/* ==========================================================================
   BonsAI — My PC Section Module (ui/sections/my_pc/my_pc.js)
   Operational diagnostics view backed by /api/my-pc and SQLite cache.
   No hardware detection or disk scanning logic lives inside the UI.
   ========================================================================== */

(function () {
  let latestSnapshot = null;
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

  function formatScanTime(iso) {
    if (!iso) return 'Mai eseguita';
    try {
      const d = new Date(iso);
      if (Number.isNaN(d.getTime())) return iso;
      return d.toLocaleString('it-IT', { dateStyle: 'short', timeStyle: 'short' });
    } catch (_) {
      return iso;
    }
  }

  function createMeterCard(label, valueText, subText, percent) {
    const wrap = el('div', 'mypc-meter');
    const head = el('div', 'mypc-meter__head');
    head.appendChild(el('span', 'mypc-meter__label', label));
    head.appendChild(el('strong', 'mypc-meter__value', valueText));

    const bar = el('div', 'mypc-meter__bar');
    const fill = el('span', 'mypc-meter__fill');
    const pct = Math.min(100, Math.max(0, Number(percent || 0)));
    fill.style.width = `${pct}%`;
    bar.appendChild(fill);

    wrap.appendChild(head);
    wrap.appendChild(bar);
    if (subText) wrap.appendChild(el('p', 'mypc-meter__sub', subText));
    return wrap;
  }

  function createStatusBadge(text, variant) {
    const cls = variant === 'ok'
      ? 'mypc-badge mypc-badge--ok'
      : variant === 'warn'
        ? 'mypc-badge mypc-badge--warn'
        : 'mypc-badge';
    return el('span', cls, text);
  }

  async function toggleRuntime(runtimeId, action, container, ctx) {
    const showToast = ctx && ctx.showToast;
    try {
      const resp = await fetch(`/api/my-pc/runtime/${encodeURIComponent(runtimeId)}/${action}`, {
        method: 'POST',
      });
      const data = await resp.json();
      if (data.snapshot) latestSnapshot = data.snapshot;
      if (showToast && data.message) showToast(data.message);
      renderSnapshot(container, ctx, latestSnapshot);
    } catch (_) {
      if (showToast) showToast('Operazione non riuscita. Riprova tra qualche secondo.');
    }
  }

  function renderSnapshot(container, ctx, snap) {
    container.innerHTML = '';
    const page = el('div', 'mypc-page');

    // ---------- Header ----------
    const header = el('header', 'mypc-header');
    const titleBox = el('div', 'mypc-header__text');
    titleBox.appendChild(el('h1', 'mypc-title', 'Il mio PC'));
    titleBox.appendChild(
      el(
        'p',
        'mypc-subtitle',
        'Controlla in un colpo d\'occhio la memoria disponibile, i motori AI e i modelli trovati sul tuo computer.'
      )
    );

    const actions = el('div', 'mypc-header__actions');
    const scanBtn = el(
      'button',
      'btn btn--cta',
      isScanning ? 'Analisi in corso…' : 'Aggiorna analisi'
    );
    scanBtn.type = 'button';
    scanBtn.disabled = isScanning;
    scanBtn.addEventListener('click', () => runScan(container, ctx, true));
    actions.appendChild(scanBtn);

    header.appendChild(titleBox);
    header.appendChild(actions);
    page.appendChild(header);

    if (!snap) {
      const loading = el('div', 'mypc-card');
      loading.appendChild(el('p', 'mypc-muted', 'Lettura delle informazioni del tuo PC in corso…'));
      page.appendChild(loading);
      container.appendChild(page);
      return;
    }

    const summary = snap.summary || {};
    const hw = snap.hardware || {};
    const mem = hw.memory || {};
    const disk = hw.disk || {};
    const cpu = hw.cpu || {};
    const gpu = hw.gpu || {};

    // ---------- 1. Plain-language Summary Card ----------
    const summaryCard = el('section', 'mypc-card mypc-summary');
    summaryCard.appendChild(el('span', 'mypc-kicker', 'In parole semplici'));
    summaryCard.appendChild(el('h2', 'mypc-summary__headline', summary.headline || 'Analisi del PC pronta'));
    summaryCard.appendChild(el('p', 'mypc-summary__detail', summary.detail || ''));

    const meters = el('div', 'mypc-meters');
    meters.appendChild(
      createMeterCard(
        'Memoria RAM',
        `${formatGb(mem.used_gb)} / ${formatGb(mem.total_gb)}`,
        `Libera ora: ${formatGb(mem.available_gb)}`,
        mem.percent
      )
    );
    const diskUsed = Math.max(0, Number(disk.total_gb || 0) - Number(disk.free_gb || 0));
    const diskPct = Number(disk.total_gb || 0) > 0
      ? (diskUsed / Number(disk.total_gb)) * 100
      : 0;
    meters.appendChild(
      createMeterCard(
        'Spazio libero su disco',
        formatGb(disk.free_gb),
        `Totale disco: ${formatGb(disk.total_gb)}`,
        diskPct
      )
    );
    summaryCard.appendChild(meters);
    summaryCard.appendChild(
      el('p', 'mypc-scan-meta', `Ultima analisi: ${formatScanTime(snap.scanned_at)}${snap.cached ? ' (cache locale)' : ''}`)
    );
    page.appendChild(summaryCard);

    // ---------- 1b. Side-by-Side: "What it can do" vs "What it cannot do" ----------
    const canDo = Array.isArray(summary.can_do) ? summary.can_do : [];
    const cannotDo = Array.isArray(summary.cannot_do) ? summary.cannot_do : [];
    if (canDo.length > 0 || cannotDo.length > 0) {
      const verdictGrid = el('section', 'mypc-verdict-grid');
      verdictGrid.setAttribute('aria-label', 'Cosa può e non può fare il tuo PC');

      const canCard = el('article', 'mypc-verdict-card mypc-verdict-card--can');
      const canHead = el('div', 'mypc-verdict-card__head');
      canHead.appendChild(createStatusBadge('Punti di forza', 'ok'));
      canHead.appendChild(el('h2', 'mypc-verdict-card__title', 'Cosa può fare questo PC'));
      canCard.appendChild(canHead);
      const canList = el('ul', 'mypc-verdict-list');
      canDo.forEach((item) => canList.appendChild(el('li', '', item)));
      canCard.appendChild(canList);

      const cannotCard = el('article', 'mypc-verdict-card mypc-verdict-card--limit');
      const cannotHead = el('div', 'mypc-verdict-card__head');
      cannotHead.appendChild(createStatusBadge('Limiti', 'warn'));
      cannotHead.appendChild(el('h2', 'mypc-verdict-card__title', 'Cosa non può fare (o farà con fatica)'));
      cannotCard.appendChild(cannotHead);
      const cannotList = el('ul', 'mypc-verdict-list');
      cannotDo.forEach((item) => cannotList.appendChild(el('li', '', item)));
      cannotCard.appendChild(cannotList);

      verdictGrid.appendChild(canCard);
      verdictGrid.appendChild(cannotCard);
      page.appendChild(verdictGrid);
    }

    // ---------- 2. Detected AI Engines ----------
    const enginesSec = el('section', 'mypc-section');
    enginesSec.appendChild(el('h2', 'mypc-section__title', 'Motori AI rilevati sul PC'));
    const enginesGrid = el('div', 'mypc-list');

    // Built-in BonsAI engine always visible first
    const builtin = snap.builtin_engine || {};
    const builtinRow = el('article', 'mypc-row mypc-row--highlight');
    const bInfo = el('div', 'mypc-row__info');
    bInfo.appendChild(el('h3', 'mypc-row__title', builtin.name || 'Motore BonsAI (integrato)'));
    bInfo.appendChild(el('p', 'mypc-row__desc', builtin.description || 'Motore locale gestito da BonsAI.'));
    const bActions = el('div', 'mypc-row__actions');
    bActions.appendChild(
      createStatusBadge(builtin.status_label || 'Da scaricare al primo utilizzo', builtin.ready ? 'ok' : 'warn')
    );
    builtinRow.appendChild(bInfo);
    builtinRow.appendChild(bActions);
    enginesGrid.appendChild(builtinRow);

    const detectedRuntimes = Array.isArray(snap.detected_runtimes) ? snap.detected_runtimes : [];
    detectedRuntimes.forEach((rt) => {
      const row = el('article', 'mypc-row');
      const info = el('div', 'mypc-row__info');
      info.appendChild(el('h3', 'mypc-row__title', rt.name));
      info.appendChild(el('p', 'mypc-row__desc', rt.description || rt.subcategory));
      const rActions = el('div', 'mypc-row__actions');
      rActions.appendChild(createStatusBadge(rt.running ? 'Acceso' : 'Spento', rt.running ? 'ok' : 'idle'));

      if (rt.controllable && rt.adapter_id) {
        const btn = el('button', rt.running ? 'btn' : 'btn btn--primary', rt.running ? 'Ferma' : 'Avvia');
        btn.type = 'button';
        btn.addEventListener('click', async () => {
          btn.disabled = true;
          btn.textContent = rt.running ? 'Arresto…' : 'Avvio…';
          await toggleRuntime(rt.adapter_id, rt.running ? 'stop' : 'start', container, ctx);
        });
        rActions.appendChild(btn);
      }

      row.appendChild(info);
      row.appendChild(rActions);
      enginesGrid.appendChild(row);
    });

    if (detectedRuntimes.length === 0) {
      enginesGrid.appendChild(
        el(
          'p',
          'mypc-muted',
          'Nessun motore esterno rilevato: puoi usare direttamente il Motore BonsAI integrato.'
        )
      );
    }
    enginesSec.appendChild(enginesGrid);
    page.appendChild(enginesSec);

    // ---------- 3. Detected Harnesses / Agents ----------
    const harnessesSec = el('section', 'mypc-section');
    harnessesSec.appendChild(el('h2', 'mypc-section__title', 'Harness e agenti rilevati sul PC'));
    const detectedHarnesses = Array.isArray(snap.detected_harnesses) ? snap.detected_harnesses : [];
    if (detectedHarnesses.length === 0) {
      harnessesSec.appendChild(
        el('p', 'mypc-muted', 'Nessun sistema harness o agente locale rilevato su questo PC.')
      );
    } else {
      const hList = el('div', 'mypc-list');
      detectedHarnesses.forEach((h) => {
        const row = el('article', 'mypc-row');
        const info = el('div', 'mypc-row__info');
        info.appendChild(el('h3', 'mypc-row__title', h.name));
        info.appendChild(el('p', 'mypc-row__desc', `${h.subcategory} — ${h.description}`));
        const hActions = el('div', 'mypc-row__actions');
        hActions.appendChild(createStatusBadge(h.running ? 'Acceso' : 'Installato', h.running ? 'ok' : 'idle'));
        row.appendChild(info);
        row.appendChild(hActions);
        hList.appendChild(row);
      });
      harnessesSec.appendChild(hList);
    }
    page.appendChild(harnessesSec);

    // ---------- 4. Models Found on Disk (Runtime + Standalone Orphans) ----------
    const modelsSec = el('section', 'mypc-section');
    modelsSec.appendChild(el('h2', 'mypc-section__title', 'Altri modelli trovati sul PC'));

    const runtimeModels = Array.isArray(snap.runtime_models) ? snap.runtime_models : [];
    const orphanModels = Array.isArray(snap.orphan_models) ? snap.orphan_models : [];

    if (runtimeModels.length > 0) {
      modelsSec.appendChild(el('h3', 'mypc-subsection__title', 'Modelli nei motori locali (visibili anche se spenti)'));
      const rmList = el('div', 'mypc-list');
      runtimeModels.forEach((m) => {
        const row = el('article', 'mypc-row');
        const info = el('div', 'mypc-row__info');
        info.appendChild(el('h3', 'mypc-row__title', m.name));
        info.appendChild(
          el(
            'p',
            'mypc-row__desc',
            `${m.runtime_label} • ${m.estimated_type || 'Modello locale'} • ${formatGb(m.disk_gb)}`
          )
        );
        const mAct = el('div', 'mypc-row__actions');
        const isOn = String(m.status_label || '').includes('attivo');
        mAct.appendChild(createStatusBadge(m.status_label || 'Pronto — motore spento', isOn ? 'ok' : 'warn'));
        row.appendChild(info);
        row.appendChild(mAct);
        rmList.appendChild(row);
      });
      modelsSec.appendChild(rmList);
    }

    modelsSec.appendChild(el('h3', 'mypc-subsection__title', 'File modello standalone rilevati fuori dai motori'));
    if (orphanModels.length === 0) {
      modelsSec.appendChild(
        el(
          'p',
          'mypc-muted',
          'Nessun file modello standalone trovato (.gguf, .onnx, .pdmodel, .safetensors, .bin, .pt, .pth, .mlmodel, .exl2).'
        )
      );
    } else {
      const omList = el('div', 'mypc-list');
      orphanModels.forEach((m) => {
        const row = el('article', 'mypc-row');
        const info = el('div', 'mypc-row__info');
        info.appendChild(el('h3', 'mypc-row__title', m.name));
        info.appendChild(
          el(
            'p',
            'mypc-row__desc',
            `${m.estimated_type || 'Modello locale'} • ${m.format || 'FILE'} • ${formatGb(m.disk_gb)} • ${m.folder || ''}`
          )
        );
        const mAct = el('div', 'mypc-row__actions');
        mAct.appendChild(createStatusBadge(m.estimated_type || 'Modello locale', 'idle'));
        row.appendChild(info);
        row.appendChild(mAct);
        omList.appendChild(row);
      });
      modelsSec.appendChild(omList);
    }

    // Add custom model folder form
    const dirForm = el('form', 'mypc-dir-form');
    const dirInput = el('input', 'mypc-dir-input');
    dirInput.type = 'text';
    dirInput.placeholder = 'Aggiungi cartella modelli personalizzata (es. C:\\ModelliAI)';
    const dirBtn = el('button', 'btn', 'Aggiungi cartella modelli');
    dirBtn.type = 'submit';
    dirForm.appendChild(dirInput);
    dirForm.appendChild(dirBtn);
    dirForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const val = dirInput.value.trim();
      if (!val) return;
      const nextDirs = Array.from(new Set([...(snap.custom_scan_dirs || []), val]));
      try {
        await fetch('/api/settings/scan-dirs', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ dirs: nextDirs }),
        });
        dirInput.value = '';
        if (ctx && ctx.showToast) ctx.showToast('Cartella aggiunta. Aggiorno la scansione…');
        await runScan(container, ctx, true);
      } catch (_) {
        if (ctx && ctx.showToast) ctx.showToast('Impossibile salvare la cartella.');
      }
    });
    modelsSec.appendChild(dirForm);

    if (Array.isArray(snap.custom_scan_dirs) && snap.custom_scan_dirs.length > 0) {
      const chips = el('div', 'mypc-dir-chips');
      snap.custom_scan_dirs.forEach((d) => {
        chips.appendChild(el('span', 'mypc-badge', d));
      });
      modelsSec.appendChild(chips);
    }
    page.appendChild(modelsSec);

    // ---------- 5. Collapsed Panel: Other supported runtimes & harnesses ----------
    const otherRuntimes = Array.isArray(snap.other_runtimes) ? snap.other_runtimes : [];
    const otherHarnesses = Array.isArray(snap.other_harnesses) ? snap.other_harnesses : [];
    const othersDetails = el('details', 'mypc-details');
    othersDetails.appendChild(
      el(
        'summary',
        'mypc-details__summary',
        `Mostra altri motori e strumenti supportati (${otherRuntimes.length + otherHarnesses.length})`
      )
    );
    const othersBody = el('div', 'mypc-details__body');
    if (otherRuntimes.length > 0) {
      othersBody.appendChild(el('h3', 'mypc-subsection__title', `Motori di inferenza (${otherRuntimes.length})`));
      const gridR = el('div', 'mypc-supported-grid');
      otherRuntimes.forEach((r) => {
        const card = el('div', 'mypc-supported-item');
        card.appendChild(el('strong', 'mypc-supported-item__name', r.name));
        card.appendChild(el('span', 'mypc-supported-item__sub', r.subcategory));
        gridR.appendChild(card);
      });
      othersBody.appendChild(gridR);
    }
    if (otherHarnesses.length > 0) {
      othersBody.appendChild(el('h3', 'mypc-subsection__title', `Harness e framework agenti (${otherHarnesses.length})`));
      const gridH = el('div', 'mypc-supported-grid');
      otherHarnesses.forEach((h) => {
        const card = el('div', 'mypc-supported-item');
        card.appendChild(el('strong', 'mypc-supported-item__name', h.name));
        card.appendChild(el('span', 'mypc-supported-item__sub', h.subcategory));
        gridH.appendChild(card);
      });
      othersBody.appendChild(gridH);
    }
    othersDetails.appendChild(othersBody);
    page.appendChild(othersDetails);

    // ---------- 6. Collapsed Panel: Technical details ----------
    const techDetails = el('details', 'mypc-details');
    techDetails.appendChild(el('summary', 'mypc-details__summary', 'Dettagli tecnici'));
    const techBody = el('div', 'mypc-details__body');
    const table = el('table', 'mypc-tech-table');
    const tbody = el('tbody');
    const gpuText = gpu.detected
      ? `${gpu.name}${gpu.vram_gb ? ` (${Number(gpu.vram_gb).toFixed(1)} GB VRAM)` : ''}`
      : 'Sola CPU (nessuna GPU dedicata rilevata)';
    const instr = Array.isArray(cpu.instructions) && cpu.instructions.length > 0
      ? cpu.instructions.join(', ')
      : '—';
    const techRows = [
      ['Sistema operativo', hw.os_label || hw.os_platform || '—'],
      ['Processore', cpu.name || '—'],
      ['Core / Thread', `${cpu.physical_cores || '?'} core / ${cpu.logical_threads || '?'} thread`],
      ['Architettura', cpu.architecture || '—'],
      ['Istruzioni CPU', instr],
      ['Scheda grafica', gpuText],
      ['Percorso disco', disk.path || '—'],
      ['Strumenti supportati nel registro', String(snap.total_supported_count || 0)],
    ];
    detectedRuntimes.concat(detectedHarnesses).forEach((d) => {
      if (Array.isArray(d.detected_paths) && d.detected_paths.length > 0) {
        techRows.push([`Percorso ${d.name}`, d.detected_paths[0]]);
      }
    });
    techRows.forEach(([k, v]) => {
      const tr = el('tr');
      tr.appendChild(el('th', '', k));
      tr.appendChild(el('td', 'mypc-tech-code', v));
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    techBody.appendChild(table);
    techDetails.appendChild(techBody);
    page.appendChild(techDetails);

    container.appendChild(page);
  }

  async function runScan(container, ctx, force) {
    if (isScanning) return;
    isScanning = true;
    renderSnapshot(container, ctx, latestSnapshot);
    try {
      const url = force ? '/api/system/report?refresh=1' : '/api/system/report';
      const resp = await fetch(url, { method: 'GET', cache: 'no-store' });
      if (resp.ok) {
        latestSnapshot = await resp.json();
      }
    } catch (_) {
      if (ctx && ctx.showToast) ctx.showToast('Impossibile completare la scansione del PC.');
    } finally {
      isScanning = false;
      renderSnapshot(container, ctx, latestSnapshot);
    }
  }

  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.my_pc = {
    id: 'my_pc',
    render(container, ctx) {
      renderSnapshot(container, ctx, latestSnapshot);
      if (window.location.protocol.startsWith('http')) {
        runScan(container, ctx, false);
      }
    },
  };
})();
