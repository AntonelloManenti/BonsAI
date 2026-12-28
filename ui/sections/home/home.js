/* ==========================================================================
   BonsAI — Home Section Module (ui/sections/home/home.js)
   Pure contact point & central router toward the other 3 sections.
   No hardware, model management, or catalog logic lives here.
   ========================================================================== */

(function () {
  const STORAGE_KEY = 'bonsai_home_activity_stats_v1';

  // Exact preset order (1-14) required by product specification with explicit accepted_inputs / file_types
  const DOC_FILE_TYPES = ['.pdf', '.txt', '.md', '.docx', '.csv'];
  const IMAGE_FILE_TYPES = ['.png', '.jpg', '.jpeg', '.webp', '.pdf'];
  const AUDIO_FILE_TYPES = ['.mp3', '.wav', '.m4a', '.ogg', '.flac'];

  const DEFAULT_ACTIVITIES = [
    {
      id: 'summarize_pdf',
      title: 'Riassumi PDF o contratti',
      description: 'Estrai concetti chiave da testi lunghi',
      buttonLabel: 'Riassumi',
      icon: 'file-text',
      targetSection: 'my_models',
      accepted_inputs: ['text', 'file'],
      file_types: DOC_FILE_TYPES,
      upload_mode: 'document',
      upload_label: 'Allega file',
      order: 1,
    },
    {
      id: 'ask_files',
      title: 'Fai domande ai tuoi file',
      description: 'Parla con PDF e documenti locali',
      buttonLabel: 'Chiedi',
      icon: 'message-circle',
      targetSection: 'my_models',
      accepted_inputs: ['text', 'file'],
      file_types: DOC_FILE_TYPES,
      upload_mode: 'document',
      upload_label: 'Allega file',
      order: 2,
    },
    {
      id: 'extract_data',
      title: 'Estrai dati e tabelle',
      description: 'Trova cifre, nomi e dati utili',
      buttonLabel: 'Estrai',
      icon: 'bar-chart',
      targetSection: 'my_models',
      accepted_inputs: ['text', 'file'],
      file_types: DOC_FILE_TYPES,
      upload_mode: 'document',
      upload_label: 'Allega file',
      order: 3,
    },
    {
      id: 'rewrite_improve',
      title: 'Riscrivi e migliora',
      description: 'Correggi, cambia tono o ottimizza bozze',
      buttonLabel: 'Riscrivi',
      icon: 'edit',
      targetSection: 'my_models',
      accepted_inputs: ['text', 'file'],
      file_types: DOC_FILE_TYPES,
      upload_mode: 'document',
      upload_label: 'Allega file',
      order: 4,
    },
    {
      id: 'translate_offline',
      title: 'Traduci offline',
      description: 'Testi in qualsiasi lingua senza internet',
      buttonLabel: 'Traduci',
      icon: 'globe',
      targetSection: 'my_models',
      accepted_inputs: ['text', 'file'],
      file_types: DOC_FILE_TYPES,
      upload_mode: 'document',
      upload_label: 'Allega file',
      order: 5,
    },
    {
      id: 'brainstorming',
      title: 'Brainstorming e scalette',
      description: 'Genera idee, riassunti e strutture',
      buttonLabel: 'Genera',
      icon: 'lightbulb',
      targetSection: 'my_models',
      accepted_inputs: ['text'],
      file_types: [],
      upload_mode: 'none',
      upload_label: '',
      order: 6,
    },
    {
      id: 'write_debug_code',
      title: 'Scrivi e debugga codice',
      description: 'Aiuto con script, errori e programmazione',
      buttonLabel: 'Codifica',
      icon: 'laptop',
      targetSection: 'my_models',
      accepted_inputs: ['text'],
      file_types: [],
      upload_mode: 'none',
      upload_label: '',
      order: 7,
    },
    {
      id: 'generate_queries',
      title: 'Genera query e comandi',
      description: 'Comandi Windows, Mac, SQL o shell',
      buttonLabel: 'Crea',
      icon: 'terminal',
      targetSection: 'my_models',
      accepted_inputs: ['text'],
      file_types: [],
      upload_mode: 'none',
      upload_label: '',
      order: 8,
    },
    {
      id: 'transcribe_meetings',
      title: 'Sbobina riunioni e lezioni',
      description: 'Trascrivi audio e note vocali',
      buttonLabel: 'Trascrivi',
      icon: 'mic',
      targetSection: 'my_models',
      accepted_inputs: ['audio', 'text'],
      file_types: AUDIO_FILE_TYPES,
      upload_mode: 'audio',
      upload_label: 'Allega audio',
      order: 9,
    },
    {
      id: 'create_minutes',
      title: 'Crea verbali automatici',
      description: 'Sintetizza incontri e punti d\'azione',
      buttonLabel: 'Verbali',
      icon: 'clipboard',
      targetSection: 'my_models',
      accepted_inputs: ['audio', 'text'],
      file_types: AUDIO_FILE_TYPES,
      upload_mode: 'audio',
      upload_label: 'Allega audio',
      order: 10,
    },
    {
      id: 'ocr_photo_text',
      title: 'Leggi testo da foto (OCR)',
      description: 'Estrai testo da foto e screenshot',
      buttonLabel: 'Leggi',
      icon: 'camera',
      targetSection: 'my_models',
      accepted_inputs: ['image', 'file'],
      file_types: IMAGE_FILE_TYPES,
      upload_mode: 'image',
      upload_label: 'Allega immagine o PDF',
      order: 11,
    },
    {
      id: 'describe_images',
      title: 'Descrivi o cataloga immagini',
      description: 'Riconosci oggetti e descrivi foto',
      buttonLabel: 'Analizza',
      icon: 'image',
      targetSection: 'my_models',
      accepted_inputs: ['image', 'file'],
      file_types: IMAGE_FILE_TYPES,
      upload_mode: 'image',
      upload_label: 'Allega immagine o PDF',
      order: 12,
    },
    {
      id: 'optimize_pc',
      title: 'Ottimizza il tuo PC',
      description: 'Consigli leggeri per memoria e velocità',
      buttonLabel: 'Ottimizza',
      icon: 'cpu',
      targetSection: 'my_pc',
      accepted_inputs: ['text'],
      file_types: [],
      upload_mode: 'none',
      upload_label: '',
      order: 13,
    },
    {
      id: 'customize_apps',
      title: 'Personalizza le tue app',
      description: 'Adatta strumenti e flussi al tuo lavoro',
      buttonLabel: 'Personalizza',
      icon: 'sliders',
      targetSection: 'catalog',
      accepted_inputs: ['text'],
      file_types: [],
      upload_mode: 'none',
      upload_label: '',
      order: 14,
    },
  ];

  // Clean line-art SVG icons inheriting currentColor
  const ICONS = {
    'file-text': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><line x1="10" y1="9" x2="8" y2="9"/></svg>',
    'message-circle': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/><circle cx="9.5" cy="12" r="0.8" fill="currentColor"/><circle cx="12.5" cy="12" r="0.8" fill="currentColor"/><circle cx="15.5" cy="12" r="0.8" fill="currentColor"/></svg>',
    'bar-chart': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="6" y1="20" x2="6" y2="14"/><line x1="12" y1="20" x2="12" y2="8"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="3" y1="20" x2="21" y2="20"/></svg>',
    'edit': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>',
    'globe': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
    'lightbulb': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18h6"/><path d="M10 22h4"/><path d="M12 2a7 7 0 0 0-4 12.7c.7.6 1 1.4 1 2.3h6c0-.9.3-1.7 1-2.3A7 7 0 0 0 12 2z"/></svg>',
    'laptop': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="12" rx="2"/><line x1="2" y1="20" x2="22" y2="20"/></svg>',
    'terminal': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M6 14h.01M10 14h.01M14 14h4"/></svg>',
    'mic': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/><line x1="8" y1="22" x2="16" y2="22"/></svg>',
    'clipboard': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1"/><line x1="8" y1="12" x2="16" y2="12"/><line x1="8" y1="16" x2="13" y2="16"/></svg>',
    'camera': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>',
    'image': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>',
    'cpu': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="2" x2="9" y2="5"/><line x1="15" y1="2" x2="15" y2="5"/><line x1="9" y1="19" x2="9" y2="22"/><line x1="15" y1="19" x2="15" y2="22"/><line x1="2" y1="9" x2="5" y2="9"/><line x1="2" y1="15" x2="5" y2="15"/><line x1="19" y1="9" x2="22" y2="9"/><line x1="19" y1="15" x2="22" y2="15"/></svg>',
    'sliders': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/></svg>',
  };

  let state = {
    lastActivityId: null,
    stats: {},
  };

  function readLocalFallback() {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === 'object') {
          return {
            lastActivityId: parsed.last_activity_id || null,
            stats: (parsed.stats && typeof parsed.stats === 'object') ? parsed.stats : {},
          };
        }
      }
    } catch (_) { /* ignore */ }
    return { lastActivityId: null, stats: {} };
  }

  function writeLocalFallback(nextState) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify({
        last_activity_id: nextState.lastActivityId,
        stats: nextState.stats,
      }));
    } catch (_) { /* ignore */ }
  }

  function sortActivities(activities, currentState) {
    const lastId = currentState && currentState.lastActivityId;
    const stats = (currentState && currentState.stats) || {};

    return activities.slice().sort((a, b) => {
      // 1. Most recently clicked activity always goes first (position 1)
      if (lastId) {
        if (a.id === lastId && b.id !== lastId) return -1;
        if (b.id === lastId && a.id !== lastId) return 1;
      }

      const sa = stats[a.id] || { use_count: 0, last_used_at: 0 };
      const sb = stats[b.id] || { use_count: 0, last_used_at: 0 };
      const countA = Number(sa.use_count || 0);
      const countB = Number(sb.use_count || 0);

      // 2. Descending use_count
      if (countA !== countB) return countB - countA;

      // 3. Tie-breaker: most recent last_used_at
      const tsA = Number(sa.last_used_at || 0);
      const tsB = Number(sb.last_used_at || 0);
      if (tsA !== tsB) return tsB - tsA;

      // 4. Default preset order (1-14)
      return a.order - b.order;
    });
  }

  async function loadStats() {
    state = readLocalFallback();
    if (!window.location.protocol.startsWith('http')) return;
    try {
      const resp = await fetch('/api/home/activity-stats', { cache: 'no-store' });
      if (resp.ok) {
        const data = await resp.json();
        state = {
          lastActivityId: data.last_activity_id || null,
          stats: (data.stats && typeof data.stats === 'object') ? data.stats : {},
        };
        writeLocalFallback(state);
      }
    } catch (_) { /* keep localStorage fallback */ }
  }

  async function recordClick(activityId) {
    const now = Date.now() / 1000;
    const prev = state.stats[activityId] || { use_count: 0, last_used_at: 0 };
    state = {
      lastActivityId: activityId,
      stats: Object.assign({}, state.stats, {
        [activityId]: {
          use_count: Number(prev.use_count || 0) + 1,
          last_used_at: now,
        },
      }),
    };
    writeLocalFallback(state);

    if (window.location.protocol.startsWith('http')) {
      try {
        const resp = await fetch('/api/home/activity-click', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ activity_id: activityId }),
        });
        if (resp.ok) {
          const data = await resp.json();
          state = {
            lastActivityId: data.last_activity_id || activityId,
            stats: (data.stats && typeof data.stats === 'object') ? data.stats : state.stats,
          };
          writeLocalFallback(state);
        }
      } catch (_) { /* offline fallback already applied */ }
    }
  }

  function renderCards(gridEl, onNotice) {
    if (!gridEl) return;
    const sorted = sortActivities(DEFAULT_ACTIVITIES, state);
    gridEl.innerHTML = '';

    sorted.forEach((act) => {
      const card = document.createElement('article');
      card.className = 'activity-card';
      card.dataset.activityId = act.id;

      const body = document.createElement('div');
      body.className = 'activity-card__body';

      const head = document.createElement('div');
      head.className = 'activity-card__head';

      const iconWrap = document.createElement('span');
      iconWrap.className = 'activity-card__icon';
      iconWrap.innerHTML = ICONS[act.icon] || ICONS['file-text'];

      const title = document.createElement('h3');
      title.className = 'activity-card__title';
      title.textContent = act.title;

      head.appendChild(iconWrap);
      head.appendChild(title);

      const desc = document.createElement('p');
      desc.className = 'activity-card__desc';
      desc.textContent = act.description;

      body.appendChild(head);
      body.appendChild(desc);

      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'activity-card__cta';
      btn.textContent = act.buttonLabel;
      btn.addEventListener('click', async () => {
        await recordClick(act.id);
        renderCards(gridEl, onNotice);
        if (typeof onNotice === 'function') {
          onNotice(act);
        }
      });

      card.appendChild(body);
      card.appendChild(btn);
      gridEl.appendChild(card);
    });
  }

  const TEXT_INPUT_ACTIVITIES = new Set([
    'summarize_pdf',
    'ask_files',
    'extract_data',
    'rewrite_improve',
    'translate_offline',
    'transcribe_meetings',
    'create_minutes',
    'ocr_photo_text',
  ]);

  function formatFileSize(bytes) {
    const size = Number(bytes || 0);
    if (size < 1024) return `${size} B`;
    if (size < 1024 * 1024) return `${(size / 1024).toFixed(0)} KB`;
    return `${(size / (1024 * 1024)).toFixed(1)} MB`;
  }

  function readFileAsBase64(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ''));
      reader.onerror = () => reject(new Error('Impossibile leggere il file selezionato.'));
      reader.readAsDataURL(file);
    });
  }

  function openWorkspace(container, ctx, options) {
    const act = (options && options.activity) || null;
    const initialPrompt = (options && options.initialPrompt) || '';
    const showToast = ctx && ctx.showToast;

    let history = [];
    let currentModel = null;
    let currentStatus = null;
    let isBusy = false;
    let lastFailedPayload = null;
    let attachedFiles = [];
    let dlTimer = null;

    const uploadMode = (act && act.upload_mode) || 'none';
    const fileTypes = (act && Array.isArray(act.file_types)) ? act.file_types : [];
    const uploadLabel = (act && act.upload_label) || 'Allega file';

    container.innerHTML = '';
    const ws = document.createElement('section');
    ws.className = 'home-ws';

    // Top bar: Back + title + model badge + Unload RAM button
    const topBar = document.createElement('div');
    topBar.className = 'home-ws__head';

    const backBtn = document.createElement('button');
    backBtn.type = 'button';
    backBtn.className = 'btn';
    backBtn.textContent = '← Torna alle attività';
    backBtn.addEventListener('click', () => {
      if (dlTimer) {
        clearInterval(dlTimer);
        dlTimer = null;
      }
      render(container, ctx);
    });

    const titleWrap = document.createElement('div');
    titleWrap.className = 'home-ws__title-wrap';
    const h1 = document.createElement('h1');
    h1.className = 'home-ws__title';
    h1.textContent = act ? act.title : 'Chat locale con BonsAI';
    titleWrap.appendChild(h1);

    const statusWrap = document.createElement('div');
    statusWrap.className = 'home-ws__model-bar';
    const modelLabel = document.createElement('span');
    modelLabel.className = 'home-ws__model-label';
    modelLabel.textContent = 'Sto preparando il modello…';
    const specialistNote = document.createElement('span');
    specialistNote.className = 'home-ws__specialist-note';
    specialistNote.style.display = 'none';
    const unloadBtn = document.createElement('button');
    unloadBtn.type = 'button';
    unloadBtn.className = 'btn';
    unloadBtn.textContent = 'Ferma / Scarica dalla RAM';
    unloadBtn.style.display = 'none';
    unloadBtn.addEventListener('click', async () => {
      if (!currentModel) return;
      try {
        const resp = await fetch('/api/models/unload', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ runtime: currentModel.runtime_id, name: currentModel.name }),
        });
        const data = await resp.json();
        if (showToast) showToast(data.message || 'Modello scaricato dalla RAM.');
      } catch (_) {
        if (showToast) showToast('Impossibile scaricare il modello dalla RAM.');
      }
    });
    statusWrap.appendChild(modelLabel);
    statusWrap.appendChild(specialistNote);
    statusWrap.appendChild(unloadBtn);

    topBar.appendChild(backBtn);
    topBar.appendChild(titleWrap);
    topBar.appendChild(statusWrap);
    ws.appendChild(topBar);

    // Optional calm 1-line low-RAM warning
    const ramHintEl = document.createElement('p');
    ramHintEl.className = 'home-ws__ram-hint';
    ramHintEl.style.display = 'none';
    ws.appendChild(ramHintEl);

    // Linear actionable model resolution banner (installed -> Usa / Avvia e usa, missing -> Scarica e avvia)
    const modelBanner = document.createElement('div');
    modelBanner.className = 'home-ws__resolver';
    modelBanner.style.display = 'none';

    const resolverCopy = document.createElement('div');
    resolverCopy.className = 'home-ws__resolver-copy';
    const resolverMsg = document.createElement('p');
    resolverMsg.className = 'home-ws__resolver-msg';
    const resolverReason = document.createElement('p');
    resolverReason.className = 'home-ws__resolver-reason';
    resolverCopy.appendChild(resolverMsg);
    resolverCopy.appendChild(resolverReason);

    const resolverActions = document.createElement('div');
    resolverActions.className = 'home-ws__resolver-actions';
    const resolverBtn = document.createElement('button');
    resolverBtn.type = 'button';
    resolverBtn.className = 'btn btn--cta';
    resolverBtn.textContent = 'Usa';
    resolverActions.appendChild(resolverBtn);

    const progressWrap = document.createElement('div');
    progressWrap.className = 'home-ws__progress';
    progressWrap.style.display = 'none';
    const progressBar = document.createElement('div');
    progressBar.className = 'home-ws__progress-bar';
    const progressFill = document.createElement('div');
    progressFill.className = 'home-ws__progress-fill';
    progressBar.appendChild(progressFill);
    const progressText = document.createElement('span');
    progressText.className = 'home-ws__progress-text';
    progressWrap.appendChild(progressBar);
    progressWrap.appendChild(progressText);

    modelBanner.appendChild(resolverCopy);
    modelBanner.appendChild(resolverActions);
    modelBanner.appendChild(progressWrap);
    ws.appendChild(modelBanner);

    let fileInputEl = null;
    let extraTextarea = null;
    let input = null;

    async function refreshStatus() {
      if (!window.location.protocol.startsWith('http')) return;
      try {
        const resp = await fetch(`/api/home/status?activity_id=${encodeURIComponent(act ? act.id : '')}`, { cache: 'no-store' });
        if (!resp.ok) return;
        const st = await resp.json();
        if (st.low_ram_hint) {
          ramHintEl.textContent = st.low_ram_hint;
          ramHintEl.style.display = '';
        }
        applySpecialistBanner(st);
      } catch (_) { /* ignore offline */ }
    }

    async function startDirectDownload(recModel) {
      if (!recModel || !recModel.entry_id) {
        if (showToast) showToast('Nessun modello scaricabile indicato per questa attività.');
        return;
      }
      resolverBtn.disabled = true;
      progressWrap.style.display = '';
      progressFill.style.width = '8%';
      progressText.textContent = `Avvio download di ${recModel.name}…`;

      try {
        const resp = await fetch('/api/catalog-v2/install', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            entry_id: recModel.entry_id,
            destination: recModel.destination || 'bonsai-builtin',
            confirm_unsuitable: false,
          }),
        });
        const res = await resp.json();
        if (!res.ok) {
          progressText.textContent = res.message || 'Impossibile avviare il download.';
          resolverBtn.disabled = false;
          return;
        }
        if (dlTimer) clearInterval(dlTimer);
        dlTimer = setInterval(async () => {
          try {
            const stResp = await fetch('/api/catalog-v2/install-status', { cache: 'no-store' });
            if (!stResp.ok) return;
            const st = await stResp.json();
            const pct = Number(st.progress || 0);
            progressFill.style.width = `${Math.max(5, Math.min(100, pct))}%`;
            progressText.textContent = st.message || `Download in corso… ${pct}%`;
            if (st.status === 'completed') {
              clearInterval(dlTimer);
              dlTimer = null;
              resolverBtn.disabled = false;
              if (showToast) showToast(`${recModel.name} pronto all'uso.`);
              await refreshStatus();
            } else if (st.status === 'error') {
              clearInterval(dlTimer);
              dlTimer = null;
              resolverBtn.disabled = false;
              progressText.textContent = st.message || 'Errore durante il download.';
            }
          } catch (_) { /* keep polling briefly */ }
        }, 700);
      } catch (_) {
        progressText.textContent = 'Errore di connessione locale durante il download.';
        resolverBtn.disabled = false;
      }
    }

    function applySpecialistBanner(data) {
      if (!data) return;
      currentStatus = data;
      const isMissing = data.resolution_state === 'missing' || Boolean(data.needs_catalog);
      const rec = data.recommended_model || (
        typeof data.model === 'object' && data.model
          ? data.model
          : (data.model ? { name: data.model, runtime_id: data.runtime_id || 'ollama', specialty_label: data.specialty_label, reason: data.reason } : null)
      );

      modelBanner.style.display = '';

      if (isMissing) {
        modelBanner.classList.add('is-missing');
        modelBanner.classList.remove('is-ready');
        const recName = (rec && rec.name) || data.specialty_label || 'modello consigliato';
        resolverMsg.innerHTML = '';
        resolverMsg.appendChild(document.createTextNode('Per questa attività ti consiglio '));
        const strong = document.createElement('strong');
        strong.textContent = recName;
        resolverMsg.appendChild(strong);
        resolverMsg.appendChild(document.createTextNode(' (non ancora installato).'));

        const sizeInfo = rec && rec.disk_gb ? ` • ${Number(rec.disk_gb).toFixed(1)} GB` : '';
        resolverReason.textContent = ((rec && rec.reason) || data.specialty_label || '') + sizeInfo;
        resolverReason.style.display = resolverReason.textContent ? '' : 'none';

        resolverBtn.textContent = 'Scarica e avvia';
        resolverBtn.disabled = false;
        resolverBtn.onclick = () => startDirectDownload(rec);

        modelLabel.textContent = `Da installare: ${recName}`;
        specialistNote.style.display = 'none';
        unloadBtn.style.display = 'none';
        currentModel = null;
        return;
      }

      // Case A: model already installed on this PC (chat LLM or direct standalone specialist like PP-OCRv6)
      modelBanner.classList.remove('is-missing');
      modelBanner.classList.add('is-ready');
      progressWrap.style.display = 'none';

      const modelObj = (typeof data.model === 'object' && data.model) ? data.model : rec;
      if (modelObj) {
        currentModel = modelObj;
        const mName = modelObj.name || 'Modello locale';
        const specLbl = modelObj.specialty_label || data.specialty_label || '';
        const isStopped = data.action_type === 'start_and_use' && !modelObj.is_standalone;

        resolverMsg.innerHTML = '';
        resolverMsg.appendChild(document.createTextNode('Modello consigliato per questa attività: '));
        const strong = document.createElement('strong');
        strong.textContent = mName;
        resolverMsg.appendChild(strong);
        resolverMsg.appendChild(document.createTextNode(' (già sul tuo PC).'));

        const noteText = modelObj.reason || data.reason || '';
        resolverReason.textContent = noteText;
        resolverReason.style.display = noteText ? '' : 'none';

        resolverBtn.textContent = isStopped ? 'Avvia e usa' : 'Usa';
        resolverBtn.disabled = false;
        resolverBtn.onclick = async () => {
          if (isStopped && modelObj.runtime_id) {
            resolverBtn.disabled = true;
            try {
              await fetch(`/api/services/${encodeURIComponent(modelObj.runtime_id)}/start`, { method: 'POST' });
              if (showToast) showToast(`Avvio di ${mName} in corso…`);
              await refreshStatus();
            } catch (_) {
              if (showToast) showToast('Impossibile avviare il motore locale.');
            } finally {
              resolverBtn.disabled = false;
            }
            return;
          }
          if (attachedFiles.length > 0 || (extraTextarea && extraTextarea.value.trim()) || (input && input.value.trim())) {
            const pText = input ? input.value.trim() : '';
            const eText = extraTextarea ? extraTextarea.value.trim() : '';
            const tLang = langSelect ? langSelect.value : '';
            if (input) input.value = '';
            appendMsg('user', pText || (attachedFiles.length ? `File: ${attachedFiles.map((f) => f.name).join(', ')}` : eText), false);
            sendRequest(pText, eText, tLang);
          } else if (fileInputEl && uploadMode !== 'none') {
            fileInputEl.click();
          } else if (input) {
            input.focus();
            if (showToast) showToast(`${mName} è pronto all'uso.`);
          }
        };

        modelLabel.textContent = specLbl
          ? `Modello (${specLbl}): ${mName}`
          : `Modello: ${mName}`;
        if (noteText) {
          specialistNote.textContent = noteText;
          specialistNote.title = noteText;
          specialistNote.style.display = '';
          modelLabel.title = noteText;
        } else {
          specialistNote.style.display = 'none';
        }
        unloadBtn.style.display = modelObj.is_standalone ? 'none' : '';
      }
    }

    // Optional task-specific controls (Translate language)
    let langSelect = null;
    if (act && act.id === 'translate_offline') {
      const ctrl = document.createElement('div');
      ctrl.className = 'home-ws__task-ctrl';
      const lbl = document.createElement('label');
      lbl.textContent = 'Traduci in:';
      langSelect = document.createElement('select');
      langSelect.className = 'catalog-select';
      ['Inglese', 'Italiano', 'Spagnolo', 'Francese', 'Tedesco'].forEach((l) => {
        const opt = document.createElement('option');
        opt.value = l;
        opt.textContent = l;
        langSelect.appendChild(opt);
      });
      ctrl.appendChild(lbl);
      ctrl.appendChild(langSelect);
      ws.appendChild(ctrl);
    }

    // Attachments state & chip list renderer (placed above the input bar)
    const chipsRow = document.createElement('div');
    chipsRow.className = 'home-ws__chips';
    chipsRow.style.display = 'none';

    function renderChips() {
      chipsRow.innerHTML = '';
      if (!attachedFiles.length) {
        chipsRow.style.display = 'none';
        return;
      }
      chipsRow.style.display = 'flex';
      attachedFiles.forEach((f, idx) => {
        const chip = document.createElement('div');
        chip.className = 'home-ws__chip';
        if (f.previewUrl) {
          const thumb = document.createElement('img');
          thumb.src = f.previewUrl;
          thumb.alt = f.name;
          thumb.className = 'home-ws__chip-thumb';
          chip.appendChild(thumb);
        }
        const meta = document.createElement('span');
        meta.className = 'home-ws__chip-name';
        meta.textContent = `${f.name} (${formatFileSize(f.size_bytes)})`;
        chip.appendChild(meta);

        const rmBtn = document.createElement('button');
        rmBtn.type = 'button';
        rmBtn.className = 'home-ws__chip-remove';
        rmBtn.setAttribute('aria-label', `Rimuovi ${f.name}`);
        rmBtn.textContent = '×';
        rmBtn.addEventListener('click', () => {
          attachedFiles.splice(idx, 1);
          renderChips();
        });
        chip.appendChild(rmBtn);
        chipsRow.appendChild(chip);
      });
    }

    async function addFiles(fileList) {
      const files = Array.from(fileList || []);
      for (const file of files) {
        const ext = `.${(file.name.split('.').pop() || '').toLowerCase()}`;
        if (fileTypes.length && !fileTypes.includes(ext)) {
          if (showToast) showToast(`Formato non supportato: ${file.name}. Formati ammessi: ${fileTypes.join(', ')}`);
          continue;
        }
        try {
          const dataUrl = await readFileAsBase64(file);
          const isImage = file.type.startsWith('image/') || ['.png', '.jpg', '.jpeg', '.webp'].includes(ext);
          attachedFiles.push({
            name: file.name,
            mime_type: file.type || 'application/octet-stream',
            size_bytes: file.size,
            data_base64: dataUrl,
            previewUrl: isImage ? dataUrl : '',
          });
        } catch (_) {
          if (showToast) showToast(`Impossibile leggere ${file.name}.`);
        }
      }
      renderChips();
    }

    // Drag & Drop upload zone tailored to activity upload_mode
    if (uploadMode !== 'none' && fileTypes.length) {
      const dropZone = document.createElement('div');
      dropZone.className = `home-ws__dropzone${uploadMode === 'image' ? ' is-primary' : ''}`;

      fileInputEl = document.createElement('input');
      fileInputEl.type = 'file';
      fileInputEl.accept = fileTypes.join(',');
      fileInputEl.multiple = true;
      fileInputEl.className = 'home-ws__file-input';
      fileInputEl.addEventListener('change', () => {
        addFiles(fileInputEl.files);
        fileInputEl.value = '';
      });

      const dzInfo = document.createElement('div');
      dzInfo.className = 'home-ws__dropzone-info';
      const dzTitle = document.createElement('strong');
      dzTitle.textContent = uploadMode === 'image'
        ? 'Trascina qui un\'immagine o un PDF da leggere'
        : (uploadMode === 'audio'
          ? 'Trascina qui un file audio della riunione o lezione'
          : 'Trascina qui un documento da analizzare');
      const dzSub = document.createElement('span');
      dzSub.textContent = `Formati supportati: ${fileTypes.join(', ')}`;
      dzInfo.appendChild(dzTitle);
      dzInfo.appendChild(dzSub);

      const pickBtn = document.createElement('button');
      pickBtn.type = 'button';
      pickBtn.className = 'btn';
      pickBtn.textContent = uploadLabel;
      pickBtn.addEventListener('click', () => fileInputEl.click());

      dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('is-dragover');
      });
      dropZone.addEventListener('dragleave', () => dropZone.classList.remove('is-dragover'));
      dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('is-dragover');
        if (e.dataTransfer && e.dataTransfer.files) addFiles(e.dataTransfer.files);
      });

      dropZone.appendChild(fileInputEl);
      dropZone.appendChild(dzInfo);
      dropZone.appendChild(pickBtn);
      ws.appendChild(dropZone);
    }

    if (act && TEXT_INPUT_ACTIVITIES.has(act.id)) {
      const areaWrap = document.createElement('div');
      areaWrap.className = 'home-ws__extra-wrap';
      extraTextarea = document.createElement('textarea');
      extraTextarea.className = 'home-ws__textarea';
      extraTextarea.rows = uploadMode === 'image' ? 2 : 4;
      extraTextarea.placeholder = uploadMode === 'audio'
        ? 'Incolla qui la trascrizione o gli appunti (oppure allega un file audio qui sopra)…'
        : (uploadMode === 'image'
          ? 'Note opzionali o testo da pulire/riordinare…'
          : 'Incolla qui il testo, gli appunti o il contenuto del documento…');
      areaWrap.appendChild(extraTextarea);
      ws.appendChild(areaWrap);
    }

    // Chat / result log
    const log = document.createElement('div');
    log.className = 'home-ws__log';
    log.setAttribute('aria-live', 'polite');
    ws.appendChild(log);

    // Attached file chips row right above the input bar
    ws.appendChild(chipsRow);

    // Form input
    const form = document.createElement('form');
    form.className = 'home-prompt__bar home-ws__form';
    const inputWrap = document.createElement('div');
    inputWrap.className = 'home-prompt__input-wrap';
    input = document.createElement('input');
    input.type = 'text';
    input.className = 'home-prompt__input';
    input.placeholder = act
      ? `Scrivi i dettagli per "${act.title}"…`
      : 'Scrivi un messaggio o fai una domanda…';
    input.autocomplete = 'off';
    inputWrap.appendChild(input);

    const sendBtn = document.createElement('button');
    sendBtn.type = 'submit';
    sendBtn.className = 'home-prompt__cta';
    sendBtn.textContent = 'Invia';
    form.appendChild(inputWrap);
    form.appendChild(sendBtn);
    ws.appendChild(form);

    container.appendChild(ws);

    function appendMsg(role, text, isError) {
      const bubble = document.createElement('div');
      bubble.className = `home-ws__msg home-ws__msg--${role}${isError ? ' is-error' : ''}`;
      bubble.textContent = text;
      log.appendChild(bubble);
      log.scrollTop = log.scrollHeight;
      return bubble;
    }

    function appendRetryRow(payload) {
      const row = document.createElement('div');
      row.className = 'home-ws__retry-row';
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn btn--cta';
      btn.textContent = 'Riprova';
      btn.addEventListener('click', () => {
        row.remove();
        sendRequest(payload.prompt, payload.extraText, payload.targetLang, payload.attachments);
      });
      row.appendChild(btn);
      log.appendChild(row);
      log.scrollTop = log.scrollHeight;
    }

    async function sendRequest(promptText, extraText, targetLang, filesSnapshot) {
      if (isBusy) return;
      isBusy = true;
      sendBtn.disabled = true;
      const thinking = appendMsg('assistant', 'Sto preparando il modello…', false);
      const sendFiles = Array.isArray(filesSnapshot) ? filesSnapshot : attachedFiles.slice();
      lastFailedPayload = { prompt: promptText, extraText, targetLang, attachments: sendFiles };

      try {
        const resp = await fetch('/api/home/run', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            prompt: promptText,
            activity_id: act ? act.id : null,
            extra_text: extraText || '',
            target_language: targetLang || '',
            history,
            attachments: sendFiles.map((f) => ({
              name: f.name,
              mime_type: f.mime_type,
              size_bytes: f.size_bytes,
              data_base64: f.data_base64,
            })),
          }),
        });
        const data = await resp.json();
        thinking.remove();

        if (data.low_ram_hint) {
          ramHintEl.textContent = data.low_ram_hint;
          ramHintEl.style.display = '';
        }

        if (data.needs_catalog || data.resolution_state === 'missing') {
          applySpecialistBanner(data);
          return;
        }

        if (data.model) {
          applySpecialistBanner(data);
        }

        if (data.ok) {
          history.push({ role: 'user', content: promptText || extraText });
          history.push({ role: 'assistant', content: data.reply });
          appendMsg('assistant', data.reply, false);
          if (sendFiles.length > 0 && currentStatus && currentStatus.resolution_state === 'installed') {
            attachedFiles = [];
            renderChips();
          }
        } else {
          appendMsg('assistant', data.reply || 'Si è verificato un problema locale.', true);
          if (data.retryable) appendRetryRow(lastFailedPayload);
        }
      } catch (_) {
        thinking.remove();
        appendMsg('assistant', 'Il motore locale non risponde al momento. Premi Riprova.', true);
        appendRetryRow(lastFailedPayload);
      } finally {
        isBusy = false;
        sendBtn.disabled = false;
      }
    }

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const promptText = input.value.trim();
      const extraText = extraTextarea ? extraTextarea.value.trim() : '';
      const targetLang = langSelect ? langSelect.value : '';
      if (!promptText && !extraText && attachedFiles.length === 0) return;
      input.value = '';
      const displayMsg = promptText || (attachedFiles.length ? `File allegati: ${attachedFiles.map((f) => f.name).join(', ')}` : extraText);
      appendMsg('user', displayMsg, false);
      sendRequest(promptText, extraText, targetLang, attachedFiles.slice());
    });

    // Check home readiness (model name + action button + low RAM hint)
    refreshStatus();

    if (initialPrompt) {
      appendMsg('user', initialPrompt, false);
      sendRequest(initialPrompt, '', '', []);
    }
  }

  function render(container, ctx) {
    if (!container) return;

    container.innerHTML = '';

    const hero = document.createElement('header');
    hero.className = 'home-hero';

    const title = document.createElement('h1');
    title.className = 'home-hero__title';
    title.textContent = 'Ciao! Cosa facciamo oggi?';

    const subtitle = document.createElement('p');
    subtitle.className = 'home-hero__subtitle';
    subtitle.textContent = 'Tutto funziona in totale privacy sul tuo computer, senza internet e senza costi.';

    hero.appendChild(title);
    hero.appendChild(subtitle);

    // Free-text prompt bar
    const promptSection = document.createElement('section');
    promptSection.className = 'home-prompt';
    promptSection.setAttribute('aria-label', 'Richiesta libera');

    const promptLabel = document.createElement('label');
    promptLabel.className = 'home-prompt__label';
    promptLabel.setAttribute('for', 'home-prompt-input');
    promptLabel.textContent = 'Scrivi direttamente cosa vuoi fare o fai una domanda';

    const promptForm = document.createElement('form');
    promptForm.className = 'home-prompt__bar';

    const inputWrap = document.createElement('div');
    inputWrap.className = 'home-prompt__input-wrap';

    const inputIcon = document.createElement('span');
    inputIcon.className = 'home-prompt__icon';
    inputIcon.innerHTML = ICONS['message-circle'];

    const input = document.createElement('input');
    input.type = 'text';
    input.id = 'home-prompt-input';
    input.className = 'home-prompt__input';
    input.placeholder = 'Scrivi cosa vuoi fare o fai una domanda... es. "Aiutami a scrivere una mail", "Riassumi questo testo"';
    input.autocomplete = 'off';

    inputWrap.appendChild(inputIcon);
    inputWrap.appendChild(input);

    const submitBtn = document.createElement('button');
    submitBtn.type = 'submit';
    submitBtn.className = 'home-prompt__cta';
    submitBtn.textContent = 'Inizia';

    promptForm.appendChild(inputWrap);
    promptForm.appendChild(submitBtn);

    promptForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const text = input.value.trim();
      openWorkspace(container, ctx, { initialPrompt: text });
    });

    const promptHint = document.createElement('p');
    promptHint.className = 'home-prompt__hint';
    promptHint.textContent = 'Scrivi qualsiasi richiesta in linguaggio naturale, BonsAI sceglierà il modello più adatto.';

    promptSection.appendChild(promptLabel);
    promptSection.appendChild(promptForm);
    promptSection.appendChild(promptHint);

    // 4-column scrollable grid of 14 activities
    const activitiesSection = document.createElement('section');
    activitiesSection.className = 'home-activities';
    activitiesSection.setAttribute('aria-label', 'Attività più comuni');

    const activitiesTitle = document.createElement('h2');
    activitiesTitle.className = 'home-activities__title';
    activitiesTitle.textContent = 'Oppure scegli tra le attività più comuni:';

    const grid = document.createElement('div');
    grid.className = 'activity-grid';
    grid.id = 'home-activity-grid';

    activitiesSection.appendChild(activitiesTitle);
    activitiesSection.appendChild(grid);

    container.appendChild(hero);
    container.appendChild(promptSection);
    container.appendChild(activitiesSection);

    const onOpenActivity = (act) => openWorkspace(container, ctx, { activity: act });
    renderCards(grid, onOpenActivity);
    loadStats().then(() => {
      renderCards(grid, onOpenActivity);
    });
  }

  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.home = {
    id: 'home',
    render,
    sortActivities,
    defaultActivities: DEFAULT_ACTIVITIES,
  };
})();
