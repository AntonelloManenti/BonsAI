/* ==========================================================================
   BonsAI — Catalog Section Module (ui/sections/catalog/catalog.js)
   Locked in Stable: renders a static blurred Beta preview with crisp overlay
   card linking to "Il mio PC" and the latest Beta pre-release.
   ========================================================================== */

(function () {
  const CATALOG_ICON_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22v-9"/><path d="M12 13C12 8.5 8.5 5 4 5c0 4.5 3.5 8 8 8Z"/><path d="M12 13c0-4.5 3.5-8 8-8 0 4.5-3.5 8-8 8Z"/></svg>';

  function buildPreviewHtml() {
    return `
      <div class="mypc-page">
        <header class="mypc-header">
          <div class="mypc-header__text">
            <h1 class="mypc-title">Catalogo</h1>
            <p class="mypc-subtitle">Esplora nuovi modelli open-source verificati in base al tuo PC.</p>
          </div>
          <span class="btn btn--primary">Aggiorna catalogo</span>
        </header>
        <div class="preview-pills-row">
          <span class="mypc-pill">Tutti</span>
          <span class="mypc-pill">Consigliati</span>
          <span class="mypc-pill">Codice</span>
          <span class="mypc-pill">OCR</span>
          <span class="mypc-pill">Audio</span>
          <span class="mypc-pill">Visione</span>
        </div>
        <section class="mypc-card">
          <h2 class="mypc-section__title">Consigliati per il tuo PC</h2>
          <div class="preview-skeleton-grid">
            <div class="preview-skeleton-card"><strong>Qwen 2.5 Coder 3B</strong><span>Codice • Adatto al tuo PC</span></div>
            <div class="preview-skeleton-card"><strong>Moondream 2</strong><span>Visione • Leggero</span></div>
            <div class="preview-skeleton-card"><strong>Faster Whisper Small</strong><span>Audio • Adatto al tuo PC</span></div>
            <div class="preview-skeleton-card"><strong>Llama 3.2 3B</strong><span>Generale • Adatto al tuo PC</span></div>
          </div>
        </section>
      </div>
    `;
  }

  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.catalog = {
    id: 'catalog',
    locked: true,
    render(container, ctx) {
      const renderPreview = (ctx && ctx.renderLockedPreview)
        || (window.BonsAILockedPreview && window.BonsAILockedPreview.render);
      if (typeof renderPreview === 'function') {
        renderPreview(container, {
          title: 'Catalogo',
          iconSvg: CATALOG_ICON_SVG,
          previewHtml: buildPreviewHtml(),
          onBackToMyPc: ctx && ctx.navigate ? () => ctx.navigate('my_pc') : null,
        });
      }
    },
  };
})();
