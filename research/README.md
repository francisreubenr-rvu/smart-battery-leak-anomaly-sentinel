# Research material

| File | What it is |
|---|---|
| `literature_review.md` | Synthesis of the literature, organised by question, citing S01 to S24 |
| `synopsis_claim_audit.md` | Each citation-backed claim in the submitted synopsis, checked and corrected |
| `deep_research_report_2026-10-22.md` | The original research report from the research pass (archived; superseded where noted) |
| `sources/` | One document per cited source: IEEE and APA citation, paraphrase, use, verification, caveats |
| `sources/README.md` | Index of sources, plus items seen but excluded because they could not be verified |
| `../references/` | BibTeX, IEEE and APA lists generated from `references/sources.py` |

## How the research was done

1. **Research pass.** A multi-source research agent searched the web and scholarly sources for
   the topics the project depends on (electrolyte composition, gas and swelling early warning,
   MOX sensor behaviour, online statistics, TinyML on ESP32, ESP32 ADC, FSR and DS18B20
   datasheets), and checked each claim in the synopsis.
2. **Metadata verification.** Every DOI was then resolved against the Crossref API on
   2026-10-22 to confirm title, authors, venue, volume, issue, pages and year. Non-DOI sources
   (datasheets, documentation, the patent, the Finch note, the arXiv paper, the Pololu page)
   were fetched directly or were read by the research agent, as recorded in each source file.
3. **Exclusion rule.** Anything whose metadata could not be verified in the session (blocked
   pages, vendor data without a retained URL) was excluded from the paper and listed under
   "Seen during research but not cited".
4. **Quotation rule.** Sources are paraphrased; at most one short quotation (under 15 words) per
   source.

## Unrelated input

`assets/inputs/unrelated_semantic_comm_search_results.txt` is a search-results file about
semantic communication for image transmission that was attached to the original request. It is
unrelated to this project, was not used for any claim, and is kept only because the brief was to
archive all material.
