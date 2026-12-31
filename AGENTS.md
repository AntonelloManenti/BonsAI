# BonsAI — Regole Operative (`AGENTS.md`)

> **VINCOLO `always_on` PRIORITARIO — [`docs/CONSISTENCY_GUARD.md`](docs/CONSISTENCY_GUARD.md):**
> Prima di modifiche architetturali, multi-file, ambigue o che toccano regole (e prima di comandi mutanti non banali), **applica obbligatoriamente** la verifica critica a due livelli definita in [`docs/CONSISTENCY_GUARD.md`](docs/CONSISTENCY_GUARD.md) (conformità alle regole, coerenza tra file, rischi/difficoltà nascoste e scetticismo su eccezioni vs cambio regola). Per fix banali e localizzati su un singolo file si applica il **fast path** ristretto definito nella sezione `0` di `docs/CONSISTENCY_GUARD.md`.

Queste regole sono vincolanti per ogni sessione futura sul progetto **BonsAI**.

## Regola 0 — Pre-check di coerenza (`docs/CONSISTENCY_GUARD.md`)
Prima di intervenire sul codice o sulla documentazione, segui sempre [`docs/CONSISTENCY_GUARD.md`](docs/CONSISTENCY_GUARD.md):
- Per richieste non coperte dal **fast path** (`§0`), esegui il cross-check mirato a 2 livelli (Livello 1: `docs/PROJECT_SNAPSHOT.md`, `version.json`, `PROJECT_MAP.md`, `docs/EXCEPTIONS.md`, branch/stato Git; Livello 2: solo i file toccati dal prompt).
- Se rilevi **anche una sola** incoerenza, violazione di regola, criticità o difficoltà non considerata, **fermati** e rispondi col formato strutturato `STOP — Criticità / incoerenze rilevate` + opzioni (`1. Procedi comunque come richiesto`, `2. Applica la soluzione proposta`, `3. Rivedo il prompt`, `4. Altro`).
- Se il prompt è pulito, chiaro e privo di criticità, dichiara sinteticamente **`OK — Nessuna criticità o violazione rilevata, procedo.`** ed esegui direttamente.

