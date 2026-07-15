from pathlib import Path
from datetime import datetime
import re

from docx import Document
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Pt
from modules.validator import SECTION_NAMES


SECTION_HEADINGS = set(SECTION_NAMES)


def clean_markdown(text: str) -> str:
    # 1. Strip bold and italic styling syntax
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"__(.*?)__", r"\1", text)

    # 2. Strip markdown structural headers (e.g., ### Title)
    text = re.sub(r"^\s*#+\s*", "", text)

    # NOTE: Removed the bullet-stripping regex from here 
    # so the main loop can handle layout structure natively.

    text = text.replace("`", "")

    return text.strip()


def is_table_separator(line: str) -> bool:
    """Return True for markdown separator rows like | --- | --- |."""
    stripped = line.strip()
    if "|" not in stripped:
        return False

    compact = stripped.replace("|", "").replace(" ", "")
    return bool(compact) and set(compact) <= {"-"}


def add_markdown_table(document: Document, table_lines: list[str]) -> None:
    """Convert a markdown table to a Word table."""
    rows: list[list[str]] = []

    for raw_line in table_lines:
        # Tables don't have bullets, so cleaning here is fine
        line = clean_markdown(raw_line)

        if not line:
            continue

        if is_table_separator(line):
            continue

        cells = [
            clean_markdown(cell.strip())
            for cell in line.strip().strip("|").split("|")
        ]
        rows.append(cells)

    if len(rows) < 2:
        return

    header = rows[0][:]

    if len(header) >= 2 and header[0].lower() == "task" and header[1].lower() == "owner":
        if len(header) < 3:
            header.append("Deadline")
        else:
            header[2] = "Deadline"

    header_count = len(header)
    normalized_rows: list[list[str]] = []

    for row in rows:
        row = row[:header_count]
        if len(row) < header_count:
            row += [""] * (header_count - len(row))
        normalized_rows.append(row)

    table = document.add_table(rows=1, cols=header_count)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    header_cells = table.rows[0].cells
    for i, cell_text in enumerate(header):
        header_cells[i].text = cell_text
        for run in header_cells[i].paragraphs[0].runs:
            run.bold = True

    for row_data in normalized_rows[1:]:
        row = table.add_row().cells
        for i, cell_text in enumerate(row_data):
            row[i].text = cell_text

    document.add_paragraph()


def generate_docx(content: str, output_dir: str, prefix: str) -> str:
    Path(output_dir).mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prefix}_{timestamp}.docx"
    file_path = Path(output_dir) / filename

    document = Document()

    # ---------- Header ----------
    title = document.add_heading(level=1)
    title_run = title.add_run("MeetingMindAI")
    title_run.font.size = Pt(22)
    title_run.bold = True
    title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER

    subtitle_text = (
        "Minutes of Meeting"
        if prefix.lower() == "mom"
        else "Transcript"
    )

    subtitle_run = subtitle.add_run(subtitle_text)
    subtitle_run.font.size = Pt(14)
    subtitle_run.italic = True

    generated = document.add_paragraph()
    generated.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER

    generated_run = generated.add_run(
        f"Generated on: {datetime.now().strftime('%d %B %Y, %I:%M %p')}"
    )
    generated_run.font.size = Pt(10)

    document.add_paragraph()

    # ---------- Body ----------
    lines = content.splitlines()
    i = 0

    while i < len(lines):
        raw_line = lines[i].strip()
        
        if not raw_line:
            i += 1
            continue

        # ---------- Markdown Tables ----------
        if "|" in raw_line:
            table_lines = []
            while i < len(lines) and "|" in lines[i]:
                table_lines.append(lines[i])
                i += 1
            add_markdown_table(document, table_lines)
            continue

        # Clean formatting for normal line analysis
        line = clean_markdown(raw_line)
        normalized = re.sub(r"^#+\s*", "", line).strip()
        normalized_title_case = normalized.rstrip(":").title()

        # ---------- Skip duplicate title ----------
        if normalized.upper() == "MINUTES OF MEETING":
            i += 1
            continue

        # ---------- Meeting Title / Date ----------
        inline_match = re.match(
            r"^(Meeting Title|Date)\s*:\s*(.*)$",
            normalized,
            flags=re.IGNORECASE
        )

        if inline_match:
            label, value = inline_match.groups()
            paragraph = document.add_paragraph()

            label_run = paragraph.add_run(f"{label.title()}: ")
            label_run.bold = True
            label_run.font.size = Pt(11)

            value_run = paragraph.add_run(value.strip() or "Not mentioned")
            value_run.font.size = Pt(11)

            i += 1
            continue

        # ---------- Section Headings ----------
        if normalized_title_case in SECTION_HEADINGS:
            heading = document.add_heading(level=2)
            run = heading.add_run(normalized_title_case)
            run.bold = True
            run.font.size = Pt(14)
            i += 1
            continue

        # ---------- Bullet Points (Explicit Check) ----------
        if raw_line.startswith("- ") or raw_line.startswith("* "):
            # Strip the bullet marker explicitly right here
            bullet_text = clean_markdown(raw_line[2:].strip())
            
            if bullet_text.isupper():
                bullet_text = bullet_text.capitalize()

            document.add_paragraph(bullet_text, style="List Bullet")
            i += 1
            continue

        # ---------- Regular Paragraph ----------
        paragraph = document.add_paragraph()
        output_text = normalized
        if output_text.isupper():
            output_text = output_text.capitalize()

        run = paragraph.add_run(output_text)
        run.font.size = Pt(11)

        i += 1

    # ---------- Footer ----------
    section = document.sections[0]
    footer = section.footer
    footer_para = footer.paragraphs[0]
    footer_para.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER

    footer_run = footer_para.add_run(
        "Generated by MeetingMindAI • Summer Trainee Project"
    )
    footer_run.font.size = Pt(9)

    document.save(file_path)

    return str(file_path)