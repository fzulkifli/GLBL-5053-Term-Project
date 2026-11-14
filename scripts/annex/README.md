# Annex transcription scripts

AI-written (Claude Code, Claude Opus 5.5), 2026-11-14. They rebuild `agent_generated/curated_data/hdb_bto_launch_prices.csv` and `agent_generated/analysis/backtest_transcription_check.md` from the raw HDB annex PDFs. They need `pypdf`, which is not in `.venv`. Use a throwaway venv, and run with `-I` so nothing is imported from the PDF folders.

```
python3 -m venv /tmp/pdfvenv && /tmp/pdfvenv/bin/pip install pypdf
mkdir -p /tmp/annex_text
/tmp/pdfvenv/bin/python -I scripts/annex/dump.py /tmp/annex_text raw_materials/hdb_bto_annexes/*.pdf raw_materials/hdb_nov2026_bto_annex_a.pdf
cd scripts/annex && /tmp/pdfvenv/bin/python -I parse_annex.py /tmp/annex_text /tmp/draft.csv
/tmp/pdfvenv/bin/python -I finalize.py /tmp/annex_text /tmp/draft.csv ../../agent_generated/curated_data/hdb_subsidy_recovery_rates.csv ../../agent_generated/curated_data/hdb_bto_launch_prices.csv ../../agent_generated/analysis/backtest_transcription_check.md
```

`parse_annex.py` holds the per-launch project list, town mapping and the reason for each Nov 2026 town (`LAUNCHES`). Add a launch there to extend the table.
