/* ==========================================================================
   BonsAI — Catalog Section Module (ui/sections/catalog/catalog.js)
   Temporarily locked while under development.
   ========================================================================== */

(function () {
  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.catalog = {
    id: 'catalog',
    lockedMessage: 'Sezione bloccata perché attualmente in sviluppo.',
    render(container, ctx) {
      container.innerHTML = '';
      const wrap = document.createElement('section');
      wrap.className = 'locked-section';

      const card = document.createElement('div');
      card.className = 'locked-card';

      const icon = document.createElement('div');
      icon.className = 'locked-card__icon';
      icon.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22v-9"/><path d="M12 13C12 8.5 8.5 5 4 5c0 4.5 3.5 8 8 8Z"/><path d="M12 13c0-4.5 3.5-8 8-8 0 4.5-3.5 8-8 8Z"/></svg>';

      const title = document.createElement('h1');
      title.className = 'locked-card__title';
      title.textContent = 'Catalogo';

      const msg = document.createElement('p');
      msg.className = 'locked-card__message';
      msg.textContent = 'Sezione bloccata perché attualmente in sviluppo.';

      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'activity-card__cta locked-card__btn';
      btn.textContent = 'Torna alla Home';
      btn.addEventListener('click', () => {
        if (ctx && ctx.navigate) ctx.navigate('home');
      });

      card.appendChild(icon);
      card.appendChild(title);
      card.appendChild(msg);
      card.appendChild(btn);
      wrap.appendChild(card);
      container.appendChild(wrap);
    },
  };
})();
