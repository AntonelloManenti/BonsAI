/* ==========================================================================
   BonsAI — i18n leggero (10 lingue, zero dipendenze, supporto RTL arabo)
   Titolo "BonsAI" e sottotitolo "Small Models, Local Power: Your AI Manager"
   restano invariati in ogni lingua.
   ========================================================================== */

(function () {
  const SUPPORTED = ['it', 'en', 'es', 'fr', 'de', 'pt', 'ar', 'zh', 'ja', 'ko', 'hi'];
  const RTL_LANGS = new Set(['ar']);
  const STORAGE_KEY = 'bonsai.lang';

  let currentLang = 'it';
  let dict = {};
  const listeners = new Set();

  function detectInitialLang() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved && SUPPORTED.includes(saved)) return saved;
    } catch (_) {
      // ignore storage errors
    }
    const nav = (navigator.language || 'it').slice(0, 2).toLowerCase();
    return SUPPORTED.includes(nav) ? nav : 'it';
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

  async function loadLanguage(lang) {
    const safeLang = SUPPORTED.includes(lang) ? lang : 'it';
    try {
      const resp = await fetch(`theme/i18n/${safeLang}.json`, { cache: 'no-store' });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      dict = await resp.json();
      currentLang = safeLang;
      try {
        localStorage.setItem(STORAGE_KEY, safeLang);
      } catch (_) {
        // ignore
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
      // Se aperta come file:// locale senza server http, resta sul testo italiano HTML
      currentLang = 'it';
      document.documentElement.lang = 'it';
      document.documentElement.dir = 'ltr';
    }
  }

  window.BonsAI_i18n = {
    supported: SUPPORTED,
    getLang: () => currentLang,
    t,
    setLanguage: loadLanguage,
    onChange: (fn) => listeners.add(fn),
    init: async () => {
      const switcher = document.getElementById('lang-switcher');
      if (switcher) {
        switcher.addEventListener('change', (e) => loadLanguage(e.target.value));
      }
      if (window.location.protocol.startsWith('http')) {
        await loadLanguage(detectInitialLang());
      }
    }
  };
})();
