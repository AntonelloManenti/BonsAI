# BonsAI — Design System (`BAI Proposal v2`)

Fonte di verità per i design token centralizzati implementati in [`theme/tokens.css`](../theme/tokens.css). Riferimento visivo: [`docs/reference/brand-board-v2.jpeg`](reference/brand-board-v2.jpeg).

> **Mission & Principio estetico (non negoziabile):** BonsAI è progettata per **NON addetti ai lavori**. L'estetica è editoriale, botanico-svizzera, calda e tattile, ma soprattutto **semplicissima, accogliente e a prova di principiante**: carta calda (`#F4F0E6`), inchiostro netto (`#181918`), verde muschio profondo (`#142E1F`), accenti terracotta (`#D64033`) e ocra (`#D99838`). Zero gergo tecnico in primo piano, zero estetica da terminale/programmatore, zero neon o gradienti startup.
>
> **Titolo e Sottotitolo ESATTI (non modificare mai):** `BonsAI` — `Small Models, Local Power: Your AI Manager`.

---

## 1. Palette Colori

| Token CSS | Nome | Hex | Ruolo principale |
| :--- | :--- | :--- | :--- |
| `--color-deep-moss` | Deep Moss | `#142E1F` | Primario, brand mark, header, card attive, stati selezionati |
| `--color-terracotta-clay` | Terracotta Clay | `#D64033` | Accento primario, call-to-action, bottoni primari, alert distruttivi, badge `Non adatto` |
| `--color-raw-parchment` | Raw Parchment | `#F4F0E6` | Sfondo principale chiaro (effetto carta calda) |
| `--color-aged-sage` | Aged Sage | `#93A689` | Secondario, superfici di supporto, badge `Consigliato`, grafici |
| `--color-ink-charcoal` | Ink Charcoal | `#181918` | Testo principale, bordi netti editoriali, icone |
| `--color-warm-ochre` | Warm Ochre | `#D99838` | Accento secondario, warning `Al limite`, metriche token |

### Note di verifica contrasto (WCAG AA)
- **Testo principale (`#181918`) su `Raw Parchment` (`#F4F0E6`):** ~15.8:1 (AAA).
- **Testo `Raw Parchment` (`#F4F0E6`) su `Deep Moss` (`#142E1F`):** ~13.4:1 (AAA).
- **Testo `Deep Moss` (`#142E1F`) su `Aged Sage` (`#93A689`):** ~5.6:1 (AA).
- **Testo `Ink Charcoal` (`#181918`) su `Warm Ochre` (`#D99838`):** ~7.7:1 (AAA). Evitare testo bianco su `#D99838`.
- **Testo `Raw Parchment` (`#F4F0E6`) su `Terracotta Clay` (`#D64033`):** ~4.1:1 — adatto a testi grandi/bold e pulsanti `14px+` bold; per testi piccoli o link ad alta leggibilità preferire bordi `#D64033` con testo `#181918` o `#9E2B20` (variante scura derivata per hover/focus).

> Nota sul brand board di riferimento: i codici canonici ufficiali sono esclusivamente quelli in `docs/PRODUCT_SPEC.md` e in questa tabella (`#142E1F`, `#D64033`, `#F4F0E6`, `#93A689`, `#181918`, `#D99838`).

---

## 2. Tipografia

| Token CSS | Famiglia | Utilizzo |
| :--- | :--- | :--- |
| `--font-serif` | `'Newsreader', 'Fraunces', Georgia, 'Palatino Linotype', serif` | Wordmark `BonsAI`, monogramma `BAI`, titoli principali |
| `--font-sans` | `'Inter', 'Plus Jakarta Sans', 'DM Sans', system-ui, -apple-system, 'Segoe UI', sans-serif` | **Tutta la UI**, pulsanti, etichette, card, numeri e testi (con `tabular-nums`) |
| `--font-mono-hidden` | `ui-monospace, Menlo, monospace` | **Vietato nella UI generale**; ammesso solo dentro pannelli opzionali *"Dettagli tecnici"* |

- **Scala tipografica:** `--text-xs` (`0.72rem`), `--text-sm` (`0.8125rem`), `--text-base` (`0.9rem`), `--text-md` (`1rem`), `--text-lg` (`1.25rem`), `--text-xl` (`1.625rem`), `--text-2xl` (`2.25rem`).
- **Interlinea:** `--leading-tight` (`1.15`) per titoli, `--leading-normal` (`1.45`) per UI e descrizioni.
- **Numeri tabulari:** `font-variant-numeric: tabular-nums` obbligatorio su contatori RAM, disco, dimensioni e velocità token.

---

## 3. Spaziature, Bordi e Raggi

- **Scala spaziatura (base 4px):** `--space-1` (`4px`), `--space-2` (`8px`), `--space-3` (`12px`), `--space-4` (`16px`), `--space-5` (`20px`), `--space-6` (`24px`), `--space-8` (`32px`), `--space-10` (`40px`).
- **Bordi editoriali netti:** `--border-thin: 1px solid var(--color-ink-charcoal)`, `--border-strong: 2px solid var(--color-ink-charcoal)`, `--border-moss: 1px solid var(--color-deep-moss)`.
- **Raggi contenuti:** `--radius-none: 0px`, `--radius-sm: 2px`, `--radius-md: 4px`, `--radius-pill: 999px` (solo per chip di stato/badge compatti).
- **Profondità tattile (senza blur neon):** ombra rigida editoriale opzionale `--shadow-offset: 3px 3px 0 var(--color-ink-charcoal)` solo su card attive o modali.

---

## 4. Stati Interattivi (Hover / Focus / Active / Disabled)

- **Hover:** leggero shift cromatico di superficie (`#EAE3D2` / `#E3DAC5` per card neutre, variante più scura `#B83226` per CTA terracotta, `#0F2318` per primari Deep Moss).
- **Focus visible:** contorno netto ad alto contrasto `outline: 2px solid var(--color-terracotta-clay); outline-offset: 2px;` (mai rimuovere il focus senza alternativa accessibile).
- **Active:** traslazione tattile `1px` verso il basso su pulsanti con bordo rigido.
- **Disabled:** opacità `0.48`, cursore `not-allowed`, nessuna ombra.

---

## 5. Regole d'Uso dei Loghi (`assets/brand/`)

1. **`bai-monogram.svg`** — Monogramma tipografico serif puro `BAI` in `Deep Moss` (`#142E1F`). Da usare quando serve un marchio pulito, privo di rametti o ornamenti botanici.
2. **`bonsai-mark.svg`** — Silhouette compatta del bonsai con chiome nervate su vaso geometrico squadrato in `#142E1F`. Da usare per header, barra laterale, favicon e icona app.
3. **`bonsai-seal.svg`** — Sigillo circolare `BAI • LOCAL AI • SMALL MODELS` attorno al bonsai centrale. Da usare per splash screen, documentazione, schermata "Profilo PC" o brand footer.

**Divieti:**
- Non deformare le proporzioni né ruotare i marchi.
- Non applicare ombre sfocate, neon o gradienti ai loghi.
- Non aggiungere elementi botanici al monogramma tipografico `BAI`.
- Mantenere sempre un'area di rispetto minima pari al 25% della larghezza del marchio.
