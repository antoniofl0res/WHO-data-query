# Table 1 (Draft): Atlas of Public WHO Epidemiological & Health-Systems Data Backplanes and Bibliometric Visibility

*Audit anchor UTC:* `2026-12-19T18:59:38+00:00`  
*Sources:* Europe PMC REST API (`https://www.ebi.ac.uk/europepmc/webservices/rest/search`) and OpenAlex Works API (`https://api.openalex.org/works`). Exact boolean query strings archived in [`../analysis/output/bibliometric_audit.json`](../analysis/output/bibliometric_audit.json).

> **Important QA note on raw hit counts:** Title spot-checks of small-count ambiguous terms revealed false positives in raw keyword hits (e.g., `"xMart"` matched *"Inno-Xmart venous stent system"*; `"whoville"` matched film/storytelling titles). Final manuscript counts should apply manual title/abstract relevance screening for all terms below 100 hits and report both raw and verified-WHO counts.

## Part A: Four Unauthenticated WHO Backplanes

| Backplane | Base Endpoint / Protocol | Public Scope & Scale | Key Join Keys & Cadence | Verified Live Safeguards (Dec 2026) |
| :--- | :--- | :--- | :--- | :--- |
| **1. Global Health Observatory (GHO)** | `https://ghoapi.azureedge.net/api/` (OData v4 JSON) | 3,092 indicator EntitySets + 5 catalog tables (mortality, NCDs, HIV/TB/malaria, workforce, UHC, qualitative policies) | ISO-3 (`SpatialDim`), `TimeDim` (int), `Dim1–Dim3` (sex, age, severity, residence); annual | `Dim1` varies (`SEX_BTSX` vs `null` vs `SEVERITY_*` on `NUTRITION_ANAEMIA_CHILDREN_NUM`); `MDG_0000000020` still omits `IND` (0 rows); `/api/Region`, `$apply`, `$count` broken/unsupported |
| **2. WHO xMart4 Public Marts** | `https://xmart-api-public.who.int/{MART}/` (OData v4 JSON) | 8 verified marts (`DATA_`, `WIISE`, `FLUMART`, `REFMART`, `SCORE`, `MNCAH`, `NUTRITION`, `NTD`); 471 documented EntitySets | Mixed: UN M49 + string `DIM_TIME` in `DATA_`; ISO-3 `COUNTRY` in `WIISE/AD_COVERAGES` vs `CODE` in `MT_AD_COV_LONG`; `isocode` in `SCORE/PULSE_EHS`; weekly ISO weeks in `FLUMART` | `MT_AD_COV_LONG` uses `CODE` (not `ISO_3_CODE`) and shows `Sys_CommitDateUtc` `2024-07-15` while `AD_COVERAGES` holds `REVISION_YEAR=2025` — prefer `AD_COVERAGES` + `max(REVISION_YEAR)` |
| **3. Global TB Programme CSV API** | `https://extranet.who.int/tme/generateCSV.asp?ds={ds}` (CSV) | 6 datasets (`dictionary` [693 variables], `estimates`, `notifications`, `outcomes`, `budget`, `policies`) | ISO-3 (`iso3`), ISO-2 (`iso2`), `year` (int); annual | Primary authoritative source & fallback when GHO `MDG_0000000020` omits `IND`; `ds=` is case-sensitive |
| **4. WHDH COVID-19 Feeds** | `https://srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/` (CSV) | `table` (summary), `daily` (time series), `vaccination` (uptake) | `table`: country `Name` only; `daily`: ISO-2 `Country_code`; `vaccination`: `ISO3` | Mixed freshness as of Dec 2026: `vaccination` frozen in 2023 (`2023-06-30` to `2023-12-29`), whereas `daily` updates through `2026-11-29` |

## Part B: Bibliometric Visibility Audit (Raw API Counts, Pending Manual Screening on Ambiguous Terms)

| Group | Resource / Term | Europe PMC (all) | Europe PMC (2020–2026) | OpenAlex (all) | Screening Flag |
| :--- | :--- | ---: | ---: | ---: | :--- |
| Headline portals & reports | Global Health Observatory | 2,306 | 1,763 | 20,860 | Exact match to blueprint baseline (`2,306`) |
| Headline portals & reports | Global Tuberculosis Report / Programme | 2,595 | 1,993 | 47,053 | Exact match to blueprint baseline (`2,595`) |
| Headline portals & reports | World Health Statistics (WHO) | 1,748 | 492 | 32,456 | Broad phrase; verify WHO attribution sample |
| Headline portals & reports | Global Health Estimates (WHO) | 988 | 778 | 26,389 | Broad phrase; verify WHO attribution sample |
| Headline portals & reports | WUENIC immunization estimates | 384 | 336 | 957 | High specificity acronym |
| Specialized vertical marts | FluNet / FLUMART | 659 | 394 | 1,710 | Higher than blueprint `439` (includes `"FLUMART"` / unquoted updates) |
| Specialized vertical marts | WIISE immunization portal | 32 | 30 | 650 | Spot-check OpenAlex false positives |
| Specialized vertical marts | Nutrition Landscape Information System (NLIS) | 32 | 15 | 1,588 | High specificity phrase |
| Specialized vertical marts | WHO World Health Data Hub | 6 | 6 | 19 | Very low visibility; manually screen all |
| Specialized vertical marts | WHO xMart / xMart4 | 11 | 11 | 111 | **False positives confirmed** (e.g. *Inno-Xmart stent*) — screen all |
| Programmatic APIs | GHO OData API | 3 | 3 | 17 | Very low visibility; manually screen all |
| Programmatic APIs | WHO Global TB CSV API (`extranet.who.int/tme`) | 3 | 2 | 30 | Very low visibility; manually screen all |
| Open-source WHO clients | `rgho` (R package) | 2 | 0 | 190 | Spot-check OpenAlex false positives |
| Open-source WHO clients | `getTBinR` (R package) | 0 | 0 | 3 | Very low visibility |
| Open-source WHO clients | WHO `xmart4` / `ghost` / `whoville` (R packages) | 3 | 3 | 124 | **False positives confirmed** (*whoville* non-WHO hits) — screen all |
