# BonsAI — Product Specification & Architecture (RAG Reference Document)

**Application name:** BonsAI
**Subtitle:** *Small Models, Local Power: Your AI Manager*
**Project origin:** Spin-off and specialized evolution of the local AI management component born inside *Mestolo 2011*.
**Exclusive scope:** **Open-weight / open-source** models and tools runnable **locally** (no dependency on paid proprietary cloud APIs).
**Reference target hardware (critical use case):** Windows (`win32`) and macOS (`darwin`) PCs even with limited resources (e.g., 8 GB DDR4 RAM, CPU-only, no dedicated GPU), favoring lightweight, quantized, low-footprint engines.
**Design philosophy:** Deterministic before "AI", zero bloat, full control over local resources, cross-platform compatibility (`win32` / `darwin`).
**Mission & Target (non-negotiable constraint):** BonsAI is designed for **non-technical users** with the goal of spreading local AI adoption. The interface must be **dead simple, welcoming, intuitive, and beginner-proof** (zero terminal aesthetics, zero technical jargon exposed upfront, readable sans-serif font across the entire UI, monospace forbidden in the general view, logos and icons clearly visible).
**Exact Title and Subtitle:** `BonsAI` — `Small Models, Local Power: Your AI Manager` (never modify or paraphrase).
**Code, Dual README, Internal Docs & i18n Language (non-negotiable constraint):** code, comments, docstrings, symbol names, technical logs, commits, tags, changelogs, and all internal technical documentation are exclusively in **English**. The project maintains two synchronized READMEs with mutual top switch links: **`README.md`** (always in **English**, with **Preview Board** -> `docs/reference/preview-board.png`) and **`README_ITA.md`** (faithful **Italian** translation, with **Preview Board / Anteprima App** -> `docs/reference/preview-board.png`). The installer/setup and app support English (default/fallback `"en"`) and all app languages; the language selected during setup is saved to `settings.json` and adopted on first launch, while always remaining changeable in-app.

---

## 1. Product Goal

**BonsAI** is a local desktop/web manager dedicated exclusively to the open-source local AI ecosystem (LLM and SLM models, inference runtimes/engines, agentic harnesses and frameworks, specialized models).

Its purpose is to let the user:
1. keep **RAM, models loaded in memory, and service status always under control** (e.g., Ollama, LM Studio, `llama.cpp`, `colibri`);
2. manage and **use already-installed models** from a single place, with safe uninstallation and goal-guided recommendations;
3. **explore an up-to-date global catalog** of open-source models and tools, immediately see whether they run on their PC, and install them directly from there.

### Hybrid Engine Strategy (Beginner-Proof Architecture)
BonsAI officially adopts a **hybrid local execution model** behind a shared **`RuntimeAdapter`** contract:
1. **Built-in BonsAI engine (transparent default):** powered by `llama.cpp` (local `.gguf` execution) and managed directly by BonsAI so beginners who have never installed Ollama, LM Studio, Colibrì, or other runtimes can start immediately.
2. **Optional external engines & harnesses:** strict automatic discovery of inference engines and agent harnesses already installed on the user's PC, allowing BonsAI to reuse existing local models without re-downloading them (including offline disk detection when an engine is stopped).
3. **Unified `RuntimeAdapter` contract:** `My PC`, `My Models`, and `Catalog` share the same abstract adapter interface (`bonsai/adapters/base.py`) so future engines plug in without refactoring the UI or backend.

---

## 2. Simplified Architecture (Status Bar + 2 Sections)

To avoid redundancy between diagnostics, catalog, management, and usage, the interface is organized into **one fixed status bar** plus **only two main sections**.

### Fixed Component — Persistent Status Bar (always visible at the top)
A compact dashboard present on every app screen:
* **RAM and Disk Monitoring:** current / total RAM usage (e.g., `5.2 / 8.0 GB`) and free disk space.
* **Models Loaded in RAM:** quick list of models currently loaded in memory, with a direct **Unload from RAM** button next to each one.
* **Service / Runtime Status:** visual indicator (on/off) for **Ollama**, **LM Studio**, **`llama.cpp`**, **`colibri`** with a quick **Start / Stop** toggle.
* **PC Profile (on click):** opens the full diagnostic summary of detected hardware (CPU, architecture, cores/threads, AVX2/NEON instructions, GPU/VRAM or *CPU-only*).

