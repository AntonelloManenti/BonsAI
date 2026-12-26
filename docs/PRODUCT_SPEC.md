# BonsAI — Specifiche di Prodotto e Architettura (Documento di Riferimento RAG)

**Nome applicazione:** BonsAI
**Sottotitolo:** *Small Models, Local Power: Your AI Manager*
**Origine del progetto:** Scorporo ed evoluzione specialistica della componente di gestione AI locale nata in *Mestolo 2011*.
**Ambito esclusivo:** Modelli e strumenti **open-weight / open-source** eseguibili **in locale** (nessuna dipendenza da API cloud proprietarie a pagamento).
**Target hardware di riferimento (caso d'uso critico):** PC Windows (`win32`) e macOS (`darwin`) anche con risorse limitate (es. 8 GB RAM DDR4, sola CPU, nessuna GPU dedicata), privilegiando motori leggeri, quantizzati e a basso consumo.
**Filosofia progettuale:** Deterministica prima che "AI", zero fronzoli, controllo totale sulle risorse locali, compatibilità cross-platform (`win32` / `darwin`).
**Mission & Target (vincolo non negoziabile):** BonsAI è progettata per **NON addetti ai lavori** con l'obiettivo di diffondere l'uso dell'AI locale. L'interfaccia deve essere **semplicissima, accogliente, intuitiva e a prova di principiante** (zero estetica da terminale, zero gergo tecnico esposto in primo piano, font sans-serif leggibile per tutta la UI, monospace vietato nella vista generale, loghi e icone ben visibili).
**Titolo e Sottotitolo esatti:** `BonsAI` — `Small Models, Local Power: Your AI Manager` (mai modificare o parafrasare).
**Lingua del codice, doppio README e i18n (vincolo non negoziabile):** codice, commenti, docstring, nomi di simboli, log tecnici e commit sono esclusivamente in **inglese**. Il progetto mantiene due README sincronizzati con switch reciproco in cima: **`README.md`** (sempre in **inglese**, con sezione **Preview Board** -> `docs/reference/preview-board.png`) e **`README_ITA.md`** (traduzione fedele in **italiano**, con sezione **Preview Board / Anteprima App** -> `docs/reference/preview-board.png`). L'installer/setup e l'app supportano l'inglese (default/fallback `"en"`) e tutte le lingue dell'app; la lingua selezionata nel setup viene salvata in `settings.json` e adottata al primo avvio, restando sempre modificabile dall'utente in app.

---

## 1. Obiettivo del Prodotto

**BonsAI** è un gestore desktop/web locale dedicato esclusivamente all'ecosistema AI open-source eseguibile in locale (modelli LLM e SLM, runtime/motori di inferenza, harness e framework agentici, modelli specializzati).

Il suo scopo è permettere all'utente di:
1. avere **sempre sotto controllo RAM, modelli in memoria e stato dei servizi** (es. Ollama, LM Studio, `llama.cpp`, `colibri`);
2. gestire e **usare i modelli già installati** da un unico posto, con disinstallazione sicura e raccomandazioni guidate per obiettivo;
3. **esplorare un catalogo globale sempre aggiornato** di tutti i modelli e gli strumenti open-source esistenti, sapere subito se girano sul proprio PC e installarli direttamente da lì.

---

## 2. Architettura Semplificata (Barra di Stato + 2 Sezioni)

Per evitare ridondanze tra diagnostica, catalogo, gestione e utilizzo, l'interfaccia è organizzata in **una barra di stato fissa** più **due sole sezioni principali**.

### Componente Fisso — Barra di Stato Persistente (sempre visibile in alto)
Un cruscotto compatto presente in ogni schermata dell'app:
* **Monitoraggio RAM e Disco:** consumo RAM attuale / totale (es. `5.2 / 8.0 GB`) e spazio disco libero.
* **Modelli caricati in RAM:** elenco rapido dei modelli effettivamente in memoria in quel momento, con pulsante diretto **Scarica dalla RAM** accanto a ciascuno.
* **Stato Servizi / Runtime:** indicatore visivo (attivo/spento) per **Ollama**, **LM Studio**, **`llama.cpp`**, **`colibri`** con toggle rapido **Avvia / Ferma**.
* **Profilo PC (al clic):** apre il riepilogo diagnostico completo dell'hardware rilevato (CPU, architettura, core/thread, istruzioni AVX2/NEON, GPU/VRAM o *sola CPU*).

### Sezione 1 — `I miei modelli` (unisce Gestione + Usa)
Raccoglie in un unico posto tutto ciò che è **già installato sul PC**, eliminando duplicazioni e passaggi inutili:
* **Elenco modelli installati:**
  * informazioni essenziali per ciascun modello: nome, motore di appartenenza, peso su disco, quantizzazione e stato (*Attivo in RAM* / *Fermo*).
* **Azioni dirette su ogni modello:**
  * **Usa:** apre una scheda/interfaccia dedicata adattata a quel modello e al suo runtime (indicando chiaramente se richiede un servizio attivo come Ollama — con avvio in un clic se spento — oppure se gira in autonomia senza Ollama).
  * **Ferma / Scarica dalla RAM:** libera immediatamente memoria senza chiudere l'app.
  * **Disinstalla (sicura con alert a cascata):** prima di rimuovere un modello o un runtime, verifica dipendenze o utilizzi noti e mostra un avviso esplicito sui possibili effetti collaterali su altre app o workflow locali (es. *"La rimozione di Ollama impedirà l'avvio di tutti i modelli collegati"*), richiedendo conferma esplicita.
* **Assistente alla scelta per obiettivo ("Cosa vuoi fare?"):**
  * l'utente indica il compito (es. *scrivere email*, *riassumere un PDF*, *generare codice Python*, *fare query SQL*, *lavorare offline con poca RAM*);
  * l'app confronta il task con l'hardware reale del PC e propone:
    1. il **miglior modello già installato** pronto all'uso;
    2. un collegamento diretto alla sezione **Esplora** se esistono modelli migliori da scaricare per quel compito.
  * La logica di raccomandazione è **deterministica e trasparente** (basata su matrice task × quantizzazione × RAM × motore).

### Sezione 2 — `Esplora` (Catalogo globale open-source + check compatibilità + installazione)
Permette di **esplorare in generale tutti i modelli e gli strumenti open-source esistenti** (compatibili o meno col proprio PC), vedere subito se girano sulla propria macchina e installarli direttamente:
* **Check compatibilità in tempo reale su ogni scheda:**
  * badge calcolato sull'hardware reale rilevato nella barra di stato: *Consigliato*, *Al limite*, *Non adatto*;
  * stima prudenziale della **RAM/VRAM richiesta** e del peso su disco prima del download.
* **Installazione diretta:**
  * pulsante **`Installa / Scarica`** direttamente dalla scheda (previo controllo spazio disco e RAM stimata);
  * se già presente sul PC, mostra **`Già installato → Usa`** e rimanda alla relativa scheda in `I miei modelli`.
* **Tassonomia per Tipologia:**
  * **Modelli** (LLM/SLM generici, chat, istruzioni, vision/multimodali, coding);
  * **Inferenziali / Reasoning** (modelli di ragionamento step-by-step / chain-of-thought);
  * **Decisionali / Router & Classificatori** (modelli leggeri per routing, classificazione, scoring, tool-calling strutturato, Text-to-SQL);
  * **Harness & Agent Framework** (strumenti e orchestrazione per agenti locali);
  * **Motori di inferenza / Runtime** (Ollama, LM Studio, `llama.cpp`, `colibri`, ONNX Runtime, ecc.);
  * **Modelli di utilità / specializzati** (embedding, reranker, OCR, speech-to-text).
* **Ricerca, Filtri e Ordinamento:**
  * ricerca testuale libera (nome, famiglia, autore, tag);
  * filtri per **task ottimale**, **tipologia**, **compatibilità hardware** (*Tutti*, *Consigliati per il mio PC*, *Al limite*, *Richiedono più risorse*), **runtime supportato** e **licenza open** (Apache 2.0, MIT, ecc.);
  * ordinamento per **compatibilità col proprio PC**, **rilevanza rispetto al task**, **dimensione / parametri / RAM stimata**, **popolarità / download**, **data di uscita / ultimo aggiornamento**.
* **Link e Fonti dati (sync leggero con cache locale):**
  * ogni scheda include il **link diretto alla repository / pagina ufficiale** (GitHub, Hugging Face, Ollama Library);
  * sincronizzazione leggera da **Ollama Library**, **Hugging Face Hub API** e un eventuale **indice JSON curato su GitHub** (per harness, runtime, task ottimali e link verificati);
  * **cache locale** (JSON o SQLite leggero) per consultazione istantanea anche offline, con pulsante manuale *"Aggiorna catalogo"*.

---

## 3. Identità Visiva & Design System (BAI Proposal v2)

### Palette Colori
| Nome Token | Codice Hex | Ruolo principale |
| :--- | :--- | :--- |
| **Deep Moss** | `#142E1F` | Primario, brand mark, header, card attive |
| **Terracotta Clay** | `#D64033` | Accento, call-to-action, bottoni primari, alert |
| **Raw Parchment** | `#F4F0E6` | Sfondo principale (chiaro, effetto carta calda) |
| **Aged Sage** | `#93A689` | Secondario, superfici di supporto, badge/grafici |
| **Ink Charcoal** | `#181918` | Testo principale, bordi netti, icone |
| **Warm Ochre** | `#D99838` | Accento secondario, warning "Al limite", metriche token |

### Tipografia & Loghi
* **Wordmark & Monogramma (`BonsAI` / `BAI`):** Serif geometrico umanista (*Newsreader* / fallback Georgia).
* **Interfaccia & Metriche:** Monospace/Sans tecnico (*IBM Plex Mono* / *JetBrains Mono* o fallback monospace).
* **Asset in `assets/brand/`:**
  * `bai-monogram.svg` — Monogramma tipografico **BAI** serif puro in `#142E1F` (senza elementi botanici accessori).
  * `bonsai-mark.svg` — Silhouette compatta del bonsai su vaso geometrico in `#142E1F`.
  * `bonsai-seal.svg` — Sigillo circolare `BAI • LOCAL AI • SMALL MODELS`.

---

## 4. Principi Tecnici e Vincoli di Sviluppo

* **Cross-platform:** compatibilità nativa con Windows (`win32`) e macOS (`darwin`), usando percorsi gestiti tramite `pathlib.Path`.
* **Leggerezza:** l'app stessa deve avere un impatto minimo su CPU e RAM, così da lasciare più memoria possibile ai modelli gestiti.
* **Focus Open-Source & Local-First:** il catalogo copre esclusivamente modelli e strumenti open-weight/open-source eseguibili in locale; i metadati sono sincronizzati in cache locale leggera e consultabili anche offline.
* **Modularità:** separazione netta tra:
  * layer di rilevamento hardware, RAM e processi attivi (`win32` / `darwin`);
  * adapter dei singoli runtime (Ollama, LM Studio, motori standalone);
  * modulo catalogo/sync, tassonomia e cache locale;
  * logica deterministica di raccomandazione e ordinamento;
  * interfaccia utente (`theme/`, `assets/brand/`).
* **Sicurezza e idempotenza:** ogni operazione di arresto, scarico dalla RAM o rimozione gestisce in modo pulito processi non attivi, file in uso o permessi mancanti con messaggi chiari.
* **Distribuzione e auto-aggiornamento (regola permanente e vincolante):** ogni rilascio stabile o beta deve **sempre** compilare via Inno Setup (`installer/bonsai.iss`) e allegare come asset principale l'installer singolo **`BonsAI-Setup.exe`** (installazione per utente `PrivilegesRequired=lowest`, `CloseApplications=yes`, multilingua con handoff in `settings.json`), mai limitandosi al solo `.zip`. Entrambi i README puntano direttamente a `/releases/latest/download/BonsAI-Setup.exe`. Il modulo **`bonsai/updater.py`** resta parte integrante dell'app, legge versione e canale esclusivamente da `version.json`, controlla automaticamente **sia all'avvio sia ogni 4 ore** (oltre al pulsante manuale **"Controlla aggiornamenti"**), rispetta `skipped_version` in `settings.json` e mantiene sempre attivi disclaimer nuova versione, barra di avanzamento e azioni **`Aggiorna ora` / `Ricordamelo dopo` / `Salta questa versione`** (con fallback al link diretto su macOS/Linux).
* **Git & Workflow:** sviluppo ordinato per fasi modulari su branch `dev` prima del merge su `main`.

---

## 5. Idee per Evoluzioni Future (Fuori dal MVP)

* Profili d'uso salvati (es. *"Modalità ufficio 8 GB RAM"*, *"Modalità coding"*).
* Confronto rapido tra due modelli sullo stesso prompt locale.
* Benchmark sintetico locale (token/sec e picco RAM) su un prompt standard.