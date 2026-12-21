# who-data-query

Unified, zero-dependency Python CLI, schema-grounded AI skill, and held-out epidemiological retrievability benchmark for public **World Health Organization (WHO)** APIs.

Covers all four unauthenticated WHO data backplanes:

1. **Global Health Observatory (GHO) OData v4 API** (`ghoapi.azureedge.net`) — 3,092 indicators
2. **WHO xMart4 Public OData APIs** (`xmart-api-public.who.int`) — `DATA_`, `WIISE`, `FLUMART`, `REFMART`, `SCORE`, `MNCAH`, `NUTRITION`, `NTD`
3. **WHO Global Tuberculosis Programme CSV API** (`extranet.who.int/tme`) — `dictionary`, `estimates`, `notifications`, `outcomes`, `budget`, `policies`
4. **WHO World Health Data Hub (WHDH) COVID-19 Archive Feeds** (`srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/`) — `table`, `daily`, `vaccination` (frozen historical archive)

## Requirements

- Standard **Python 3.9+** with zero external dependencies (stdlib only).

## Quick start

```bash
# Search GHO indicators
python scripts/who_query.py gho-search "life expectancy"

# Inspect stratification dimensions
python scripts/who_query.py gho-dims WHOSIS_000001 --show-values

# Query GHO observations (handles Dim1=SEX_BTSX vs null automatically)
python scripts/who_query.py gho-data WHOSIS_000001 --countries BRA,ZAF,IND --start-year 2018 --top 30

# Query WHO xMart4 (e.g. WIISE WUENIC immunization coverage)
python scripts/who_query.py xmart-query WIISE AD_COVERAGES --filter "COUNTRY eq 'BRA' and YEAR eq 2023 and COVERAGE_CATEGORY eq 'WUENIC'" --select "COUNTRY,YEAR,REVISION_YEAR,VACCINECODE,PERCENTAGE" --top 30

# Query WHO Global TB Programme live CSV
python scripts/who_query.py tb-data estimates --countries BRA,ZAF,MOZ --start-year 2020 --cols country,iso3,year,e_inc_100k,e_inc_100k_lo,e_inc_100k_hi,e_mort_100k,c_cdr

# Query WHDH COVID-19 historical archive
python scripts/who_query.py whdh-covid table --countries BRA,ZAF,IND
```

See [`SKILL.md`](SKILL.md) for the complete query workflow and [`references/who_apis_catalog.md`](references/who_apis_catalog.md) for verified table schemas, join keys, and indicator codes.

## Repository layout

```text
who-data-query/
├── SKILL.md                          # Portable schema-grounded AI workflow skill
├── scripts/who_query.py              # Zero-dependency unified WHO CLI
├── references/who_apis_catalog.md    # Verified 4-backplane API catalog
├── benchmark/
│   ├── sanity_checks.json            # 6 deterministic edge-case checks (S01-S06)
│   ├── queries_heldout.json          # 30 unseen held-out queries (H01-H30)
│   ├── fetch_ground_truth.py         # Anchored snapshot fetcher + SHA-256 manifest
│   ├── score.py                      # Deterministic epidemiological-validity grader
│   ├── manifest_sha256.json          # SHA-256 hashes (no raw WHO tables redistributed)
│   └── _snapshots/                   # Local gitignored snapshot cache
├── analysis/
│   ├── bibliometric_audit.py         # Reproducible Europe PMC + OpenAlex audit
│   └── output/                       # Audit CSV/JSON outputs
├── manuscript/                       # Draft tables, boxes, and preprint sections
├── LICENSE                           # MIT (code, skill files, benchmark harness)
├── DATA_LICENSE.md                   # WHO data attribution & non-redistribution notice
└── CITATION.cff                      # Citation metadata (v1.0.0 / Zenodo placeholder)
```

## Reproducing the benchmark & audit

```bash
# 1. Fetch anchored live WHO ground truth & generate SHA-256 verification manifest
python benchmark/fetch_ground_truth.py

# 2. Verify all 6 deterministic sanity checks (S01-S06) against scripts/who_query.py
python benchmark/score.py --verify-sanity

# 3. Run the Europe PMC + OpenAlex bibliometric visibility audit
python analysis/bibliometric_audit.py
```

## Dual licensing

- **Software, skill instructions, API catalog, and benchmark harness:** MIT License (see [`LICENSE`](LICENSE)).
- **Underlying WHO data:** **Not redistributed** in this repository. All outputs fetched from public WHO APIs remain subject to WHO's terms and attribution requirements (**CC BY-NC-SA 3.0 IGO**; see [`DATA_LICENSE.md`](DATA_LICENSE.md)).