### Section 1 — `My Models` (combines Manage + Use)
Brings together in one place everything **already installed on the PC**, eliminating duplication and unnecessary steps:
* **Installed models list:**
  * essential info for each model: name, owning engine, disk footprint, quantization, and status (*Active in RAM* / *Stopped*).
* **Direct actions on every model:**
  * **Use:** opens a dedicated sheet/interface tailored to that model and its runtime (clearly indicating whether it requires an active service like Ollama — with one-click start if stopped — or runs standalone without Ollama).
  * **Stop / Unload from RAM:** immediately frees memory without closing the app.
  * **Uninstall (safe with cascading alert):** before removing a model or runtime, checks known dependencies or usages and displays an explicit warning about potential side effects on other apps or local workflows (e.g., *"Removing Ollama will prevent all linked models from starting"*), requiring explicit confirmation.
* **Goal-based recommendation assistant ("What do you want to do?"):**
  * the user picks a task (e.g., *write emails*, *summarize a PDF*, *generate Python code*, *run SQL queries*, *work offline with low RAM*);
  * the app matches the task against the real PC hardware and proposes:
    1. the **best already-installed model** ready to use;
    2. a direct link to the **Explore** section if better models are available to download for that task.
  * The recommendation logic is **deterministic and transparent** (based on a task × quantization × RAM × engine matrix).

### Section 2 — `Explore` (global open-source catalog + compatibility check + installation)
Allows users to **browse all open-source models and tools** (compatible with their PC or not), immediately see whether they run on their machine, and install them directly:
* **Real-time compatibility check on every card:**
  * badge computed against the real hardware detected in the status bar: *Recommended*, *Borderline*, *Not suitable*;
  * conservative estimate of **required RAM/VRAM** and disk footprint before downloading.
* **Direct installation:**
  * **`Install / Download`** button directly on the card (after checking disk space and estimated RAM);
  * if already installed on the PC, shows **`Already installed → Use`** and jumps to the corresponding card in `My Models`.
* **Taxonomy by Type:**
  * **Models** (general LLMs/SLMs, chat, instruct, vision/multimodal, coding);
  * **Reasoning / Inference** (step-by-step / chain-of-thought reasoning models);
  * **Decision / Routers & Classifiers** (lightweight models for routing, classification, scoring, structured tool-calling, Text-to-SQL);
  * **Harnesses & Agent Frameworks** (tools and orchestration for local agents);
  * **Inference Engines / Runtimes** (Ollama, LM Studio, `llama.cpp`, `colibri`, ONNX Runtime, etc.);
  * **Utility / Specialized Models** (embeddings, rerankers, OCR, speech-to-text).
* **Search, Filters, and Sorting:**
  * free-text search (name, family, author, tags);
  * filters by **best task**, **type**, **hardware compatibility** (*All*, *Recommended for my PC*, *Borderline*, *Needs more resources*), **supported runtime**, and **open license** (Apache 2.0, MIT, etc.);
  * sorting by **PC compatibility**, **task relevance**, **size / parameters / estimated RAM**, **popularity / downloads**, **release date / last updated**.
* **Links and Data Sources (lightweight sync with local cache):**
  * every card includes a **direct link to the official repository / page** (GitHub, Hugging Face, Ollama Library);
  * lightweight sync from **Ollama Library**, **Hugging Face Hub API**, and an optional **curated JSON index on GitHub** (for harnesses, runtimes, optimal tasks, and verified links);
  * **local cache** (JSON or lightweight SQLite) for instant offline browsing, with a manual *"Refresh catalog"* button.

---

## 3. Visual Identity & Design System (BAI Proposal v2)

