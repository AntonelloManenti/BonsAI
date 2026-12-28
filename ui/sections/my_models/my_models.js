/* ==========================================================================
   BonsAI — My Models Section Module (ui/sections/my_models/my_models.js)
   Locked in Stable: renders a static blurred Beta preview with crisp overlay
   card linking to "Il mio PC" and the latest Beta pre-release.
   ========================================================================== */

(function () {
  const MODELS_ICON_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>';

  function buildPreviewHtml() {
    return `
      <div class="mypc-page">
        <header class="mypc-header">
          <div class="mypc-header__text">
            <h1 class="mypc-title">I miei modelli</h1>
            <p class="mypc-subtitle">Gestisci i modelli installati, libera spazio o RAM e controlla i motori locali.</p>
          </div>
          <span class="btn btn--cta">Aggiorna elenco</span>
        </header>
        <section class="mypc-card">
          <h2 class="mypc-section__title">Modelli gestiti da motori locali</h2>
          <div class="preview-skeleton-grid">
            <div class="preview-skeleton-card"><strong>qwen2.5:3b</strong><span>Ollama • 1.9 GB • Pronto</span></div>
            <div class="preview-skeleton-card"><strong>llama3.2:1b</strong><span>Ollama • 1.3 GB • Leggero</span></div>
            <div class="preview-skeleton-card"><strong>gemma2:2b</strong><span>Ollama • 1.6 GB • Pronto</span></div>
          </div>
        </section>
        <section class="mypc-card">
          <h2 class="mypc-section__title">Altri modelli rilevati sul PC</h2>
          <div class="preview-skeleton-grid">
            <div class="preview-skeleton-card"><strong>PP-OCRv6 small det</strong><span>Cartella condivisa • Protetto</span></div>
            <div class="preview-skeleton-card"><strong>whisper-small.bin</strong><span>Cartella locale • Protetto</span></div>
          </div>
        </section>
      </div>
    `;
  }

  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.my_models = {
    id: 'my_models',
    locked: true,
    render(container, ctx) {
      const renderPreview = (ctx && ctx.renderLockedPreview)
        || (window.BonsAILockedPreview && window.BonsAILockedPreview.render);
      if (typeof renderPreview === 'function') {
        renderPreview(container, {
          title: 'I miei modelli',
          iconSvg: MODELS_ICON_SVG,
          previewHtml: buildPreviewHtml(),
          onBackToMyPc: ctx && ctx.navigate ? () => ctx.navigate('my_pc') : null,
        });
      }
    },
  };
})();
