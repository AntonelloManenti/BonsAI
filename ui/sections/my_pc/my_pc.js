/* ==========================================================================
   BonsAI — My PC Section Module (ui/sections/my_pc/my_pc.js)
   Temporarily locked while under development.
   ========================================================================== */

(function () {
  function renderLockedNotice(container, titleText, messageText, iconSvg, onBackHome) {
    container.innerHTML = '';
    const wrap = document.createElement('section');
    wrap.className = 'locked-section';

    const card = document.createElement('div');
    card.className = 'locked-card';

    const icon = document.createElement('div');
    icon.className = 'locked-card__icon';
    icon.innerHTML = iconSvg;

    const title = document.createElement('h1');
    title.className = 'locked-card__title';
    title.textContent = titleText;

    const msg = document.createElement('p');
    msg.className = 'locked-card__message';
    msg.textContent = messageText;

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'activity-card__cta locked-card__btn';
    btn.textContent = 'Torna alla Home';
    btn.addEventListener('click', () => {
      if (typeof onBackHome === 'function') onBackHome();
    });

    card.appendChild(icon);
    card.appendChild(title);
    card.appendChild(msg);
    card.appendChild(btn);
    wrap.appendChild(card);
    container.appendChild(wrap);
  }

  window.BonsAISections = window.BonsAISections || {};
  window.BonsAISections.my_pc = {
    id: 'my_pc',
    lockedMessage: 'Sezione bloccata perché attualmente in sviluppo.',
    render(container, ctx) {
      const iconSvg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="12" rx="2"/><line x1="2" y1="20" x2="22" y2="20"/></svg>';
      renderLockedNotice(
        container,
        'Il mio PC',
        'Sezione bloccata perché attualmente in sviluppo.',
        iconSvg,
        ctx && ctx.navigate ? () => ctx.navigate('home') : null
      );
    },
  };
})();
