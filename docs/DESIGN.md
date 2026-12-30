# BonsAI — Design System (`Option 1: Swiss-Botanical Editorial`)

Single source of truth for centralized design tokens implemented in [`theme/tokens.css`](../theme/tokens.css). Visual references: [`docs/reference/brand-board-v2.jpeg`](reference/brand-board-v2.jpeg) and `docs/reference/design-board-v1.jpg` *(pending attachment)*.

> **Mission & Aesthetic Principle (non-negotiable):** BonsAI is designed for **non-technical users**. The aesthetic is Swiss-botanical editorial, warm, crisp, and tactile — above all **simple, welcoming, and beginner-proof**: warm parchment (`#F4F0E6`), crisp ink (`#181918`), deep moss green (`#142E1F`), terracotta (`#D64033`), aged sage (`#93A689`), and warm ochre (`#D99838`). Zero technical jargon upfront, zero terminal aesthetic, zero neon or startup gradients.
>
> **Exact Title and Subtitle (never modify):** `BonsAI` — `Small Models, Local Power: Your AI Manager`.

---

## 1. Centralized Token Architecture (`theme/tokens.css`)

All visual properties are centralized in [`theme/tokens.css`](../theme/tokens.css). **Zero hardcoded hex colors, fonts, or radii** are allowed outside `theme/tokens.css`.

### Core Brand Palette
| CSS Token | Hex | Primary Role |
| :--- | :--- | :--- |
| `--color-deep-moss` | `#142E1F` | Primary, `BonsAI` wordmark, active headers, accents |
| `--color-terracotta-clay` | `#D64033` | Primary CTA (`Use`), important/destructive actions, `Not suitable` badge |
| `--color-raw-parchment` | `#F4F0E6` | Primary warm-paper background |
| `--color-aged-sage` | `#93A689` | `Recommended` badge, supporting surfaces, active cards |
| `--color-ink-charcoal` | `#181918` | Primary text, crisp editorial hairline borders, icons |
| `--color-warm-ochre` | `#D99838` | `Borderline` badge, warnings, memory metrics |

### Semantic Tokens
| Category | Tokens |
| :--- | :--- |
| **Surfaces & Text** | `--bg-app`, `--bg-surface`, `--bg-surface-muted`, `--bg-surface-hover`, `--text-primary`, `--text-secondary` |
| **Borders & Depth** | `--border-color`, `--border-hairline` (`1px solid var(--border-color)`), `--border-strong`, `--shadow-none`, `--shadow-soft`, `--shadow-offset-sm/md` |
| **Buttons & Badges** | `--btn-primary-bg`, `--btn-primary-hover`, `--btn-secondary-bg`, `--btn-moss-hover`, `--badge-ok-bg`, `--badge-warn-bg`, `--badge-danger-bg` |
| **Typography** | `--font-display` (`Newsreader` / `Fraunces` / `Georgia`), `--font-ui` (`Inter` / system sans), `--font-mono` (hidden *"Technical details"* only), `--text-xs` … `--text-2xl`, `--weight-regular/medium/semibold/bold`, `--leading-tight/normal` |
| **Geometry & Motion** | `--space-1` … `--space-10` (4px base), `--radius-card`, `--radius-button`, `--radius-pill`, `--radius-window`, `--transition-fast`, `--focus-ring` |

### Contrast Verification (WCAG AA)
- **`#181918` on `#F4F0E6`:** ~15.8:1 (AAA).
- **`#F4F0E6` on `#142E1F`:** ~13.4:1 (AAA).
- **`#142E1F` on `#93A689`:** ~5.6:1 (AA).
- **`#181918` on `#D99838`:** ~7.7:1 (AAA). Avoid white text on `#D99838`.
- **`#F4F0E6` on `#D64033`:** ~4.1:1 — use for bold `14px+` CTAs; for small text use `#181918` or `#B83226`.

---

## 2. How to Restyle BonsAI in Seconds

1. **Change palette:** edit the 6 `--color-*` tokens and semantic `--bg-*`/`--text-*`/`--badge-*` values in [`theme/tokens.css`](../theme/tokens.css). `assets/brand/bonsai-site-logo.png` recolors automatically via CSS `mask-image`.
2. **Change typography:** edit `--font-display` and `--font-ui` (and `--text-*` scale) in `theme/tokens.css`.
3. **Change borders, radii, or shadows:** edit `--border-hairline`, `--radius-card`, `--radius-button`, `--radius-pill`, `--radius-window`, and `--shadow-soft` in `theme/tokens.css`.
4. **Swap or recolor icons:** update [`assets/icons/sprite.svg`](../assets/icons/sprite.svg) or [`assets/icons/icons.js`](../assets/icons/icons.js). All 10 line-art SVG icons (`scissors`, `chip-ram`, `cube-model`, `download`, `lock-offline`, `node-graph`, `trash`, `leaf`, `database`, `monitor`) use `stroke="currentColor"` (`fill="none"`) and inherit the active CSS palette automatically.

