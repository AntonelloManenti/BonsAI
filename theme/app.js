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

  // ---------- Tab 1: 5-Category Inventory ----------
  let customScanDirs = [];

  function setBadgeCount(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = String(value);
  }

  function buildTextModelCard(item) {
    const runtimeRunning = item.runtime_running !== false;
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
    icon.src = 'assets/icons/cube-model.svg';
    icon.alt = '';
    iconBox.appendChild(icon);

    const titleWrap = document.createElement('div');
    const h3 = document.createElement('h3');
    h3.className = 'model-card__name';
    h3.textContent = item.name;
    const eng = document.createElement('div');
    eng.className = 'model-card__engine';
    eng.textContent = `Gestito da ${item.runtime_label}`;
    titleWrap.appendChild(h3);
    titleWrap.appendChild(eng);

    identity.appendChild(iconBox);
    identity.appendChild(titleWrap);

    const badge = document.createElement('span');
    if (item.loaded_in_ram) {
      badge.className = 'badge badge--active';
      badge.textContent = 'In uso';
    } else if (runtimeRunning) {
      badge.className = 'badge badge--recommended';
      badge.textContent = "Pronto all'uso";
    } else {
      badge.className = 'badge badge--idle';
      badge.textContent = 'Motore spento';
    }

    head.appendChild(identity);
    head.appendChild(badge);

    const desc = document.createElement('p');
    desc.className = 'model-card__desc';
    desc.textContent = runtimeRunning
      ? (item.description || 'Pronto sul tuo computer.')
      : `Pronto sul disco — avvia ${item.runtime_label} per usarlo.`;

    const meta = document.createElement('div');
    meta.className = 'model-meta';
    [
      ['Motore', item.runtime_label],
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
    useBtn.className = runtimeRunning ? 'btn btn--primary' : 'btn btn--cta';
    useBtn.textContent = runtimeRunning ? 'Usa' : `Avvia ${item.runtime_label} e usa`;
    useBtn.addEventListener('click', async () => {
      if (!runtimeRunning) {
        await toggleService(item.runtime, item.runtime_label, false);
        return;
      }
      openChatModal(item);
    });
    actions.appendChild(useBtn);

    if (item.loaded_in_ram) {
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

  function renderTextModels(models) {
    if (installedCountBadge) installedCountBadge.textContent = String(models.length);
    setBadgeCount('count-text-models', models.length);
    installedGrid.innerHTML = '';

    if (models.length === 0) {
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

    models.forEach((item) => installedGrid.appendChild(buildTextModelCard(item)));
  }

  function renderSpecializedModels(items, lastScan) {
    const grid = document.getElementById('specialized-grid');
    const metaEl = document.getElementById('specialized-scan-meta');
    setBadgeCount('count-specialized-models', items.length);
    if (metaEl && lastScan) {
      const when = new Date(lastScan).toLocaleString('it-IT', { dateStyle: 'short', timeStyle: 'short' });
      metaEl.textContent = `Modelli trovati fuori da Ollama (OCR, PII, audio, ONNX, GGUF) • Ultima scansione: ${when}`;
    }
    if (!grid) return;
    grid.innerHTML = '';
    if (items.length === 0) {
      grid.innerHTML = '<p class="inv-empty-note">Nessun modello specializzato rilevato fuori da Ollama. Puoi aggiungere cartelle personalizzate in <strong>Il mio PC</strong>.</p>';
      return;
    }
    items.forEach((item) => {
      const article = document.createElement('article');
      article.className = 'model-card';
      article.innerHTML =
        `<div class="model-card__head">` +
          `<div class="model-card__identity">` +
            `<div class="model-card__icon-box"><img class="icon-md" src="assets/icons/node-graph.svg" alt=""></div>` +
            `<div><h3 class="model-card__name"></h3><div class="model-card__engine"></div></div>` +
          `</div>` +
          `<span class="badge badge--recommended"></span>` +
        `</div>` +
        `<p class="model-card__desc"></p>` +
        `<div class="model-meta">` +
          `<div class="model-meta__item"><span class="model-meta__label">Formato</span><span class="model-meta__value metric-num"></span></div>` +
          `<div class="model-meta__item"><span class="model-meta__label">Origine</span><span class="model-meta__value"></span></div>` +
          `<div class="model-meta__item"><span class="model-meta__label">Peso</span><span class="model-meta__value metric-num"></span></div>` +
        `</div>`;
      article.querySelector('.model-card__name').textContent = item.name;
      article.querySelector('.model-card__engine').textContent = item.filename || '';
      article.querySelector('.badge').textContent = item.category || 'Locale';
      article.querySelector('.model-card__desc').textContent = item.description || '';
      const vals = article.querySelectorAll('.model-meta__value');
      vals[0].textContent = item.extension || '—';
      vals[1].textContent = item.source || '—';
      vals[2].textContent = item.size_mb >= 1024 ? `${Number(item.disk_gb).toFixed(1)} GB` : `${item.size_mb} MB`;
      grid.appendChild(article);
    });
  }

  function renderRuntimes(runtimes) {
    const grid = document.getElementById('runtimes-grid');
    setBadgeCount('count-runtimes', runtimes.length);
    if (!grid) return;
    grid.innerHTML = '';
    runtimes.forEach((rt) => {
      const article = document.createElement('article');
      article.className = 'model-card' + (rt.running ? ' is-loaded' : '');

      const head = document.createElement('div');
      head.className = 'model-card__head';
      const title = document.createElement('h3');
      title.className = 'model-card__name';
      title.textContent = rt.name;
      const badge = document.createElement('span');
      badge.className = rt.running ? 'badge badge--active' : 'badge badge--idle';
      badge.textContent = rt.running ? 'Acceso' : 'Spento';
      head.appendChild(title);
      head.appendChild(badge);

      const desc = document.createElement('p');
      desc.className = 'model-card__desc';
      if (!rt.installed && !rt.running) {
        desc.textContent = 'Non rilevato come installato su questo PC.';
      } else {
        desc.textContent = rt.model_count > 0
          ? `${rt.model_count} modelli collegati`
          : 'Pronto sul sistema.';
      }

      const actions = document.createElement('div');
      actions.className = 'model-card__actions';
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = rt.running ? 'btn' : 'btn btn--primary';
      btn.textContent = rt.running ? 'Ferma' : 'Avvia';
      btn.disabled = !rt.installed && !rt.running;
      btn.addEventListener('click', () => toggleService(rt.id, rt.name, rt.running));
      actions.appendChild(btn);

      article.appendChild(head);
      article.appendChild(desc);
      article.appendChild(actions);
      grid.appendChild(article);
    });
  }

  function renderAiApps(apps) {
    const grid = document.getElementById('ai-apps-grid');
    setBadgeCount('count-ai-apps', apps.length);
    if (!grid) return;
    grid.innerHTML = '';
    if (apps.length === 0) {
      grid.innerHTML = '<p class="inv-empty-note">Nessuna app AI o agente aggiuntivo rilevato.</p>';
      return;
    }
    apps.forEach((app) => {
      const row = document.createElement('div');
      row.className = 'compact-row';
      row.innerHTML =
        `<div class="compact-row__info"><div class="compact-row__title"></div><div class="compact-row__sub"></div></div>` +
        `<span class="badge badge--recommended"></span>`;
      row.querySelector('.compact-row__title').textContent = app.name;
      row.querySelector('.compact-row__sub').textContent = app.role || '';
      row.querySelector('.badge').textContent = app.status || 'Installato';
      grid.appendChild(row);
    });
  }

  function renderCloudKeys(keys) {
    const grid = document.getElementById('cloud-keys-grid');
    setBadgeCount('count-cloud-keys', keys.length);
    if (!grid) return;
    grid.innerHTML = '';
    if (keys.length === 0) {
      grid.innerHTML = '<p class="inv-empty-note">Nessuna chiave API cloud rilevata (solo ambiente locale).</p>';
      return;
    }
    keys.forEach((k) => {
      const row = document.createElement('div');
      row.className = 'compact-row';
      row.innerHTML =
        `<div class="compact-row__info"><div class="compact-row__title"></div><div class="compact-row__sub"></div></div>` +
        `<span class="badge badge--borderline">Presente</span>`;
      row.querySelector('.compact-row__title').textContent = k.service;
      row.querySelector('.compact-row__sub').textContent = `Fonte: ${k.source}`;
      grid.appendChild(row);
    });
  }

  function renderCustomScanDirs(dirs) {
    customScanDirs = Array.isArray(dirs) ? [...dirs] : [];
    const list = document.getElementById('custom-scan-dirs-list');
    if (!list) return;
    list.innerHTML = '';
    if (customScanDirs.length === 0) {
      const li = document.createElement('li');
      li.className = 'compact-row__sub';
      li.textContent = 'Nessuna cartella personalizzata aggiunta.';
      list.appendChild(li);
      return;
    }
    customScanDirs.forEach((dirPath, idx) => {
      const li = document.createElement('li');
      li.className = 'scan-dir-item';
      const span = document.createElement('span');
      span.textContent = dirPath;
      const rmBtn = document.createElement('button');
      rmBtn.type = 'button';
      rmBtn.className = 'btn';
      rmBtn.textContent = 'Rimuovi';
      rmBtn.addEventListener('click', async () => {
        const next = customScanDirs.filter((_, i) => i !== idx);
        await saveCustomScanDirs(next);
      });
      li.appendChild(span);
      li.appendChild(rmBtn);
      list.appendChild(li);
    });
  }

  async function saveCustomScanDirs(dirs) {
    try {
      const resp = await fetch('/api/settings/scan-dirs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dirs })
      });
      if (resp.ok) {
        const data = await resp.json();
        renderCustomScanDirs(data.custom_scan_dirs || dirs);
        showToast('Cartelle aggiornate. Nuova scansione in corso…');
        await refreshInventory(true);
      }
    } catch (_) {
      showToast('Impossibile salvare le cartelle.');
    }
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

  async function refreshInventory(forceScan) {
    try {
      const url = forceScan ? '/api/inventory/scan' : '/api/inventory';
      const opts = forceScan ? { method: 'POST' } : { cache: 'no-store' };
      const resp = await fetch(url, opts);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      backendConnected = true;
      renderTextModels(Array.isArray(data.text_models) ? data.text_models : []);
      renderSpecializedModels(Array.isArray(data.specialized_models) ? data.specialized_models : [], data.last_scan);
      renderRuntimes(Array.isArray(data.runtimes) ? data.runtimes : []);
      renderAiApps(Array.isArray(data.ai_apps) ? data.ai_apps : []);
      renderCloudKeys(Array.isArray(data.cloud_keys) ? data.cloud_keys : []);
      renderCustomScanDirs(Array.isArray(data.custom_scan_dirs) ? data.custom_scan_dirs : []);
    } catch (_) {
      // Offline
    }
  }

  async function refreshModels() {
    await refreshInventory(false);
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
    showToast(isRunning ? `Arresto di ${serviceName}…` : `Avvio di ${serviceName} in corso…`);
    try {
      const resp = await fetch(`/api/services/${encodeURIComponent(serviceId)}/${action}`, { method: 'POST' });
      const data = await resp.json();
      showToast(data.message || `${serviceName}: operazione completata.`);
      await pollStatus();
      await refreshInventory(false);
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

  const rescanBtn = document.getElementById('btn-rescan-local');
  if (rescanBtn) {
    rescanBtn.addEventListener('click', async () => {
      rescanBtn.disabled = true;
      showToast('Scansione cartelle locali in corso…');
      await refreshInventory(true);
      showToast('Scansione completata.');
      rescanBtn.disabled = false;
    });
  }

  const addScanDirBtn = document.getElementById('btn-add-scan-dir');
  if (addScanDirBtn) {
    addScanDirBtn.addEventListener('click', async () => {
      const input = document.getElementById('input-custom-scan-dir');
      const val = input ? input.value.trim() : '';
      if (!val) return;
      input.value = '';
      await saveCustomScanDirs([...customScanDirs, val]);
    });
  }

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
            updateProgressText.textContent = `Scaricamento aggiornamento… ${pct}%`;
          }
        } else if (st.status === 'completed') {
          clearInterval(updatePollTimer);
          if (updateFallbackWrap) updateFallbackWrap.style.display = 'none';
          if (updateProgressText) {
            updateProgressText.textContent = st.message
              || 'Aggiornamento scaricato. Apri il file per completare.';
          }
          if (updateNowBtn) updateNowBtn.disabled = false;
        } else if (st.status === 'ready') {
          clearInterval(updatePollTimer);
          if (st.fallback_required) {
            showUpdateFallback(st.download_url || fallbackUrl, st.error || st.message);
          } else if (updateProgressText) {
            updateProgressText.textContent = st.message || t(
              'update.readyRestart',
              "Download completato. BonsAI si riavvierà per completare l'aggiornamento."
            );
          }
        } else if (st.status === 'error') {
          clearInterval(updatePollTimer);
          showUpdateFallback(st.download_url || fallbackUrl, st.error || st.message);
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

  // ---------- App Info (Side-by-Side Stable/Beta) & Settings Panel ----------
  let appInfo = null;
  let autoCheckUpdatesEnabled = true;

  const betaBadgeBtn = document.getElementById('btn-beta-badge');
  const openSettingsBtn = document.getElementById('btn-open-settings');
  const settingsVersionEl = document.getElementById('settings-version-label');
  const settingsChannelEl = document.getElementById('settings-channel-label');
  const settingsAutoToggle = document.getElementById('settings-auto-updates');
  const settingsCheckBtn = document.getElementById('btn-settings-check-updates');
  const settingsUpdateNowBtn = document.getElementById('btn-settings-update-now');
  const settingsSkipBtn = document.getElementById('btn-settings-skip-update');
  const settingsFeedbackEl = document.getElementById('settings-update-feedback');
  const settingsRepoLink = document.getElementById('settings-repo-link');
  const settingsReleasesLink = document.getElementById('settings-releases-link');

  function applyAppIdentity(info) {
    if (!info) return;
    appInfo = info;
    document.title = `${info.app_name || 'BonsAI'} — Small Models, Local Power: Your AI Manager`;

    const favPng = document.getElementById('favicon-png');
    const favIco = document.getElementById('favicon-ico');
    const favApple = document.getElementById('favicon-apple');
    if (favPng && info.icon_favicon) favPng.href = info.icon_favicon;
    if (favIco && info.icon_ico) favIco.href = info.icon_ico;
    if (favApple && info.icon_apple) favApple.href = info.icon_apple;

    if (betaBadgeBtn) {
      if (info.is_beta) {
        betaBadgeBtn.style.display = 'inline-flex';
        betaBadgeBtn.textContent = `BETA • v${info.version}`;
      } else {
        betaBadgeBtn.style.display = 'none';
      }
    }

    if (settingsVersionEl) {
      settingsVersionEl.textContent = `${info.app_name} v${info.version}`;
    }
    if (settingsChannelEl) {
      settingsChannelEl.textContent = info.is_beta ? 'Versione Beta / Anteprima' : 'Versione Stabile';
      settingsChannelEl.classList.toggle('is-beta', Boolean(info.is_beta));
    }
    if (settingsRepoLink && info.repo_url) settingsRepoLink.href = info.repo_url;
    if (settingsReleasesLink && info.releases_url) settingsReleasesLink.href = info.releases_url;
  }

  async function loadAppInfoAndSettings() {
    try {
      const resp = await fetch('/api/app-info', { cache: 'no-store' });
      if (resp.ok) applyAppIdentity(await resp.json());
    } catch (_) { /* ignore offline */ }
    try {
      const resp = await fetch('/api/settings', { cache: 'no-store' });
      if (resp.ok) {
        const s = await resp.json();
        autoCheckUpdatesEnabled = s.auto_check_updates !== false;
        if (settingsAutoToggle) settingsAutoToggle.checked = autoCheckUpdatesEnabled;
      }
    } catch (_) { /* ignore offline */ }
  }

  if (betaBadgeBtn) betaBadgeBtn.addEventListener('click', () => openModal('modal-settings'));
  if (openSettingsBtn) openSettingsBtn.addEventListener('click', () => openModal('modal-settings'));

  if (settingsAutoToggle) {
    settingsAutoToggle.addEventListener('change', async () => {
      autoCheckUpdatesEnabled = Boolean(settingsAutoToggle.checked);
      try {
        await fetch('/api/settings', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            language: (i18n && i18n.getLanguage ? i18n.getLanguage() : 'en'),
            auto_check_updates: autoCheckUpdatesEnabled,
          }),
        });
        showToast(autoCheckUpdatesEnabled ? 'Controllo automatico aggiornamenti attivo.' : 'Controllo automatico disattivato.');
      } catch (_) {
        showToast('Impossibile salvare la preferenza.');
      }
    });
  }

  if (settingsCheckBtn) {
    settingsCheckBtn.addEventListener('click', async () => {
      settingsCheckBtn.disabled = true;
      if (settingsFeedbackEl) settingsFeedbackEl.textContent = 'Controllo aggiornamenti in corso…';
      if (settingsUpdateNowBtn) settingsUpdateNowBtn.style.display = 'none';
      if (settingsSkipBtn) settingsSkipBtn.style.display = 'none';
      try {
        const resp = await fetch('/api/update/check', { cache: 'no-store' });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        if (data.update_available) {
          availableUpdate = data;
          if (settingsFeedbackEl) {
            settingsFeedbackEl.textContent = `Nuova versione disponibile: v${data.latest_version}`;
          }
          if (settingsUpdateNowBtn) settingsUpdateNowBtn.style.display = '';
          if (settingsSkipBtn) settingsSkipBtn.style.display = '';
        } else if (data.error) {
          if (settingsFeedbackEl) settingsFeedbackEl.textContent = 'Impossibile controllare gli aggiornamenti ora.';
        } else {
          if (settingsFeedbackEl) settingsFeedbackEl.textContent = 'BonsAI è già aggiornato.';
        }
      } catch (_) {
        if (settingsFeedbackEl) settingsFeedbackEl.textContent = 'Impossibile controllare gli aggiornamenti ora.';
      } finally {
        settingsCheckBtn.disabled = false;
      }
    });
  }

  if (settingsUpdateNowBtn) {
    settingsUpdateNowBtn.addEventListener('click', () => {
      closeModal('modal-settings');
      if (availableUpdate) showUpdateModal(availableUpdate);
    });
  }

  if (settingsSkipBtn) {
    settingsSkipBtn.addEventListener('click', async () => {
      if (!availableUpdate || !availableUpdate.latest_version) return;
      try {
        await fetch('/api/update/skip', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ version: availableUpdate.latest_version }),
        });
        settingsUpdateNowBtn.style.display = 'none';
        settingsSkipBtn.style.display = 'none';
        if (settingsFeedbackEl) settingsFeedbackEl.textContent = `Versione v${availableUpdate.latest_version} saltata.`;
      } catch (_) { /* ignore */ }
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
      await loadAppInfoAndSettings();
      await i18n.init();
      await pollStatus();
      await refreshModels();
      await refreshAdvisor(currentTask);
      await refreshCatalog();
    })();
    setInterval(pollStatus, STATUS_POLL_MS);
    // Automatic non-blocking update check shortly after launch + every 4 hours (if enabled)
    setTimeout(() => { if (autoCheckUpdatesEnabled) checkForUpdates(false); }, UPDATE_STARTUP_DELAY_MS);
    setInterval(() => { if (autoCheckUpdatesEnabled) checkForUpdates(false); }, UPDATE_POLL_MS);
  }
})();
