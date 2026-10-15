---
name: office-xlsx
description: Read, create, and modify Excel workbooks (.xlsx), including data, formulas, formatting, and pandas analysis. Use for Excel inputs or deliverables. Load before running Office commands. Data and formula tasks skip visual inspection; inspect only for formatting or layout needs. Uses the system Python with openpyxl and pandas; formula recalculation and PDF export only when a system soffice is available.
disable-model-invocation: true
---

# Excel workbooks

Follow an explicit user or applicable AGENTS.md requirement for an environment or library. Otherwise run the system `python` from PATH with the installed `openpyxl` and `pandas` (verified on this machine: Python 3.11.9 with `openpyxl` 3.1.5, `pandas` 3.0.3, `python-docx` 1.2.0, `python-pptx` 1.0.2, and `Pillow` 12.2.0); there is no bundled dependency loader. Confirm the libraries with `python -c "import openpyxl, pandas"`. Do not install packages for the default workflow, and fall back to another already configured interpreter only when an explicit user or AGENTS.md requirement demands one.

Keep scripts, working files, and outputs in the task workspace. The runtime and skill directory are shared read-only resources. Save to a new workbook unless the user requests an in-place edit.

## Read and modify

Use `openpyxl` for existing XLSX workbooks and targeted cell or style changes. Load with `data_only=False` when formulas must survive. Inspect sheet names, the affected cell types, formulas, styles, merged ranges, and referenced ranges before editing. Check the saved file by reopening it, including unchanged content that the request requires preserving.

Use pandas for data analysis and transformations. A DataFrame is not the workbook: exporting it over an existing file can lose sheets, formulas, charts, and formatting. Write analysis results back to the intended ranges with openpyxl. `XlsxWriter` can create new workbooks, but cannot read or modify existing ones.

For a new workbook, the system Python can write editable values, styles, and formulas directly:

```python
from openpyxl import Workbook
from openpyxl.styles import Font

workbook = Workbook()
sheet = workbook.active
sheet.title = "Revenue"
for row in [("Quarter", "Revenue"), ("Q1", 12), ("Q2", 18), ("Total", "=SUM(B2:B3)")]:
    sheet.append(row)
for cell in sheet[1]:
    cell.font = Font(bold=True)
sheet.column_dimensions["A"].width = 18
sheet.column_dimensions["B"].width = 18
workbook.save("report.xlsx")
```

Preserve numbers, dates, booleans, and identifiers as the intended cell types; formatting is not a type conversion. For modifications, load the existing file with `openpyxl.load_workbook("input.xlsx", data_only=False)`, change the requested ranges, and save a separate result. Avoid a DataFrame round trip when workbook features must survive.

Writing a formula does not calculate its result. openpyxl and XlsxWriter do not evaluate Excel formulas; `data_only=True` returns stored cached values that may be absent or stale. A recalculation engine is available only through `soffice`, which is not installed on this machine (see LibreOffice operations below). When a system `soffice` is present, recalculate into a new workbook with `soffice --headless --convert-to xlsx --outdir recalc report.xlsx`, then reopen that result with both `data_only=False` and `data_only=True` to check formulas and calculated values against the requested logic. Recalculation does not validate business logic or guarantee Excel-specific feature compatibility. Without a recalculation engine, state the limit; do not replace requested formulas with constants or report old cached values as newly calculated results.

Do not rename `.xls`, `.xlsb`, encrypted files, or macro-enabled files to `.xlsx`. They need an appropriate supported operation. `keep_vba=True` can preserve VBA package content in an XLSM workflow, but does not execute or edit macros and does not guarantee every advanced workbook feature survives. Preserve the original and verify such requirements explicitly.

## Check and deliver

Run the shared checker with the system `python`; `<skill-directory>` is this loaded skill's resource base. It uses only the standard library:

```sh
python "<skill-directory>/../scripts/check_office.py" <workbook.xlsx> --out <checks.json>
```

It checks ZIP/XML integrity and internal relationships, and reports sheet names, populated-cell counts, and formula counts. Repeated `--contains TEXT` arguments check string cells and sheet names, and `--count N` checks sheet count. `--contains` excludes numeric cells and does not validate formula results; verify those separately with openpyxl. The checker does not calculate formulas or judge workbook appearance. Compare relevant values, types, formulas, styles, and totals with the task's source data.

For data and formula tasks, deliver after structural and data checks pass. Skip preview rendering and visual inspection, and do not add an unrequested caveat that visual inspection was omitted. Basic styling such as bold headers or number formats does not itself require visual inspection. Formula recalculation is independent of rendering and remains necessary when calculated results must be refreshed.

Inspect relevant regions when the task concerns formatting, layout, chart appearance, print layout, or a known display problem. Before generating inspection images, establish that the current model accepts images. If it does not, finish structural and data checks and report the requested visual check as unavailable; do not rasterize unreadable previews or retry `read_image`. Export requested images or PDFs even when visual inspection is unnecessary, but note that no export is possible while `soffice` is missing.

A successful command or image read does not prove that a preview contains workbook content. For a populated range, a fully transparent or uniformly blank image is a renderer failure, not evidence that the workbook needs fixing. Stop all visual QA for that workbook immediately; do not try a wider range, another sheet, a different DPI, or another output format. Check suspicious previews with the installed Pillow library, compositing RGBA onto white before comparing pixels. Do not create diagnostic workbooks, repeatedly retry rendering, modify print settings, or convert to PDF solely to investigate a failed preview. Preserve the requested workbook changes, finish structural and data checks, and report the visual check as unavailable. Only change print areas or scaling when the user requests printed layout.

## LibreOffice operations

There is no bundled LibreOffice kit, no `render_document` tool, and no `soffice` on this machine. Probe before relying on any of them:

```sh
command -v soffice || ls "/c/Program Files/LibreOffice/program/soffice.exe" 2>/dev/null
```

When the probe finds nothing, do not install LibreOffice, do not keep searching other paths, and do not build a substitute renderer or recalculation engine. Report the limit plainly: formula caches cannot be refreshed, and no preview, image, or PDF export is possible for this workbook. Windows COM automation, `npx`-based renderers, and downloaded replacements are out of scope for routine QA.

When the probe does find `soffice`, use it for recalculation and for requested exports, always writing to a **new** file or pre-created directory:

```sh
soffice --headless --convert-to xlsx --outdir recalc report.xlsx
soffice --headless --convert-to pdf --outdir preview-v1 report.xlsx
```

Reopen a recalculated copy with both `data_only=False` and `data_only=True` to check formulas and refreshed cached values against the requested logic. LibreOffice recalculation does not validate business logic or guarantee Excel-specific feature compatibility, and its PDF pagination follows print settings rather than worksheet numbers. For a region-level visual check, convert the relevant sheet or range once per saved source and reuse the output; re-render only after a requested source change. A fully transparent or uniformly blank result is a renderer failure, not evidence that the workbook needs fixing — stop visual QA for that workbook immediately and report the visual check as unavailable. Outputs must be new directories/files.

There is no `present` tool here. State the final workbook's absolute path in your reply and leave that file in place; keep intermediate scripts and reports out of the delivery unless requested.
