"""Unit tests for automatic best-model selection in Home router."""

from __future__ import annotations

import unittest

from bonsai.detection.home_router import select_best_model_for_task


class HomeRouterTests(unittest.TestCase):
    def test_returns_none_when_no_runnable_models(self) -> None:
        self.assertIsNone(select_best_model_for_task("summarize_pdf", managed_models=[], profile_dict={}))

    def test_prefers_coder_model_for_code_task(self) -> None:
        models = [
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
            {"name": "qwen2.5-coder:1.5b", "runtime_id": "ollama", "disk_gb": 1.0, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 16.0}}
        picked = select_best_model_for_task("write_debug_code", managed_models=models, profile_dict=profile)
        self.assertIsNotNone(picked)
        self.assertEqual(picked["name"], "qwen2.5-coder:1.5b")

    def test_prefers_loaded_in_ram_model_for_general_chat(self) -> None:
        models = [
            {"name": "llama3.2:3b", "runtime_id": "ollama", "disk_gb": 2.0, "loaded_in_ram": True},
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 16.0}}
        picked = select_best_model_for_task(None, managed_models=models, profile_dict=profile)
        self.assertIsNotNone(picked)
        self.assertEqual(picked["name"], "llama3.2:3b")

    def test_avoids_large_model_on_16gb_ram(self) -> None:
        models = [
            {"name": "qwen2.5:14b", "runtime_id": "ollama", "disk_gb": 9.0, "loaded_in_ram": False},
            {"name": "gemma2:2b", "runtime_id": "ollama", "disk_gb": 1.6, "loaded_in_ram": False},
        ]
        profile = {"memory": {"total_gb": 15.7}}
        picked = select_best_model_for_task("summarize_pdf", managed_models=models, profile_dict=profile)
        self.assertIsNotNone(picked)
        self.assertEqual(picked["name"], "gemma2:2b")

    def test_selects_standalone_ocr_onnx_directly(self) -> None:
        other = [
            {
                "name": "PP-OCRv6 small det",
                "runtime_id": "standalone",
                "path": "C:/models/pp-ocrv6/det.onnx",
                "format": "onnx",
                "disk_gb": 0.05,
            }
        ]
        profile = {"memory": {"total_gb": 16.0}}
        picked = select_best_model_for_task(
            "ocr_photo_text",
            managed_models=[],
            other_models=other,
            profile_dict=profile,
        )
        self.assertIsNotNone(picked)
        self.assertEqual(picked["name"], "PP-OCRv6 small det")
        self.assertTrue(picked["can_run_directly"])
        self.assertTrue(picked["is_standalone"])
        self.assertEqual(picked["path"], "C:/models/pp-ocrv6/det.onnx")

    def test_extract_document_text_and_decode_attachment(self) -> None:
        import base64
        import io
        import zipfile

        from bonsai.detection.local_runner import decode_attachment, extract_document_text

        sample_b64 = base64.b64encode(b"Ciao mondo").decode("ascii")
        name, ext, raw = decode_attachment(
            {"name": "note.txt", "data_base64": f"data:text/plain;base64,{sample_b64}"}
        )
        self.assertEqual(name, "note.txt")
        self.assertEqual(ext, ".txt")
        txt, note = extract_document_text(name, ext, raw)
        self.assertEqual(txt, "Ciao mondo")
        self.assertEqual(note, "")

        # Minimal in-memory .docx archive test
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Contratto di esempio</w:t></w:r></w:p></w:body></w:document>',
            )
        docx_txt, docx_note = extract_document_text("contratto.docx", ".docx", buf.getvalue())
        self.assertEqual(docx_txt, "Contratto di esempio")
        self.assertEqual(docx_note, "")


if __name__ == "__main__":
    unittest.main()
