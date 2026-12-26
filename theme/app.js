/* ==========================================================================
   BonsAI — UI Logic (Vanilla JS, plain language for everyday users)
   Connects Status Bar, "My PC", "My models", task advisor, "Explore"
   (offline SQLite catalog + live compatibility badges), and local chat.
   ========================================================================== */

(function () {
  const STATUS_POLL_MS = 3500;
  const UPDATE_STARTUP_DELAY_MS = 4000;
  const UPDATE_POLL_MS = 4 * 60 * 60 * 1000; // Every 4 hours while app stays open
  let backendConnected = false;
  let currentLoadedModel = null;
  let currentTask = 'email';
  let pendingUninstallId = null;
  let activeChatModel = null;
  let activeChatHistory = [];
  let toastTimer = null;
  let availableUpdate = null;
  let updatePollTimer = null;

  const i18n = window.BonsAI_i18n || { t: (_k, fb) => fb || _k, init: async () => {}, onChange: () => {} };
  const t = (key, fallback) => i18n.t(key, fallback);

  const toastEl = document.getElementById('toast');

  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('is-visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('is-visible'), 3800);
  }

  function iconForCategory(category) {
    switch (category) {
      case 'reasoning': return 'assets/icons/scissors.svg';
      case 'router': return 'assets/icons/chip-ram.svg';
      case 'utility': return 'assets/icons/lock-offline.svg';
      case 'harness': return 'assets/icons/node-graph.svg';
      case 'runtime': return 'assets/icons/download.svg';
      default: return 'assets/icons/cube-model.svg';
    }
  }

  // ---------- Tabs ----------
  const tabs = [
    { btn: document.getElementById('tab-installed'), panel: document.getElementById('panel-installed') },
    { btn: document.getElementById('tab-explore'), panel: document.getElementById('panel-explore') }
  ];

  function activateTab(index) {
    tabs.forEach((t, i) => {
      const active = i === index;
      t.btn.classList.toggle('is-active', active);
      t.btn.setAttribute('aria-selected', String(active));
      t.panel.classList.toggle('is-active', active);
    });
  }

  tabs[0].btn.addEventListener('click', () => activateTab(0));
  tabs[1].btn.addEventListener('click', () => activateTab(1));
  document.getElementById('btn-advisor-explore').addEventListener('click', () => activateTab(1));

  // ---------- DOM refs ----------
  const ramReadout = document.getElementById('ram-readout');
  const ramFill = document.getElementById('ram-fill');
  const diskReadout = document.getElementById('disk-readout');
  const loadedChip = document.getElementById('loaded-model-chip');
  const loadedLabel = document.getElementById('loaded-model-label');
  const topUnloadBtn = document.getElementById('btn-topbar-unload');
  const profileBody = document.getElementById('profile-table-body');
  const profileTitle = document.getElementById('modal-profile-title');
  const installedGrid = document.getElementById('installed-grid');
  const installedCountBadge = document.querySelector('#tab-installed .tab-count');
  const exploreGrid = document.getElementById('explore-grid');
  const exploreCountBadge = document.querySelector('#tab-explore .tab-count');
  const catalogStatusEl = document.getElementById('catalog-status');
  const advisorResultEl = document.getElementById('advisor-result').firstElementChild;

  // ---------- Status Bar ----------
  function renderStatusSnapshot(data) {
    if (!data || !data.memory || !data.disk) return;

    const mem = data.memory;
    ramReadout.textContent = `${mem.used_gb.toFixed(1)} / ${mem.total_gb.toFixed(1)} GB`;
    ramFill.style.width = `${Math.min(100, Math.max(0, mem.percent))}%`;
    diskReadout.textContent = `${data.disk.free_gb.toFixed(1)} GB`;

    const loaded = Array.isArray(data.loaded_models) ? data.loaded_models : [];
    if (loaded.length > 0) {
      const first = loaded[0];
      currentLoadedModel = first;
      const extra = loaded.length > 1 ? ` +${loaded.length - 1}` : '';
      const sizeText = first.size_gb > 0 ? ` (${first.size_gb.toFixed(1)} GB)` : '';
      loadedChip.classList.remove('is-empty');
      loadedLabel.textContent = `${t('nav.inUsePrefix', 'In uso:')} ${first.name}${sizeText}${extra}`;
      topUnloadBtn.style.display = '';
    } else {
      currentLoadedModel = null;
      loadedChip.classList.add('is-empty');
      loadedLabel.textContent = t('nav.noModelInUse', 'Nessun modello in uso');
      topUnloadBtn.style.display = 'none';
    }

    const services = Array.isArray(data.services) ? data.services : [];
    services.forEach((svc) => {
      const pill = document.querySelector(`.service-pill[data-service-id="${svc.id}"]`);
      if (!pill) return;
      pill.classList.toggle('is-running', Boolean(svc.running));
      const stateEl = pill.querySelector('.service-pill__action');
      if (stateEl) stateEl.textContent = svc.running ? t('state.on', 'Acceso') : t('state.off', 'Spento');
    });
  }

  // ---------- PC Profile ("My PC") ----------
  function renderProfile(profile) {
    if (!profile || !profileBody) return;
    const cpu = profile.cpu || {};
    const gpu = profile.gpu || {};
    const mem = profile.memory || {};
    const disk = profile.disk || {};

    profileTitle.textContent = 'Il mio PC — Dettagli';
    const gpuText = gpu.detected
      ? `${gpu.name}${gpu.vram_gb ? ` (${gpu.vram_gb.toFixed(1)} GB)` : ''}`
      : 'Nessuna scheda video dedicata (usa il processore)';

    const rows = [
      ['Sistema', profile.os_label || profile.os_platform],
      ['Processore', `${cpu.name || '—'} (${cpu.physical_cores || '?'} core)`],
      ['Memoria totale', `${mem.total_gb?.toFixed?.(1) ?? '—'} GB`],
      ['Memoria libera ora', `${mem.available_gb?.toFixed?.(1) ?? '—'} GB`],
      ['Scheda grafica', gpuText],
      ['Spazio libero disco', `${disk.free_gb?.toFixed?.(1) ?? '—'} GB su ${disk.total_gb?.toFixed?.(1) ?? '—'} GB`]
    ];

    profileBody.innerHTML = '';
    rows.forEach(([label, value]) => {
      const tr = document.createElement('tr');
      const th = document.createElement('th');
      const td = document.createElement('td');
      th.textContent = label;
      td.textContent = String(value);
      tr.appendChild(th);
      tr.appendChild(td);
      profileBody.appendChild(tr);
    });

    const techBody = document.getElementById('profile-tech-body');
    if (techBody) {
      const instructions = Array.isArray(cpu.instructions) && cpu.instructions.length > 0
        ? cpu.instructions.join(', ')
        : '—';
      techBody.innerHTML = '';
      [
        ['Architettura', cpu.architecture || '—'],
        ['Istruzioni', instructions],
        ['Thread logici', `${cpu.logical_threads || '—'}`],
        ['Percorso disco', disk.path || '—']
      ].forEach(([label, value]) => {
        const tr = document.createElement('tr');
        const th = document.createElement('th');
        const td = document.createElement('td');
        td.className = 'tech-code';
        th.textContent = label;
        td.textContent = String(value);
        tr.appendChild(th);
        tr.appendChild(td);
        techBody.appendChild(tr);
      });
    }
  }

  // ---------- Tab 1: My models ----------
  function buildInstalledCard(item) {
    const article = document.createElement('article');
    article.className = 'model-card' + (item.loaded_in_ram ? ' is-loaded' : '');

    const head = document.createElement('div');
    head.className = 'model-card__head';

    const identity = document.createElement('div');
    identity.className = 'model-card__identity';

    const iconBox = document.createElement('div');
    iconBox.className = 'model-card__icon-box';
    const icon = document.createElement('img');
    icon.className = 'icon-md';
    icon.src = item.kind === 'runtime' ? 'assets/icons/chip-ram.svg' : 'assets/icons/cube-model.svg';
    icon.alt = '';
    iconBox.appendChild(icon);

    const titleWrap = document.createElement('div');
    const h3 = document.createElement('h3');
    h3.className = 'model-card__name';
    h3.textContent = item.name;
    const eng = document.createElement('div');
    eng.className = 'model-card__engine';
    eng.textContent = item.kind === 'runtime'
      ? `Motore di avvio • ${item.runtime_label}`
      : `Gestito da ${item.runtime_label}`;
    titleWrap.appendChild(h3);
    titleWrap.appendChild(eng);

    identity.appendChild(iconBox);
    identity.appendChild(titleWrap);

    const badge = document.createElement('span');
    if (item.kind === 'runtime') {
      badge.className = item.loaded_in_ram ? 'badge badge--recommended' : 'badge badge--idle';
      badge.textContent = item.loaded_in_ram ? 'Acceso' : 'Spento';
    } else {
      badge.className = item.loaded_in_ram ? 'badge badge--active' : 'badge badge--recommended';
      badge.textContent = item.loaded_in_ram ? 'In uso' : "Pronto all'uso";
    }

    head.appendChild(identity);
    head.appendChild(badge);

    const desc = document.createElement('p');
    desc.className = 'model-card__desc';
    desc.textContent = item.description || 'Pronto sul tuo computer.';

    const meta = document.createElement('div');
    meta.className = 'model-meta';
    [
      ['Tipo', item.kind === 'runtime' ? 'Motore' : 'Assistente'],
      ['Peso', item.disk_gb <= 2.5 ? 'Leggero' : 'Medio'],
      ['Spazio', `${Number(item.disk_gb || 0).toFixed(1)} GB`]
    ].forEach(([label, value]) => {
      const box = document.createElement('div');
      box.className = 'model-meta__item';
      box.innerHTML = `<span class="model-meta__label">${label}</span><span class="model-meta__value metric-num">${value}</span>`;
      meta.appendChild(box);
    });

    const actions = document.createElement('div');
    actions.className = 'model-card__actions';

    const useBtn = document.createElement('button');
    useBtn.type = 'button';
    useBtn.className = 'btn btn--primary';
    useBtn.textContent = item.kind === 'runtime' ? (item.loaded_in_ram ? 'Ferma' : 'Avvia') : 'Usa';
    useBtn.addEventListener('click', async () => {
      if (item.kind === 'runtime') {
        await toggleService(item.runtime, item.runtime_label, item.loaded_in_ram);
      } else {
        openChatModal(item);
      }
    });
    actions.appendChild(useBtn);

    if (item.kind === 'model' && item.loaded_in_ram) {
      const unloadBtn = document.createElement('button');
      unloadBtn.type = 'button';
      unloadBtn.className = 'btn';
      unloadBtn.textContent = 'Metti in pausa';
      unloadBtn.addEventListener('click', () => performUnload(item.runtime, item.name));
      actions.appendChild(unloadBtn);
    }

    const delBtn = document.createElement('button');
    delBtn.type = 'button';
    delBtn.className = 'btn btn--danger-outline';
    delBtn.innerHTML = '<img class="icon-sm" src="assets/icons/trash.svg" alt=""><span>Rimuovi</span>';
    delBtn.addEventListener('click', () => openRealUninstallModal(item.id, item.name));
    actions.appendChild(delBtn);

    article.appendChild(head);
    article.appendChild(desc);
    article.appendChild(meta);
    article.appendChild(actions);
    return article;
  }

  function renderInstalledItems(items) {
    if (installedCountBadge) installedCountBadge.textContent = String(items.length);
    installedGrid.innerHTML = '';

    if (items.length === 0) {
      const empty = document.createElement('article');
      empty.className = 'empty-state';
      empty.innerHTML =
        '<img class="empty-state__art" src="assets/brand/bonsai-mark.svg" alt="BonsAI">' +
        '<div>' +
        `<h3 class="empty-state__title">${t('empty.title', 'Non hai ancora scaricato nessun modello')}</h3>` +
        `<p class="empty-state__text">${t('empty.text', 'Nessun problema: vai su Esplora e scegli un modello consigliato per te.')}</p>` +
        `<button type="button" class="btn btn--cta" id="btn-empty-go-explore"><img class="icon-sm" src="assets/icons/download.svg" alt=""><span>${t('empty.cta', 'Apri Esplora')}</span></button>` +
        '</div>';
      installedGrid.appendChild(empty);
      const goBtn = document.getElementById('btn-empty-go-explore');
      if (goBtn) goBtn.addEventListener('click', () => activateTab(1));
      return;
    }

    items.forEach((item) => installedGrid.appendChild(buildInstalledCard(item)));
  }

  // ---------- Tab 2: Explore (offline catalog) ----------
  function buildExploreCard(entry) {
    const article = document.createElement('article');
    article.className = 'model-card';

    const head = document.createElement('div');
    head.className = 'model-card__head';

    const identity = document.createElement('div');
    identity.className = 'model-card__identity';

    const iconBox = document.createElement('div');
    iconBox.className = 'model-card__icon-box';
    const icon = document.createElement('img');
    icon.className = 'icon-md';
    icon.src = iconForCategory(entry.category);
    icon.alt = '';
    iconBox.appendChild(icon);

    const titleWrap = document.createElement('div');
    const h3 = document.createElement('h3');
    h3.className = 'model-card__name';
    h3.textContent = entry.name;
    const sub = document.createElement('div');
    sub.className = 'model-card__engine';
    sub.textContent = `${entry.category_label} • ${entry.license}`;
    titleWrap.appendChild(h3);
    titleWrap.appendChild(sub);

    identity.appendChild(iconBox);
    identity.appendChild(titleWrap);

    const badge = document.createElement('span');
    if (entry.compatibility === 'recommended') {
      badge.className = 'badge badge--recommended';
      badge.textContent = t('badge.recommended', entry.compatibility_label);
    } else if (entry.compatibility === 'borderline') {
      badge.className = 'badge badge--borderline';
      badge.textContent = t('badge.borderline', entry.compatibility_label);
    } else {
      badge.className = 'badge badge--unsuitable';
      badge.textContent = t('badge.unsuitable', entry.compatibility_label);
    }

    head.appendChild(identity);
    head.appendChild(badge);

    const desc = document.createElement('p');
    desc.className = 'model-card__desc';
    desc.textContent = entry.description;

    const compatNote = document.createElement('p');
    compatNote.className = 'model-card__engine';
    compatNote.textContent = entry.compatibility_reason;

    const meta = document.createElement('div');
    meta.className = 'model-meta';
    const sizeWord = Number(entry.disk_gb) <= 2.5
      ? t('card.light', 'Leggero')
      : Number(entry.disk_gb) <= 6
        ? t('card.medium', 'Medio')
        : t('card.large', 'Grande');
    [
      [t('card.memory', 'Memoria'), `~${Number(entry.ram_gb).toFixed(1)} GB`],
      [t('card.space', 'Spazio disco'), `${Number(entry.disk_gb).toFixed(1)} GB`],
      [t('card.size', 'Taglia'), sizeWord]
    ].forEach(([label, value]) => {
      const box = document.createElement('div');
      box.className = 'model-meta__item';
      box.innerHTML = `<span class="model-meta__label">${label}</span><span class="model-meta__value metric-num">${value}</span>`;
      meta.appendChild(box);
    });

    const links = document.createElement('div');
    links.className = 'model-card__links';
    if (entry.official_url) {
      const a = document.createElement('a');
      a.href = entry.official_url;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.textContent = `Pagina ufficiale (${entry.source_label})`;
      links.appendChild(a);
    }

    const actions = document.createElement('div');
    actions.className = 'model-card__actions';

    if (entry.installed) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn btn--primary';
      btn.textContent = t('card.alreadyOnPc', 'Già sul PC → Apri');
      btn.addEventListener('click', () => activateTab(0));
      actions.appendChild(btn);
    } else if (entry.compatibility === 'unsuitable') {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn';
      btn.disabled = true;
      btn.textContent = t('card.tooBig', 'Troppo grande per il tuo PC');
      actions.appendChild(btn);
    } else if (entry.ollama_tag) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn btn--cta';
      btn.innerHTML = `<img class="icon-sm" src="assets/icons/download.svg" alt=""><span>${t('card.install', 'Scarica e installa')}</span>`;
      btn.addEventListener('click', () => installFromCatalog(entry.id, entry.name));
      actions.appendChild(btn);
    } else if (entry.official_url) {
      const a = document.createElement('a');
      a.className = 'btn';
      a.href = entry.official_url;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.textContent = t('card.openDownload', 'Apri pagina download');
      actions.appendChild(a);
    }

    article.appendChild(head);
    article.appendChild(desc);
    article.appendChild(compatNote);
    article.appendChild(meta);
    article.appendChild(links);
    article.appendChild(actions);
    return article;
  }

  // ---------- API Calls ----------
  async function pollStatus() {
    try {
      const resp = await fetch('/api/status', { cache: 'no-store' });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      backendConnected = true;
      renderStatusSnapshot(data);
    } catch (_) {
      // Silent fallback when backend is offline
    }
  }

  async function refreshModels() {
    try {
      const resp = await fetch('/api/models', { cache: 'no-store' });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      backendConnected = true;
      renderInstalledItems(Array.isArray(data.items) ? data.items : []);
    } catch (_) {
      // Offline
    }
  }

  async function refreshCatalog() {
    const q = document.getElementById('search-catalog').value.trim();
    const category = document.getElementById('filter-type').value;
    const compat = document.getElementById('filter-compat').value;
    const sort = document.getElementById('filter-sort').value;

    const params = new URLSearchParams({ q, category, compat, sort });
    try {
      const resp = await fetch(`/api/catalog?${params.toString()}`, { cache: 'no-store' });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      const items = Array.isArray(data.items) ? data.items : [];
      if (exploreCountBadge) exploreCountBadge.textContent = String(data.count || items.length);

      exploreGrid.innerHTML = '';
      if (items.length === 0) {
        const empty = document.createElement('article');
        empty.className = 'model-card';
        empty.innerHTML = '<h3 class="model-card__name">Nessun risultato</h3><p class="model-card__desc">Prova a cambiare la ricerca o i filtri qui sopra.</p>';
        exploreGrid.appendChild(empty);
      } else {
        items.forEach((entry) => exploreGrid.appendChild(buildExploreCard(entry)));
      }

      if (data.last_sync) {
        const when = new Date(data.last_sync).toLocaleString('it-IT', { dateStyle: 'short', timeStyle: 'short' });
        catalogStatusEl.textContent = `Catalogo salvato sul PC (funziona anche senza internet) • Ultimo controllo: ${when}`;
      }
    } catch (_) {
      catalogStatusEl.textContent = 'Apri BonsAI dall\'app desktop per consultare il catalogo completo.';
    }
  }

  async function refreshAdvisor(task) {
    currentTask = task;
    try {
      const resp = await fetch(`/api/advisor?task=${encodeURIComponent(task)}`, { cache: 'no-store' });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const rec = await resp.json();
      if (rec.recommended_item) {
        advisorResultEl.textContent = `Ti consigliamo: ${rec.reason}`;
      } else {
        advisorResultEl.textContent = `Per "${rec.task_label}" ti consigliamo: ${rec.explore_suggestion}. Trovi tutto in Esplora!`;
      }
    } catch (_) {
      advisorResultEl.textContent = 'Scegli un modello adatto al tuo PC nella sezione Esplora.';
    }
  }

  async function toggleService(serviceId, serviceName, isRunning) {
    const action = isRunning ? 'stop' : 'start';
    try {
      const resp = await fetch(`/api/services/${encodeURIComponent(serviceId)}/${action}`, { method: 'POST' });
      const data = await resp.json();
      showToast(data.message || `${serviceName}: operazione completata.`);
      await pollStatus();
      await refreshModels();
    } catch (_) {
      showToast(`Errore durante l'operazione su ${serviceName}.`);
    }
  }

  async function performUnload(runtime, name) {
    try {
      const resp = await fetch('/api/models/unload', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ runtime, name })
      });
      const data = await resp.json();
      showToast(data.message || 'Memoria liberata.');
      await pollStatus();
      await refreshModels();
    } catch (_) {
      showToast('Non riesco a liberare la memoria in questo momento.');
    }
  }

  async function installFromCatalog(entryId, name) {
    try {
      const resp = await fetch('/api/catalog/install', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ entry_id: entryId })
      });
      const data = await resp.json();
      showToast(data.message || `Richiesta inviata per ${name}.`);
    } catch (_) {
      showToast(`Errore durante il download di ${name}.`);
    }
  }

  async function openRealUninstallModal(itemId, fallbackName) {
    pendingUninstallId = itemId;
    document.getElementById('uninstall-target-name').textContent = fallbackName;
    document.getElementById('uninstall-impact-text').textContent = 'Controllo in corso…';
    openModal('modal-uninstall');

    try {
      const resp = await fetch(`/api/models/impact?item_id=${encodeURIComponent(itemId)}`, { cache: 'no-store' });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const impact = await resp.json();
      document.getElementById('uninstall-target-name').textContent = impact.name;
      const lines = [...(impact.warnings || [])];
      if (Array.isArray(impact.dependents) && impact.dependents.length > 0) {
        lines.push(`Coinvolti: ${impact.dependents.join(', ')}.`);
      }
      document.getElementById('uninstall-impact-text').textContent = lines.join(' ');
    } catch (_) {
      document.getElementById('uninstall-impact-text').textContent =
        'Confermi di voler rimuovere questo elemento?';
    }
  }

  // ---------- UI Events ----------
  document.querySelectorAll('.service-pill').forEach((pill) => {
    pill.addEventListener('click', () => {
      if (!backendConnected) return;
      toggleService(pill.dataset.serviceId, pill.dataset.service, pill.classList.contains('is-running'));
    });
  });

  topUnloadBtn.addEventListener('click', () => {
    if (!currentLoadedModel) return;
    const runtimeId = currentLoadedModel.runtime.toLowerCase().replace(/\s+/g, '-');
    performUnload(runtimeId, currentLoadedModel.name);
  });

  document.querySelectorAll('#task-selector .task-chip').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#task-selector .task-chip').forEach((b) => b.classList.remove('is-selected'));
      btn.classList.add('is-selected');
      refreshAdvisor(btn.dataset.task);
    });
  });

  ['search-catalog', 'filter-type', 'filter-compat', 'filter-sort'].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener(id === 'search-catalog' ? 'input' : 'change', refreshCatalog);
  });

  document.getElementById('btn-sync-catalog').addEventListener('click', async () => {
    showToast('Controllo aggiornamenti del catalogo…');
    try {
      const resp = await fetch('/api/catalog/sync', { method: 'POST' });
      const data = await resp.json();
      showToast(data.message || 'Catalogo aggiornato.');
      await refreshCatalog();
    } catch (_) {
      showToast('Impossibile aggiornare ora: il catalogo locale resta disponibile.');
    }
  });

  function openModal(id) { document.getElementById(id).classList.add('is-open'); }
  function closeModal(id) { document.getElementById(id).classList.remove('is-open'); }

  // ---------- Simple local chat ----------
  const chatLog = document.getElementById('chat-log');
  const chatForm = document.getElementById('chat-form');
  const chatInput = document.getElementById('chat-input');
  const chatSendBtn = document.getElementById('chat-send-btn');

  function appendChatBubble(role, text) {
    if (!chatLog) return;
    const div = document.createElement('div');
    div.className = `chat-bubble chat-bubble--${role}`;
    div.textContent = text;
    chatLog.appendChild(div);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  function openChatModal(item) {
    activeChatModel = item;
    activeChatHistory = [];
    document.getElementById('modal-chat-title').textContent = item.name;
    document.getElementById('modal-chat-subtitle').textContent =
      `Conversazione privata in locale (${item.runtime_label})`;
    chatLog.innerHTML = '';
    appendChatBubble('system', `Pronto! Tutto ciò che scrivi resta sul tuo PC (${item.name}).`);
    openModal('modal-chat');
    if (chatInput) chatInput.focus();
  }

  if (chatForm) {
    chatForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!activeChatModel) return;
      const text = chatInput.value.trim();
      if (!text) return;

      chatInput.value = '';
      appendChatBubble('user', text);
      activeChatHistory.push({ role: 'user', content: text });
      chatSendBtn.disabled = true;

      try {
        const resp = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            runtime: activeChatModel.runtime,
            model: activeChatModel.name,
            messages: activeChatHistory
          })
        });
        const data = await resp.json();
        const reply = data.reply || 'Nessuna risposta ricevuta.';
        appendChatBubble(data.ok ? 'assistant' : 'system', reply);
        if (data.ok) {
          activeChatHistory.push({ role: 'assistant', content: reply });
        }
      } catch (_) {
        appendChatBubble('system', 'Errore di comunicazione con il motore locale.');
      } finally {
        chatSendBtn.disabled = false;
        chatInput.focus();
        pollStatus();
      }
    });
  }

  document.getElementById('btn-open-profile').addEventListener('click', async () => {
    try {
      const resp = await fetch('/api/profile', { cache: 'no-store' });
      if (resp.ok) renderProfile(await resp.json());
    } catch (_) {
      // Keep default message
    }
    openModal('modal-profile');
  });

  document.querySelectorAll('[data-close-modal]').forEach((btn) => {
    btn.addEventListener('click', () => closeModal(btn.dataset.closeModal));
  });

  document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.classList.remove('is-open');
    });
  });

  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-action="go-explore"]');
    if (btn) activateTab(1);
  });

  document.getElementById('btn-confirm-uninstall').addEventListener('click', async () => {
    closeModal('modal-uninstall');
    if (!pendingUninstallId) return;
    try {
      const resp = await fetch('/api/models/uninstall', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ item_id: pendingUninstallId, confirm: true })
      });
      const data = await resp.json();
      showToast(data.message || 'Rimozione completata.');
      pendingUninstallId = null;
      await pollStatus();
      await refreshModels();
      await refreshCatalog();
      await refreshAdvisor(currentTask);
    } catch (_) {
      showToast('Errore durante la rimozione.');
    }
  });

  // ---------- Auto-Updater ----------
  const updateIndicatorBtn = document.getElementById('btn-update-indicator');
  const updateCheckBtn = document.getElementById('btn-check-updates');
  const updateCheckFeedback = document.getElementById('update-check-feedback');
  const updateNotesEl = document.getElementById('update-notes');
  const updateCurrentVerEl = document.getElementById('update-current-ver');
  const updateLatestVerEl = document.getElementById('update-latest-ver');
  const updateProgressWrap = document.getElementById('update-progress-wrap');
  const updateProgressFill = document.getElementById('update-progress-fill');
  const updateProgressText = document.getElementById('update-progress-text');
  const updateFallbackWrap = document.getElementById('update-fallback');
  const updateFallbackText = document.getElementById('update-fallback-text');
  const updateFallbackLink = document.getElementById('update-fallback-link');
  const updateNowBtn = document.getElementById('btn-update-now');
  const updateLaterBtn = document.getElementById('btn-update-later');
  const updateSkipBtn = document.getElementById('btn-update-skip');

  function formatTemplate(template, vars) {
    return Object.keys(vars).reduce(
      (acc, k) => acc.replace(new RegExp(`\\{${k}\\}`, 'g'), String(vars[k])),
      template
    );
  }

  function showUpdateModal(info) {
    if (!info) return;
    availableUpdate = info;
    if (updateCurrentVerEl) updateCurrentVerEl.textContent = `v${info.current_version || '—'}`;
    if (updateLatestVerEl) updateLatestVerEl.textContent = `v${info.latest_version || '—'}`;
    if (updateNotesEl) {
      updateNotesEl.textContent = (info.release_notes || '').trim()
        || t('update.noNotes', 'Questa versione include miglioramenti e correzioni per rendere BonsAI ancora più affidabile.');
    }
    if (updateProgressWrap) updateProgressWrap.style.display = 'none';
    if (updateProgressFill) updateProgressFill.style.width = '0%';
    if (updateFallbackWrap) updateFallbackWrap.style.display = 'none';
    if (updateNowBtn) updateNowBtn.disabled = false;
    openModal('modal-update');
  }

  async function checkForUpdates(manual) {
    if (manual && updateCheckFeedback) {
      updateCheckFeedback.textContent = t('update.checking', 'Controllo aggiornamenti in corso…');
    }
    if (manual && updateCheckBtn) updateCheckBtn.disabled = true;

    try {
      const resp = await fetch('/api/update/check', { cache: 'no-store' });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();

      if (data.error && !data.update_available) {
        if (manual && updateCheckFeedback) {
          updateCheckFeedback.textContent = t('update.offline', 'Impossibile controllare gli aggiornamenti ora. Riprova più tardi.');
        }
        return;
      }

      if (data.update_available) {
        availableUpdate = data;
        if (updateIndicatorBtn) {
          updateIndicatorBtn.style.display = '';
          const labelEl = document.getElementById('update-indicator-label');
          if (labelEl) labelEl.textContent = `v${data.latest_version}`;
        }
        if (manual && updateCheckFeedback) updateCheckFeedback.textContent = '';
        showUpdateModal(data);
      } else {
        if (updateIndicatorBtn) updateIndicatorBtn.style.display = 'none';
        if (manual) {
          const msg = formatTemplate(
            t('update.upToDate', 'BonsAI è già aggiornato (v{version}).'),
            { version: data.current_version || '—' }
          );
          if (updateCheckFeedback) updateCheckFeedback.textContent = msg;
          showToast(msg);
        }
      }
    } catch (_) {
      // Silent on automatic startup/periodic checks when offline
      if (manual && updateCheckFeedback) {
        updateCheckFeedback.textContent = t('update.offline', 'Impossibile controllare gli aggiornamenti ora. Riprova più tardi.');
      }
    } finally {
      if (manual && updateCheckBtn) updateCheckBtn.disabled = false;
    }
  }

  function showUpdateFallback(url, message) {
    if (updateFallbackWrap) updateFallbackWrap.style.display = '';
    if (updateFallbackText) {
      updateFallbackText.textContent = message
        || t('update.fallbackManual', 'Puoi scaricare e installare manualmente la nuova versione dal link qui sotto.');
    }
    if (updateFallbackLink && url) updateFallbackLink.href = url;
    if (updateNowBtn) updateNowBtn.disabled = false;
  }

  function startUpdateStatusPolling(fallbackUrl) {
    clearInterval(updatePollTimer);
    updatePollTimer = setInterval(async () => {
      try {
        const resp = await fetch('/api/update/status', { cache: 'no-store' });
        if (!resp.ok) return;
        const st = await resp.json();
        const pct = Math.min(100, Math.max(0, Number(st.progress || 0)));
        if (updateProgressFill) updateProgressFill.style.width = `${pct}%`;

        if (st.status === 'downloading') {
          if (updateProgressText) {
            updateProgressText.textContent = `${t('update.downloading', "Download dell'aggiornamento in corso…")} (${pct}%)`;
          }
        } else if (st.status === 'ready') {
          clearInterval(updatePollTimer);
          if (st.fallback_required) {
            showUpdateFallback(st.download_url || fallbackUrl);
          } else if (updateProgressText) {
            updateProgressText.textContent = t(
              'update.readyRestart',
              "Download completato. BonsAI si riavvierà per completare l'aggiornamento."
            );
          }
        } else if (st.status === 'error') {
          clearInterval(updatePollTimer);
          showUpdateFallback(st.download_url || fallbackUrl, st.error);
        }
      } catch (_) {
        // Server likely shutting down to run the installer
        clearInterval(updatePollTimer);
      }
    }, 450);
  }

  if (updateIndicatorBtn) {
    updateIndicatorBtn.addEventListener('click', () => {
      if (availableUpdate) showUpdateModal(availableUpdate);
      else checkForUpdates(true);
    });
  }

  if (updateCheckBtn) {
    updateCheckBtn.addEventListener('click', () => checkForUpdates(true));
  }

  if (updateLaterBtn) {
    updateLaterBtn.addEventListener('click', () => closeModal('modal-update'));
  }

  if (updateSkipBtn) {
    updateSkipBtn.addEventListener('click', async () => {
      const targetVer = availableUpdate && availableUpdate.latest_version;
      closeModal('modal-update');
      if (!targetVer) return;
      try {
        await fetch('/api/update/skip', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ version: targetVer })
        });
        if (updateIndicatorBtn) updateIndicatorBtn.style.display = 'none';
        availableUpdate = null;
        showToast(t('update.skippedToast', 'Versione saltata. Ti avviseremo quando uscirà una versione più recente.'));
      } catch (_) {
        // ignore
      }
    });
  }

  if (updateNowBtn) {
    updateNowBtn.addEventListener('click', async () => {
      if (!availableUpdate) return;
      updateNowBtn.disabled = true;
      if (updateFallbackWrap) updateFallbackWrap.style.display = 'none';
      if (updateProgressWrap) updateProgressWrap.style.display = '';
      if (updateProgressFill) updateProgressFill.style.width = '5%';
      if (updateProgressText) {
        updateProgressText.textContent = t('update.downloading', "Download dell'aggiornamento in corso…");
      }

      try {
        const resp = await fetch('/api/update/download-and-install', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            download_url: availableUpdate.download_url || '',
            asset_name: availableUpdate.asset_name || ''
          })
        });
        const data = await resp.json();
        if (data.fallback_required) {
          if (updateProgressWrap) updateProgressWrap.style.display = 'none';
          showUpdateFallback(data.download_url || availableUpdate.download_url);
          return;
        }
        startUpdateStatusPolling(data.download_url || availableUpdate.download_url);
      } catch (_) {
        showUpdateFallback(availableUpdate.download_url);
      }
    });
  }

  // ---------- Bootstrap ----------
  if (window.location.protocol.startsWith('http')) {
    i18n.onChange(async () => {
      await pollStatus();
      await refreshModels();
      await refreshAdvisor(currentTask);
      await refreshCatalog();
    });
    (async () => {
      await i18n.init();
      await pollStatus();
      await refreshModels();
      await refreshAdvisor(currentTask);
      await refreshCatalog();
    })();
    setInterval(pollStatus, STATUS_POLL_MS);
    // Automatic non-blocking update check shortly after launch + every 4 hours
    setTimeout(() => checkForUpdates(false), UPDATE_STARTUP_DELAY_MS);
    setInterval(() => checkForUpdates(false), UPDATE_POLL_MS);
  }
})();
