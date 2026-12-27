/**
 * BonsAI — Centralized Icon Registry (Swiss-Botanical Editorial)
 * Single lookup point so every section ("My PC", "My Models", "Catalog")
 * can swap or restyle icons from one file. All symbols use currentColor.
 */
(function (global) {
  "use strict";

  const SPRITE_PATH = "assets/icons/sprite.svg";

  const ICON_PATHS = {
    scissors: "assets/icons/scissors.svg",
    "chip-ram": "assets/icons/chip-ram.svg",
    "cube-model": "assets/icons/cube-model.svg",
    download: "assets/icons/download.svg",
    "lock-offline": "assets/icons/lock-offline.svg",
    "node-graph": "assets/icons/node-graph.svg",
    trash: "assets/icons/trash.svg",
    leaf: "assets/icons/leaf.svg",
    database: "assets/icons/database.svg",
    monitor: "assets/icons/monitor.svg",
    settings: "assets/icons/settings.svg",
  };

  function iconMarkup(name, className) {
    const safeName = ICON_PATHS[name] ? name : "cube-model";
    const cls = className ? `icon ${className}` : "icon";
    return `<svg class="${cls}" aria-hidden="true"><use href="${SPRITE_PATH}#icon-${safeName}"></use></svg>`;
  }

  global.BonsAIIcons = {
    spritePath: SPRITE_PATH,
    paths: ICON_PATHS,
    markup: iconMarkup,
  };
})(window);
