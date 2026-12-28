/* ==========================================================================
   BonsAI — My PC Section Module (ui/sections/my_pc/my_pc.js)
   Focused strictly on real PC state, capabilities, and limits.
   Model management lives in the dedicated `my_models` module.
   ========================================================================== */

(function () {
  let latestSnapshot = null;
  let isScanning = false;
  let liveEnvEl = null;

  const ENGINE_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="3"/><circle cx="12" cy="12" r="3"/></svg>';
  const AGENT_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2L4 7v10l8 5 8-5V7l-8-5z"/><path d="M12 22V12"/><path d="M20 7l-8 5-8-5"/></svg>';

  function applyLiveMonitorToEnvRow(monitorData, fallbackEnv) {
    if (!liveEnvEl) return;
    liveEnvEl.innerHTML = '';

    let isActive = false;
    let text = 'Nessun modello o motore AI è attualmente attivo in RAM';

    if (monitorData && typeof monitorData === 'object') {
      isActive = Boolean(monitorData.active);
      if (isActive) {
        const parts = [];
        const engines = Array.isArray(monitorData.engines) ? monitorData.engines : [];
        const loaded = Array.isArray(monitorData.loaded_models) ? monitorData.loaded_models : [];
        if (engines.length > 0) {
          parts.push(`Motori attivi: ${engines.map((e) => e.name).join(', ')}`);
        }
        if (loaded.length > 0) {
          const mLabel = loaded
            .map((m) => (m.size_gb > 0 ? `${m.name} (${m.status_label || 'Attivo'} • ${Number(m.size_gb).toFixed(1)} GB)` : `${m.name} (${m.status_label || 'Attivo'})`))
            .join(', ');
          parts.push(`Modello in RAM: ${mLabel}`);
        } else {
          parts.push('Nessun modello caricato in RAM');
        }
        if (Number(monitorData.ram_total_gb || 0) > 0) {
          parts.push(
            `RAM AI: ${Number(monitorData.ram_ai_gb || 0).toFixed(1)} GB / ${Number(monitorData.ram_total_gb).toFixed(1)} GB (${Number(monitorData.ram_ai_percent || 0)}%)`
          );
        }
        text = parts.join(' • ');
      }
    } else if (fallbackEnv) {
      isActive = Boolean(fallbackEnv.has_active_now);
      text = fallbackEnv.active_now_text || text;
    }

    liveEnvEl.className = isActive ? 'mypc-env-live is-active' : 'mypc-env-live';
    const dot = el('span', isActive ? 'mypc-env-live__dot' : 'mypc-env-live__dot is-idle');
    dot.setAttribute('aria-hidden', 'true');
    liveEnvEl.appendChild(dot);
    liveEnvEl.appendChild(el('span', '', text));
  }

  window.addEventListener('bonsai:monitor-update', (ev) => {
    if (liveEnvEl && document.body.contains(liveEnvEl)) {
      applyLiveMonitorToEnvRow(ev.detail, latestSnapshot && latestSnapshot.simple_environment);
    }
  });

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
    const specsItems = Array.isArray(summary.specs_items) ? summary.specs_items : [];
    if (specsItems.length > 0) {
      const strip = el('div', 'mypc-specs-strip');
      specsItems.forEach((item, idx) => {
        if (!item || !item.label) return;
        if (idx > 0) {
          strip.appendChild(el('span', 'mypc-spec-sep', '•'));
        }
        const pair = el('span', 'mypc-spec-item');
        pair.appendChild(el('span', 'mypc-spec-item__label', `${item.label}:`));
        pair.appendChild(el('span', 'mypc-spec-item__val', item.value || '—'));
        strip.appendChild(pair);
      });
      resCard.appendChild(strip);
    } else if (summary.os_summary) {
      const osLine = el('p', 'mypc-os-line');
      osLine.appendChild(el('span', 'mypc-os-line__label', 'Sistema operativo: '));
      osLine.appendChild(el('span', '', summary.os_summary));
      resCard.appendChild(osLine);
    }
    page.appendChild(resCard);

    // ---------- 3. Side-by-Side: "What it can do" vs "Limits" ----------
    const canDo = Array.isArray(summary.can_do) ? summary.can_do : [];
    const exampleModels = Array.isArray(summary.example_models) ? summary.example_models : [];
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
      if (exampleModels.length > 0) {
        const exBox = el('div', 'mypc-examples-box');
        exBox.appendChild(el('span', 'mypc-examples-box__label', 'Esempi adatti (indicativi):'));
        exampleModels.forEach((name) => exBox.appendChild(el('span', 'mypc-pill', name)));
        canCard.appendChild(exBox);
      }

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

    // ---------- 4. Refined Local AI Environment & Live Monitoring Card ----------
    const env = snap.simple_environment || {};
    const envCard = el('section', 'mypc-card mypc-env-card');
    envCard.setAttribute('aria-label', 'Ambiente AI locale e monitoraggio risorse');

    // Row 1: Installed engines & harnesses (compact badges + icons, no manage buttons)
    const rowEngines = el('div', 'mypc-env-row');
    rowEngines.appendChild(el('span', 'mypc-env-row__label', 'Motori già installati trovati'));
    const engList = Array.isArray(env.installed_engines) ? env.installed_engines : [];
    const engWrap = el('div', 'mypc-env-engines');
    if (engList.length > 0) {
      engList.forEach((item) => {
        const badge = el('span', 'mypc-engine-badge');
        const iconSpan = el('span', 'mypc-engine-badge__icon');
        iconSpan.innerHTML = item.category === 'harness' ? AGENT_SVG : ENGINE_SVG;
        badge.appendChild(iconSpan);
        badge.appendChild(el('span', '', item.name));
        badge.appendChild(createStatusBadge(item.status_label || 'Installato', 'ok'));
        engWrap.appendChild(badge);
      });
    } else {
      engWrap.appendChild(el('span', 'mypc-muted', env.installed_engines_text || 'Nessuno'));
    }
    rowEngines.appendChild(engWrap);

    // Row 2: Installed models (count + rounded pill chips + "+N altri")
    const rowModels = el('div', 'mypc-env-row');
    rowModels.appendChild(el('span', 'mypc-env-row__label', 'Modelli già installati trovati'));
    const modCount = Number(env.total_models_count || 0);
    const modPreview = Array.isArray(env.installed_models_preview) ? env.installed_models_preview : [];
    const modRemaining = Number(env.installed_models_remaining || 0);
    const modWrap = el('div', 'mypc-env-models');
    if (modCount > 0) {
      const noun = modCount === 1 ? 'modello installato' : 'modelli installati';
      modWrap.appendChild(el('span', 'mypc-env-models__count', `${modCount} ${noun}`));
      modPreview.forEach((mName) => modWrap.appendChild(el('span', 'mypc-pill', mName)));
      if (modRemaining > 0) {
        modWrap.appendChild(el('span', 'mypc-pill mypc-pill--more', `+${modRemaining} altri`));
      }
    } else {
      modWrap.appendChild(el('span', 'mypc-muted', 'Nessuno'));
    }
    rowModels.appendChild(modWrap);

    // Row 3: Live active RAM status synced with sidebar monitor
    const rowActive = el('div', 'mypc-env-row');
    rowActive.appendChild(el('span', 'mypc-env-row__label', 'Attivo ora in RAM — Monitoraggio live'));
    liveEnvEl = el('div', 'mypc-env-live');
    applyLiveMonitorToEnvRow(window.BonsAILatestMonitor || null, env);
    rowActive.appendChild(liveEnvEl);

    envCard.appendChild(rowEngines);
    envCard.appendChild(rowModels);
    envCard.appendChild(rowActive);
    page.appendChild(envCard);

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
