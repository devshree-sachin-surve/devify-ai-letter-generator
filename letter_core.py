"""Pure-Python core logic for Letter AI by Devify: validation, prompt building, storage, and PDF export."""

import csv
import json
import os
from datetime import datetime
from pathlib import Path

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter as LETTER_SIZE
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
]

CSV_HEADERS = [
    "timestamp",
    "letter_type",
    "tone_style",
    "lines_per_paragraph",
    "sender_name",
    "sender_address",
    "recipient_name",
    "recipient_address",
    "topic",
    "reason",
    "generated_letter",
    "pdf_path",
]

LETTER_TYPES = {
    "Cover Letter": {
        "tone": "Formal",
        "lines": "4",
        "recipient": "Hiring Manager, Acme Corp",
        "topic": "Application for Senior Product Designer Position",
        "reason": "Applying for Senior Product Designer role. 5+ years experience in UX/UI, led mobile redesign project, proficient in Figma and design systems.",
        "guidance": "Highlight relevant qualifications, measurable impact, alignment with the organization's mission, and enthusiasm for an interview.",
    },
    "Academic Leave Application": {
        "tone": "Formal",
        "lines": "3",
        "recipient": "The Principal / Head of Department",
        "topic": "Application for Leave of Absence",
        "reason": "Requesting leave for 3 days due to medical recovery / family commitment. Assuring completion of missed coursework.",
        "guidance": "Maintain respectful academic etiquette, state exact absence dates clearly, and affirm commitment to catching up on studies.",
    },
    "Bonafide Certificate Request": {
        "tone": "Formal",
        "lines": "3",
        "recipient": "The Registrar / Administrative Officer",
        "topic": "Request for Issuance of Bonafide Certificate",
        "reason": "Need an official bonafide certificate for internship verification / scholarship application purposes.",
        "guidance": "Be concise, administrative, and clear about applicant identity and the exact purpose of the certificate.",
    },
    "Banking / Official Request": {
        "tone": "Formal",
        "lines": "3",
        "recipient": "The Branch Manager",
        "topic": "Request for Updating Registered Residential Address",
        "reason": "Requesting update of residential address in bank records along with attached self-attested address proof.",
        "guidance": "Use clear, formal banking/administrative phrasing referencing attached documentation and requesting confirmation.",
    },
    "Complaint / Escalation Letter": {
        "tone": "Persuasive",
        "lines": "4",
        "recipient": "The Customer Support Manager",
        "topic": "Complaint Regarding Delayed Service Delivery",
        "reason": "Reporting a recurring service issue despite prior follow-ups and requesting prompt resolution within 5 working days.",
        "guidance": "State facts objectively, outline the impact of the issue, and specify a clear, reasonable resolution timeline.",
    },
    "Personal / Informal Letter": {
        "tone": "Friendly",
        "lines": "4",
        "recipient": "Dear Rohan",
        "topic": "Catching Up & Weekend Get-Together",
        "reason": "Warmly inviting you to join us this weekend for dinner and celebration at our residence.",
        "guidance": "Use warm, conversational, natural everyday language suited for close friends or family without stiff corporate phrasing.",
    },
}


class LetterValidationError(ValueError):
    """Raised when required letter inputs are missing or invalid."""


def load_api_key(base_dir=None):
    """Loads GEMINI_API_KEY from environment or a local .env file without hardcoding secrets."""
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    if env_key and "your-google-ai-studio-key" not in env_key:
        return env_key

    search_dir = Path(base_dir) if base_dir else Path(__file__).resolve().parent
    env_file = search_dir / ".env"
    if env_file.exists():
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            if key.strip() == "GEMINI_API_KEY":
                cleaned = val.strip().strip('"').strip("'")
                if cleaned and "your-google-ai-studio-key" not in cleaned:
                    return cleaned
    return ""


def validate_letter_inputs(sender, recipient, topic, reason, lines_str):
    if not str(lines_str).strip().isdigit() or not (1 <= int(str(lines_str).strip()) <= 15):
        raise LetterValidationError("Please enter a valid number of lines per paragraph (1 to 15).")
    if not sender.strip() or not recipient.strip() or not topic.strip() or not reason.strip():
        raise LetterValidationError("Please fill in Your Name, Recipient Name, Topic, and Key Points.")
    return int(str(lines_str).strip())


def build_letter_header(letter_category, sender, s_addr, recipient, r_addr, topic, date_str=None):
    today = date_str or datetime.now().strftime("%B %d, %Y")
    header_lines = [f"{sender.strip()}\n{s_addr.strip()}" if s_addr.strip() else sender.strip()]
    header_lines.append(today)
    header_lines.append(f"{recipient.strip()}\n{r_addr.strip()}" if r_addr.strip() else recipient.strip())
    if letter_category != "Personal / Informal Letter":
        header_lines.append(f"Subject: {topic.strip()}")
    return "\n\n".join(header_lines)


