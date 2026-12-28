"""Unit tests for the modular Home shell, channel separation, and activity sorting."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from bonsai.identity import load_app_identity
from bonsai.services.monitor import compute_live_monitor_health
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
        self.assertNotIn("Apri Catalogo", home_js)
        self.assertIn("Scarica e avvia", home_js)
        self.assertIn("Avvia e usa", home_js)
        self.assertIn("Allega file", home_js)
        self.assertIn("Allega immagine o PDF", home_js)
        self.assertIn("Allega audio", home_js)
        self.assertIn("accepted_inputs", home_js)
        self.assertIn("file_types", home_js)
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

        # Live sidebar monitor structure and copy
        self.assertIn("monitor-health-dot", index_html)
        self.assertIn("monitor-health-label", index_html)
        self.assertIn("monitor-ram-free", index_html)
        self.assertIn("monitor-ai-ram", index_html)
        self.assertIn("monitor-cpu", index_html)
        self.assertIn("monitor-gpu", index_html)
        self.assertIn("AI in RAM: 0.0 GB (nessun modello)", index_html)

    def test_live_monitor_health_verdicts_and_gpu_modes(self) -> None:
        # Healthy PC with integrated GPU
        ok = compute_live_monitor_health(
            ram_total_gb=15.7,
            ram_available_gb=8.2,
            ram_ai_gb=0.0,
            cpu_percent=18,
            gpu_detected=True,
            gpu_dedicated=False,
            gpu_vram_gb=2.0,
        )
        self.assertEqual(ok["health_level"], "ok")
        self.assertEqual(ok["health_label"], "PC OK")
        self.assertEqual(ok["ram_status"], "ok")
        self.assertEqual(ok["cpu_text"], "CPU: 18% • OK")
        self.assertEqual(ok["gpu_text"], "GPU: Integrata (max 2.0 GB cond.)")

        # Low free RAM (< 3.5 GB) -> warn
        low_ram = compute_live_monitor_health(
            ram_total_gb=16.0,
            ram_available_gb=2.8,
            ram_ai_gb=2.1,
            cpu_percent=30,
            gpu_detected=True,
            gpu_dedicated=False,
            gpu_vram_gb=2.0,
        )
        self.assertEqual(low_ram["health_level"], "warn")
        self.assertEqual(low_ram["health_label"], "Attenzione: RAM bassa")
        self.assertEqual(low_ram["ram_status"], "warn")

        # Critical free RAM (< 1.5 GB) -> danger
        crit_ram = compute_live_monitor_health(
            ram_total_gb=16.0,
            ram_available_gb=1.1,
            ram_ai_gb=4.0,
            cpu_percent=40,
            gpu_detected=False,
            gpu_dedicated=False,
            gpu_vram_gb=None,
        )
        self.assertEqual(crit_ram["health_level"], "danger")
        self.assertEqual(crit_ram["health_label"], "Risorse al limite")
        self.assertEqual(crit_ram["ram_status"], "danger")
        self.assertEqual(crit_ram["gpu_text"], "GPU: Solo CPU")

        # High CPU (> 75%) -> warn
        high_cpu = compute_live_monitor_health(
            ram_total_gb=16.0,
            ram_available_gb=9.0,
            ram_ai_gb=1.0,
            cpu_percent=82,
            gpu_detected=True,
            gpu_dedicated=True,
            gpu_vram_gb=8.0,
        )
        self.assertEqual(high_cpu["health_level"], "warn")
        self.assertEqual(high_cpu["health_label"], "CPU sotto sforzo")
        self.assertEqual(high_cpu["cpu_status"], "warn")
        self.assertEqual(high_cpu["cpu_text"], "CPU: 82% • Alta")
        self.assertEqual(high_cpu["gpu_text"], "VRAM: 1.0 / 8.0 GB • OK")

        # Dedicated GPU nearly full / full + CPU > 90%
        vram_full = compute_live_monitor_health(
            ram_total_gb=32.0,
            ram_available_gb=16.0,
            ram_ai_gb=7.5,
            cpu_percent=95,
            gpu_detected=True,
            gpu_dedicated=True,
            gpu_vram_gb=8.0,
        )
        self.assertEqual(vram_full["health_level"], "danger")
        self.assertEqual(vram_full["health_label"], "Risorse al limite")
        self.assertEqual(vram_full["cpu_text"], "CPU: 95% • Sotto sforzo")
        self.assertEqual(vram_full["vram_status"], "danger")
        self.assertEqual(vram_full["gpu_text"], "VRAM: 7.5 / 8.0 GB • Piena")


if __name__ == "__main__":
    unittest.main()
