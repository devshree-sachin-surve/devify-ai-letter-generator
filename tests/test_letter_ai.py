"""Headless unit tests for Letter AI by Devify core logic."""

import tempfile
import unittest
from pathlib import Path

from letter_core import (
    LetterStorage,
    LetterValidationError,
    build_letter_header,
    export_letter_to_pdf,
    generate_offline_demo_letter,
    load_api_key,
    validate_letter_inputs,
)


class LetterCoreTests(unittest.TestCase):
    def test_validate_inputs_success_and_bounds(self):
        self.assertEqual(validate_letter_inputs("Devshree", "Hiring Manager", "Role", "Experienced", "4"), 4)
        with self.assertRaises(LetterValidationError):
            validate_letter_inputs("", "Hiring Manager", "Role", "Experienced", "4")
        with self.assertRaises(LetterValidationError):
            validate_letter_inputs("Devshree", "Hiring Manager", "Role", "Experienced", "20")

    def test_build_header_formal_vs_informal(self):
        formal = build_letter_header("Cover Letter", "Devshree", "Thane", "HR", "", "Internship", date_str="Dec 16, 2026")
        self.assertIn("Subject: Internship", formal)

        informal = build_letter_header("Personal / Informal Letter", "Devshree", "", "Rohan", "", "Weekend", date_str="Dec 16, 2026")
        self.assertNotIn("Subject:", informal)

    def test_offline_demo_letter_and_pdf_export(self):
        letter_text = generate_offline_demo_letter(
            "Cover Letter", "Formal", "Devshree", "Thane", "Hiring Manager", "", "Python Intern", "Built 6 Python projects"
        )
        self.assertIn("Dear Hiring Manager,", letter_text)
        self.assertIn("Sincerely,", letter_text)

        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = Path(tmp) / "sample.pdf"
            export_letter_to_pdf(pdf_path, letter_text, font_family="Georgia", font_size=13, align="left")
            self.assertTrue(pdf_path.exists())
            self.assertTrue(pdf_path.read_bytes().startswith(b"%PDF-"))

    def test_storage_profile_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = LetterStorage(tmp)
            storage.save_profile("Devshree Surve", "Thane, India")
            self.assertEqual(storage.load_profile()["sender_name"], "Devshree Surve")

            storage.log_record({
                "timestamp": "2026-12-16 12:00:00",
                "letter_type": "Cover Letter",
                "tone_style": "Formal",
                "lines_per_paragraph": "4",
                "sender_name": "Devshree",
                "sender_address": "",
                "recipient_name": "HR",
                "recipient_address": "",
                "topic": "Application",
                "reason": "Details",
                "generated_letter": "Sample text",
                "pdf_path": "Not exported yet",
            })
            self.assertEqual(len(storage.load_history()), 1)

    def test_load_api_key_from_dotenv(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".env").write_text("GEMINI_API_KEY=AIzaTestDemo123\n", encoding="utf-8")
            self.assertEqual(load_api_key(tmp), "AIzaTestDemo123")


if __name__ == "__main__":
    unittest.main()
