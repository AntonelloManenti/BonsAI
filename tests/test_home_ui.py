"""Unit tests for the modular Home shell, channel separation, and activity sorting."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from bonsai.identity import load_app_identity
from bonsai.settings import (
    get_home_activity_stats,
    load_settings,
    record_home_activity_click,
    save_settings,
)

ROOT = Path(__file__).resolve().parent.parent


class HomeAndChannelTests(unittest.TestCase):
    def test_identity_stable_has_no_beta_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vfile = Path(tmp) / "version.json"
            vfile.write_text(
                json.dumps({"version": "0.2.12", "channel": "stable"}),
                encoding="utf-8",
            )
            ident = load_app_identity(path=vfile)
            self.assertFalse(ident["is_beta"])
            self.assertEqual(ident["channel"], "stable")
            self.assertEqual(ident["app_name"], "BonsAI")
            self.assertEqual(ident["window_title"], "BonsAI — v0.2.12")
            self.assertEqual(ident["icon_stem"], "bonsai-icon")
            self.assertNotIn("beta", ident["app_name"].lower())
            self.assertNotIn("beta", ident["window_title"].lower())
            self.assertNotIn("beta", ident["icon_stem"].lower())

    def test_identity_beta_marks_beta_channel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vfile = Path(tmp) / "version.json"
            vfile.write_text(
                json.dumps({"version": "0.2.12-beta.2", "channel": "beta"}),
                encoding="utf-8",
            )
            ident = load_app_identity(path=vfile)
            self.assertTrue(ident["is_beta"])
            self.assertEqual(ident["channel"], "beta")
            self.assertEqual(ident["app_name"], "BonsAI Beta")
            self.assertEqual(ident["window_title"], "BonsAI Beta — v0.2.12-beta.2")
            self.assertEqual(ident["icon_stem"], "bonsai-icon-beta")

    def test_home_activity_stats_persist_and_preserve_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            save_settings("it", path=path, skipped_version="0.9.9", auto_check_updates=False)
            record_home_activity_click("summarize_pdf", timestamp=100.0, path=path)
            record_home_activity_click("summarize_pdf", timestamp=110.0, path=path)
            record_home_activity_click("translate_offline", timestamp=120.0, path=path)

            stats = get_home_activity_stats(path=path)
            self.assertEqual(stats["last_activity_id"], "translate_offline")
            self.assertEqual(stats["stats"]["summarize_pdf"]["use_count"], 2)
            self.assertEqual(stats["stats"]["translate_offline"]["use_count"], 1)

            cfg = load_settings(path=path)
            self.assertEqual(cfg["language"], "it")
            self.assertEqual(cfg["skipped_version"], "0.9.9")
            self.assertFalse(cfg["auto_check_updates"])

    def test_modular_sections_exist_with_required_copy(self) -> None:
        home_js = (ROOT / "ui" / "sections" / "home" / "home.js").read_text(encoding="utf-8")
        my_pc_js = (ROOT / "ui" / "sections" / "my_pc" / "my_pc.js").read_text(encoding="utf-8")
        my_models_js = (ROOT / "ui" / "sections" / "my_models" / "my_models.js").read_text(encoding="utf-8")
        catalog_js = (ROOT / "ui" / "sections" / "catalog" / "catalog.js").read_text(encoding="utf-8")
        index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        shell_css = (ROOT / "ui" / "shell.css").read_text(encoding="utf-8")

        self.assertIn("Ciao! Cosa facciamo oggi?", home_js)
        self.assertNotIn("con l'AI", home_js)
        self.assertNotIn("→", home_js.replace("←", ""))
        self.assertIn("Sto preparando il modello…", home_js)
        self.assertIn("Ferma / Scarica dalla RAM", home_js)
        self.assertIn("Apri Catalogo", home_js)
        self.assertIn("Riprova", home_js)
        self.assertNotIn("attualmente in sviluppo", home_js)

        for label in (
            "Riassumi PDF o contratti",
            "Fai domande ai tuoi file",
            "Estrai dati e tabelle",
            "Riscrivi e migliora",
            "Traduci offline",
            "Brainstorming e scalette",
            "Scrivi e debugga codice",
            "Genera query e comandi",
            "Sbobina riunioni e lezioni",
            "Crea verbali automatici",
            "Leggi testo da foto (OCR)",
            "Descrivi o cataloga immagini",
            "Ottimizza il tuo PC",
            "Personalizza le tue app",
        ):
            self.assertIn(label, home_js)

        locked_msg = "Sezione bloccata perché attualmente in sviluppo."
        self.assertIn("Aggiorna analisi", my_pc_js)
        self.assertIn("Cosa può fare bene questo PC", my_pc_js)
        self.assertIn("Limiti e attenzioni", my_pc_js)
        self.assertIn("Esempi adatti (indicativi):", my_pc_js)
        self.assertIn("Motori già installati trovati", my_pc_js)
        self.assertIn("Modelli già installati trovati", my_pc_js)
        self.assertIn("Attivo ora in RAM — Monitoraggio live", my_pc_js)
        self.assertNotIn("Gestisci modelli", my_pc_js)
        self.assertIn("specs_items", my_pc_js)
        self.assertNotIn("Dettagli tecnici", my_pc_js)
        self.assertNotIn("detected_paths", my_pc_js)
        self.assertNotIn("Mostra altri motori e strumenti supportati", my_pc_js)
        self.assertNotIn("Aggiungi cartella modelli personalizzata", my_pc_js)
        self.assertIn("sidebar-live-monitor", index_html)
        self.assertIn("Spegni modello (Scarica RAM)", index_html)
        self.assertIn("nav-item__dots", index_html)
        self.assertNotIn("nav-item.is-active .nav-item__dot", shell_css)
        self.assertNotIn("lockedMessage", my_pc_js)
        self.assertNotIn("lockedMessage", my_models_js)
        self.assertIn("Modelli nei motori locali", my_models_js)
        self.assertIn("Altri modelli sul PC", my_models_js)
        self.assertIn("Ferma / Scarica dalla RAM", my_models_js)
        self.assertIn("Apri cartella", my_models_js)
        self.assertIn("Disinstalla", my_models_js)
        self.assertNotIn("'Usa'", my_models_js)
        self.assertNotIn('"Usa"', my_models_js)
        self.assertNotIn("lockedMessage", catalog_js)
        self.assertIn("Aggiorna catalogo", catalog_js)
        self.assertIn("Già installato", catalog_js)
        self.assertIn("Installa", catalog_js)
        self.assertIn("Vedi pagina ufficiale", catalog_js)
        self.assertNotIn("'Usa'", catalog_js)
        self.assertNotIn('"Usa"', catalog_js)

        self.assertNotIn("PC pronto", index_html)
        self.assertNotIn(">BETA<", index_html)
        # Ensure zero hardcoded hex colors in ui/shell.css
        self.assertEqual(re.findall(r"#[0-9A-Fa-f]{3,8}\b", shell_css), [])


if __name__ == "__main__":
    unittest.main()
