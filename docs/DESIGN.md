# BonsAI — Design System (`BAI Proposal v2`)

Source of truth for the centralized design tokens implemented in [`theme/tokens.css`](../theme/tokens.css). Visual reference: [`docs/reference/brand-board-v2.jpeg`](reference/brand-board-v2.jpeg).

> **Mission & Aesthetic Principle (non-negotiable):** BonsAI is designed for **non-technical users**. The aesthetic is editorial, botanical-Swiss, warm, and tactile — above all **simple, welcoming, and beginner-proof**: warm paper (`#F4F0E6`), crisp ink (`#181918`), deep moss green (`#142E1F`), terracotta (`#D64033`), and ochre (`#D99838`) accents. Zero technical jargon upfront, zero terminal/developer aesthetic, zero neon or startup gradients.
>
> **Exact Title and Subtitle (never modify):** `BonsAI` — `Small Models, Local Power: Your AI Manager`.

---

## 1. Color Palette

| CSS Token | Name | Hex | Primary Role |
| :--- | :--- | :--- | :--- |
| `--color-deep-moss` | Deep Moss | `#142E1F` | Primary, brand mark, header, active cards, selected states |
| `--color-terracotta-clay` | Terracotta Clay | `#D64033` | Primary accent, call-to-action, primary buttons, destructive alerts, `Not suitable` badge |
| `--color-raw-parchment` | Raw Parchment | `#F4F0E6` | Primary light background (warm paper effect) |
| `--color-aged-sage` | Aged Sage | `#93A689` | Secondary, supporting surfaces, `Recommended` badge, charts |
| `--color-ink-charcoal` | Ink Charcoal | `#181918` | Primary text, crisp editorial borders, icons |
| `--color-warm-ochre` | Warm Ochre | `#D99838` | Secondary accent, `Borderline` warning, token metrics |

### Contrast Verification Notes (WCAG AA)
- **Primary text (`#181918`) on `Raw Parchment` (`#F4F0E6`):** ~15.8:1 (AAA).
- **`Raw Parchment` (`#F4F0E6`) text on `Deep Moss` (`#142E1F`):** ~13.4:1 (AAA).
- **`Deep Moss` (`#142E1F`) text on `Aged Sage` (`#93A689`):** ~5.6:1 (AA).
- **`Ink Charcoal` (`#181918`) text on `Warm Ochre` (`#D99838`):** ~7.7:1 (AAA). Avoid white text on `#D99838`.
- **`Raw Parchment` (`#F4F0E6`) text on `Terracotta Clay` (`#D64033`):** ~4.1:1 — suitable for large/bold text and `14px+` bold buttons; for small text or high-readability links prefer `#D64033` borders with `#181918` or `#9E2B20` text (derived dark hover/focus variant).

> Note on the reference brand board: the official canonical codes are exclusively those in `docs/PRODUCT_SPEC.md` and this table (`#142E1F`, `#D64033`, `#F4F0E6`, `#93A689`, `#181918`, `#D99838`).

---

## 2. Typography

| CSS Token | Family | Usage |
| :--- | :--- | :--- |
| `--font-serif` | `'Newsreader', 'Fraunces', Georgia, 'Palatino Linotype', serif` | `BonsAI` wordmark, `BAI` monogram, main headings |
| `--font-sans` | `'Inter', 'Plus Jakarta Sans', 'DM Sans', system-ui, -apple-system, 'Segoe UI', sans-serif` | **Entire UI**, buttons, labels, cards, numbers, and body copy (with `tabular-nums`) |
| `--font-mono-hidden` | `ui-monospace, Menlo, monospace` | **Forbidden in general UI**; allowed only inside optional *"Technical details"* panels |

- **Type scale:** `--text-xs` (`0.72rem`), `--text-sm` (`0.8125rem`), `--text-base` (`0.9rem`), `--text-md` (`1rem`), `--text-lg` (`1.25rem`), `--text-xl` (`1.625rem`), `--text-2xl` (`2.25rem`).
- **Line height:** `--leading-tight` (`1.15`) for headings, `--leading-normal` (`1.45`) for UI and descriptions.
- **Tabular numerals:** `font-variant-numeric: tabular-nums` required on RAM, disk, size, and token-speed counters.

