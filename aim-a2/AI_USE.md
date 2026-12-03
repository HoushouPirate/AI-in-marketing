# AI_USE.md

| Date | Tool | Traffic light | What it did | How I checked it |
|---|---|---|---|---|
| 2026-11-27/29 | Claude (Anthropic) | Green | Wrote the Python code in `src/` (build, checks, Data Card, M2 profile, M3 model, label sheets) | Re-ran from raw files; order count 96,478 matches the course reference; I read and can explain each script |
| 2026-11-29 | Claude | Yellow | Proposed the rule, model candidates, M4 methods and the Portuguese word list (written after gold texts were seen), label scheme and first drafts of the M2/M3 write-ups | I reviewed choices (see process/DECISIONS.md) and checked numbers against metrics.json |
| 2026-11-29 | Google Translate (Documents) | Yellow | Translated the 100 sampled reviews to English as a reading aid; added as a column in both label sheets (labels/google_translate_EN_readingcopy.xlsx) | Labels chosen by people; Portuguese original kept next to the translation |

Not done with AI: the 100 gold-set labels and their reasons (written by people before any text-model output).
No review text was sent to an AI tool for translation or labelling.