---

## 3. Brand Asset Protection & Logo Usage Rules (`assets/brand/`)

1. **`bonsai-readme-hero.jpeg`** — Official full-color README hero banner (`Readme_03.jpeg`, featuring the bonsai illustration, intro copy, and key feature highlights). Displayed centered at full width (`width="100%"`) immediately below the badges in `README.md` and `README_ITA.md` with no duplicate text underneath.
2. **`bonsai-site-logo.png`** — Official monochrome circular site/app logo (`SMALL MODELS • LOCAL POWER`) with transparent background. Rendered via CSS `mask-image` in the app header, hero, and Brand Kit Check tile.
3. **`bai-monogram.svg` / `bonsai-mark.svg` / `bonsai-seal.svg`** — Secondary/legacy SVG brand marks.

**Permanent Protection Rule (non-negotiable):**
- The 3 official brand images — **(1)** `assets/brand/bonsai-readme-hero.jpeg`, **(2)** `assets/brand/bonsai-site-logo.png`, and **(3)** `docs/reference/preview-board.png` / existing brand reference board — must **NEVER** be modified, redrawn, overwritten, or regenerated automatically unless explicitly requested by the user.
- **Protected localized README assets (EN/IT):** `assets/brand/bonsai-readme-hero-en.jpeg`, `assets/brand/bonsai-readme-hero-it.jpeg`, `docs/reference/preview-home-en.jpeg`, `docs/reference/preview-my-pc-en.jpeg`, `docs/reference/preview-home-it.jpeg`, and `docs/reference/preview-my-pc-it.jpeg` (alongside legacy `assets/brand/bonsai-readme-hero.jpeg`, `docs/reference/preview-home.jpeg`, and `docs/reference/preview-my-pc.jpeg`) are **protected official assets**: they must **NEVER** be modified, regenerated, or overwritten automatically during future README updates (only replaced manually by the user).

**Automatic Palette Adaptation (`bonsai-site-logo.png` only):**
- Whenever the site/app color palette changes, **`assets/brand/bonsai-site-logo.png`** must keep its **transparent background** and automatically adapt its foreground color to the active theme palette via CSS masking (`mask-image` / `-webkit-mask-image` + `background-color: var(--color-...)`, e.g., `--color-raw-parchment` on dark headers and `--color-deep-moss` on light surfaces) without altering the original PNG file.
- If there is **any doubt** about which color token to use or whether contrast against the background is optimal, **stop and ask the user for explicit confirmation** before applying it.

**Restrictions:**
- Do not distort proportions or rotate the marks.
- Do not apply blurred shadows, neon effects, or gradients to the logos.
- Always maintain a minimum clear space equal to 25% of the mark's width.

---

## 4. Asset Registry & Propagation Map

| Source Asset | Purpose | Linked Targets | Sync Method | Status |
| :--- | :--- | :--- | :--- | :--- |
| `theme/tokens.css` | Global CSS design tokens (colors, fonts, spacing, borders, radii) | `ui/shell.css`, `theme/app.css` | Direct CSS import | Active |
| `assets/brand/bonsai-site-logo.png` | Official monochrome site/app logo (transparent background) | App header, hero, Brand Kit Check tile | CSS `mask-image` recolor | Protected |
| `assets/brand/bonsai-readme-hero.jpeg` | Official README hero banner (plus `-en.jpeg` / `-it.jpeg` localized variants) | `README.md`, `README_ITA.md` | Manual only | Protected |
| `docs/reference/preview-home-{en,it}.jpeg`, `preview-my-pc-{en,it}.jpeg`, `preview-board.png` | Official README Preview Board screenshots | `README.md`, `README_ITA.md` | Manual only | Protected |
| `assets/brand/bonsai-icon-{1024,512}.png`, `bonsai-icon.{ico,icns}` | Stable channel desktop/app/installer icons | `bonsai.spec`, `installer/bonsai.iss`, `packaging/` | Manual / packaging | Active |
| `assets/brand/bonsai-icon-beta-{1024,512}.png`, `bonsai-icon-beta.{ico,icns}` | Beta channel desktop/app/installer icons (Terracotta Clay) | `bonsai.spec`, `installer/bonsai.iss`, `packaging/` | Manual / packaging | Active |
| `assets/icons/sprite.svg`, `assets/icons/icons.js` | 10 `currentColor` line-art UI icons | UI buttons, headers, cards | Direct import | Active |
| `docs/reference/design-board-v1.jpg` | Legacy visual reference cited above | `docs/DESIGN.md` | Pending attachment (`EXC-004`) | Missing |
