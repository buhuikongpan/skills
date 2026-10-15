---
name: office-docx
description: Create, read, edit, and check Word documents (.docx), including reports, letters, and formatted tables. Use when a DOCX file is an input or requested deliverable. Load this skill before running Office commands. Uses the system Python with python-docx; LibreOffice-based rendering or PDF export only when a system soffice is available.
disable-model-invocation: true
---

# Word documents

Use `python-docx` for DOCX creation and ordinary edits. There is no bundled dependency loader here: run the system `python` from PATH (verified on this machine: Python 3.11.9 with `python-docx` 1.2.0, `openpyxl` 3.1.5, `python-pptx` 1.0.2, `pandas` 3.0.3, and `Pillow` 12.2.0 already installed). Confirm the library before relying on it with `python -c "import docx"`. Do not install packages for the default workflow, and fall back to another already configured interpreter only when an explicit user or AGENTS.md requirement demands one.

Keep source scripts, intermediate files, and final documents in the task workspace; the runtime and this skill directory are read-only resources. Use the user's requested language and preserve an existing document's design unless a redesign is requested.

## Create and edit

For existing files, inspect paragraphs, runs, tables, sections, headers, and footers before changing the affected content. Save to a new file unless the user requests an in-place edit. Replacing a paragraph's `.text` destroys its run formatting; change the relevant runs when formatting must survive. Reconstructing the whole document can lose features outside python-docx's supported editing API.

Use paragraph styles for headings and body text. Size tables for the section that contains them, and account for merged cells and nested tables. Chinese, Japanese, and Korean text may need an explicit `w:eastAsia` font assignment in addition to `run.font.name`; font names alone do not establish glyph availability or rendered appearance.

For a new document, run the system `python`:

```python
from docx import Document

document = Document()
document.add_heading("Project report", level=0)
document.add_paragraph("Summary", style="Heading 1")
document.add_paragraph("The requested findings go here.")
document.save("report.docx")
```

python-docx does not paginate or render documents. Do not represent ordinary replacement, colored text, or comments as tracked changes. When real revisions or unsupported OOXML features matter, preserve their package parts and verify the requested operation rather than silently discarding them.

## Check and deliver

Run the shared checker with the system `python`; `<skill-directory>` is this loaded skill's resource base. It uses only the standard library:

```sh
python "<skill-directory>/../scripts/check_office.py" <document.docx> --out <checks.json>
```

It checks ZIP/XML integrity and internal relationships, and reports paragraphs, logical table dimensions, and sections. Optional `--contains TEXT` arguments assert required text. A successful structural check does not verify pagination, clipping, fonts, or visual appearance. Compare the summary and reopened document with the user's request, including unchanged content that matters to an edit.

Render only for a requested image/PDF deliverable or an actionable layout check. Before generating images purely for inspection, establish that the current model accepts images. If image input is unavailable, finish structural and content checks and state that visual layout was not inspected; do not generate unreadable previews or retry `read_image`.

There is no bundled LibreOffice kit and no `render_document` tool here. Probe for a system LibreOffice binary before promising any render or PDF export:

```sh
command -v soffice || ls "/c/Program Files/LibreOffice/program/soffice.exe" 2>/dev/null
```

On this machine LibreOffice is not installed, so the probe normally finds nothing. When it finds nothing, do not install LibreOffice, do not keep searching other paths, and do not build a substitute rendering pipeline: finish the structural check and tell the user plainly that image/PDF rendering is unavailable. Windows COM automation, `npx`-based renderers, and downloaded replacements are out of scope for routine QA.

When the probe does find `soffice`, convert to a **new** output file or pre-created directory:

```sh
soffice --headless --convert-to pdf --outdir preview-v1 report.docx
```

Render once per saved source, reuse the output, and re-render only after a source change or to diagnose a concrete failure. LibreOffice pagination can differ from Microsoft Word, and a successful conversion does not certify visual appearance. Once the requested content and applicable checks pass, deliver the document.

There is no `present` tool here. State the final DOCX's absolute path in your reply and leave that file in place; do not copy its bytes elsewhere. Mention intermediate QA reports only if the user asked for them.