---

## 3. Spacing, Borders, and Radii

- **Spacing scale (4px base):** `--space-1` (`4px`), `--space-2` (`8px`), `--space-3` (`12px`), `--space-4` (`16px`), `--space-5` (`20px`), `--space-6` (`24px`), `--space-8` (`32px`), `--space-10` (`40px`).
- **Crisp editorial borders:** `--border-thin: 1px solid var(--color-ink-charcoal)`, `--border-strong: 2px solid var(--color-ink-charcoal)`, `--border-moss: 1px solid var(--color-deep-moss)`.
- **Restrained radii:** `--radius-none: 0px`, `--radius-sm: 2px`, `--radius-md: 4px`, `--radius-pill: 999px` (status chips/compact badges only).
- **Tactile depth (no neon blur):** optional rigid editorial offset shadow `--shadow-offset: 3px 3px 0 var(--color-ink-charcoal)` on active cards or modals only.

---

## 4. Interactive States (Hover / Focus / Active / Disabled)

- **Hover:** subtle surface color shift (`#EAE3D2` / `#E3DAC5` for neutral cards, darker `#B83226` for terracotta CTAs, `#0F2318` for Deep Moss primaries).
- **Focus visible:** crisp high-contrast outline `outline: 2px solid var(--color-terracotta-clay); outline-offset: 2px;` (never remove focus without an accessible alternative).
- **Active:** `1px` downward tactile press translation on hard-bordered buttons.
- **Disabled:** opacity `0.48`, cursor `not-allowed`, no shadow.

---

## 5. Brand Asset Protection & Logo Usage Rules (`assets/brand/`)

1. **`bonsai-readme-hero.png`** — Official full-color hero bonsai illustration (`Bons / SMALL MODELS`, `AI / LOCAL POWER`). Displayed centered immediately below the badges in `README.md` and `README_ITA.md`.
2. **`bonsai-site-logo.png`** — Official monochrome circular site/app logo (`SMALL MODELS • LOCAL POWER`) with transparent background. Used in the app header, hero, and Brand Kit Check tile.
3. **`bai-monogram.svg`** — Pure serif `BAI` typographic monogram in `Deep Moss` (`#142E1F`). Use when a clean mark without twigs or botanical ornaments is needed.
4. **`bonsai-mark.svg`** — Compact bonsai silhouette with veined foliage on a square geometric pot in `#142E1F`. Secondary decorative mark.
5. **`bonsai-seal.svg`** — Legacy circular seal `BAI • LOCAL AI • SMALL MODELS`. Kept for reference.

**Permanent Protection Rule (non-negotiable):**
- The 3 official brand images — **(1)** `assets/brand/bonsai-readme-hero.png`, **(2)** `assets/brand/bonsai-site-logo.png`, and **(3)** `docs/reference/preview-board.png` / existing brand reference board — must **NEVER** be modified, redrawn, overwritten, or replaced unless explicitly requested by the user.

**Automatic Palette Adaptation (`bonsai-site-logo.png` only):**
- Whenever the site/app color palette changes, **`assets/brand/bonsai-site-logo.png`** must keep its **transparent background** and automatically adapt its foreground color to the active theme palette via CSS masking (`mask-image` / `-webkit-mask-image` + `background-color: var(--color-...)`, e.g., `--color-raw-parchment` on dark headers and `--color-deep-moss` on light surfaces) without altering the original PNG file.
- If there is **any doubt** about which color token to use or whether contrast against the background is optimal, **stop and ask the user for explicit confirmation** before applying it.

**Restrictions:**
- Do not distort proportions or rotate the marks.
- Do not apply blurred shadows, neon effects, or gradients to the logos.
- Do not add botanical elements to the pure `BAI` typographic monogram.
- Always maintain a minimum clear space equal to 25% of the mark's width.
