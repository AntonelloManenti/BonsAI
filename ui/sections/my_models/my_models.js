/* ==========================================================================
   BonsAI — My Models Section Module (ui/sections/my_models/my_models.js)
   Dedicated strictly to inspecting, stopping/unloading, and safely removing
   models already on the PC. Models are NEVER used/chatted with here (Home only).
   ========================================================================== */

(function () {
  let latestData = null;
  let isScanning = false;

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function formatGb(val) {
    const num = Number(val || 0);
    if (!Number.isFinite(num) || num <= 0) return '—';
    return `${num.toFixed(1)} GB`;
  }

  function openConfirmModal(title, bodyText, confirmLabel, onConfirm) {
    let backdrop = document.getElementById('modal-mymodels-confirm');
    if (!backdrop) {
      backdrop = el('div', 'modal-backdrop');
      backdrop.id = 'modal-mymodels-confirm';
      backdrop.setAttribute('role', 'dialog');
      backdrop.setAttribute('aria-modal', 'true');
      const modal = el('div', 'modal');
      const head = el('div', 'modal__head');
      const h2 = el('h2', 'modal__title');
      h2.id = 'modal-mymodels-confirm-title';
      const closeBtn = el('button', 'modal__close', '×');
      closeBtn.type = 'button';
      closeBtn.setAttribute('aria-label', 'Chiudi');
      closeBtn.addEventListener('click', () => backdrop.classList.remove('is-open'));
      head.appendChild(h2);
      head.appendChild(closeBtn);

      const p = el('p', 'modal__body-text');
      p.id = 'modal-mymodels-confirm-body';

      const actions = el('div', 'modal__actions');
      const cancelBtn = el('button', 'btn', 'Annulla');
      cancelBtn.type = 'button';
      cancelBtn.addEventListener('click', () => backdrop.classList.remove('is-open'));
      const okBtn = el('button', 'btn btn--cta', 'Conferma');
      okBtn.type = 'button';
      okBtn.id = 'modal-mymodels-confirm-ok';
      actions.appendChild(cancelBtn);
      actions.appendChild(okBtn);

      modal.appendChild(head);
      modal.appendChild(p);
      modal.appendChild(actions);
      backdrop.appendChild(modal);
      backdrop.addEventListener('click', (e) => {
        if (e.target === backdrop) backdrop.classList.remove('is-open');
      });
      document.body.appendChild(backdrop);
    }

    document.getElementById('modal-mymodels-confirm-title').textContent = title;
    document.getElementById('modal-mymodels-confirm-body').textContent = bodyText;
    const oldOk = document.getElementById('modal-mymodels-confirm-ok');
    const newOk = oldOk.cloneNode(true);
    newOk.textContent = confirmLabel || 'Conferma';
    oldOk.parentNode.replaceChild(newOk, oldOk);
    newOk.addEventListener('click', async () => {
      backdrop.classList.remove('is-open');
      if (typeof onConfirm === 'function') await onConfirm();
    });
    backdrop.classList.add('is-open');
  }

  function makeBadge(text, level) {
    const cls = level === 'ok'
      ? 'mypc-badge mypc-badge--ok'
      : level === 'warn'
        ? 'mypc-badge mypc-badge--warn'
        : level === 'danger'
          ? 'mypc-badge mypc-badge--danger'
          : 'mypc-badge';
    return el('span', cls, text);
  }

  async function unloadModel(model, container, ctx) {
    try {
      const resp = await fetch('/api/models/unload', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ runtime: model.runtime_id, name: model.name }),
      });
      const data = await resp.json();
      if (ctx && ctx.showToast) ctx.showToast(data.message || 'Modello scaricato dalla RAM.');
      await fetchModels(container, ctx, false);
    } catch (_) {
      if (ctx && ctx.showToast) ctx.showToast('Impossibile scaricare il modello dalla RAM.');
    }
  }

  async function uninstallModel(model, kind, container, ctx) {
    try {
      const resp = await fetch('/api/my-models/uninstall', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: model.id, kind, confirm: true }),
      });
      const data = await resp.json();
      if (ctx && ctx.showToast) ctx.showToast(data.message || 'Operazione completata.');
      if (data.inventory) {
        latestData = data.inventory;
        render(container, ctx, latestData);
      } else {
        await fetchModels(container, ctx, true);
      }
    } catch (_) {
      if (ctx && ctx.showToast) ctx.showToast('Errore durante la disinstallazione.');
    }
  }

  async function openFolder(pathStr, ctx) {
    try {
      const resp = await fetch('/api/my-models/open-folder', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: pathStr }),
      });
      const data = await resp.json();
      if (ctx && ctx.showToast && data.message) ctx.showToast(data.message);
    } catch (_) {
      if (ctx && ctx.showToast) ctx.showToast('Impossibile aprire la cartella.');
    }
  }

  async function toggleEngine(engine, action, container, ctx) {
    try {
      const resp = await fetch(`/api/my-pc/runtime/${encodeURIComponent(engine.adapter_id)}/${action}`, {
        method: 'POST',
      });
      const data = await resp.json();
      if (ctx && ctx.showToast && data.message) ctx.showToast(data.message);
      await fetchModels(container, ctx, true);
    } catch (_) {
      if (ctx && ctx.showToast) ctx.showToast('Operazione non riuscita.');
    }
  }

  function render(container, ctx, data) {
    container.innerHTML = '';
    const page = el('div', 'mypc-page');

    // ---------- Header ----------
    const header = el('header', 'mypc-header');
    const titleBox = el('div', 'mypc-header__text');
    titleBox.appendChild(el('h1', 'mypc-title', 'I miei modelli'));
    titleBox.appendChild(
      el(
        'p',
        'mypc-subtitle',
        'Gestisci, ferma o rimuovi in sicurezza i modelli e i motori presenti sul tuo PC. Per usare un modello, vai alla Home.'
      )
    );
    const actions = el('div', 'mypc-header__actions');
    const refreshBtn = el('button', 'btn btn--cta', isScanning ? 'Scansione in corso…' : 'Aggiorna scansione');
    refreshBtn.type = 'button';
    refreshBtn.disabled = isScanning;
    refreshBtn.addEventListener('click', () => fetchModels(container, ctx, true));
    actions.appendChild(refreshBtn);
    header.appendChild(titleBox);
    header.appendChild(actions);
    page.appendChild(header);

    if (!data) {
      const loading = el('div', 'mypc-card');
      loading.appendChild(el('p', 'mypc-muted', 'Lettura dei modelli locali in corso…'));
      page.appendChild(loading);
      container.appendChild(page);
      return;
    }

    const managed = Array.isArray(data.managed_models) ? data.managed_models : [];
    const others = Array.isArray(data.other_models) ? data.other_models : [];
    const engines = Array.isArray(data.engines) ? data.engines : [];

    // ---------- 1. Runtime-managed models (management only, no use action) ----------
    const managedSec = el('section', 'mypc-section');
    managedSec.appendChild(el('h2', 'mypc-section__title', `Modelli nei motori locali (${managed.length})`));
    if (managed.length === 0) {
      managedSec.appendChild(
        el('p', 'mypc-muted', 'Nessun modello gestito da motori locali trovato al momento.')
      );
    } else {
      const list = el('div', 'mypc-list');
      managed.forEach((m) => {
        const card = el('article', m.loaded_in_ram ? 'mypc-row mypc-row--highlight' : 'mypc-row');
        const info = el('div', 'mypc-row__info');
        info.appendChild(el('h3', 'mypc-row__title', m.name));
        info.appendChild(
          el(
            'p',
            'mypc-row__desc',
            `${m.runtime_label} • ${formatGb(m.disk_gb)}`
          )
        );

        const right = el('div', 'mypc-row__actions');
        const statusLvl = m.loaded_in_ram ? 'ok' : (m.engine_running ? 'idle' : 'warn');
        right.appendChild(makeBadge(m.status_label || 'Pronto — motore spento', statusLvl));

        if (m.can_unload) {
          const unloadBtn = el('button', 'btn', 'Ferma / Scarica dalla RAM');
          unloadBtn.type = 'button';
          unloadBtn.addEventListener('click', () => unloadModel(m, container, ctx));
          right.appendChild(unloadBtn);
        }

        if (m.repo_url) {
          const repoLink = el('a', 'btn', 'Vedi repo');
          repoLink.href = m.repo_url;
          repoLink.target = '_blank';
          repoLink.rel = 'noopener noreferrer';
          right.appendChild(repoLink);
        }

        const rmBtn = el('button', 'btn mymodels-btn-danger', 'Disinstalla');
        rmBtn.type = 'button';
        rmBtn.disabled = !m.can_uninstall;
        rmBtn.addEventListener('click', () => {
          openConfirmModal(
            `Disinstalla ${m.name}`,
            `Vuoi rimuovere "${m.name}" (${formatGb(m.disk_gb)}) da ${m.runtime_label}? L'operazione libera spazio su disco ma il motore resterà installato.`,
            'Sì, disinstalla',
            () => uninstallModel(m, 'managed', container, ctx)
          );
        });
        right.appendChild(rmBtn);

        card.appendChild(info);
        card.appendChild(right);
        list.appendChild(card);
      });
      managedSec.appendChild(list);
    }
    page.appendChild(managedSec);

    // ---------- 2. Other models on PC (standalone + app-owned safety lock) ----------
    const othersSec = el('section', 'mypc-section');
    othersSec.appendChild(el('h2', 'mypc-section__title', `Altri modelli sul PC (${others.length})`));
    if (others.length === 0) {
      othersSec.appendChild(
        el('p', 'mypc-muted', 'Nessun file modello standalone trovato fuori dai motori locali.')
      );
    } else {
      const list = el('div', 'mypc-list');
      others.forEach((m) => {
        const card = el('article', 'mymodels-other-card');
        const top = el('div', 'mymodels-other-card__top');
        const info = el('div', 'mypc-row__info');
        info.appendChild(el('h3', 'mypc-row__title', m.name));
        info.appendChild(
          el(
            'p',
            'mypc-row__desc',
            `${m.estimated_type} • ${formatGb(m.disk_gb)} • Origine: ${m.origin_label}`
          )
        );
        const right = el('div', 'mypc-row__actions');
        right.appendChild(makeBadge(m.estimated_type, 'idle'));

        const openBtn = el('button', 'btn', 'Apri cartella');
        openBtn.type = 'button';
        openBtn.addEventListener('click', () => openFolder(m.path || m.folder, ctx));
        right.appendChild(openBtn);

        if (m.repo_url) {
          const repoLink = el('a', 'btn', 'Vedi repo');
          repoLink.href = m.repo_url;
          repoLink.target = '_blank';
          repoLink.rel = 'noopener noreferrer';
          right.appendChild(repoLink);
        }

        const rmBtn = el('button', 'btn mymodels-btn-danger', 'Disinstalla');
        rmBtn.type = 'button';
        if (m.belongs_to_app || !m.can_uninstall) {
          rmBtn.disabled = true;
          rmBtn.title = 'Disinstallazione bloccata per sicurezza: appartiene a un\'altra app.';
        } else {
          rmBtn.addEventListener('click', () => {
            openConfirmModal(
              `Rimuovi ${m.name}`,
              `Vuoi eliminare definitivamente il file "${m.file_name || m.name}" (${formatGb(m.disk_gb)}) dal disco?`,
              'Sì, disinstalla',
              () => uninstallModel(m, 'other', container, ctx)
            );
          });
        }
        right.appendChild(rmBtn);

        top.appendChild(info);
        top.appendChild(right);
        card.appendChild(top);

        // Mandatory safety alert for models belonging to another app
        if (m.belongs_to_app && m.lock_reason) {
          const lockAlert = el('div', 'mymodels-lock-alert');
          lockAlert.setAttribute('role', 'alert');
          lockAlert.textContent = m.lock_reason;
          card.appendChild(lockAlert);
        }

        list.appendChild(card);
      });
      othersSec.appendChild(list);
    }
    page.appendChild(othersSec);

    // ---------- 3. Installed AI engines quick control ----------
    const engSec = el('section', 'mypc-section');
    engSec.appendChild(el('h2', 'mypc-section__title', 'Motori AI rilevati sul PC'));
    const engList = el('div', 'mypc-list');
    engines.forEach((eng) => {
      const row = el('article', eng.is_builtin ? 'mypc-row mypc-row--highlight' : 'mypc-row');
      const info = el('div', 'mypc-row__info');
      info.appendChild(el('h3', 'mypc-row__title', eng.name));
      if (!eng.is_builtin && eng.model_count > 0) {
        info.appendChild(
          el('p', 'mypc-row__desc', `${eng.model_count} ${eng.model_count === 1 ? 'modello collegato' : 'modelli collegati'}`)
        );
      }
      const right = el('div', 'mypc-row__actions');
      const lvl = eng.is_builtin ? (eng.ready ? 'ok' : 'warn') : (eng.running ? 'ok' : 'idle');
      right.appendChild(makeBadge(eng.status_label, lvl));

      if (eng.controllable && eng.adapter_id) {
        const btn = el('button', eng.running ? 'btn' : 'btn btn--primary', eng.running ? 'Ferma' : 'Avvia');
        btn.type = 'button';
        btn.addEventListener('click', () => {
          if (eng.running && eng.cascade_warning) {
            openConfirmModal(
              `Ferma ${eng.name}`,
              eng.cascade_warning,
              'Sì, ferma',
              () => toggleEngine(eng, 'stop', container, ctx)
            );
          } else {
            btn.disabled = true;
            btn.textContent = eng.running ? 'Arresto…' : 'Avvio…';
            toggleEngine(eng, eng.running ? 'stop' : 'start', container, ctx);
          }
        });
        right.appendChild(btn);
      }

      row.appendChild(info);
      row.appendChild(right);
      engList.appendChild(row);
    });
    engSec.appendChild(engList);
    page.appendChild(engSec);

    // ---------- 4. Compact custom folders row ----------
    const dirsSec = el('section', 'mypc-card mymodels-dirs-card');
    dirsSec.appendChild(el('h2', 'mypc-section__title', 'Cartelle personalizzate'));
    const dirForm = el('form', 'mypc-dir-form');
    const dirInput = el('input', 'mypc-dir-input');
    dirInput.type = 'text';
    dirInput.placeholder = 'Aggiungi cartella modelli (es. C:\\ModelliAI)';
    const addBtn = el('button', 'btn', 'Aggiungi cartella modelli');
    addBtn.type = 'submit';
    dirForm.appendChild(dirInput);
    dirForm.appendChild(addBtn);
    dirForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const val = dirInput.value.trim();
      if (!val) return;
      const nextDirs = Array.from(new Set([...(data.custom_scan_dirs || []), val]));
      try {
        await fetch('/api/settings/scan-dirs', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ dirs: nextDirs }),
        });
        dirInput.value = '';
        if (ctx && ctx.showToast) ctx.showToast('Cartella aggiunta. Aggiorno la scansione…');
        await fetchModels(container, ctx, true);
      } catch (_) {
        if (ctx && ctx.showToast) ctx.showToast('Impossibile salvare la cartella.');
      }
    });
    dirsSec.appendChild(dirForm);

    if (Array.isArray(data.custom_scan_dirs) && data.custom_scan_dirs.length > 0) {
      const chips = el('div', 'mypc-dir-chips');
      data.custom_scan_dirs.forEach((d) => chips.appendChild(el('span', 'mypc-badge', d)));
      dirsSec.appendChild(chips);
    }
    page.appendChild(dirsSec);

    container.appendChild(page);
  }

  async function fetchModels(container, ctx, force) {
    if (isScanning) return;
    isScanning = true;
    render(container, ctx, latestData);
    try {
      const url = force ? '/api/my-models?refresh=1' : '/api/my-models';
      const resp = await fetch(url, { method: 'GET', cache: 'no-store' });
      if (resp.ok) {
        latestData = await resp.json();
      }
    } catch (_) {
      if (ctx && ctx.showToast) ctx.showToast('Impossibile caricare i modelli locali.');
    } finally {
      isScanning = false;
      render(container, ctx, latestData);
    }
  }

  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.my_models = {
    id: 'my_models',
    render(container, ctx) {
      render(container, ctx, latestData);
      if (window.location.protocol.startsWith('http')) {
        fetchModels(container, ctx, false);
      }
    },
  };
})();
