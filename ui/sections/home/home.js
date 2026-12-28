/* ==========================================================================
   BonsAI — Home Section Module (ui/sections/home/home.js)
   Locked in Stable: renders a static blurred Beta preview with crisp overlay
   card linking to "Il mio PC" and the latest Beta pre-release.
   ========================================================================== */

(function () {
  const HOME_ICON_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5"/></svg>';

  const PREVIEW_CARDS = [
    ['Riassumi PDF o contratti', 'Estrai concetti chiave da testi lunghi', 'Riassumi'],
    ['Fai domande ai tuoi file', 'Parla con PDF e documenti locali', 'Chiedi'],
    ['Estrai dati e tabelle', 'Trova cifre, nomi e dati utili', 'Estrai'],
    ['Riscrivi e migliora', 'Correggi, cambia tono o ottimizza bozze', 'Riscrivi'],
    ['Traduci offline', 'Testi in qualsiasi lingua senza internet', 'Traduci'],
    ['Brainstorming e scalette', 'Genera idee, riassunti e strutture', 'Genera'],
    ['Scrivi e debugga codice', 'Aiuto con script, errori e programmazione', 'Codifica'],
    ['Genera query e comandi', 'Comandi Windows, Mac, SQL o shell', 'Crea'],
  ];

  function buildPreviewHtml() {
    const cardsHtml = PREVIEW_CARDS.map(([title, desc, cta]) => `
      <article class="activity-card">
        <div class="activity-card__body">
          <div class="activity-card__head"><h3 class="activity-card__title">${title}</h3></div>
          <p class="activity-card__desc">${desc}</p>
        </div>
        <span class="activity-card__cta">${cta}</span>
      </article>
    `).join('');

    return `
      <header class="home-hero">
        <h1 class="home-hero__title">Ciao! Cosa facciamo oggi?</h1>
        <p class="home-hero__subtitle">Tutto funziona in totale privacy sul tuo computer, senza internet e senza costi.</p>
      </header>
      <section class="home-prompt">
        <span class="home-prompt__label">Scrivi direttamente cosa vuoi fare o fai una domanda</span>
        <div class="home-prompt__bar">
          <div class="home-prompt__input-wrap">
            <span class="home-prompt__input" style="opacity:0.6;">Scrivi cosa vuoi fare o fai una domanda…</span>
          </div>
          <span class="home-prompt__cta" style="display:inline-flex;align-items:center;">Inizia</span>
        </div>
      </section>
      <section class="home-activities">
        <h2 class="home-activities__title">Oppure scegli tra le attività più comuni:</h2>
        <div class="activity-grid">${cardsHtml}</div>
      </section>
    `;
  }

  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.home = {
    id: 'home',
    locked: true,
    render(container, ctx) {
      const renderPreview = (ctx && ctx.renderLockedPreview)
        || (window.BonsAILockedPreview && window.BonsAILockedPreview.render);
      if (typeof renderPreview === 'function') {
        renderPreview(container, {
          title: 'Home',
          iconSvg: HOME_ICON_SVG,
          previewHtml: buildPreviewHtml(),
          onBackToMyPc: ctx && ctx.navigate ? () => ctx.navigate('my_pc') : null,
        });
      }
    },
  };
})();
