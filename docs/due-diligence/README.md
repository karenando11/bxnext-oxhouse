# Due-diligence layer: planning documents

Planning material for the due-diligence research layer that runs on the top 50 companies from the daily screen. Nothing in this folder is built yet; these are requirements and design notes.

| File | What it is |
| --- | --- |
| `design-notes.md` | Requirements decided, source strategy, overlap with the screener, LLM design summary, open items. Start here. |
| `data-points-by-category.md` | Every new data point in the three categories (Science, Fundamental, Market), with source and where it comes from. Also lists the screener fields already stored and the fields that are not collected. |
| `llm-extraction-packs.md` | How the 83 LLM data points are grouped into 20 packs, the shared output record, the code-side checks and the open points. |
| `data-model.md` | Proposed data model for this layer: new tables, changes to existing ones, how daily runs decide what to do, and what the later analysis layer reads (point-in-time snapshots that combine this data with screening data). Design only. |
| `data-fields-and-sources.xlsx` | The working list, one row per data point (129), with category, source, phase and a Status column. Also sheets for existing screener fields, not-collected fields and live summary counts. |

## Rebuilding the workbook

The workbook is generated from `scripts/due_diligence/fields_data.py` by `scripts/due_diligence/build_workbook.py`. To change a field, edit the data file and rebuild:

```bash
python scripts/due_diligence/build_workbook.py
```

The rebuilt file has no cached formula values, so recalculate it (for example with LibreOffice) before reading it with tools that need the Summary numbers. A rebuild also resets the Status column.

The two Markdown documents were written by hand and are not generated. If the field list changes, update them to match.
