/* ==========================================================================
   BonsAI — Navigation Shell & Channel Identity (ui/shell.js)
   Centralized router between the 4 modular sections (home, my_pc,
   my_models, catalog), Settings panel, and Auto-Updater.
   ========================================================================== */

(function () {
  const UPDATE_STARTUP_DELAY_MS = 4000;
  const UPDATE_POLL_MS = 4 * 60 * 60 * 1000; // Every 4 hours while app stays open

  let activeSectionId = 'home';
  let availableUpdate = null;
  let updatePollTimer = null;
  let autoCheckUpdatesEnabled = true;
  let toastTimer = null;

  const container = document.getElementById('section-root');
  const navButtons = Array.from(document.querySelectorAll('.nav-item[data-section]'));
  const noticeModal = document.getElementById('modal-notice');
  const noticeTitleEl = document.getElementById('modal-notice-title');
  const noticeBodyEl = document.getElementById('modal-notice-body');
  const toastEl = document.getElementById('toast');

  function showToast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('is-visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('is-visible'), 3600);
  }

  function openModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.add('is-open');
  }

  function closeModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove('is-open');
  }

  function showNotice(title, message) {
    if (noticeTitleEl) noticeTitleEl.textContent = title || 'Avviso';
    if (noticeBodyEl) noticeBodyEl.textContent = message || '';
    if (noticeModal) noticeModal.classList.add('is-open');
  }

  function navigate(sectionId, navOptions) {
    const sections = window.BonsAISections || {};
    const mod = sections[sectionId] || sections.home;
    if (!mod || !container) return;

    activeSectionId = mod.id;
    navButtons.forEach((btn) => {
      const active = btn.dataset.section === activeSectionId;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-current', active ? 'page' : 'false');
    });

    mod.render(container, {
      navigate,
      showNotice,
      showToast,
      navOptions: navOptions || null,
    });

    if (mod.lockedMessage) {
      showNotice('Sezione in sviluppo', mod.lockedMessage);
    }
  }

  navButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.section || 'home';
      navigate(target);
    });
  });

  // Modal close handlers
  document.querySelectorAll('[data-close-modal]').forEach((btn) => {
    btn.addEventListener('click', () => closeModal(btn.dataset.closeModal));
  });

  document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.classList.remove('is-open');
    });
  });

  // ---------- Channel Identity (Strict Stable vs Beta Separation) ----------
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
  const settingsUninstallSection = document.getElementById('settings-uninstall-section');
  const settingsUninstallBtn = document.getElementById('btn-settings-uninstall');
  const confirmUninstallBtn = document.getElementById('btn-confirm-uninstall');

  function applyAppIdentity(info) {
    if (!info) return;
    const isBeta = Boolean(info.is_beta);
    const version = String(info.version || '').replace(/^v/i, '');

    if (isBeta) {
      document.title = `BonsAI Beta — v${version}`;
      if (betaBadgeBtn) {
        betaBadgeBtn.hidden = false;
        betaBadgeBtn.textContent = `BETA • v${version}`;
      }
      if (settingsVersionEl) settingsVersionEl.textContent = `BonsAI Beta v${version}`;
      if (settingsChannelEl) {
        settingsChannelEl.textContent = 'Canale Beta';
        settingsChannelEl.classList.add('is-beta');
      }
    } else {
      document.title = version ? `BonsAI — v${version}` : 'BonsAI';
      if (betaBadgeBtn) {
        betaBadgeBtn.hidden = true;
        betaBadgeBtn.textContent = '';
      }
      if (settingsVersionEl) settingsVersionEl.textContent = version ? `BonsAI v${version}` : 'BonsAI';
      if (settingsChannelEl) {
        settingsChannelEl.textContent = 'Versione Stabile';
        settingsChannelEl.classList.remove('is-beta');
      }
    }

    const favPng = document.getElementById('favicon-png');
    const favIco = document.getElementById('favicon-ico');
    const favApple = document.getElementById('favicon-apple');
    if (favPng && info.icon_favicon) favPng.href = info.icon_favicon;
    if (favIco && info.icon_ico) favIco.href = info.icon_ico;
    if (favApple && info.icon_apple) favApple.href = info.icon_apple;

    if (settingsRepoLink && info.repo_url) settingsRepoLink.href = info.repo_url;
    if (settingsReleasesLink && info.releases_url) settingsReleasesLink.href = info.releases_url;

    // Show Uninstall section on both Stable and Beta with dynamic edition labels
    const appName = isBeta ? 'BonsAI Beta' : 'BonsAI';
    const otherEdition = isBeta ? 'BonsAI Stabile' : 'BonsAI Beta';
    const uninstallNoteEl = document.getElementById('settings-uninstall-note');
    const uninstallTitleEl = document.getElementById('modal-uninstall-title');
    const uninstallBodyEl = document.getElementById('modal-uninstall-body');
    if (settingsUninstallSection) {
      settingsUninstallSection.hidden = false;
    }
    if (settingsUninstallBtn) {
      settingsUninstallBtn.textContent = `Disinstalla ${appName}`;
    }
    if (confirmUninstallBtn) {
      confirmUninstallBtn.textContent = `Disinstalla ${appName}`;
    }
    if (uninstallNoteEl) {
      uninstallNoteEl.textContent = `Rimuove solo ${appName}. L'eventuale ${otherEdition} installato side-by-side e i modelli Ollama o esterni sul PC non verranno eliminati.`;
    }
    if (uninstallTitleEl) {
      uninstallTitleEl.textContent = `Conferma disinstallazione di ${appName}`;
    }
    if (uninstallBodyEl) {
      uninstallBodyEl.innerHTML = '';
      const line1 = document.createTextNode(`Vuoi davvero disinstallare `);
      const strong1 = document.createElement('strong');
      strong1.textContent = appName;
      const line2 = document.createTextNode(' da questo computer?');
      const br1 = document.createElement('br');
      const br2 = document.createElement('br');
      const line3 = document.createTextNode('Questa operazione rimuove ');
      const strong2 = document.createElement('strong');
      strong2.textContent = isBeta ? 'solo l\'installazione Beta' : 'solo l\'installazione Stabile';
      const line4 = document.createTextNode(` e non toccherà l'eventuale ${otherEdition} installato side-by-side né i modelli Ollama o gli altri modelli esterni presenti sul PC.`);
      uninstallBodyEl.append(line1, strong1, line2, br1, br2, line3, strong2, line4);
    }
  }

  async function loadAppInfoAndSettings() {
    if (!window.location.protocol.startsWith('http')) return;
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

  if (settingsUninstallBtn) {
    settingsUninstallBtn.addEventListener('click', () => {
      closeModal('modal-settings');
      openModal('modal-uninstall-confirm');
    });
  }

  if (confirmUninstallBtn) {
    confirmUninstallBtn.addEventListener('click', async () => {
      confirmUninstallBtn.disabled = true;
      try {
        const resp = await fetch('/api/system/uninstall', { method: 'POST' });
        const data = await resp.json();
        closeModal('modal-uninstall-confirm');
        if (!resp.ok || !data.ok) {
          showNotice('Disinstallazione non riuscita', data.error || data.message || 'Impossibile avviare la disinstallazione.');
          return;
        }
        if (data.manual_required) {
          showNotice('Come disinstallare', data.message || 'Rimuovi manualmente la cartella dell\'app.');
        } else {
          showToast(data.message || 'Disinstallazione avviata. Chiusura in corso…');
        }
      } catch (_) {
        closeModal('modal-uninstall-confirm');
        showNotice('Disinstallazione non riuscita', 'Errore di comunicazione con il backend locale.');
      } finally {
        confirmUninstallBtn.disabled = false;
      }
    });
  }

  if (settingsAutoToggle) {
    settingsAutoToggle.addEventListener('change', async () => {
      autoCheckUpdatesEnabled = Boolean(settingsAutoToggle.checked);
      try {
        await fetch('/api/settings', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            language: 'it',
            auto_check_updates: autoCheckUpdatesEnabled,
          }),
        });
        showToast(
          autoCheckUpdatesEnabled
            ? 'Controllo automatico aggiornamenti attivo.'
            : 'Controllo automatico disattivato.'
        );
      } catch (_) {
        showToast('Impossibile salvare la preferenza.');
      }
    });
  }

  // ---------- Auto-Updater ----------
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

  function showUpdateModal(info) {
    if (!info) return;
    availableUpdate = info;
    if (updateCurrentVerEl) updateCurrentVerEl.textContent = `v${info.current_version || '—'}`;
    if (updateLatestVerEl) updateLatestVerEl.textContent = `v${info.latest_version || '—'}`;
    if (updateNotesEl) {
      updateNotesEl.textContent = (info.release_notes || '').trim()
        || 'Questa versione include miglioramenti e correzioni per rendere BonsAI ancora più affidabile.';
    }
    if (updateProgressWrap) updateProgressWrap.style.display = 'none';
    if (updateProgressFill) updateProgressFill.style.width = '0%';
    if (updateFallbackWrap) updateFallbackWrap.style.display = 'none';
    if (updateNowBtn) updateNowBtn.disabled = false;
    openModal('modal-update');
  }

  async function checkForUpdates(manual) {
    if (!window.location.protocol.startsWith('http')) return;
    if (manual && settingsFeedbackEl) settingsFeedbackEl.textContent = 'Controllo aggiornamenti in corso…';
    if (manual && settingsCheckBtn) settingsCheckBtn.disabled = true;
    if (manual && settingsUpdateNowBtn) settingsUpdateNowBtn.style.display = 'none';
    if (manual && settingsSkipBtn) settingsSkipBtn.style.display = 'none';

    try {
      const resp = await fetch('/api/update/check', { cache: 'no-store' });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();

      if (data.error && !data.update_available) {
        if (manual && settingsFeedbackEl) {
          settingsFeedbackEl.textContent = 'Impossibile controllare gli aggiornamenti ora. Riprova più tardi.';
        }
        return;
      }

      if (data.update_available) {
        availableUpdate = data;
        if (manual && settingsFeedbackEl) {
          settingsFeedbackEl.textContent = `Nuova versione disponibile: v${data.latest_version}`;
        }
        if (manual && settingsUpdateNowBtn) settingsUpdateNowBtn.style.display = '';
        if (manual && settingsSkipBtn) settingsSkipBtn.style.display = '';
        showUpdateModal(data);
      } else if (manual && settingsFeedbackEl) {
        settingsFeedbackEl.textContent = `BonsAI è già aggiornato (v${data.current_version || '—'}).`;
        showToast(settingsFeedbackEl.textContent);
      }
    } catch (_) {
      if (manual && settingsFeedbackEl) {
        settingsFeedbackEl.textContent = 'Impossibile controllare gli aggiornamenti ora.';
      }
    } finally {
      if (manual && settingsCheckBtn) settingsCheckBtn.disabled = false;
    }
  }

  function showUpdateFallback(url, message) {
    if (updateFallbackWrap) updateFallbackWrap.style.display = '';
    if (updateFallbackText) {
      updateFallbackText.textContent = message
        || 'Puoi scaricare e installare manualmente la nuova versione dal link qui sotto.';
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
          if (updateProgressText) updateProgressText.textContent = `Scaricamento aggiornamento… ${pct}%`;
        } else if (st.status === 'completed') {
          clearInterval(updatePollTimer);
          if (updateFallbackWrap) updateFallbackWrap.style.display = 'none';
          if (updateProgressText) {
            updateProgressText.textContent = st.message || 'Aggiornamento scaricato. Apri il file per completare.';
          }
          if (updateNowBtn) updateNowBtn.disabled = false;
        } else if (st.status === 'ready') {
          clearInterval(updatePollTimer);
          if (st.fallback_required) {
            showUpdateFallback(st.download_url || fallbackUrl, st.error || st.message);
          } else if (updateProgressText) {
            updateProgressText.textContent = st.message
              || 'Download completato. BonsAI si riavvierà per completare l\'aggiornamento.';
          }
        } else if (st.status === 'error') {
          clearInterval(updatePollTimer);
          showUpdateFallback(st.download_url || fallbackUrl, st.error || st.message);
        }
      } catch (_) {
        clearInterval(updatePollTimer);
      }
    }, 450);
  }

  if (settingsCheckBtn) settingsCheckBtn.addEventListener('click', () => checkForUpdates(true));
  if (settingsUpdateNowBtn) {
    settingsUpdateNowBtn.addEventListener('click', () => {
      closeModal('modal-settings');
      if (availableUpdate) showUpdateModal(availableUpdate);
    });
  }
  if (settingsSkipBtn) {
    settingsSkipBtn.addEventListener('click', async () => {
      const targetVer = availableUpdate && availableUpdate.latest_version;
      if (!targetVer) return;
      try {
        await fetch('/api/update/skip', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ version: targetVer }),
        });
        if (settingsUpdateNowBtn) settingsUpdateNowBtn.style.display = 'none';
        if (settingsSkipBtn) settingsSkipBtn.style.display = 'none';
        if (settingsFeedbackEl) settingsFeedbackEl.textContent = `Versione v${targetVer} saltata.`;
      } catch (_) { /* ignore */ }
    });
  }

  if (updateLaterBtn) updateLaterBtn.addEventListener('click', () => closeModal('modal-update'));
  if (updateSkipBtn) {
    updateSkipBtn.addEventListener('click', async () => {
      const targetVer = availableUpdate && availableUpdate.latest_version;
      closeModal('modal-update');
      if (!targetVer) return;
      try {
        await fetch('/api/update/skip', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ version: targetVer }),
        });
        availableUpdate = null;
        showToast('Versione saltata. Ti avviseremo quando uscirà una versione più recente.');
      } catch (_) { /* ignore */ }
    });
  }

  if (updateNowBtn) {
    updateNowBtn.addEventListener('click', async () => {
      if (!availableUpdate) return;
      updateNowBtn.disabled = true;
      if (updateFallbackWrap) updateFallbackWrap.style.display = 'none';
      if (updateProgressWrap) updateProgressWrap.style.display = '';
      if (updateProgressFill) updateProgressFill.style.width = '5%';
      if (updateProgressText) updateProgressText.textContent = 'Download dell\'aggiornamento in corso…';

      try {
        const resp = await fetch('/api/update/download-and-install', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            download_url: availableUpdate.download_url || '',
            asset_name: availableUpdate.asset_name || '',
          }),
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

  const MONITOR_POLL_MS = 2500;
  let activeMonitorData = null;
  let monitorInFlight = false;
  let monitorUnloadBusy = false;

  const monitorBox = document.getElementById('sidebar-live-monitor');
  const monitorHealthDotEl = document.getElementById('monitor-health-dot');
  const monitorHealthLabelEl = document.getElementById('monitor-health-label');
  const monitorRamEl = document.getElementById('monitor-ram');
  const monitorRamFreeEl = document.getElementById('monitor-ram-free');
  const monitorRamFillEl = document.getElementById('monitor-ram-fill');
  const monitorAiRamEl = document.getElementById('monitor-ai-ram');
  const monitorCpuEl = document.getElementById('monitor-cpu');
  const monitorGpuEl = document.getElementById('monitor-gpu');
  const monitorEngineEl = document.getElementById('monitor-engine');
  const monitorAlertEl = document.getElementById('monitor-alert');
  const monitorUnloadBtn = document.getElementById('btn-monitor-unload');

  function applyStatusClass(el, level) {
    if (!el) return;
    const norm = level === 'danger' ? 'danger' : (level === 'warn' ? 'warn' : 'ok');
    el.classList.toggle('is-ok', norm === 'ok');
    el.classList.toggle('is-warn', norm === 'warn');
    el.classList.toggle('is-danger', norm === 'danger');
  }

  function renderSidebarDots(dotsMap) {
    const map = dotsMap && typeof dotsMap === 'object' ? dotsMap : {};
    navButtons.forEach((btn) => {
      const sectionId = btn.dataset.section || '';
      const dotsWrap = btn.querySelector('.nav-item__dots');
      if (!dotsWrap) return;

      const rawItems = Array.isArray(map[sectionId]) ? map[sectionId].slice() : [];
      // Surface update availability as an amber dot on Settings/Home only if needed;
      // keep active/inactive items strictly free of dots when there are no issues.
      const warnReasons = [];
      const dangerReasons = [];
      rawItems.forEach((item) => {
        if (!item) return;
        const tip = String(item.tooltip || '').trim();
        if (item.level === 'danger') {
          if (tip) dangerReasons.push(tip);
          else dangerReasons.push('Problema da risolvere');
        } else if (item.level === 'warn') {
          if (tip) warnReasons.push(tip);
          else warnReasons.push('Richiede attenzione');
        }
      });

      dotsWrap.innerHTML = '';
      if (warnReasons.length > 0) {
        const wDot = document.createElement('span');
        wDot.className = 'nav-dot nav-dot--warn';
        wDot.title = warnReasons.join(' • ');
        dotsWrap.appendChild(wDot);
      }
      if (dangerReasons.length > 0) {
        const dDot = document.createElement('span');
        dDot.className = 'nav-dot nav-dot--danger';
        dDot.title = dangerReasons.join(' • ');
        dotsWrap.appendChild(dDot);
      }
    });
  }

  function renderSidebarMonitor(data) {
    if (!data || !monitorBox) return;
    activeMonitorData = data;
    window.BonsAILatestMonitor = data;
    window.dispatchEvent(new CustomEvent('bonsai:monitor-update', { detail: data }));

    renderSidebarDots(data.sidebar_dots);

    if (!data.active) {
      monitorBox.hidden = true;
      return;
    }

    monitorBox.hidden = false;
    const engines = Array.isArray(data.engines) ? data.engines : [];
    const loaded = Array.isArray(data.loaded_models) ? data.loaded_models : [];

    // 1. Header health verdict (traffic-light level computed in backend)
    const healthLevel = String(data.health_level || 'ok');
    const healthLabel = String(data.health_label || 'PC OK');
    applyStatusClass(monitorHealthDotEl, healthLevel);
    applyStatusClass(monitorHealthLabelEl, healthLevel);
    if (monitorHealthLabelEl) {
      monitorHealthLabelEl.textContent = healthLabel;
    }

    // 2. Real PC RAM in absolute values + bar color driven by backend ram_status
    const ramUsed = Number(data.ram_used_gb || 0);
    const ramTot = Number(data.ram_total_gb || 0);
    const ramFree = Number(data.ram_available_gb || 0);
    const ramPct = ramTot > 0
      ? Math.min(100, Math.max(0, Math.round(Number(data.ram_percent != null ? data.ram_percent : (ramUsed / ramTot) * 100))))
      : 0;
    if (monitorRamEl) {
      monitorRamEl.textContent = ramTot > 0
        ? `RAM: ${ramUsed.toFixed(1)} / ${ramTot.toFixed(1)} GB`
        : 'RAM: —';
    }
    if (monitorRamFreeEl) {
      monitorRamFreeEl.textContent = ramTot > 0
        ? `(${ramFree.toFixed(1)} GB liberi)`
        : '';
    }
    if (monitorRamFillEl) {
      monitorRamFillEl.style.width = `${ramPct}%`;
      applyStatusClass(monitorRamFillEl, String(data.ram_status || 'ok'));
    }

    // Secondary row: active AI models in RAM
    if (monitorAiRamEl) {
      monitorAiRamEl.textContent = data.ai_ram_text
        ? String(data.ai_ram_text)
        : (loaded.length > 0
          ? `AI in RAM: ${Number(data.ram_ai_gb || 0).toFixed(1)} GB (${loaded.map((m) => m.name).join(', ')})`
          : 'AI in RAM: 0.0 GB (nessun modello)');
    }

    // 3. CPU and GPU/VRAM with health status computed in backend
    if (monitorCpuEl) {
      monitorCpuEl.textContent = data.cpu_text
        ? String(data.cpu_text)
        : `CPU: ${Number(data.cpu_percent || 0)}% • OK`;
      applyStatusClass(monitorCpuEl, String(data.cpu_status || 'ok'));
    }
    if (monitorGpuEl) {
      monitorGpuEl.textContent = data.gpu_text
        ? String(data.gpu_text)
        : (data.vram_label ? `GPU: ${data.vram_label}` : 'GPU: Solo CPU');
      applyStatusClass(monitorGpuEl, String(data.vram_status || 'ok'));
    }

    // 4. Active engine (concise)
    if (monitorEngineEl) {
      monitorEngineEl.textContent = engines.length > 0
        ? engines.map((e) => `${e.name} (${e.status_label || 'attivo'})`).join(', ')
        : '—';
    }

    if (monitorAlertEl) {
      const alerts = Array.isArray(data.alerts) ? data.alerts : [];
      if (alerts.length > 0) {
        const top = alerts.find((a) => a.level === 'danger') || alerts[0];
        monitorAlertEl.hidden = false;
        monitorAlertEl.textContent = top.message || '';
        monitorAlertEl.classList.toggle('is-danger', top.level === 'danger');
      } else {
        monitorAlertEl.hidden = true;
        monitorAlertEl.textContent = '';
      }
    }

    if (monitorUnloadBtn) {
      monitorUnloadBtn.hidden = loaded.length === 0;
      monitorUnloadBtn.disabled = monitorUnloadBusy;
    }
  }

  async function pollSystemMonitor() {
    if (!window.location.protocol.startsWith('http') || monitorInFlight) return;
    monitorInFlight = true;
    try {
      const resp = await fetch('/api/system/monitor', { cache: 'no-store' });
      if (resp.ok) {
        renderSidebarMonitor(await resp.json());
      }
    } catch (_) {
      /* keep last known state without spamming UI */
    } finally {
      monitorInFlight = false;
    }
  }

  if (monitorUnloadBtn) {
    monitorUnloadBtn.addEventListener('click', async () => {
      const loaded = (activeMonitorData && Array.isArray(activeMonitorData.loaded_models))
        ? activeMonitorData.loaded_models
        : [];
      if (loaded.length === 0 || monitorUnloadBusy) return;
      monitorUnloadBusy = true;
      monitorUnloadBtn.disabled = true;
      try {
        for (const m of loaded) {
          const runtime = m.runtime_id || String(m.runtime || 'ollama').toLowerCase();
          await fetch('/api/models/unload', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ runtime, name: m.name }),
          });
        }
        showToast('Modello scaricato dalla RAM.');
      } catch (_) {
        showToast('Impossibile scaricare il modello dalla RAM.');
      } finally {
        monitorUnloadBusy = false;
        pollSystemMonitor();
      }
    });
  }

  // ---------- Bootstrap ----------
  navigate('home');
  if (window.location.protocol.startsWith('http')) {
    loadAppInfoAndSettings();
    pollSystemMonitor();
    setInterval(pollSystemMonitor, MONITOR_POLL_MS);
    setTimeout(() => {
      if (autoCheckUpdatesEnabled) checkForUpdates(false);
    }, UPDATE_STARTUP_DELAY_MS);
    setInterval(() => {
      if (autoCheckUpdatesEnabled) checkForUpdates(false);
    }, UPDATE_POLL_MS);
  }
})();
