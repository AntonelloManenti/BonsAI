/* ==========================================================================
   BonsAI — Optional / on-demand i18n manager (11 languages, RTL Arabic)
   English ('en') is always bundled as default; other languages are installed
   by Setup when chosen, or downloaded on demand from the app.
   ========================================================================== */

(function () {
  const SUPPORTED = ['en', 'it', 'es', 'fr', 'de', 'pt', 'ar', 'zh', 'ja', 'ko', 'hi'];
  const RTL_LANGS = new Set(['ar']);
  const STORAGE_KEY = 'bonsai.lang';

  let currentLang = 'en';
  let dict = {};
  let languagesMeta = [];
  const listeners = new Set();

  async function refreshLanguagesMeta() {
    try {
      const resp = await fetch('/api/i18n/languages', { cache: 'no-store' });
      if (!resp.ok) return;
      const data = await resp.json();
      if (!Array.isArray(data.languages)) return;
      languagesMeta = data.languages;
      const switcher = document.getElementById('lang-switcher');
      if (!switcher) return;
      Array.from(switcher.options).forEach((opt) => {
        const meta = languagesMeta.find((item) => item.code === opt.value);
        if (!meta) return;
        opt.textContent = meta.installed ? meta.name : `${meta.name} ↓`;
        opt.title = meta.installed ? meta.name : `${meta.name} (download)`;
      });
      switcher.value = currentLang;
    } catch (_) {
      // Backend unavailable (e.g. file:// preview)
    }
  }

  function isInstalledLocally(lang) {
    if (lang === 'en') return true;
    const meta = languagesMeta.find((item) => item.code === lang);
    return meta ? Boolean(meta.installed) : true;
  }

  async function ensureLanguageDownloaded(lang) {
    if (lang === 'en' || isInstalledLocally(lang)) return true;
    try {
      const resp = await fetch('/api/i18n/download', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ lang })
      });
      if (!resp.ok) return false;
      const data = await resp.json();
      if (data.ok && data.installed) {
        await refreshLanguagesMeta();
        return true;
      }
      return false;
    } catch (_) {
      return false;
    }
  }

  async function detectInitialLang() {
    // 1. Setup -> App handoff via settings.json
    try {
      const resp = await fetch('/api/settings', { cache: 'no-store' });
      if (resp.ok) {
        const cfg = await resp.json();
        const lang = String(cfg.language || '').slice(0, 2).toLowerCase();
        if (SUPPORTED.includes(lang)) return lang;
      }
    } catch (_) {
      // ignore when backend is not available
    }
    // 2. Prefer user choice saved in localStorage
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved && SUPPORTED.includes(saved)) return saved;
    } catch (_) {
      // ignore storage errors
    }
    // 3. Safe fallback to English ('en')
    return 'en';
  }

  function t(key, fallback) {
    return Object.prototype.hasOwnProperty.call(dict, key) ? dict[key] : (fallback || key);
  }

  function applyDomTranslations() {
    document.documentElement.lang = currentLang;
    document.documentElement.dir = RTL_LANGS.has(currentLang) ? 'rtl' : 'ltr';

    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.getAttribute('data-i18n');
      if (key && Object.prototype.hasOwnProperty.call(dict, key)) {
        el.textContent = dict[key];
      }
    });

    document.querySelectorAll('[data-i18n-placeholder]').forEach((el) => {
      const key = el.getAttribute('data-i18n-placeholder');
      if (key && Object.prototype.hasOwnProperty.call(dict, key)) {
        el.setAttribute('placeholder', dict[key]);
      }
    });

    const switcher = document.getElementById('lang-switcher');
    if (switcher) switcher.value = currentLang;
  }

  async function loadLanguage(lang, opts) {
    const safeLang = SUPPORTED.includes(lang) ? lang : 'en';
    const allowDownload = !(opts && opts.allowDownload === false);
    let targetLang = safeLang;

    if (window.location.protocol.startsWith('http') && !isInstalledLocally(safeLang)) {
      if (allowDownload) {
        const ok = await ensureLanguageDownloaded(safeLang);
        if (!ok) targetLang = 'en';
      } else {
        targetLang = 'en';
      }
    }

    try {
      let resp = await fetch(`/api/i18n/${targetLang}.json`, { cache: 'no-store' });
      if (!resp.ok) {
        resp = await fetch(`theme/i18n/${targetLang}.json`, { cache: 'no-store' });
      }
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const resolved = (resp.headers.get('X-BonsAI-Lang') || targetLang).slice(0, 2).toLowerCase();
      dict = await resp.json();
      currentLang = SUPPORTED.includes(resolved) ? resolved : 'en';
      try {
        localStorage.setItem(STORAGE_KEY, currentLang);
      } catch (_) {
        // ignore
      }
      if (allowDownload) {
        fetch('/api/settings', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ language: currentLang })
        }).catch(() => {});
      }
      applyDomTranslations();
      listeners.forEach((fn) => {
        try {
          fn(currentLang);
        } catch (_) {
          // ignore
        }
      });
    } catch (_) {
      currentLang = 'en';
      document.documentElement.lang = 'en';
      document.documentElement.dir = 'ltr';
    }
  }

  window.BonsAI_i18n = {
    supported: SUPPORTED,
    getLang: () => currentLang,
    t,
    setLanguage: (lang) => loadLanguage(lang, { allowDownload: true }),
    refreshLanguages: refreshLanguagesMeta,
    onChange: (fn) => listeners.add(fn),
    init: async () => {
      const switcher = document.getElementById('lang-switcher');
      if (switcher) {
        switcher.addEventListener('change', (e) => loadLanguage(e.target.value, { allowDownload: true }));
      }
      if (window.location.protocol.startsWith('http')) {
        await refreshLanguagesMeta();
        const initial = await detectInitialLang();
        await loadLanguage(initial, { allowDownload: false });
      }
    }
  };
})();