## Notifica obbligatoria cambio regole ed eccezioni
Ogni volta che modifichi un file di governance (`AGENTS.md`, `docs/CONSISTENCY_GUARD.md`, `docs/EXCEPTIONS.md`, `docs/DESIGN.md`, `docs/PRODUCT_SPEC.md`, `docs/skills/release_protocol.md`, `.agents/skills/git-release-workflow/SKILL.md`), annuncialo esplicitamente in **cima** alla risposta:
- **`[RULE UPDATED]`** `<percorso file>` — sintesi di una riga della regola generale modificata.
- **`[EXCEPTION RECORDED]`** `<ID in docs/EXCEPTIONS.md>` — ambito, regola derogata e conferma che non dovrà mai essere annullata automaticamente.
  - Aggiungi anche il **NotebookLM Reminder (`EXCEPTIONS`)** con il percorso locale cliccabile definito nella sezione *Workflow Git e aggiornamento documentazione*.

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
- **Elementi grafici e icone obbligatori:** usa attivamente e in modo ben visibile i loghi in `assets/brand/` (`bonsai-site-logo.png` in header/hero app, `bonsai-readme-hero.jpeg` nei README, monogramma/marchi dove appropriato) e le icone SVG in `assets/icons/` (forbici, chip/memoria, lucchetto offline, cubo modello, download, cestino) in tutta la UI, soprattutto in header, bottoni principali e card.
- **Protezione permanente delle 3 immagini ufficiali di brand (vincolante):** le 3 immagini ufficiali — **(1)** `assets/brand/bonsai-readme-hero.jpeg` (hero banner `Readme_03.jpeg`), **(2)** `assets/brand/bonsai-site-logo.png` (`Logo Grafico su sito.png`) e **(3)** `docs/reference/preview-board.png` / immagine di riferimento del brand già presente nel progetto — **NON devono MAI essere modificate, ridisegnate, sovrascritte o rigenerate in automatico**, salvo richiesta esplicita dell'utente.
- **Asset protetti dei README localizzati EN/IT (vincolante):** le 6 immagini ufficiali — `assets/brand/bonsai-readme-hero-en.jpeg`, `assets/brand/bonsai-readme-hero-it.jpeg`, `docs/reference/preview-home-en.jpeg`, `docs/reference/preview-my-pc-en.jpeg`, `docs/reference/preview-home-it.jpeg`, `docs/reference/preview-my-pc-it.jpeg` (oltre ai precedenti `assets/brand/bonsai-readme-hero.jpeg`, `docs/reference/preview-home.jpeg` e `docs/reference/preview-my-pc.jpeg`) — sono **asset ufficiali protetti**: non devono **MAI** essere modificate, rigenerate o sovrascritte in automatico durante futuri aggiornamenti dei README (le sostituisce solo l'utente manualmente).
- **Adattamento cromatico automatico del solo logo del sito (`bonsai-site-logo.png`):** ogni volta che viene cambiata la palette colori del sito/tema, **solo `assets/brand/bonsai-site-logo.png`** deve mantenere lo **sfondo trasparente** e adattare automaticamente il colore del tratto/riempimento alla palette attiva tramite maschera CSS (`mask-image` / `-webkit-mask-image` + `background-color: var(--color-...)`, oppure variante monocromatica con canale alpha pulito coerente col token primario). **Se esiste qualsiasi dubbio** sul colore della nuova palette da usare o sul contrasto rispetto allo sfondo, **fermati e chiedi conferma esplicita all'utente** prima di applicarlo.
- **Linguaggio semplice in home:** nascondi i tecnicismi (`Q4_K_M`, `AVX2`, `tok/s`, porte) dietro stati intuitivi come **"Pronto all'uso"**, **"Acceso / Spento"**, **"Adatto al tuo PC"**, **"Leggero"**; i dettagli tecnici restano solo in un pannello opzionale *"Dettagli tecnici"* o *"Profilo PC"*.

## Lingua del codice, README, documentazione interna e Installer/App (i18n — vincolante)
- **Solo lingua inglese:** codice, commenti, docstring, nomi tecnici, log, commit, tag, changelog, **`README.md`** e **tutta la documentazione tecnica e interna del repository** (`docs/PRODUCT_SPEC.md`, `docs/DESIGN.md`, `docs/ROADMAP.md`, `PROJECT_MAP.md`, `CHANGELOG.md`, ecc.) devono essere esclusivamente in **inglese**.
- **Uniche eccezioni in italiano:** **`README_ITA.md`** (traduzione fedele e sempre sincronizzata di `README.md`, con link switch inverso `[🇬🇧 English](README.md) | 🇮🇹 Italiano` e sezione **`## Preview Board / Anteprima App`** che mostra `docs/reference/preview-board.png`) e le **risposte in chat** quando l'utente scrive in italiano.
- **`README.md` (default GitHub):** sempre e solo in **inglese** (con link switch in cima `🇬🇧 English | [🇮🇹 Italiano](README_ITA.md)` e sezione **`## Preview Board`** che mostra `docs/reference/preview-board.png`).
- Titolo `BonsAI` e sottotitolo `Small Models, Local Power: Your AI Manager` restano invariati in entrambi i README.
- **Installer/Setup multilingua:** disponibile in **inglese** (`en`, default/fallback) e in tutte le **11 lingue** supportate dall'app (`en`, `it`, `es`, `fr`, `de`, `pt`, `ar`, `zh`, `ja`, `ko`, `hi`).
- **Collegamento Setup → App:** al primo avvio l'app legge la lingua scelta nel setup da `settings.json` (fallback `"en"`); l'utente può comunque cambiarla in qualsiasi momento dalla UI senza reinstallare.

## Separazione architetturale
Mantieni rigorosamente separati:
- **UI e Design System:** `theme/`, `assets/`, shell e viste frontend.
- **Layer hardware e OS (`win32` / `darwin`):** rilevamento CPU, istruzioni, GPU/VRAM, RAM, disco e processi.
- **Adapter runtime:** un connettore isolato per ogni motore (`Ollama`, `LM Studio`, `llama.cpp`, `colibri`).
- **Catalogo e cache locale:** tassonomia open-source, sync leggero e persistenza offline (JSON o SQLite).
- **Logica deterministica di raccomandazione e ordinamento:** matrice trasparente `task × quantizzazione × RAM × motore`.
- **Router Specialist-First auto-estensibile (vincolante):** ogni nuovo caso d'uso / card attività aggiunto alla `Home` (`ui/sections/home/home.js`) **deve** essere registrato in `USE_CASE_REGISTRY` (`bonsai/detection/specialty_router.py`) con il relativo `preferred_specialty` (e opzionale `secondary_specialty` / `needs_local_context`), così il router si aggiorna automaticamente rispettando isolamenti di dominio (`coder`, `ocr`, `asr`, `pii`, `vision`) e RAM libera reale.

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
- **Separazione Stabile vs Beta (vincolante):** in `.github/workflows/release.yml`, ogni tag `-beta` deve essere pubblicato con `prerelease: true` e `make_latest: false` (mai badge `Latest`); i tag stabili `vX.Y.Z` su `main` usano `prerelease: false` e `make_latest: true`. Nei due README (`README.md` e `README_ITA.md`), la sezione Download mantiene sempre due blocchi distinti: **Ultima Versione Stabile (`Latest`)** e **Ultima Versione Beta (`Pre-release`)**.
- **Installer Windows `.exe` e Auto-Updater obbligatori ad ogni rilascio (vincolante):**
  - Ogni rilascio stabile o beta su GitHub Actions deve **sempre** compilare via Inno Setup e allegare come asset principale l'installer singolo **`BonsAI-Setup.exe`** (`installer/bonsai.iss`), non limitandosi mai al solo `.zip`.
- **Composizione canonica dei README (vincolante — unica regola per `README.md` e `README_ITA.md`):**
  - Due file sempre sincronizzati: **`README.md`** (solo inglese, switch `🇬🇧 English | [🇮🇹 Italiano](README_ITA.md)`) e **`README_ITA.md`** (traduzione fedele in italiano, switch `[🇬🇧 English](README.md) | 🇮🇹 Italiano`).
  - **Struttura fissa a 7 sezioni (stesso ordine, nessuna sezione extra):** (1) Titolo `BonsAI` + sottotitolo `Small Models, Local Power: Your AI Manager` + switch lingua; (2) Badge (versione da `version.json`, stato, piattaforme) + `assets/brand/bonsai-readme-hero.jpeg` centrato (`width="100%"`, protetto, comprensivo dell'introduzione grafica — nessun testo descrittivo duplicato sotto); (3) *Integrata nel banner hero* (**vietato** citare `Mestolo` o `Mestolo 2011`); (4) `Preview Board`: le due immagini (`preview-home` e `preview-my-pc`, protette) devono essere **sempre disposte verticalmente una sotto l'altra** (`width="100%"` in due paragrafi `<p align="center">` separati), **mai affiancate** (`width="49%"` vietato); (5) `Downloads` diviso in due sotto-blocchi: **Stable Release (`Latest` — `vX.Y.Z`)** con **zero testo descrittivo** sotto l'intestazione (subito la tabella dei download con link diretti `/releases/latest/download/...` per Windows `BonsAI-Setup.exe` + nota `.zip`, macOS `BonsAI-macos.dmg`, Linux `BonsAI-linux-x64.tar.gz`) e **Beta Release (`Pre-release` — `vX.Y.Z-beta.N`)** con il **testo fisso e immutabile** (senza `(make_latest: false)` né `Terracotta Clay`; `make_latest: false` resta obbligatorio solo in `.github/workflows/release.yml`): in `README.md` `Can be installed side-by-side with the Stable version — separate data directory and AppId, distinct icon, visible BETA badge in the header, and a Settings panel configured for the beta update channel.`, e in `README_ITA.md` la traduzione fedele `Può essere installata insieme alla versione Stabile — cartella dati e AppId separati, icona dedicata, badge BETA visibile nell'header e pannello Impostazioni configurato per il canale beta.`, seguita subito dalla tabella dei download Beta; (6) `Documentation` (solo link rapidi a `docs/PRODUCT_SPEC.md`, `docs/DESIGN.md`, `docs/ROADMAP.md`, `CHANGELOG.md`, `PROJECT_MAP.md`); (7) `Current Status` (sintesi da `docs/ROADMAP.md`, inclusi aggiornamenti automatici e uso affiancato Stabile/Beta).
  - **Sezioni vietate nei README:** `Goal`, `Interface Architecture`, `Supported Languages`, `Design System — BAI Proposal v2`, tabella colori Hex.
  - **Aggiornamento obbligatorio e automatico dei README ad ogni rilascio (Stabile o Beta — vincolante):**
    - Ogni volta che viene creato o bumpato un tag **Stabile** (`vX.Y.Z`) o **Beta** (`vX.Y.Z-beta.N`), **prima** del commit/push devono essere aggiornati automaticamente sia `README.md` sia `README_ITA.md` (verificandone l'allineamento su entrambi i branch `dev` e `main` quando opportuno).
    - La sezione **Downloads** deve avere **sempre due tabelle simmetriche**, una per **Stable Release (`Latest`)** e una per **Beta Release (`Pre-release`)**, mostrando in chiaro il **numero esatto dell'ultima versione pubblicata** di ciascun canale (letto da `version.json` / dai tag remoti reali su GitHub, zero numeri vecchi o hardcodati a mano).
    - Mantieni invariate le altre sezioni fisse dei README e **NON modificare mai** le immagini ufficiali protette (`assets/brand/bonsai-readme-hero.jpeg`, `assets/brand/bonsai-readme-hero-{en,it}.jpeg`, `assets/brand/bonsai-site-logo.png`, `docs/reference/preview-board.png`, `docs/reference/preview-home-{en,it}.jpeg`, `docs/reference/preview-my-pc-{en,it}.jpeg`).
  - L'installer resta multilingua (Inglese + lingue dell'app supportate da Inno Setup) e salva la lingua scelta in `settings.json` per il primo avvio.
  - Il modulo `bonsai/updater.py` deve rimanere parte integrante dell'app, leggere sempre versione e canale da `version.json` (zero versioni hardcodate), controllare automaticamente **sia all'avvio sia ogni 4 ore** mentre l'app è aperta, e mantenere il pulsante manuale **"Controlla aggiornamenti"**, il disclaimer nuova versione, la barra di avanzamento e i pulsanti **`Aggiorna ora` / `Ricordamelo dopo` / `Salta questa versione`**.
- Al termine di ogni task completato, aggiorna `docs/ROADMAP.md` (spunte delle fasi e sezione `## Registro stato sessioni`) e `PROJECT_MAP.md` se cambiano file o cartelle.
- **Snapshot unificato pre-commit obbligatorio (`docs/PROJECT_SNAPSHOT.md`):** alla fine di ogni modifica significativa (aggiornando sezione **8. Ultimi Prompt / Istruzioni Operative** e stato `[Solo locale / Non committata]`) e **prima di ogni `git commit`** (locale, Beta o Stabile), esegui `.venv\Scripts\python.exe scripts/generate_snapshot.py` (`.venv/bin/python` su macOS/Linux) e includi sempre `docs/PROJECT_SNAPSHOT.md` nello stesso commit (`git add docs/PROJECT_SNAPSHOT.md`).
- **Promemoria obbligatorio NotebookLM:** **ogni volta** che rigeneri/aggiorni `docs/PROJECT_SNAPSHOT.md` (dopo una modifica significativa non committata o durante un `git commit` locale, beta o stabile) **oppure** aggiungi/aggiorni un'eccezione in `docs/EXCEPTIONS.md`, aggiungi una singola riga finale ben visibile per file aggiornato (evitando duplicati nello stesso turno), includendo sempre il percorso locale cliccabile (`file:///...`):
  - **NotebookLM Reminder (`PROJECT_SNAPSHOT`):** `docs/PROJECT_SNAPSHOT.md è stato aggiornato — ricordati di sostituirlo manualmente nel NotebookLM del progetto.` (`file:///<abs-path>/docs/PROJECT_SNAPSHOT.md`)
  - **NotebookLM Reminder (`EXCEPTIONS`):** `docs/EXCEPTIONS.md è stato aggiornato — ricordati di sostituirlo manualmente nel NotebookLM del progetto.` (`file:///<abs-path>/docs/EXCEPTIONS.md`)
- **Commit, push, versionamento e rilascio (vincolante):** per qualsiasi operazione Git, commit, push, beta pre-release, rilascio stabile, hotfix o allineamento `dev`/`main`, attiva e segui esclusivamente la skill **`git-release-workflow`** ([`.agents/skills/git-release-workflow/SKILL.md`](.agents/skills/git-release-workflow/SKILL.md)) come unica fonte di verità. Per i controlli qualità specifici di BonsAI prima di un rilascio (test, `version.json`, `BonsAI-Setup.exe`, `updater.py`, docs), consulta [`docs/skills/release_protocol.md`](docs/skills/release_protocol.md).

## Efficienza e risparmio token
- **Lettura mirata:** leggi solo file e sezioni strettamente necessari partendo da `PROJECT_MAP.md` (≤ 120 righe).
- **Modifiche chirurgiche:** usa patch/diff mirati evitando di riscrivere file interi se bastano poche righe.
- **Output sintetico:** riporta solo il riepilogo essenziale (file modificati, cosa è cambiato, eventuali errori), senza stampare interi file o log verbosi se non richiesti.

### Regola operativa: Test rapidi, isolati e dentro `.venv`
- **Ambiente corretto obbligatorio:** esegui i test Python **sempre** dentro il virtual environment del progetto (`.venv\Scripts\python.exe` su Windows, `.venv/bin/python` su macOS/Linux), mai col Python globale di sistema.
- **Test mirati ed esecuzione sincrona:** lancia solo i file di test pertinenti al modulo modificato (evitando suite globali inutili) e preferisci esecuzione sincrona con output immediato invece di task in background.
- **Unit test puri e istantanei (< 1s):** gli unit test **non devono mai** fare chiamate HTTP/rete reali (es. Ollama/LM Studio/GitHub), scansioni reali del disco, interrogazioni PowerShell/OS lente o scrivere su DB SQLite di produzione. Mocka sempre I/O, rete, hardware (`psutil`/report) e usa SQLite in memoria (`:memory:`) o directory temporanee isolate (`tempfile`).
- **Separazione integrazione:** eventuali verifiche reali sul PC (rete/motori/disco) vanno eseguite solo come test di integrazione separati o su esplicita richiesta dell'utente.

## Trigger "Stato progetto / Ripresa"
Se l'utente chiede a che punto siamo, cosa manca o come riprendere, rispondi in **sola lettura** basandoti su `docs/PROJECT_SNAPSHOT.md`, `docs/ROADMAP.md`, `PROJECT_MAP.md`, `version.json` e `git status`, senza modificare alcun file. Riporta fase corrente, stato branch/commit, problemi aperti e prossimi step.
