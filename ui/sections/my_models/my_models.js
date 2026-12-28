/* ==========================================================================
   BonsAI — My Models Section Module (ui/sections/my_models/my_models.js)
   Temporarily locked while under development.
   ========================================================================== */

(function () {
  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.my_models = {
    id: 'my_models',
    lockedMessage: 'Sezione bloccata perché attualmente in sviluppo.',
    render(container, ctx) {
      container.innerHTML = '';
      const wrap = document.createElement('section');
      wrap.className = 'locked-section';

      const card = document.createElement('div');
      card.className = 'locked-card';

      const icon = document.createElement('div');
      icon.className = 'locked-card__icon';
      icon.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>';

      const title = document.createElement('h1');
      title.className = 'locked-card__title';
      title.textContent = 'I miei modelli';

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
