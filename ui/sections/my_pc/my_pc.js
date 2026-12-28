/* ==========================================================================
   BonsAI — My PC Section Module (ui/sections/my_pc/my_pc.js)
   Focused strictly on real PC state, capabilities, and limits.
   Model management lives in the dedicated `my_models` module.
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

  function badgeClassForLevel(level) {
    if (level === 'ok') return 'mypc-badge mypc-badge--ok';
    if (level === 'warn') return 'mypc-badge mypc-badge--warn';
    if (level === 'danger') return 'mypc-badge mypc-badge--danger';
    return 'mypc-badge';
  }

  function fillClassForLevel(level) {
    if (level === 'danger') return 'mypc-meter__fill mypc-meter__fill--danger';
    if (level === 'warn') return 'mypc-meter__fill mypc-meter__fill--warn';
    return 'mypc-meter__fill';
  }

  function createMeterCard(label, valueText, subText, percent, statusObj) {
    const wrap = el('div', 'mypc-meter');
    const head = el('div', 'mypc-meter__head');
    head.appendChild(el('span', 'mypc-meter__label', label));
    if (statusObj && statusObj.label) {
      head.appendChild(el('span', badgeClassForLevel(statusObj.level), statusObj.label));
    }

    const valRow = el('div', 'mypc-meter__val-row');
    valRow.appendChild(el('strong', 'mypc-meter__value', valueText));
    if (subText) valRow.appendChild(el('span', 'mypc-meter__sub-inline', subText));

    const bar = el('div', 'mypc-meter__bar');
    const fill = el('span', fillClassForLevel(statusObj && statusObj.level));
    const pct = Math.min(100, Math.max(0, Number(percent || 0)));
    fill.style.width = `${pct}%`;
    bar.appendChild(fill);

    wrap.appendChild(head);
    wrap.appendChild(valRow);
    wrap.appendChild(bar);
    if (statusObj && statusObj.advice) {
      wrap.appendChild(el('p', 'mypc-meter__sub', statusObj.advice));
    }
    return wrap;
  }

  function createStatusBadge(text, level) {
    return el('span', badgeClassForLevel(level), text);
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

    // ---------- 1. Hero Verdict Card ----------
    const header = el('header', 'mypc-header');
    const titleBox = el('div', 'mypc-header__text');
    titleBox.appendChild(el('h1', 'mypc-title', 'Il mio PC'));
    titleBox.appendChild(
      el(
        'p',
        'mypc-subtitle',
        'Stato reale delle risorse e capacità del tuo computer per l\'AI locale.'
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
      loading.appendChild(el('p', 'mypc-muted', 'Analisi del tuo PC in corso…'));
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

    const verdictCard = el('section', 'mypc-card mypc-summary');
    verdictCard.appendChild(el('span', 'mypc-kicker', 'Verdetto'));
    verdictCard.appendChild(el('h2', 'mypc-summary__headline', summary.headline || 'Analisi del PC pronta'));
    verdictCard.appendChild(el('p', 'mypc-summary__detail', summary.detail || ''));
    if (summary.low_ram_warning) {
      const alertBox = el('div', 'mypc-alert');
      alertBox.setAttribute('role', 'alert');
      alertBox.textContent = summary.low_ram_warning;
      verdictCard.appendChild(alertBox);
    }
    verdictCard.appendChild(
      el('p', 'mypc-scan-meta', `Ultima analisi: ${formatScanTime(snap.scanned_at)}${snap.cached ? ' (cache locale)' : ''}`)
    );
    page.appendChild(verdictCard);

    // ---------- 2. Hardware Summary for Local AI (always visible) ----------
    const resCard = el('section', 'mypc-card mypc-resources');
    resCard.appendChild(el('h2', 'mypc-section__title', 'Hardware per l\'AI'));

    const hwFacts = el('div', 'mypc-hw-facts');

    const gpuFact = el('div', 'mypc-hw-fact');
    const gpuHead = el('div', 'mypc-hw-fact__head');
    gpuHead.appendChild(el('span', 'mypc-hw-fact__label', 'Scheda video (GPU)'));
    gpuHead.appendChild(
      createStatusBadge(
        summary.gpu_status_label || (summary.has_dedicated_gpu ? 'Sì — GPU dedicata rilevata' : 'No — nessuna GPU dedicata'),
        summary.has_dedicated_gpu ? 'ok' : 'warn'
      )
    );
    gpuFact.appendChild(gpuHead);
    gpuFact.appendChild(el('p', 'mypc-hw-fact__note', summary.gpu_note || summary.gpu_summary || 'Sola CPU'));

    const cpuFact = el('div', 'mypc-hw-fact');
    const cpuHead = el('div', 'mypc-hw-fact__head');
    cpuHead.appendChild(el('span', 'mypc-hw-fact__label', 'Processore (CPU)'));
    cpuHead.appendChild(
      createStatusBadge(
        summary.has_avx2_or_neon ? 'Accelerazione CPU presente' : 'Accelerazione CPU assente',
        summary.has_avx2_or_neon ? 'ok' : 'warn'
      )
    );
    cpuFact.appendChild(cpuHead);
    cpuFact.appendChild(el('p', 'mypc-hw-fact__val', summary.cpu_summary || cpu.name || '—'));
    if (summary.cpu_accel_label) {
      cpuFact.appendChild(el('p', 'mypc-hw-fact__note', summary.cpu_accel_label));
    }

    hwFacts.appendChild(gpuFact);
    hwFacts.appendChild(cpuFact);
    resCard.appendChild(hwFacts);

    const meters = el('div', 'mypc-meters');
    meters.appendChild(
      createMeterCard(
        'Memoria RAM',
        `${formatGb(mem.used_gb)} / ${formatGb(mem.total_gb)}`,
        `Libera ora: ${formatGb(mem.available_gb)}`,
        mem.percent,
        summary.ram_status
      )
    );
    const diskUsed = Math.max(0, Number(disk.total_gb || 0) - Number(disk.free_gb || 0));
    const diskPct = Number(disk.total_gb || 0) > 0
      ? (diskUsed / Number(disk.total_gb)) * 100
      : 0;
    meters.appendChild(
      createMeterCard(
        'Spazio libero su disco',
        `${formatGb(disk.free_gb)} liberi`,
        `su ${formatGb(disk.total_gb)} totali`,
        diskPct,
        summary.disk_status
      )
    );
    resCard.appendChild(meters);
    page.appendChild(resCard);

    // ---------- 3. Side-by-Side: "What it can do" vs "Limits" ----------
    const canDo = Array.isArray(summary.can_do) ? summary.can_do : [];
    const cannotDo = Array.isArray(summary.cannot_do) ? summary.cannot_do : [];
    if (canDo.length > 0 || cannotDo.length > 0) {
      const verdictGrid = el('section', 'mypc-verdict-grid');
      verdictGrid.setAttribute('aria-label', 'Cosa può fare bene questo PC e limiti');

      const canCard = el('article', 'mypc-verdict-card mypc-verdict-card--can');
      const canHead = el('div', 'mypc-verdict-card__head');
      canHead.appendChild(createStatusBadge('Punti di forza', 'ok'));
      canHead.appendChild(el('h2', 'mypc-verdict-card__title', 'Cosa può fare bene questo PC'));
      canCard.appendChild(canHead);
      const canList = el('ul', 'mypc-verdict-list');
      canDo.forEach((item) => canList.appendChild(el('li', '', item)));
      canCard.appendChild(canList);

      const cannotCard = el('article', 'mypc-verdict-card mypc-verdict-card--limit');
      const cannotHead = el('div', 'mypc-verdict-card__head');
      cannotHead.appendChild(createStatusBadge('Attenzioni', 'warn'));
      cannotHead.appendChild(el('h2', 'mypc-verdict-card__title', 'Limiti e attenzioni'));
      cannotCard.appendChild(cannotHead);
      const cannotList = el('ul', 'mypc-verdict-list');
      cannotDo.forEach((item) => cannotList.appendChild(el('li', '', item)));
      cannotCard.appendChild(cannotList);

      verdictGrid.appendChild(canCard);
      verdictGrid.appendChild(cannotCard);
      page.appendChild(verdictGrid);
    }

    // ---------- 4. Local AI Environment (Compact + link to My Models) ----------
    const envSec = el('section', 'mypc-section');
    envSec.appendChild(el('h2', 'mypc-section__title', 'Ambiente AI locale'));
    const envList = el('div', 'mypc-list');

    // Built-in BonsAI engine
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
    envList.appendChild(builtinRow);

    // Installed external engines & harnesses only
    const detectedRuntimes = Array.isArray(snap.detected_runtimes) ? snap.detected_runtimes : [];
    const detectedHarnesses = Array.isArray(snap.detected_harnesses) ? snap.detected_harnesses : [];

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
      envList.appendChild(row);
    });

    detectedHarnesses.forEach((h) => {
      const row = el('article', 'mypc-row');
      const info = el('div', 'mypc-row__info');
      info.appendChild(el('h3', 'mypc-row__title', h.name));
      info.appendChild(el('p', 'mypc-row__desc', `${h.subcategory} — ${h.description}`));
      const hActions = el('div', 'mypc-row__actions');
      hActions.appendChild(createStatusBadge(h.running ? 'Acceso' : 'Installato', h.running ? 'ok' : 'idle'));
      row.appendChild(info);
      row.appendChild(hActions);
      envList.appendChild(row);
    });

    // Single compact link row pointing to My Models (no duplicated model cards)
    const modelsSummary = snap.models_summary || {};
    const runtimeCount = Number(modelsSummary.runtime_count ?? (snap.runtime_models || []).length);
    const orphanCount = Number(modelsSummary.orphan_count ?? (snap.orphan_models || []).length);
    const summaryText = modelsSummary.message || (
      runtimeCount + orphanCount > 0
        ? `Trovati ${runtimeCount + orphanCount} modelli locali sul disco.`
        : 'Nessun modello locale rilevato al momento sul disco.'
    );

    const modelsLinkRow = el('article', 'mypc-row mypc-row--models-link');
    const mInfo = el('div', 'mypc-row__info');
    mInfo.appendChild(el('h3', 'mypc-row__title', 'Modelli sul tuo PC'));
    mInfo.appendChild(el('p', 'mypc-row__desc', summaryText));
    const mActions = el('div', 'mypc-row__actions');
    const manageBtn = el('button', 'btn btn--cta', 'Gestisci modelli');
    manageBtn.type = 'button';
    manageBtn.addEventListener('click', () => {
      if (ctx && typeof ctx.navigate === 'function') {
        ctx.navigate('my_models');
      }
    });
    mActions.appendChild(manageBtn);
    modelsLinkRow.appendChild(mInfo);
    modelsLinkRow.appendChild(mActions);
    envList.appendChild(modelsLinkRow);

    envSec.appendChild(envList);
    page.appendChild(envSec);

    // ---------- 5. Collapsed Panel: Technical details ----------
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
      if (ctx && ctx.showToast) ctx.showToast('Impossibile completare l\'analisi del PC.');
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
