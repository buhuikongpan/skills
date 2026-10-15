---
name: office-pptx
description: Create, read, edit, and check PowerPoint presentations (.pptx), including slide text, tables, images, and charts. Use when a PPTX file is an input or requested deliverable. Load this skill before running Office commands. Uses the system Python with python-pptx; slide rendering, images, and PDF export only when a system soffice is available.
disable-model-invocation: true
---

# PowerPoint presentations

Follow an explicit user or applicable AGENTS.md requirement for an environment or library. Otherwise run the system `python` from PATH (verified on this machine: Python 3.11.9 with `python-pptx` 1.0.2, `python-docx` 1.2.0, `openpyxl` 3.1.5, `pandas` 3.0.3, and `Pillow` 12.2.0 already installed); there is no bundled dependency loader. Confirm the library with `python -c "import pptx"`. Do not install npm or pip packages for the default workflow, and fall back to another already configured interpreter only when an explicit user or AGENTS.md requirement demands one.

Keep scripts and output files in the task workspace. The runtime and skill directory contain shared read-only resources. Match the requested slide language and the supplied presentation's design when editing it.

## Create and edit

Use `python-pptx` to inspect or modify an existing presentation. Inspect slide layouts, text runs, images, tables, and charts before editing. Change only the requested content, preserve mixed text formatting, and save to a new file unless the user requests an in-place edit. Rebuilding slides can discard unsupported animation, SmartArt, or other extension content.

For a new deck, use `python-pptx` with editable text, tables, and charts. Use local image assets rather than network-dependent image URLs. Set slide dimensions, text sizes, and chart data explicitly.

A minimal editable deck, run with `python`:

```python
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches, Pt

presentation = Presentation()
presentation.slide_width = Inches(13.333)
presentation.slide_height = Inches(7.5)
slide = presentation.slides.add_slide(presentation.slide_layouts[6])
title = slide.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12), Inches(0.8))
run = title.text_frame.paragraphs[0].add_run()
run.text = "Quarterly report"
run.font.size = Pt(30)
data = CategoryChartData()
data.categories = ["Q1", "Q2"]
data.add_series("Revenue", [12, 18])
slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,
                       Inches(0.8), Inches(1.6), Inches(11.5), Inches(4.8), data)
presentation.save("report.pptx")
```

Use `Inches` or `Cm` for positions and sizes and `Pt` for font sizes. To edit a generated title while retaining its other slides and charts:

```python
from pptx import Presentation

presentation = Presentation("report.pptx")
for shape in presentation.slides[0].shapes:
    if shape.has_text_frame and shape.text == "Quarterly report":
        shape.text_frame.paragraphs[0].runs[0].text = "Quarterly results"
presentation.save("report-edited.pptx")
```

Check that text and images fit the slide dimensions, titles form a useful sequence, and chart labels agree with source values. A native chart's embedded workbook is part of the deliverable and must contain the intended data. Library support for writing PPTX is not a rendering engine or a guarantee that every PowerPoint feature survives editing.

## Check and deliver

Run the shared checker with the system `python`; `<skill-directory>` is this loaded skill's resource base. It uses only the standard library:

```sh
python "<skill-directory>/../scripts/check_office.py" <presentation.pptx> --out <checks.json>
```

It checks ZIP/XML integrity and internal relationships and reports slide count and extracted text. Use repeated `--contains TEXT` arguments for required slide text and `--count N` for a requested slide count; `--contains` excludes chart text and speaker notes. Reopen the file to check the requested edits, chart data, and notes. Structural success does not establish text fit, alignment, readable contrast, or rendering fidelity.

Render only for requested images/PDFs or an actionable layout check. Before generating images purely for inspection, establish that the current model accepts images. If it does not, finish structural and content checks and state that visual layout was not inspected; do not rasterize slides the model cannot read or retry `read_image`.

There is no bundled LibreOffice kit and no `render_document` tool here. Probe for a system LibreOffice binary before promising any render, PDF, or image export:

```sh
command -v soffice || ls "/c/Program Files/LibreOffice/program/soffice.exe" 2>/dev/null
```

On this machine LibreOffice is not installed, so the probe normally finds nothing. When it finds nothing, do not install LibreOffice, do not keep searching other paths, and do not build a substitute renderer: finish the structural check and tell the user plainly that slide rendering, image, and PDF export are unavailable. Windows COM automation, `npx`-based renderers, and downloaded replacements are out of scope for routine QA.

When the probe does find `soffice`, export to a **new** output file or pre-created directory:

```sh
soffice --headless --convert-to pdf --outdir preview-v1 report.pptx
```

Render once per saved source and reuse the output; re-render only after edits or to diagnose a concrete failure. Inspect every slide for a new deck or a whole-deck design review, checking clipping, alignment, contrast, and chart labels. Do not substitute guessed geometry for visual evidence. LibreOffice previews do not certify pixel-identical PowerPoint or Keynote output, animation, or media playback. Deliver once the requested content and applicable checks pass.

There is no `present` tool here. State the final PPTX's absolute path in your reply and leave that file in place; do not copy its bytes elsewhere. Mention intermediate images and QA reports only if the user asked for them.