def build_gemini_prompt(letter_category, tone_style, sender, recipient, topic, reason, target_lines):
    guidance = LETTER_TYPES.get(letter_category, {}).get("guidance", "")
    approx_words = target_lines * 13
    return f"""Write ONLY the salutation, body paragraphs, and sign-off for a {letter_category} in a {tone_style.lower()} tone.
- Sender Name: {sender}
- Recipient: {recipient}
- Topic/Subject: {topic}
- Key Points & Details: {reason}
- Content Direction for {letter_category}: {guidance}

Strict Structural Rules:
1. Do NOT include sender address, date, recipient address, or Subject line (they are already placed above).
2. Start directly with the salutation (e.g., 'Dear {recipient},').
3. Write the body as EXACTLY THREE PARAGRAPHS tailored specifically to a '{letter_category}'.
4. Paragraph Length Rule: Each of the 3 paragraphs MUST be approximately {target_lines} lines long on a standard page (roughly {approx_words - 10} to {approx_words + 10} words per paragraph). Keep all three paragraphs balanced to this line count.
5. End with an appropriate closing (e.g., 'Sincerely,' or 'Warm regards,') followed by {sender}.
6. Output ONLY the letter text itself—no extra remarks, titles, or markdown formatting."""


def generate_offline_demo_letter(
    letter_category, tone_style, sender, s_addr, recipient, r_addr, topic, reason, date_str=None
):
    """Generates a clean 3-paragraph template letter when no Gemini API key is configured."""
    header = build_letter_header(letter_category, sender, s_addr, recipient, r_addr, topic, date_str=date_str)
    salutation = f"{recipient.strip()}," if recipient.strip().lower().startswith("dear ") else f"Dear {recipient.strip()},"
    closing = "Warm regards," if tone_style == "Friendly" else "Sincerely,"

    p1 = (
        f"I am writing to you regarding {topic.strip().lower()}. "
        f"This {letter_category.lower()} outlines the key details for your review and consideration."
    )
    p2 = f"Specifically, {reason.strip().rstrip('.')}."
    p3 = (
        "Thank you for your time and attention to this matter. "
        "Please feel free to reach out if you need any additional information or clarification."
    )
    return f"{header}\n\n{salutation}\n\n{p1}\n\n{p2}\n\n{p3}\n\n{closing}\n{sender.strip()}"


def export_letter_to_pdf(file_path, letter_content, font_family="Georgia", font_size=13, align="left"):
    if not letter_content or not letter_content.strip():
        raise LetterValidationError("Generate or write a letter before downloading PDF.")

    doc = SimpleDocTemplate(
        str(file_path),
        pagesize=LETTER_SIZE,
        rightMargin=1.0 * inch,
        leftMargin=1.0 * inch,
        topMargin=1.0 * inch,
        bottomMargin=1.0 * inch,
    )
    styles = getSampleStyleSheet()
    align_map = {
        "left": TA_LEFT,
        "center": TA_CENTER,
        "right": TA_RIGHT,
        "justify": TA_JUSTIFY,
    }
    pdf_font = "Times-Roman" if font_family in ("Georgia", "Times New Roman") else "Helvetica"
    body_style = ParagraphStyle(
        "IntactLetterBody",
        parent=styles["Normal"],
        fontName=pdf_font,
        fontSize=max(10, font_size - 1),
        leading=max(15, int((font_size - 1) * 1.45)),
        alignment=align_map.get(align, TA_LEFT),
        spaceAfter=11,
        textColor="#111827",
    )

    story = []
    for block in letter_content.split("\n\n"):
        formatted_block = block.strip().replace("\n", "<br/>")
        if formatted_block:
            story.append(Paragraph(formatted_block, body_style))

    doc.build(
        story,
        onFirstPage=lambda canvas, doc: None,
        onLaterPages=lambda canvas, doc: None,
    )
    return str(file_path)


class LetterStorage:
    def __init__(self, data_dir):
        self.data_dir = Path(data_dir)
        self.profile_file = self.data_dir / "user_profile.json"
        self.history_json_file = self.data_dir / "letters_history.json"
        self.history_csv_file = self.data_dir / "letters_history.csv"
        self.init_storage_files()

    def init_storage_files(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.history_json_file.exists():
            self.history_json_file.write_text("[]", encoding="utf-8")
        if not self.history_csv_file.exists():
            with self.history_csv_file.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
                writer.writeheader()

    def save_profile(self, sender_name, sender_address):
        profile_data = {
            "sender_name": sender_name.strip(),
            "sender_address": sender_address.strip(),
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.profile_file.write_text(json.dumps(profile_data, indent=4), encoding="utf-8")
        return profile_data

    def load_profile(self):
        if not self.profile_file.exists():
            return {}
        try:
            return json.loads(self.profile_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def log_record(self, record):
        records = self.load_history()
        records.append(record)
        self.history_json_file.write_text(json.dumps(records, indent=4, ensure_ascii=False), encoding="utf-8")

        file_exists = self.history_csv_file.exists()
        with self.history_csv_file.open("a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
            if not file_exists:
                writer.writeheader()
            writer.writerow(record)

    def load_history(self):
        if not self.history_json_file.exists():
            return []
        try:
            data = json.loads(self.history_json_file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
