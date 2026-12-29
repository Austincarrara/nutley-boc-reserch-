# Walsh Act structural-risk review (Dec 2026)

This folder looks at the Nutley Board of Commissioners as a **Walsh Act commission**. It asks where that form of government leaves room to hide or misdirect money. It checks the knowledge base's own records against those patterns, and it lists the records that would settle each open question.

**Read this first.** Nothing here is a finding of wrongdoing. Each item is a *concern* or an *open question*. Each one separates three things:

- **Verified facts:** a Township record (file and page), the user-supplied ELEC export (sheet row), or a public web page (URL).
- **Inferences:** what the facts could mean.
- **What would settle it:** the record that would confirm the concern or rule it out.

The brief's rules apply (`RESEARCH_BRIEF.md`): about 99.5% of votes cast are "aye", so a yes vote proves nothing by itself, and a name match is not identity unless a record states the tie.

| File | What it is |
|---|---|
| [01_walsh_act_structural_risk_primer.md](01_walsh_act_structural_risk_primer.md) | How the Walsh Act works (statute, Nutley's own description), and each place the structure can be used to hide or steer money, with the safeguard that is supposed to catch it |
| [02_comparative_case_file.md](02_comparative_case_file.md) | Current and former NJ commission towns, and why some left the form. Documented cases in Walsh Act towns, NJ-wide patterns (U.S. Attorney, Comptroller, SCI, Local Finance Board), Essex County and neighbouring towns, and commission cities outside NJ (Galveston, Portland) |
| [03_nutley_areas_of_concern.md](03_nutley_areas_of_concern.md) | Nutley-specific concerns ranked by priority and confidence: facts, inferences, what would confirm or rule out |
| [04_forensic_checks.md](04_forensic_checks.md) | Red-flag indicators anyone can run on Nutley's public financial data, and the results of the checks run here |
| [05_opra_and_next_steps.md](05_opra_and_next_steps.md) | Ready-to-send OPRA requests and the follow-up research order |
| `*.csv` | Output of `report_walsh_act_checks.py` (rerun it after a rebuild) |

**Rebuild the CSVs:**

```
python report_walsh_act_checks.py   # reads data/boc.sqlite3 read-only; writes reports/walsh_act/*.csv
```

The database used was unpacked from `seed/` at commit `aa6544f` (sha256 `bb92fad9…aec34`, matching `seed/SHA256SUMS`).

**What could not be reached.** Pages that refused automated fetches: ELEC's own search (already noted in the README), nj.com, pressofatlanticcity.com, Reuters, NPR and the Washington Post. Where one of those is the only source of a fact, the text says so and cites the search-result headline. A browser or library database could confirm them.
