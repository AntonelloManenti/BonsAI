/* ==========================================================================
   BonsAI — Catalog Section Module (ui/sections/catalog/catalog.js)
   Offline-first discovery, honest PC compatibility, and safe download/install.
   No chat, no prompt box, and no use button live here (Home only).
   ========================================================================== */

(function () {
  let latestData = null;
  let isSyncing = false;
  let pollTimer = null;
  let activeDownload = null; // { entry_id, progress, status, message }
  let specialtyOptionsCache = [];

  const filters = {
    q: '',
    compat: 'all',
    use: 'all',
    specialty: 'all',
    sort: 'compatibility',
  };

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

  function formatDate(iso) {
    if (!iso) return 'Mai aggiornato';
    try {
      const d = new Date(iso);
      if (Number.isNaN(d.getTime())) return iso;
      return d.toLocaleString('it-IT', { dateStyle: 'short', timeStyle: 'short' });
    } catch (_) {
      return iso;
    }
  }

  function compatBadgeClass(compat) {
    if (compat === 'recommended') return 'mypc-badge mypc-badge--ok';
    if (compat === 'borderline') return 'mypc-badge mypc-badge--warn';
    if (compat === 'unsuitable') return 'mypc-badge mypc-badge--danger';
    return 'mypc-badge';
  }

  function openConfirmModal(title, bodyText, confirmLabel, onConfirm) {
    let backdrop = document.getElementById('modal-catalog-confirm');
    if (!backdrop) {
      backdrop = el('div', 'modal-backdrop');
      backdrop.id = 'modal-catalog-confirm';
      backdrop.setAttribute('role', 'dialog');
      backdrop.setAttribute('aria-modal', 'true');
      const modal = el('div', 'modal');
      const head = el('div', 'modal__head');
      const h2 = el('h2', 'modal__title');
      h2.id = 'modal-catalog-confirm-title';
      const closeBtn = el('button', 'modal__close', '×');
      closeBtn.type = 'button';
      closeBtn.setAttribute('aria-label', 'Chiudi');
      closeBtn.addEventListener('click', () => backdrop.classList.remove('is-open'));
      head.appendChild(h2);
      head.appendChild(closeBtn);

      const p = el('p', 'modal__body-text');
      p.id = 'modal-catalog-confirm-body';

      const actions = el('div', 'modal__actions');
      const cancelBtn = el('button', 'btn', 'Annulla');
      cancelBtn.type = 'button';
      cancelBtn.addEventListener('click', () => backdrop.classList.remove('is-open'));
      const okBtn = el('button', 'btn btn--cta', 'Procedi comunque');
      okBtn.type = 'button';
      okBtn.id = 'modal-catalog-confirm-ok';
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

    document.getElementById('modal-catalog-confirm-title').textContent = title;
    document.getElementById('modal-catalog-confirm-body').textContent = bodyText;
    const oldOk = document.getElementById('modal-catalog-confirm-ok');
    const newOk = oldOk.cloneNode(true);
    newOk.textContent = confirmLabel || 'Procedi comunque';
    oldOk.parentNode.replaceChild(newOk, oldOk);
    newOk.addEventListener('click', async () => {
      backdrop.classList.remove('is-open');
      if (typeof onConfirm === 'function') await onConfirm();
    });
    backdrop.classList.add('is-open');
  }

  function startInstallPolling(container, ctx) {
    clearInterval(pollTimer);
    pollTimer = setInterval(async () => {
      try {
        const resp = await fetch('/api/catalog-v2/install-status', { cache: 'no-store' });
        if (!resp.ok) return;
        const st = await resp.json();
        activeDownload = st;
        renderCardsOnly(container, ctx);
        if (st.status === 'completed' || st.status === 'error') {
          clearInterval(pollTimer);
          if (ctx && ctx.showToast && st.message) ctx.showToast(st.message);
          if (st.status === 'completed') {
            await fetchCatalog(container, ctx);
          }
        }
      } catch (_) {
        clearInterval(pollTimer);
      }
    }, 500);
  }

  async function triggerInstall(item, destination, confirmUnsuitable, container, ctx) {
    try {
      const resp = await fetch('/api/catalog-v2/install', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          entry_id: item.id,
          destination: destination || 'bonsai-builtin',
          confirm_unsuitable: Boolean(confirmUnsuitable),
        }),
      });
      const data = await resp.json();
      if (data.requires_confirm) {
        openConfirmModal(
          `Conferma installazione di ${item.name}`,
          `${data.message} Vuoi davvero procedere comunque con l'installazione?`,
          'Sì, installa comunque',
          () => triggerInstall(item, destination, true, container, ctx)
        );
        return;
      }
      if (!data.ok) {
        if (ctx && ctx.showToast) ctx.showToast(data.message || 'Installazione non avviata.');
        return;
      }
      activeDownload = {
        entry_id: item.id,
        status: 'downloading',
        progress: 5,
        message: data.message || 'Download avviato…',
      };
      renderCardsOnly(container, ctx);
      startInstallPolling(container, ctx);
    } catch (_) {
      if (ctx && ctx.showToast) ctx.showToast('Impossibile avviare il download.');
    }
  }

  function buildCatalogCard(item, destinations, container, ctx, options) {
    const isHighlight = Boolean(options && options.highlight);
    const card = el('article', isHighlight ? 'catalog-card catalog-card--highlight' : 'catalog-card');

    // Header row: name + honest compatibility badge
    const head = el('div', 'catalog-card__head');
    head.appendChild(el('h3', 'catalog-card__title', item.name));
    head.appendChild(el('span', compatBadgeClass(item.compat), item.compat_label));
    card.appendChild(head);

    // Subtle missing-specialist badge for uncovered Home use cases
    if (Array.isArray(item.missing_for_titles) && item.missing_for_titles.length > 0 && !item.already_installed) {
      const preview = item.missing_for_titles.slice(0, 2).join(', ');
      const suffix = item.missing_for_titles.length > 2 ? ` (+${item.missing_for_titles.length - 2})` : '';
      const missingBadge = el('span', 'catalog-missing-badge', `Ti manca per: ${preview}${suffix}`);
      missingBadge.title = item.missing_for_titles.join(', ');
      card.appendChild(missingBadge);
    }

    // 1-line role summary aligned to specialty_registry
    card.appendChild(el('p', 'catalog-card__desc', item.role_summary || item.description));

    // Honest 1-sentence reason
    card.appendChild(el('p', 'catalog-card__reason', item.compat_reason));

    // Meta: disk + recommended RAM
    const meta = el('div', 'catalog-card__meta');
    meta.appendChild(el('span', '', `Spazio: ~${formatGb(item.disk_gb)}`));
    meta.appendChild(el('span', '', `RAM cons.: ~${formatGb(item.ram_gb)}`));
    card.appendChild(meta);

    // Specialty badge (single source of truth) + use-case tags
    const tags = el('div', 'catalog-card__tags');
    if (item.specialty_label) {
      tags.appendChild(el('span', 'mypc-badge catalog-spec-badge', item.specialty_label));
    }
    if (Array.isArray(item.use_labels)) {
      item.use_labels.forEach((lbl) => {
        if (lbl !== item.specialty_label) {
          tags.appendChild(el('span', 'mypc-badge', lbl));
        }
      });
    }
    if (tags.children.length > 0) {
      card.appendChild(tags);
    }

    // Download progress bar for active item
    const isDownloadingThis = activeDownload && activeDownload.entry_id === item.id && activeDownload.status === 'downloading';
    if (isDownloadingThis) {
      const prog = el('div', 'catalog-progress');
      const bar = el('div', 'mypc-meter__bar');
      const fill = el('span', 'mypc-meter__fill');
      fill.style.width = `${Math.min(100, Math.max(5, Number(activeDownload.progress || 5)))}%`;
      bar.appendChild(fill);
      prog.appendChild(bar);
      prog.appendChild(el('p', 'mypc-meter__sub', activeDownload.message || 'Download in corso…'));
      card.appendChild(prog);
    }

    // Actions footer (no chat, no prompt box, no use action)
    const footer = el('div', 'catalog-card__footer');
    if (item.already_installed) {
      const instWrap = el('div', 'catalog-installed-note');
      instWrap.appendChild(el('span', 'mypc-badge mypc-badge--ok', 'Già installato'));
      instWrap.appendChild(el('span', 'catalog-installed-sub', 'Gestiscilo in I miei modelli'));
      footer.appendChild(instWrap);
    } else {
      let selectedDest = 'bonsai-builtin';
      if (destinations.length > 1 && item.ollama_tag) {
        const destSel = el('select', 'catalog-select');
        destSel.setAttribute('aria-label', 'Destinazione installazione');
        destinations.forEach((d) => {
          const opt = el('option', '', d.label);
          opt.value = d.id;
          destSel.appendChild(opt);
        });
        destSel.addEventListener('change', () => {
          selectedDest = destSel.value;
        });
        footer.appendChild(destSel);
      } else {
        footer.appendChild(el('p', 'catalog-dest-note', 'Destinazione: Motore BonsAI integrato'));
      }

      const btnRow = el('div', 'catalog-btn-row');
      const installBtn = el('button', 'btn btn--cta', isDownloadingThis ? 'Download…' : 'Installa');
      installBtn.type = 'button';
      installBtn.disabled = Boolean(isDownloadingThis);
      installBtn.addEventListener('click', () => {
        triggerInstall(item, selectedDest, false, container, ctx);
      });
      btnRow.appendChild(installBtn);

      if (item.official_url) {
        const repoLink = el('a', 'btn', 'Vedi pagina ufficiale');
        repoLink.href = item.official_url;
        repoLink.target = '_blank';
        repoLink.rel = 'noopener noreferrer';
        btnRow.appendChild(repoLink);
      }
      footer.appendChild(btnRow);
    }

    if (item.already_installed && item.official_url) {
      const repoLink = el('a', 'btn', 'Vedi pagina ufficiale');
      repoLink.href = item.official_url;
      repoLink.target = '_blank';
      repoLink.rel = 'noopener noreferrer';
      footer.appendChild(repoLink);
    }

    card.appendChild(footer);
    return card;
  }

  function renderSpecialtyPills(container, ctx) {
    const pillsWrap = container.querySelector('#catalog-specialty-pills');
    if (!pillsWrap) return;
    pillsWrap.innerHTML = '';

    const opts = (latestData && Array.isArray(latestData.specialty_options) && latestData.specialty_options.length > 0)
      ? latestData.specialty_options
      : specialtyOptionsCache;

    if (Array.isArray(opts) && opts.length > 0) {
      specialtyOptionsCache = opts;
    }

    const allOptions = [{ id: 'all', label: 'Tutti' }].concat(specialtyOptionsCache);
    allOptions.forEach((opt) => {
      const btn = el(
        'button',
        filters.specialty === opt.id ? 'catalog-pill is-active' : 'catalog-pill',
        opt.label
      );
      btn.type = 'button';
      btn.setAttribute('aria-pressed', filters.specialty === opt.id ? 'true' : 'false');
      btn.addEventListener('click', () => {
        filters.specialty = opt.id;
        filters.use = 'all';
        renderSpecialtyPills(container, ctx);
        fetchCatalog(container, ctx);
      });
      pillsWrap.appendChild(btn);
    });
  }

  function renderCardsOnly(container, ctx) {
    const grid = container.querySelector('#catalog-grid');
    const highlightSection = container.querySelector('#catalog-missing-section');
    const highlightGrid = container.querySelector('#catalog-missing-grid');
    if (!grid || !latestData) return;
    grid.innerHTML = '';

    const items = Array.isArray(latestData.items) ? latestData.items : [];
    const destinations = Array.isArray(latestData.destinations)
      ? latestData.destinations
      : [{ id: 'bonsai-builtin', label: 'Motore BonsAI integrato (GGUF)' }];

    // Highlight only recommended specialists for uncovered Home use cases when viewing all
    const showMissingHighlight = Boolean(
      highlightSection && highlightGrid &&
      filters.specialty === 'all' &&
      !filters.q.trim() &&
      filters.compat !== 'unsuitable' &&
      filters.compat !== 'borderline'
    );

    if (highlightSection && highlightGrid) {
      const missingRecommended = showMissingHighlight
        ? items.filter((it) => it.is_recommended_missing)
        : [];
      if (missingRecommended.length > 0) {
        highlightSection.hidden = false;
        highlightGrid.innerHTML = '';
        missingRecommended.forEach((item) => {
          highlightGrid.appendChild(buildCatalogCard(item, destinations, container, ctx, { highlight: true }));
        });
      } else {
        highlightSection.hidden = true;
        highlightGrid.innerHTML = '';
      }
    }

    if (items.length === 0) {
      grid.appendChild(el('p', 'mypc-muted', 'Nessun modello trovato con questi filtri.'));
      return;
    }

    items.forEach((item) => {
      grid.appendChild(buildCatalogCard(item, destinations, container, ctx, { highlight: false }));
    });
  }

  function renderShell(container, ctx) {
    container.innerHTML = '';
    const page = el('div', 'mypc-page');

    // Header
    const header = el('header', 'mypc-header');
    const titleBox = el('div', 'mypc-header__text');
    titleBox.appendChild(el('h1', 'mypc-title', 'Catalogo'));
    titleBox.appendChild(
      el(
        'p',
        'mypc-subtitle',
        'Scopri modelli open-source locali, controlla la compatibilità reale col tuo PC e installali con un clic.'
      )
    );
    const actions = el('div', 'mypc-header__actions');
    const syncBtn = el('button', 'btn btn--cta', isSyncing ? 'Aggiornamento…' : 'Aggiorna catalogo');
    syncBtn.type = 'button';
    syncBtn.disabled = isSyncing;
    syncBtn.addEventListener('click', async () => {
      isSyncing = true;
      syncBtn.disabled = true;
      syncBtn.textContent = 'Aggiornamento…';
      try {
        await fetch('/api/catalog-v2/sync', { method: 'POST' });
        await fetchCatalog(container, ctx);
        if (ctx && ctx.showToast) ctx.showToast('Catalogo locale aggiornato.');
      } catch (_) {
        if (ctx && ctx.showToast) ctx.showToast('Impossibile aggiornare il catalogo ora.');
      } finally {
        isSyncing = false;
        syncBtn.disabled = false;
        syncBtn.textContent = 'Aggiorna catalogo';
      }
    });
    actions.appendChild(syncBtn);
    header.appendChild(titleBox);
    header.appendChild(actions);
    page.appendChild(header);

    // Optional live low free RAM warning
    if (latestData && latestData.low_ram_warning) {
      const warn = el('div', 'mypc-alert');
      warn.setAttribute('role', 'alert');
      warn.textContent = latestData.low_ram_warning;
      page.appendChild(warn);
    }

    // Filter bar
    const filterBar = el('section', 'mypc-card catalog-filters');
    const searchInput = el('input', 'mypc-dir-input');
    searchInput.type = 'search';
    searchInput.placeholder = 'Cerca per nome o utilizzo…';
    searchInput.value = filters.q;
    searchInput.addEventListener('input', () => {
      filters.q = searchInput.value;
      fetchCatalog(container, ctx);
    });

    const compatSel = el('select', 'catalog-select');
    compatSel.setAttribute('aria-label', 'Compatibilità col tuo PC');
    [
      ['all', 'Compatibilità: Tutti'],
      ['recommended', 'Consigliati'],
      ['borderline', 'Al limite'],
      ['unsuitable', 'Non adatti'],
    ].forEach(([val, lbl]) => {
      const opt = el('option', '', lbl);
      opt.value = val;
      if (filters.compat === val) opt.selected = true;
      compatSel.appendChild(opt);
    });
    compatSel.addEventListener('change', () => {
      filters.compat = compatSel.value;
      fetchCatalog(container, ctx);
    });

    const useSel = el('select', 'catalog-select');
    useSel.setAttribute('aria-label', 'Utilizzo');
    [
      ['all', 'Utilizzo: Tutti'],
      ['testi', 'Testi ed email'],
      ['pdf', 'Riassunti / PDF'],
      ['domande', 'Domande veloci'],
      ['codice', 'Codice'],
      ['traduzioni', 'Traduzioni'],
      ['ocr_privacy', 'OCR / Privacy'],
    ].forEach(([val, lbl]) => {
      const opt = el('option', '', lbl);
      opt.value = val;
      if (filters.use === val) opt.selected = true;
      useSel.appendChild(opt);
    });
    useSel.addEventListener('change', () => {
      filters.use = useSel.value;
      filters.specialty = 'all';
      fetchCatalog(container, ctx);
    });

    const sortSel = el('select', 'catalog-select');
    sortSel.setAttribute('aria-label', 'Ordinamento');
    [
      ['compatibility', 'Più adatti al tuo PC'],
      ['size', 'Più leggeri'],
      ['name', 'Nome'],
    ].forEach(([val, lbl]) => {
      const opt = el('option', '', lbl);
      opt.value = val;
      if (filters.sort === val) opt.selected = true;
      sortSel.appendChild(opt);
    });
    sortSel.addEventListener('change', () => {
      filters.sort = sortSel.value;
      fetchCatalog(container, ctx);
    });

    filterBar.appendChild(searchInput);
    filterBar.appendChild(compatSel);
    filterBar.appendChild(useSel);
    filterBar.appendChild(sortSel);
    page.appendChild(filterBar);

    // Quick specialty filter pills generated dynamically from specialty_registry
    const pillsWrap = el('div', 'catalog-pills');
    pillsWrap.id = 'catalog-specialty-pills';
    pillsWrap.setAttribute('role', 'group');
    pillsWrap.setAttribute('aria-label', 'Filtri rapidi per specialità');
    page.appendChild(pillsWrap);
    renderSpecialtyPills(container, ctx);

    // Highlight section: recommended specialists for uncovered Home use cases
    const missingSection = el('section', 'catalog-highlight-section');
    missingSection.id = 'catalog-missing-section';
    missingSection.hidden = true;
    const missingHead = el('div', 'catalog-highlight-section__head');
    missingHead.appendChild(el('h2', 'catalog-section-title', 'Consigliati per il tuo PC'));
    missingHead.appendChild(
      el(
        'p',
        'catalog-section-sub',
        'Specialisti leggeri adatti al tuo hardware per i casi d\'uso della Home ancora scoperti.'
      )
    );
    missingSection.appendChild(missingHead);
    const missingGrid = el('div', 'catalog-grid');
    missingGrid.id = 'catalog-missing-grid';
    missingSection.appendChild(missingGrid);
    page.appendChild(missingSection);

    // Subtle last updated timestamp
    const metaRow = el(
      'p',
      'mypc-scan-meta',
      latestData
        ? `Ultimo aggiornamento catalogo: ${formatDate(latestData.updated_at)} • ${latestData.count || 0} voci`
        : 'Caricamento catalogo locale…'
    );
    metaRow.id = 'catalog-meta-row';
    page.appendChild(metaRow);

    const grid = el('div', 'catalog-grid');
    grid.id = 'catalog-grid';
    page.appendChild(grid);

    container.appendChild(page);
    renderSpecialtyPills(page, ctx);
    renderCardsOnly(container, ctx);
  }

  async function fetchCatalog(container, ctx) {
    try {
      const params = new URLSearchParams({
        q: filters.q || '',
        compat: filters.compat || 'all',
        use: filters.use || 'all',
        specialty: filters.specialty || 'all',
        sort: filters.sort || 'compatibility',
      });
      const resp = await fetch(`/api/catalog-v2?${params.toString()}`, { cache: 'no-store' });
      if (resp.ok) {
        let data = await resp.json();
        // If deep-linked with compat=recommended and none match, fall back to all sorted best-first
        if (
          filters.specialty !== 'all' &&
          filters.compat === 'recommended' &&
          Number(data.count || 0) === 0
        ) {
          filters.compat = 'all';
          const fallbackParams = new URLSearchParams({
            q: filters.q || '',
            compat: 'all',
            use: filters.use || 'all',
            specialty: filters.specialty || 'all',
            sort: 'compatibility',
          });
          const fbResp = await fetch(`/api/catalog-v2?${fallbackParams.toString()}`, { cache: 'no-store' });
          if (fbResp.ok) {
            data = await fbResp.json();
          }
        }
        latestData = data;
        renderSpecialtyPills(container, ctx);
        const metaRow = container.querySelector('#catalog-meta-row');
        if (metaRow) {
          metaRow.textContent = `Ultimo aggiornamento catalogo: ${formatDate(latestData.updated_at)} • ${latestData.count || 0} voci`;
        }
        renderCardsOnly(container, ctx);
      }
    } catch (_) {
      if (ctx && ctx.showToast) ctx.showToast('Impossibile leggere il catalogo locale.');
    }
  }

  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.catalog = {
    id: 'catalog',
    render(container, ctx) {
      if (ctx && ctx.navOptions && (ctx.navOptions.specialty || ctx.navOptions.use || ctx.navOptions.compat)) {
        filters.q = '';
        filters.specialty = ctx.navOptions.specialty ? String(ctx.navOptions.specialty) : 'all';
        filters.use = ctx.navOptions.specialty ? 'all' : (ctx.navOptions.use ? String(ctx.navOptions.use) : 'all');
        filters.compat = ctx.navOptions.compat ? String(ctx.navOptions.compat) : 'recommended';
        filters.sort = 'compatibility';
      } else {
        filters.q = '';
        filters.specialty = 'all';
        filters.use = 'all';
        filters.compat = 'all';
        filters.sort = 'compatibility';
      }
      renderShell(container, ctx);
      if (window.location.protocol.startsWith('http')) {
        fetchCatalog(container, ctx).then(() => {
          renderShell(container, ctx);
        });
      }
    },
  };
})();