### Color Palette
| Token Name | Hex Code | Primary Role |
| :--- | :--- | :--- |
| **Deep Moss** | `#142E1F` | Primary, brand mark, header, active cards |
| **Terracotta Clay** | `#D64033` | Accent, call-to-action, primary buttons, alerts |
| **Raw Parchment** | `#F4F0E6` | Primary background (light, warm paper effect) |
| **Aged Sage** | `#93A689` | Secondary, supporting surfaces, badges/charts |
| **Ink Charcoal** | `#181918` | Primary text, crisp borders, icons |
| **Warm Ochre** | `#D99838` | Secondary accent, "Borderline" warnings, token metrics |

### Typography & Logos
* **Wordmark & Monogram (`BonsAI` / `BAI`):** Humanist geometric serif (*Newsreader* / Georgia fallback).
* **UI & Body Copy:** Clean, readable sans-serif (*Inter*, *Plus Jakarta Sans*, *DM Sans* or system fallback).
* **Assets in `assets/brand/`:**
  * `bai-monogram.svg` — Pure serif **BAI** typographic monogram in `#142E1F` (no botanical ornaments).
  * `bonsai-mark.svg` — Compact bonsai silhouette on a geometric pot in `#142E1F`.
  * `bonsai-seal.svg` — Circular seal `BAI • LOCAL AI • SMALL MODELS`.

---

## 4. Technical Principles & Development Constraints

* **Cross-platform:** native compatibility with Windows (`win32`) and macOS (`darwin`), using paths managed via `pathlib.Path`.
* **Lightweight:** the app itself must have minimal CPU and RAM footprint, leaving as much memory as possible for managed models.
* **Open-Source & Local-First Focus:** the catalog covers exclusively open-weight/open-source models and tools runnable locally; metadata is synced to a lightweight local cache and browsable offline.
* **Modularity:** clear separation between:
  * hardware, RAM, and active process detection layer (`win32` / `darwin`);
  * individual runtime adapters (Ollama, LM Studio, standalone engines);
  * catalog/sync module, taxonomy, and local cache;
  * deterministic recommendation and sorting logic;
  * user interface (`theme/`, `assets/brand/`).
* **Safety and idempotency:** every stop, unload-from-RAM, or removal operation cleanly handles inactive processes, in-use files, or missing permissions with clear messages.
* **Specialist-First Auto-Extensible Routing (permanent rule):** Home uses two declarative registries in `bonsai/detection/specialty_router.py` (`SPECIALTY_REGISTRY` and `USE_CASE_REGISTRY`). **Every new use case / activity card added to Home must be registered in `USE_CASE_REGISTRY` with its `preferred_specialty`** (plus optional `secondary_specialty` and `needs_local_context`) so the router automatically selects the best hardware-compatible specialist while enforcing hard cross-domain exclusions (`coder`, `ocr`, `asr`, `pii`, `vision`).
* **Distribution and auto-update (permanent binding rule):** every stable or beta release must **always** compile via Inno Setup (`installer/bonsai.iss`) and attach the single installer **`BonsAI-Setup.exe`** as the primary asset (per-user install `PrivilegesRequired=lowest`, `CloseApplications=yes`, multilingual with handoff via `settings.json`), never limiting releases to `.zip` alone. Both READMEs point directly to `/releases/latest/download/BonsAI-Setup.exe`. The **`bonsai/updater.py`** module remains an integral part of the app, reads version and channel exclusively from `version.json`, checks automatically **both on startup and every 4 hours** (in addition to the manual **"Check for updates"** button), respects `skipped_version` in `settings.json`, and keeps the new-version disclaimer, progress bar, and **`Update now` / `Remind me later` / `Skip this version`** actions active (with direct-link fallback on macOS/Linux).
* **Git & Workflow:** orderly modular development on branch `dev` before merging to `main`.

---

## 5. Future Evolution Ideas (Out of MVP Scope)

* Saved usage profiles (e.g., *"8 GB RAM office mode"*, *"Coding mode"*).
* Quick side-by-side comparison of two models on the same local prompt.
* Synthetic local benchmark (tokens/sec and peak RAM) on a standard prompt.
