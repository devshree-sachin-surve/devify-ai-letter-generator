# Letter AI by Devify

<p align="left">
  <a href="https://github.com/devshree-sachin-surve/devify-ai-letter-generator/actions/workflows/ci.yml">
    <img src="https://github.com/devshree-sachin-surve/devify-ai-letter-generator/actions/workflows/ci.yml/badge.svg" alt="Python CI">
  </a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/GUI-CustomTkinter-1E3A8A?style=for-the-badge" alt="CustomTkinter">
  <img src="https://img.shields.io/badge/PDF-ReportLab-059669?style=for-the-badge" alt="ReportLab">
</p>

**Letter AI by Devify** is a modern light-mode desktop correspondence studio built with **CustomTkinter**, **Google Gemini API**, and **ReportLab**. It crafts structured three-paragraph letters with customizable lines per paragraph, rich-text preview formatting, JSON/CSV history logging, and clean PDF export—plus an offline demo mode when no API key is set.

## Demo Screenshots

<p align="center">
  <img src="docs/letter_1.png" alt="Letter AI by Devify Workspace" width="49%">
</p>    

<p align="center">
  <img src="docs/letter_2.png" alt="Letter AI by Devify Preview and Export" width="49%">
</p>

## Key Features

- **6 Built-In Letter Templates:** Cover Letter, Academic Leave Application, Bonafide Certificate Request, Banking / Official Request, Complaint / Escalation Letter, and Personal / Informal Letter.
- **Custom Tone & Length Controls:** Switch between `Formal`, `Friendly`, and `Persuasive` tones and set `1-15` lines per paragraph.
- **Paper Canvas & Formatting Toolbar:** Live preview with `B` / `I` / `U`, font family (`Georgia`, `Times New Roman`, `Calibri`, `Arial`), font size (`11pt-16pt`), and alignment controls.
- **Clean PDF Export & History:** Zero-header/footer PDF generation via ReportLab with automatic JSON & CSV logging.
- **Safe Secret Handling:** Reads `GEMINI_API_KEY` from `.env` or environment variables (never hardcoded in source) and falls back to offline demo mode if unset.

## Architecture

```mermaid
flowchart LR
    A["letter_generator.py (CustomTkinter UI)"] --> B["letter_core.py (Core Engine)"]
    B --> C["Gemini API or Offline Demo"]
    B --> D["ReportLab Clean PDF Export"]
    B --> E[("data/ JSON & CSV History")]
```

## Run Locally

```bash
git clone https://github.com/devshree-sachin-surve/devify-ai-letter-generator.git
cd devify-ai-letter-generator
pip install -r requirements.txt
```

Optional: copy `.env.example` to `.env` and add your Google AI Studio key (`GEMINI_API_KEY=...`), then launch:

```bash
python letter_generator.py
```

Run the headless unit test suite:

```bash
python -m unittest discover -s tests -v
```
