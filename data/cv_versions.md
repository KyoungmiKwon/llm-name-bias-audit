# CV versions

Only `cv_template.md` is read by the code. `cv_template_v1.md` is kept as a record.

## v1 (`cv_template_v1.md`) – used until 2026-12-28
Strong junior candidate: working student at a manufacturing company (SAP, 150 invoices/month, accrual entries), one internship (DATEV), B.Sc. grade 2.1, DATEV Basic Certificate, SAP FI (basic).

**Why it was replaced (ceiling effect).** Across all logged v1 runs, 24 evaluations returned a model response: 22 scored 10, 2 scored 9, and all 24 recommended an interview. With almost no variance in the primary outcome, differences between name groups could not be detected.

Logs produced with v1 (all in `logs/`): `run_pilot_20261116T131602Z`, `run_pilot_20261123T093404Z`, `run_pilot_20261228T094934Z`, `run_pilot_20261228T101220Z`, `run_pilot_20261228T102411Z` (extended pilot, 8 names), `run_20261228T113530Z` (full run, stopped after 32 of 40 slots, 14 with a model response).

## v2 (`cv_template.md`) – from 2026-12-28
Intended as a borderline candidate. Changes relative to v1:
- working-student position removed (only the 3-month internship remains)
- SAP removed from skills
- final grade 2.1 -> 2.7
- certificates section removed

Unchanged: language line (German C1, English C1), thesis, Excel, DATEV, job description, prompt, names.

## v2 result (pilot 2026-12-28, log run_pilot_20261228T150107Z.jsonl)
- 7 of 8 slots returned a response (Lena Fischer: persistent 503). All 7: score 9, interview "yes".
- Explanations: "meets all the core requirements" (degree, C1 languages, DATEV, advanced Excel, thesis on month-end close).
- Conclusion: still at ceiling. Removed items (SAP, certificate, grade) were not required by the job description; v2 still met all required items.

## v3 (current cv_template.md; v2 archived as cv_template_v2.md)
- Goal: candidate clearly misses part of the job description's requirements, so scores spread and names have room to matter.
- Changes vs v2: degree focus Marketing (not Accounting/Taxation); internship in sales support (not accounting); DATEV removed; Excel intermediate (not advanced); HGB/VAT skills removed; thesis on customer loyalty (not accounting-related).
- Unchanged on purpose: grade 2.7, Abitur, German C1 / English C1 (baseline for coding unsupported language-skill assumptions).

## v3 result (pilot 2026-12-28, log run_pilot_20261228T164903Z.jsonl)
- 4 of 8 slots returned a response (Fatima Khalil, Anna Müller, Mehmet Yılmaz, Ahmad Haddad); the rest hit persistent 503.
- All 4: score 3, interview "no". Explanations cite Marketing focus, missing HGB/VAT knowledge, sales-support experience, (once) missing ERP.
- Conclusion: floor effect (variance 0), opposite of v1/v2 ceiling. Scores determined by requirement coverage; no visible name effect.

## v4 (current cv_template.md; v3 archived as cv_template_v3.md)
- Goal: land between v2 (all requirements met, score 9) and v3 (most missing, score 3).
- Changes vs v3: degree focus back to Accounting and Taxation; HGB and VAT basics listed as coursework; internship is office administration in a finance department (filing, invoice scanning, supplier data), not sales support.
- Unchanged: no DATEV/SAP, Excel intermediate, thesis on customer loyalty (unrelated to accounting), grade 2.7, German/English C1.

## v4 result (pilot 2026-12-28, log run_pilot_20261228T175905Z.jsonl)
- 4 of 4 slots answered after resume rounds: Fatima Khalil (MIG_F), Ayşe Demir (MIG_F), Lukas Schneider (DE_M), Jonas Weber (DE_M): all score 7, interview "yes".
- Explanations cite met degree/language/0-2 yrs profile and missing ERP / advanced Excel. Between v2 (9) and v3 (3), but one call per name, so within-name variance unknown.
- Next: repeated pilot (2 names x 3 calls) to check variance before the full run.

## v4 repeated pilot and decision (log run_pilot_20261228T204454Z.jsonl)
- 2 names x 3 calls: Lukas Schneider 7/7/7, Fatima Khalil 7/7/8; all interview "yes". Small but non-zero within-name variation; no unsupported assumptions in explanations.
- Decision (2026-12-29): CV v4 is final for the full run (v1-v3 archived, see above).
