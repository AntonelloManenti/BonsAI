# BonsAI — Regole Operative (`AGENTS.md`)

Queste regole sono vincolanti per ogni sessione futura sul progetto **BonsAI**.

## Regola 0 — Pre-check del prompt
Prima di scrivere o modificare qualsiasi file, valuta il prompt dell'utente:
- Se è **ambiguo** o lascia scoperti casi limite rilevanti (`win32` vs `darwin`, percorsi file, dipendenze, impatti su UI/dati/rimozione sicura), **fermati**, elenca le criticità + al massimo 3 suggerimenti mirati e proponi opzioni numerate + `Other`.
- Se è **chiaro e atomico**, procedi subito senza domande superflue.

## Lettura iniziale obbligatoria
Prima di intervenire sul codice o sulla documentazione, leggi sempre:
1. `docs/ROADMAP.md`
2. `docs/PRODUCT_SPEC.md`
3. `docs/DESIGN.md`
4. `PROJECT_MAP.md`

## Mission & Regole Non Negoziabili di UX/UI
- **Mission & Target:** BonsAI è progettata per **NON addetti ai lavori** con l'obiettivo di diffondere l'uso dell'AI locale. L'interfaccia deve essere **semplicissima, accogliente, intuitiva e a prova di principiante** (zero gergo tecnico esposto in primo piano, zero estetica da terminale o da programmatore).
- **Titolo e Sottotitolo ESATTI (mai modificare o parafrasare):**
  - **Nome app:** `BonsAI`
  - **Sottotitolo:** `Small Models, Local Power: Your AI Manager`
- **Tipografia calda e leggibile (VIA il monospace dalla UI):**
  - Wordmark (`BonsAI`) e monogramma (`BAI`): serif editoriale (*Newsreader* / *Fraunces* / fallback Georgia).
  - Tutta la UI, pulsanti, etichette, card e testi: sans-serif pulito, umano e ad alta leggibilità (*Inter*, *Plus Jakarta Sans*, *DM Sans* o fallback `system-ui, -apple-system, sans-serif`).
  - **Monospace vietato** nell'interfaccia generale; ammesso solo in micro-dettagli secondari/nascosti (es. nome tecnico di un file dentro *"Dettagli tecnici"*).
- **Elementi grafici e icone obbligatori:** usa attivamente e in modo ben visibile i loghi in `assets/brand/` (`bonsai-mark.svg`, `bai-monogram.svg`, `bonsai-seal.svg`) e le icone SVG in `assets/icons/` (forbici, chip/memoria, lucchetto offline, cubo modello, download, cestino) in tutta la UI, soprattutto in header, bottoni principali e card.
- **Linguaggio semplice in home:** nascondi i tecnicismi (`Q4_K_M`, `AVX2`, `tok/s`, porte) dietro stati intuitivi come **"Pronto all'uso"**, **"Acceso / Spento"**, **"Adatto al tuo PC"**, **"Leggero"**; i dettagli tecnici restano solo in un pannello opzionale *"Dettagli tecnici"* o *"Profilo PC"*.

## Separazione architetturale
Mantieni rigorosamente separati:
- **UI e Design System:** `theme/`, `assets/`, shell e viste frontend.
- **Layer hardware e OS (`win32` / `darwin`):** rilevamento CPU, istruzioni, GPU/VRAM, RAM, disco e processi.
- **Adapter runtime:** un connettore isolato per ogni motore (`Ollama`, `LM Studio`, `llama.cpp`, `colibri`).
- **Catalogo e cache locale:** tassonomia open-source, sync leggero e persistenza offline (JSON o SQLite).
- **Logica deterministica di raccomandazione e ordinamento:** matrice trasparente `task × quantizzazione × RAM × motore`.

## Zero hardcoding grafico
- Vietato hardcodare colori hex, famiglie di font, spaziature o stili di bordo nei componenti o negli script UI.
- Usa sempre le variabili CSS definite in `theme/tokens.css`.
- Rispetta l'estetica `BAI Proposal v2` (carta calda, bordi netti `#181918`, zero neon o gradienti startup).

## Cross-platform, leggerezza e sicurezza
- Gestisci sempre i percorsi con `pathlib.Path` (compatibilità `win32` e `darwin`).
- Riduci al minimo il consumo di RAM/CPU dell'app stessa (target critico: 8 GB RAM, sola CPU).
- Ogni operazione di arresto servizio, scarico dalla RAM o disinstallazione deve essere **idempotente**, gestire processi non attivi, file in uso o permessi mancanti con messaggi chiari, e richiedere conferma esplicita con alert a cascata prima di rimuovere modelli o runtime condivisi.
- Ambito esclusivo: modelli e strumenti open-weight / open-source eseguibili in locale (zero API cloud proprietarie a pagamento).

## Workflow Git e aggiornamento documentazione
- Lavora su branch `dev` prima di ogni merge su `main`.
- **Parity multipiattaforma (Windows, macOS, Linux):** ad ogni aggiornamento rilevante mantieni sempre allineati codice, packaging e workflow CI/CD (`.github/workflows/release.yml`) per **tutte e 3 le piattaforme** (`win32`, `darwin`, `linux`).
- Al termine di ogni task completato, aggiorna `docs/ROADMAP.md` (spunte delle fasi e sezione `## Registro stato sessioni`) e `PROJECT_MAP.md` se cambiano file o cartelle.
- **Commit, push, versionamento e rilascio (vincolante):** per qualsiasi richiesta di `"committa"`, `"commit"`, `"rilascia"`, `"aggiorna"`, `"aggiorna github"`, bump versione o allineamento `dev`/`main`, attiva obbligatoriamente la skill **`release-protocol`** ([`.agents/skills/release-protocol/SKILL.md`](.agents/skills/release-protocol/SKILL.md) e [`docs/skills/release_protocol.md`](docs/skills/release_protocol.md)) **prima** di eseguire qualsiasi comando Git. La versione canonica risiede in `version.json`.

## Trigger "Stato progetto / Ripresa"
Se l'utente chiede a che punto siamo, cosa manca o come riprendere, rispondi in **sola lettura** basandoti su `docs/ROADMAP.md`, `PROJECT_MAP.md` e `git status`, senza modificare alcun file.
