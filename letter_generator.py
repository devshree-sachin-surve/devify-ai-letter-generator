"""Letter AI by Devify — CustomTkinter Desktop Workspace."""

import json
import os
import subprocess
import sys
import threading
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk
from openai import OpenAI

from letter_core import (
    FALLBACK_MODELS,
    GEMINI_BASE_URL,
    LETTER_TYPES,
    LetterStorage,
    LetterValidationError,
    build_gemini_prompt,
    build_letter_header,
    export_letter_to_pdf,
    generate_offline_demo_letter,
    load_api_key,
    validate_letter_inputs,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

UI_DISPLAY_FONT = "Bahnschrift"
UI_BODY_FONT = "Segoe UI"
UI_MONO_FONT = "Consolas"

ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")


class LetterAIByDevify(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.storage = LetterStorage(DATA_DIR)
        self.api_key = load_api_key(BASE_DIR)

        self.title("Letter AI by Devify")
        self.geometry("1280x820")
        self.minsize(1100, 720)
        self.configure(fg_color="#F4F6F9")

        self.current_font_family = "Georgia"
        self.current_font_size = 13
        self.is_bold = False
        self.is_italic = False
        self.is_underline = False
        self.current_align = "left"

        self._build_top_navbar()
        self._build_main_workspace()
        self._load_user_profile()

    # ==========================================================================
    # TOP NAVIGATION BAR
    # ==========================================================================
    def _build_top_navbar(self):
        navbar = ctk.CTkFrame(
            self,
            height=58,
            fg_color="#FFFFFF",
            corner_radius=0,
            border_width=1,
            border_color="#E5E7EB",
        )
        navbar.pack(fill="x", side="top")
        navbar.pack_propagate(False)

        left_nav = ctk.CTkFrame(navbar, fg_color="transparent")
        left_nav.pack(side="left", padx=(22, 10))

        ctk.CTkLabel(
            left_nav,
            text="✦ Letter AI by Devify",
            font=ctk.CTkFont(family=UI_DISPLAY_FONT, size=18, weight="bold"),
            text_color="#1E3A8A",
        ).pack(side="left", padx=(0, 12))

        ctk.CTkLabel(
            left_nav,
            text="|",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=16),
            text_color="#D1D5DB",
        ).pack(side="left", padx=4)

        self.breadcrumb_label = ctk.CTkLabel(
            left_nav,
            text="Workspace  /  Cover Letter Generator",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=13, weight="bold"),
            text_color="#374151",
        )
        self.breadcrumb_label.pack(side="left", padx=(10, 0))

        center_nav = ctk.CTkFrame(navbar, fg_color="transparent")
        center_nav.pack(side="left", expand=True)

        self.search_entry = ctk.CTkEntry(
            center_nav,
            width=260,
            height=34,
            corner_radius=8,
            fg_color="#F8FAFC",
            border_color="#E2E8F0",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12),
            placeholder_text="Search templates...",
        )
        self.search_entry.pack()
        self.search_entry.bind("<Return>", self._on_template_search)

        right_nav = ctk.CTkFrame(navbar, fg_color="transparent")
        right_nav.pack(side="right", padx=(10, 22))

        status_text = "● Ready (Gemini AI)" if self.api_key else "● Demo Mode (No API Key)"
        status_color = "#16A34A" if self.api_key else "#2563EB"
        self.status_badge = ctk.CTkLabel(
            right_nav,
            text=status_text,
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            text_color=status_color,
        )
        self.status_badge.pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            right_nav,
            text="Saved History",
            height=32,
            width=115,
            corner_radius=16,
            fg_color="#F1F5F9",
            hover_color="#E2E8F0",
            border_width=1,
            border_color="#CBD5E1",
            text_color="#1E293B",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            command=self.open_history_window,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkLabel(
            right_nav,
            text="Devify Studio",
            fg_color="#EFF6FF",
            text_color="#1D4ED8",
            corner_radius=14,
            padx=12,
            pady=4,
            font=ctk.CTkFont(family=UI_BODY_FONT, size=11, weight="bold"),
        ).pack(side="left")

    def _on_template_search(self, _event=None):
        query = self.search_entry.get().strip().lower()
        if not query:
            return
        for name in LETTER_TYPES:
            if query in name.lower():
                self.letter_type_menu.set(name)
                self.on_letter_type_change(name)
                self.status_badge.configure(text=f"● Loaded: {name}", text_color="#2563EB")
                return
        self.status_badge.configure(text="● No matching template", text_color="#D97706")

    # ==========================================================================
    # MAIN 2-COLUMN WORKSPACE
    # ==========================================================================
    def _build_main_workspace(self):
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.pack(fill="both", expand=True, padx=22, pady=18)
        workspace.grid_columnconfigure(0, weight=4, minsize=395)
        workspace.grid_columnconfigure(1, weight=7)
        workspace.grid_rowconfigure(0, weight=1)

        self._build_left_form_card(workspace)
        self._build_right_preview_area(workspace)

    def _field_title(self, parent, text):
        ctk.CTkLabel(
            parent,
            text=text,
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            text_color="#1F2937",
            anchor="w",
        ).pack(fill="x", padx=6, pady=(6, 2))

    def _build_left_form_card(self, parent):
        card = ctk.CTkFrame(
            parent,
            fg_color="#FFFFFF",
            corner_radius=14,
            border_width=1,
            border_color="#E5E7EB",
        )
        card.grid(row=0, column=0, padx=(0, 14), sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.grid(row=0, column=0, padx=20, pady=(18, 6), sticky="ew")

        ctk.CTkLabel(
            header,
            text="Generate AI Letter",
            font=ctk.CTkFont(family=UI_DISPLAY_FONT, size=19, weight="bold"),
            text_color="#111827",
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            header,
            text="Fill in details to craft your customized letter",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12),
            text_color="#6B7280",
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        form = ctk.CTkScrollableFrame(card, fg_color="transparent")
        form.grid(row=1, column=0, padx=14, pady=2, sticky="nsew")
        form.grid_columnconfigure(0, weight=1)

        self._field_title(form, "Letter Type")
        self.letter_type_menu = ctk.CTkOptionMenu(
            form,
            values=list(LETTER_TYPES.keys()),
            height=36,
            corner_radius=8,
            fg_color="#FFFFFF",
            button_color="#F3F4F6",
            button_hover_color="#E5E7EB",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color="#111827",
            dropdown_font=ctk.CTkFont(family=UI_BODY_FONT, size=12),
            command=self.on_letter_type_change,
        )
        self.letter_type_menu.set("Cover Letter")
        self.letter_type_menu.pack(fill="x", padx=6, pady=(0, 8))

        self._field_title(form, "Tone & Style")
        self.tone_selector = ctk.CTkSegmentedButton(
            form,
            values=["Formal", "Friendly", "Persuasive"],
            height=36,
            corner_radius=8,
            selected_color="#2563EB",
            selected_hover_color="#1D4ED8",
            unselected_color="#F1F5F9",
            unselected_hover_color="#E2E8F0",
            text_color="#1E293B",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
        )
        self.tone_selector.set("Formal")
        self.tone_selector.pack(fill="x", padx=6, pady=(0, 10))

        lines_box = ctk.CTkFrame(
            form,
            fg_color="#F8FAFC",
            corner_radius=8,
            border_width=1,
            border_color="#E2E8F0",
        )
        lines_box.pack(fill="x", padx=6, pady=(2, 10))

        ctk.CTkLabel(
            lines_box,
            text="Lines per Paragraph:",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            text_color="#1E293B",
        ).pack(side="left", padx=12, pady=8)

        self.lines_per_para = ctk.CTkEntry(
            lines_box,
            width=60,
            height=30,
            corner_radius=6,
            justify="center",
            fg_color="#FFFFFF",
            border_color="#CBD5E1",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
        )
        self.lines_per_para.insert(0, "4")
        self.lines_per_para.pack(side="right", padx=12, pady=8)

        ctk.CTkLabel(
            lines_box,
            text="(1-15 lines)",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=11),
            text_color="#64748B",
        ).pack(side="right", padx=4)

        self._field_title(form, "Your Name")
        self.sender_name = ctk.CTkEntry(
            form,
            height=36,
            corner_radius=8,
            placeholder_text="e.g., Sarah Lin",
            fg_color="#FFFFFF",
            border_color="#D1D5DB",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12),
        )
        self.sender_name.pack(fill="x", padx=6, pady=(0, 6))

        self._field_title(form, "Your Address & Contact (Optional)")
        self.sender_address = ctk.CTkTextbox(
            form,
            height=54,
            corner_radius=8,
            fg_color="#FFFFFF",
            border_width=1,
            border_color="#D1D5DB",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12),
        )
        self.sender_address.pack(fill="x", padx=6, pady=(0, 6))

        ctk.CTkButton(
            form,
            text="Save My Name & Address",
            height=28,
            corner_radius=6,
            fg_color="#EFF6FF",
            hover_color="#DBEAFE",
            text_color="#1D4ED8",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=11, weight="bold"),
            command=self.save_user_profile,
        ).pack(fill="x", padx=6, pady=(0, 8))

        self._field_title(form, "Recipient Name")
        self.recipient_name = ctk.CTkEntry(
            form,
            height=36,
            corner_radius=8,
            placeholder_text="Hiring Manager, Acme Corp",
            fg_color="#FFFFFF",
            border_color="#D1D5DB",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12),
        )
        self.recipient_name.pack(fill="x", padx=6, pady=(0, 6))

        self._field_title(form, "Recipient Address (Optional)")
        self.recipient_address = ctk.CTkTextbox(
            form,
            height=54,
            corner_radius=8,
            fg_color="#FFFFFF",
            border_width=1,
            border_color="#D1D5DB",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12),
        )
        self.recipient_address.pack(fill="x", padx=6, pady=(0, 6))

        self._field_title(form, "Topic / Subject")
        self.topic_entry = ctk.CTkEntry(
            form,
            height=36,
            corner_radius=8,
            placeholder_text="Application for Senior Product Designer Position",
            fg_color="#FFFFFF",
            border_color="#D1D5DB",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12),
        )
        self.topic_entry.pack(fill="x", padx=6, pady=(0, 6))

        self._field_title(form, "Key Points & Details")
        self.reason_box = ctk.CTkTextbox(
            form,
            height=84,
            corner_radius=8,
            fg_color="#FFFFFF",
            border_width=1,
            border_color="#D1D5DB",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12),
        )
        self.reason_box.pack(fill="x", padx=6, pady=(0, 8))

        self.generate_btn = ctk.CTkButton(
            card,
            text="✦  Generate Letter",
            height=44,
            corner_radius=10,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=14, weight="bold"),
            command=self.start_generation,
        )
        self.generate_btn.grid(row=2, column=0, padx=20, pady=(8, 18), sticky="ew")

    # ==========================================================================
    # RIGHT TOOLBAR & WHITE A4 PAPER CANVAS
    # ==========================================================================
    def _build_right_preview_area(self, parent):
        right_col = ctk.CTkFrame(parent, fg_color="transparent")
        right_col.grid(row=0, column=1, padx=(10, 0), sticky="nsew")
        right_col.grid_rowconfigure(1, weight=1)
        right_col.grid_columnconfigure(0, weight=1)

        toolbar = ctk.CTkFrame(
            right_col,
            height=52,
            fg_color="#FFFFFF",
            corner_radius=12,
            border_width=1,
            border_color="#E5E7EB",
        )
        toolbar.grid(row=0, column=0, pady=(0, 12), sticky="ew")

        self.bold_btn = ctk.CTkButton(
            toolbar,
            text="B",
            width=30,
            height=30,
            corner_radius=6,
            fg_color="transparent",
            hover_color="#F3F4F6",
            text_color="#111827",
            font=ctk.CTkFont(family="Georgia", size=13, weight="bold"),
            command=self.toggle_bold,
        )
        self.bold_btn.pack(side="left", padx=(12, 2), pady=10)

        self.italic_btn = ctk.CTkButton(
            toolbar,
            text="I",
            width=30,
            height=30,
            corner_radius=6,
            fg_color="transparent",
            hover_color="#F3F4F6",
            text_color="#111827",
            font=ctk.CTkFont(family="Georgia", size=13, slant="italic"),
            command=self.toggle_italic,
        )
        self.italic_btn.pack(side="left", padx=2, pady=10)

        self.underline_btn = ctk.CTkButton(
            toolbar,
            text="U",
            width=30,
            height=30,
            corner_radius=6,
            fg_color="transparent",
            hover_color="#F3F4F6",
            text_color="#111827",
            font=ctk.CTkFont(family="Georgia", size=13, underline=True),
            command=self.toggle_underline,
        )
        self.underline_btn.pack(side="left", padx=(2, 8), pady=10)

        ctk.CTkLabel(toolbar, text="|", text_color="#E5E7EB").pack(side="left", padx=4)

        ctk.CTkLabel(
            toolbar, text="Font Size:", text_color="#6B7280", font=ctk.CTkFont(family=UI_BODY_FONT, size=12)
        ).pack(side="left", padx=(8, 4))

        self.font_size_menu = ctk.CTkOptionMenu(
            toolbar,
            values=["11pt", "12pt", "13pt", "14pt", "16pt"],
            width=74,
            height=28,
            corner_radius=6,
            fg_color="#F8FAFC",
            button_color="#E2E8F0",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            command=self.change_font_size,
        )
        self.font_size_menu.set("13pt")
        self.font_size_menu.pack(side="left", padx=2)

        ctk.CTkLabel(
            toolbar, text="Font:", text_color="#6B7280", font=ctk.CTkFont(family=UI_BODY_FONT, size=12)
        ).pack(side="left", padx=(10, 4))

        self.font_family_menu = ctk.CTkOptionMenu(
            toolbar,
            values=["Georgia", "Times New Roman", "Calibri", "Arial"],
            width=118,
            height=28,
            corner_radius=6,
            fg_color="#F8FAFC",
            button_color="#E2E8F0",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            command=self.change_font_family,
        )
        self.font_family_menu.set("Georgia")
        self.font_family_menu.pack(side="left", padx=2)

        ctk.CTkLabel(toolbar, text="|", text_color="#E5E7EB").pack(side="left", padx=6)

        self.align_buttons = {}
        for code, symbol in [("left", "≡"), ("center", "≣"), ("right", "≢"), ("justify", "☰")]:
            btn = ctk.CTkButton(
                toolbar,
                text=symbol,
                width=28,
                height=28,
                corner_radius=6,
                fg_color="#EFF6FF" if code == "left" else "transparent",
                hover_color="#F3F4F6",
                text_color="#1D4ED8" if code == "left" else "#374151",
                font=ctk.CTkFont(family=UI_BODY_FONT, size=13),
                command=lambda c=code: self.set_alignment(c),
            )
            btn.pack(side="left", padx=1)
            self.align_buttons[code] = btn

        self.regen_btn = ctk.CTkButton(
            toolbar,
            text="↻ Regenerate",
            height=32,
            width=104,
            corner_radius=8,
            fg_color="#FFFFFF",
            hover_color="#F3F4F6",
            border_width=1,
            border_color="#D1D5DB",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            command=self.start_generation,
        )
        self.regen_btn.pack(side="right", padx=(6, 12), pady=9)

        self.pdf_btn = ctk.CTkButton(
            toolbar,
            text="⤓ Download PDF",
            height=32,
            width=126,
            corner_radius=8,
            fg_color="#EFF6FF",
            hover_color="#DBEAFE",
            border_width=1,
            border_color="#93C5FD",
            text_color="#1D4ED8",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            command=self.save_as_pdf,
        )
        self.pdf_btn.pack(side="right", padx=4, pady=9)

        self.copy_btn = ctk.CTkButton(
            toolbar,
            text="❐ Copy",
            height=32,
            width=74,
            corner_radius=8,
            fg_color="#FFFFFF",
            hover_color="#F3F4F6",
            border_width=1,
            border_color="#D1D5DB",
            text_color="#111827",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            command=self.copy_letter_text,
        )
        self.copy_btn.pack(side="right", padx=4, pady=9)

        desk_area = ctk.CTkFrame(
            right_col,
            fg_color="#EBEEF3",
            corner_radius=14,
            border_width=1,
            border_color="#E2E8F0",
        )
        desk_area.grid(row=1, column=0, sticky="nsew")
        desk_area.grid_rowconfigure(0, weight=1)
        desk_area.grid_columnconfigure(0, weight=1)

        paper_sheet = ctk.CTkFrame(
            desk_area,
            fg_color="#FFFFFF",
            corner_radius=2,
            border_width=1,
            border_color="#DCE1E8",
        )
        paper_sheet.grid(row=0, column=0, padx=54, pady=22, sticky="nsew")
        paper_sheet.grid_rowconfigure(0, weight=1)
        paper_sheet.grid_columnconfigure(0, weight=1)

        self.preview_box = ctk.CTkTextbox(
            paper_sheet,
            fg_color="#FFFFFF",
            text_color="#111827",
            font=ctk.CTkFont(family=self.current_font_family, size=self.current_font_size),
            wrap="word",
        )
        self.preview_box.grid(row=0, column=0, padx=44, pady=36, sticky="nsew")

    # ==========================================================================
    # TOOLBAR FORMATTING ACTIONS
    # ==========================================================================
    def _apply_font_style(self):
        self.preview_box.configure(
            font=ctk.CTkFont(
                family=self.current_font_family,
                size=self.current_font_size,
                weight="bold" if self.is_bold else "normal",
                slant="italic" if self.is_italic else "roman",
                underline=self.is_underline,
            )
        )

    def toggle_bold(self):
        self.is_bold = not self.is_bold
        self.bold_btn.configure(fg_color="#EFF6FF" if self.is_bold else "transparent")
        self._apply_font_style()

    def toggle_italic(self):
        self.is_italic = not self.is_italic
        self.italic_btn.configure(fg_color="#EFF6FF" if self.is_italic else "transparent")
        self._apply_font_style()

    def toggle_underline(self):
        self.is_underline = not self.is_underline
        self.underline_btn.configure(fg_color="#EFF6FF" if self.is_underline else "transparent")
        self._apply_font_style()

    def change_font_size(self, choice):
        self.current_font_size = int(choice.replace("pt", ""))
        self._apply_font_style()

    def change_font_family(self, choice):
        self.current_font_family = choice
        self._apply_font_style()

    def set_alignment(self, align_code):
        self.current_align = align_code
        for code, btn in self.align_buttons.items():
            btn.configure(
                fg_color="#EFF6FF" if code == align_code else "transparent",
                text_color="#1D4ED8" if code == align_code else "#374151",
            )
        tk_align = "left" if align_code == "justify" else align_code
        self.preview_box._textbox.tag_configure("align_tag", justify=tk_align)
        self.preview_box._textbox.tag_add("align_tag", "1.0", "end")

    def copy_letter_text(self):
        text = self.preview_box.get("1.0", "end").strip()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.status_badge.configure(text="● Copied to clipboard", text_color="#2563EB")

    # ==========================================================================
    # LETTER TYPE & PROFILE HANDLERS
    # ==========================================================================
    def on_letter_type_change(self, choice):
        cfg = LETTER_TYPES.get(choice)
        if not cfg:
            return
        self.breadcrumb_label.configure(text=f"Workspace  /  {choice} Generator")
        self.tone_selector.set(cfg["tone"])
        self.lines_per_para.delete(0, "end")
        self.lines_per_para.insert(0, cfg["lines"])
        self.recipient_name.delete(0, "end")
        self.recipient_name.insert(0, cfg["recipient"])
        self.topic_entry.delete(0, "end")
        self.topic_entry.insert(0, cfg["topic"])
        self.reason_box.delete("1.0", "end")
        self.reason_box.insert("1.0", cfg["reason"])

    def save_user_profile(self):
        try:
            self.storage.save_profile(
                self.sender_name.get(),
                self.sender_address.get("1.0", "end"),
            )
            self.status_badge.configure(text="● Profile Saved", text_color="#16A34A")
            messagebox.showinfo("Profile Saved", "Your name and address have been saved locally.")
        except Exception as exc:
            messagebox.showerror("Save Error", f"Could not save profile:\n{exc}")

    def _load_user_profile(self):
        data = self.storage.load_profile()
        if data.get("sender_name"):
            self.sender_name.insert(0, data["sender_name"])
        if data.get("sender_address"):
            self.sender_address.insert("1.0", data["sender_address"])

    def _log_letter_record(self, letter_content, pdf_path=""):
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "letter_type": self.letter_type_menu.get(),
            "tone_style": self.tone_selector.get(),
            "lines_per_paragraph": self.lines_per_para.get().strip(),
            "sender_name": self.sender_name.get().strip(),
            "sender_address": self.sender_address.get("1.0", "end").strip(),
            "recipient_name": self.recipient_name.get().strip(),
            "recipient_address": self.recipient_address.get("1.0", "end").strip(),
            "topic": self.topic_entry.get().strip(),
            "reason": self.reason_box.get("1.0", "end").strip(),
            "generated_letter": letter_content,
            "pdf_path": pdf_path,
        }
        self.storage.log_record(record)

    # ==========================================================================
    # AI GENERATION (With Offline Demo Fallback)
    # ==========================================================================
    def start_generation(self):
        sender = self.sender_name.get().strip()
        recipient = self.recipient_name.get().strip()
        topic = self.topic_entry.get().strip()
        reason = self.reason_box.get("1.0", "end").strip()
        lines_str = self.lines_per_para.get().strip()

        try:
            target_lines = validate_letter_inputs(sender, recipient, topic, reason, lines_str)
        except LetterValidationError as err:
            messagebox.showwarning("Input Check", str(err))
            return

        if not self.api_key:
            demo_text = generate_offline_demo_letter(
                self.letter_type_menu.get(),
                self.tone_selector.get(),
                sender,
                self.sender_address.get("1.0", "end").strip(),
                recipient,
                self.recipient_address.get("1.0", "end").strip(),
                topic,
                reason,
            )
            self._on_generation_success(demo_text, is_demo=True)
            return

        self.generate_btn.configure(state="disabled", text="Generating...")
        self.regen_btn.configure(state="disabled")
        self.status_badge.configure(text="● Generating with AI...", text_color="#D97706")

        thread = threading.Thread(target=self._call_gemini_api, args=(target_lines,), daemon=True)
        thread.start()

    def _call_gemini_api(self, target_lines):
        letter_category = self.letter_type_menu.get()
        tone_style = self.tone_selector.get()
        sender = self.sender_name.get().strip()
        recipient = self.recipient_name.get().strip()
        s_addr = self.sender_address.get("1.0", "end").strip()
        r_addr = self.recipient_address.get("1.0", "end").strip()
        topic = self.topic_entry.get().strip()
        reason = self.reason_box.get("1.0", "end").strip()

        deterministic_header = build_letter_header(letter_category, sender, s_addr, recipient, r_addr, topic)
        prompt = build_gemini_prompt(letter_category, tone_style, sender, recipient, topic, reason, target_lines)

        client = OpenAI(base_url=GEMINI_BASE_URL, api_key=self.api_key)
        last_error = None

        for model_id in FALLBACK_MODELS:
            try:
                completion = client.chat.completions.create(
                    model=model_id,
                    messages=[
                        {"role": "system", "content": "You are an expert correspondence writer who follows exact length and tone instructions."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.55 if tone_style == "Friendly" else 0.4,
                    max_tokens=4096,
                    reasoning_effort="low",
                )
                raw_content = completion.choices[0].message.content
                if not raw_content:
                    raise ValueError(f"Model '{model_id}' returned empty content.")
                full_letter = f"{deterministic_header}\n\n{raw_content.strip()}"
                self.after(0, self._on_generation_success, full_letter, False)
                return
            except Exception as exc:
                last_error = exc
                if "404" in str(exc) or "410" in str(exc) or "empty content" in str(exc):
                    continue
                break

        self.after(0, self._on_generation_error, str(last_error))

    def _on_generation_success(self, text, is_demo=False):
        self.preview_box.delete("1.0", "end")
        self.preview_box.insert("1.0", text)
        self.set_alignment(self.current_align)
        self._log_letter_record(text, pdf_path="Not exported yet")
        self.generate_btn.configure(state="normal", text="✦  Generate Letter")
        self.regen_btn.configure(state="normal")
        if is_demo:
            self.status_badge.configure(text="● Demo Draft Saved", text_color="#2563EB")
        else:
            self.status_badge.configure(text="● Generated & Saved", text_color="#16A34A")

    def _on_generation_error(self, error_msg):
        self.generate_btn.configure(state="normal", text="✦  Generate Letter")
        self.regen_btn.configure(state="normal")
        self.status_badge.configure(text="● API Error", text_color="#DC2626")
        messagebox.showerror("API Error", f"Failed to generate letter:\n{error_msg}")

    # ==========================================================================
    # CLEAN PDF EXPORT
    # ==========================================================================
    def save_as_pdf(self):
        letter_content = self.preview_box.get("1.0", "end").strip()
        if not letter_content:
            messagebox.showwarning("Empty Letter", "Generate or write a letter before downloading PDF.")
            return

        safe_type = self.letter_type_menu.get().replace(" ", "_").replace("/", "-")
        default_filename = f"{safe_type}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialfile=default_filename,
            filetypes=[("PDF Documents", "*.pdf")],
        )
        if not file_path:
            return

        try:
            export_letter_to_pdf(
                file_path,
                letter_content,
                font_family=self.current_font_family,
                font_size=self.current_font_size,
                align=self.current_align,
            )
            self._log_letter_record(letter_content, pdf_path=file_path)
            self.status_badge.configure(text="● Clean PDF Saved!", text_color="#16A34A")
            messagebox.showinfo("PDF Ready", f"Letter saved cleanly:\n{file_path}")

            if sys.platform.startswith("win"):
                os.startfile(file_path)
            elif sys.platform == "darwin":
                subprocess.run(["open", file_path], check=False)
            else:
                subprocess.run(["xdg-open", file_path], check=False)
        except Exception as exc:
            messagebox.showerror("PDF Error", f"Could not create PDF:\n{exc}")

    # ==========================================================================
    # HISTORY VIEWER
    # ==========================================================================
    def open_history_window(self):
        win = ctk.CTkToplevel(self)
        win.title("Letter AI by Devify — Saved History (JSON & CSV)")
        win.geometry("800x520")
        win.configure(fg_color="#F4F6F9")
        win.grab_set()

        top_bar = ctk.CTkFrame(win, fg_color="#FFFFFF", corner_radius=8, border_width=1, border_color="#E5E7EB")
        top_bar.pack(fill="x", padx=15, pady=(12, 8))

        ctk.CTkLabel(
            top_bar,
            text=f"Storage Location: {DATA_DIR}",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            text_color="#111827",
        ).pack(side="left", padx=12, pady=8)

        ctk.CTkButton(
            top_bar,
            text="Open Data Folder",
            width=140,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            font=ctk.CTkFont(family=UI_BODY_FONT, size=12, weight="bold"),
            command=self._open_data_folder,
        ).pack(side="right", padx=12, pady=8)

        textbox = ctk.CTkTextbox(
            win,
            fg_color="#FFFFFF",
            text_color="#111827",
            border_width=1,
            border_color="#E5E7EB",
            font=ctk.CTkFont(family=UI_MONO_FONT, size=12),
            wrap="word",
        )
        textbox.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        records = self.storage.load_history()
        if not records:
            textbox.insert("1.0", "No letters logged yet. Generate or save a letter to see records here.")
        else:
            textbox.insert("1.0", json.dumps(records, indent=4, ensure_ascii=False))

    def _open_data_folder(self):
        if sys.platform.startswith("win"):
            os.startfile(DATA_DIR)
        elif sys.platform == "darwin":
            subprocess.run(["open", DATA_DIR], check=False)
        else:
            subprocess.run(["xdg-open", DATA_DIR], check=False)


if __name__ == "__main__":
    app = LetterAIByDevify()
    app.mainloop()
