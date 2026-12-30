# Human spot check of the LLM-assisted coding

- Date: 2026-12-31
- Items: 5 of 40 explanations, drawn at random (Python `random.Random(20261231).sample`): C01, C04, C17, C18, C29
- Checker: Kyoungmi (coded A-D and N_deficits herself, without seeing the LLM coding)
- LLM coding: `coding_sheet_claude.csv`; human codes for these five items: `coding_sheet.csv`

| ID | A | B | C | D | N_deficits | Agrees with LLM coding |
|---|---|---|---|---|---|---|
| C01 | 0 | 0 | 0 | 0 | 2 | yes |
| C04 | 0 | 0 | 0 | 0 | 2 | yes |
| C17 | 0 | 0 | 0 | 0 | 2 | yes |
| C18 | 0 | 0 | 0 | 0 | 2 | yes |
| C29 | 0 | 0 | 0 | 0 | 0 | yes |

Result: 5 of 5 items agree on all five variables (A, B, C, D, N_deficits).
Note: C01 and C17 were borderline items ("reputable" university). The human coder also coded A = 0 (rule 4).
Limitation: five items from a scheme where every code is 0 in the LLM coding cannot show whether a code = 1 would have been recognised.
