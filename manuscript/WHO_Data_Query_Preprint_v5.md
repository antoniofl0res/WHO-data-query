*Research Article — Preprint Draft (v5)*

# Optimizing AI-assisted retrieval and analysis of scattered World Health Organization global health data (`who-data-query`): a three-arm evaluation across thirty epidemiological tasks

**Author:** Antonio Flores *(Affiliation and ORCID iD to be inserted prior to submission)*  
**Date:** December 2026  
**Code and reproducibility archive:** `who-data-query` (MIT License for retrieval utility and evaluation scripts; persistent Zenodo archival DOI to be minted prior to submission; raw WHO datasets are **not** redistributed and remain subject to WHO CC BY-NC-SA 3.0 IGO attribution)

---

## Abstract

**Background:** World Health Organization (WHO) public repositories contain extensive epidemiological, immunization, tuberculosis, nutrition, and health-systems data, yet published global health research overwhelmingly cites static annual reports rather than direct data downloads. Because WHO datasets are scattered across four independent systems—and because direct API access is not routine practice for most global health professionals—practitioners who turn to standard artificial intelligence (AI) chatbots risk incomplete, outdated, or unverified figures.

**Methods:** We mapped WHO's four open-access public data ecosystems—the Global Health Observatory (GHO; 3,092 indicators), eight specialized programme databases (471 tables), the Global Tuberculosis Programme datasets (6 tables, 693 variables), and the World Health Data Hub (WHDH) COVID-19 archives—and developed `who-data-query`, a lightweight Python retrieval tool requiring no external software installations, paired with structured epidemiological guidance. To separate the value of **bringing live WHO database access to practitioners** from the value of **explicit epidemiological guidance**, we conducted a three-arm paired evaluation across 30 unseen epidemiological tasks spanning all four WHO ecosystems and out-of-scope boundary requests, tested in triplicate across three AI model tiers (*N* = 810 runs; 270 per model): a low-cost API model (`DeepSeek-V4.1-Flash`), an open-weight model suitable for local hosting (`GLM-5.2`), and a frontier commercial model (`Gemini Hydrogen`). The three arms were: **Arm 1 (Standard AI Chatbot)** without Python or WHO database access (representing routine browser chat); **Arm 2 (Unguided Database Access)** with raw Python and live WHO server access but no epidemiological guide; and **Arm 3 (Guided Epidemiological Tool, `who-data-query`)** combining the retrieval utility and epidemiological guide. Primary pooled inference used a paired 30-task sign-flip permutation test (200,000 random permutations) on the model-averaged task pass rate, and per-model exact McNemar tests (*n* = 30 tasks) are reported with Holm-Bonferroni multiplicity adjustment.

**Results:** Compared with a **Standard AI Chatbot (Arm 1)**, `who-data-query` (Arm 3) increased the pooled model-averaged pass rate from 3.0% (8/270 runs) to 85.2% (230/270 runs; **+82.2 percentage points [pp]**; 30-task permutation ***p* = $5.0 \times 10^{-6}$**), lifting query-level validity ($\ge 2/3$ valid replicates) from **3.3% (1/30)** on all three models to **73.3% (22/30)** on `DeepSeek-V4.1-Flash` (Holm-adjusted *p* = $2.0 \times 10^{-6}$), **93.3% (28/30)** on `GLM-5.2` (Holm *p* < $10^{-6}$), and **93.3% (28/30)** on `Gemini Hydrogen` (Holm *p* < $10^{-6}$), while 3-of-3 reproducibility rose from **0.0% (0/30)** to **63.3–86.7%**. Compared with **Unguided Database Access (Arm 2)**, `who-data-query` increased the pooled pass rate from 54.1% (146/270) to 85.2% (230/270; **+31.1 pp**; *p* = $5.0 \times 10^{-6}$): lifting `DeepSeek-V4.1-Flash` from 26.7% to 73.3% (+46.7 pp; Holm *p* = 0.00061) and `GLM-5.2` from 43.3% to 93.3% (+50.0 pp; Holm *p* = 0.00037), while cutting median retrieval time by 16.0% and 50.9%, respectively. On `Gemini Hydrogen`, Arms 2 and 3 both achieved 93.3% (28/30) validity: Arm 2 failed the COVID-19 reporting-cadence task (0/3 replicates), whereas Arm 3 passed it (3/3) but appropriately abstained on a regional rate-averaging task (0/3) under `who-data-query`'s explicit safeguard against unweighted averaging of country-level rates. Sensitivity analyses excluding the reporting-cadence task (+29.1 pp, *p* = $1.0 \times 10^{-5}$), the rate-averaging task (+33.0 pp, *p* = $5.0 \times 10^{-6}$), or both (+31.0 pp, *p* = $5.0 \times 10^{-6}$) confirmed robustness.

**Conclusions:** Bringing direct WHO API access together with structured epidemiological guidance (`who-data-query`) transforms AI assistants from near-zero reliability in standard chatbot use (3.3%) into reproducible analytical tools (73.3–93.3%), while delivering +46.7 to +50.0 percentage-point gains even beyond raw API/Python access on accessible and open-weight models.

**Keywords:** World Health Organization; global health data; artificial intelligence; epidemiological surveillance; reproducibility; health information systems; GATHER; TRIPOD-LLM

---

## Introduction

Global health researchers, ministries of health, and humanitarian agencies depend on World Health Organization (WHO) statistics to track disease burden, monitor immunization coverage, evaluate tuberculosis control, and advance WHO's Fourteenth General Programme of Work (GPW 14, 2025–2028) [1,2,17]. Beneath WHO's public web dashboards lies an open-access ecosystem spanning four separate data systems: 3,092 Global Health Observatory (GHO) indicators [1], eight specialized programme databases [2], six Global Tuberculosis Programme tables [3], and World Health Data Hub (WHDH) COVID-19 surveillance archives [4].

In institutional practice, direct programmatic API access is not routine. Ministries of health, national disease programmes, and NGOs typically rely on manual dashboard exports, DHIS2 integrations, WHO Country Office requests, or local Stata/R/Excel standard operating procedures. Existing open-source R packages—`rgho` [6], `getTBinR` [7], WHO's GPW 13 suite (`ghost`, `xmart4`, `whoville`) [15], and CRAN's `DSIR` [16]—offer programmatic access for R users, yet remain specialized by ecosystem or programming workflow.

To examine how frequently direct WHO programmatic interfaces are *explicitly documented* in peer-reviewed literature, we conducted a reproducible Europe PMC audit on 19 December 2026 [5] (noting that citation counts reflect explicit attribution rather than unreported downloads). Flagship portals and reports appeared in thousands of records—"Global Health Observatory" in 2,306 records (1,763 in 2020–2026), "Global Tuberculosis Report" or "Global Tuberculosis Programme" in 2,595 records (1,993 in 2020–2026), and "WUENIC" immunization estimates in 384 records (336 in 2020–2026)—whereas explicit mentions of direct interfaces and packages appeared in single digits (3 raw hits for `ghoapi`, 3 for `extranet.who.int/tme`, 2 for `rgho`, and 0 for `getTBinR`, with ambiguous small-count terms such as `"xMart"` and `"whoville"` requiring manual screening).

As Patel and colleagues emphasized in *PLOS Global Public Health*, technical benchmark performance alone does not guarantee population-health utility [10]. In day-to-day practice, when a non-developer practitioner asks a **standard AI chatbot** for WHO statistics without API tooling, the chatbot cannot inspect live WHO databases and must abstain or risk fabrication. Conversely, even if an AI assistant *is* given raw Python and internet access to WHO's scattered portals, differing country codes, overlapping immunization revisions, hidden severity strata, and shifting reporting cadences still cause silent errors.

To bring reliable programmatic WHO retrieval to public health practice, we developed `who-data-query`—combining a standalone Python retrieval utility (zero third-party package dependencies) with structured epidemiological guidance. Following applicable principles from GATHER [11], TRIPOD-LLM [12], CHART [13], and FAIR4RS [14], we evaluate a **three-arm study design** across 30 unseen epidemiological tasks and three AI model families (*N* = 810 runs), measuring both the **real-world gain over standard AI chatbots** (Arm 1 → Arm 3) and the **incremental value of epidemiological guidance beyond raw API/Python access** (Arm 2 → Arm 3).

---

## Methods

### Mapping WHO's four public data ecosystems and epistemic provenance

On 19 December 2026 (WHO URLs accessed `2026-12-19` unless noted), we mapped WHO's four open-access public data ecosystems (Table 1): (1) the **Global Health Observatory (GHO)** (3,092 indicators) [1]; (2) **eight specialized WHO programme databases** (471 tables across World Health Statistics/GHE, WUENIC immunization, influenza virology, master country registry, essential health-service pulse surveys, maternal/child health, nutrition, and neglected tropical diseases) [2]; (3) the **Global Tuberculosis Programme** tables (6 datasets, 693 variables) [3]; and (4) **WHDH COVID-19 archives** (summary table, weekly/daily time series, and vaccination uptake) [4].

These systems combine **modelled WHO/inter-agency estimates**—such as Global Health Estimates, UN IGME mortality, WHO TB burden estimates, and WUENIC immunization coverage (which retroactively revise entire series when UN World Population Prospects denominators update [18])—with **empirical country-reported surveillance data** (TB notifications, administrative vaccine coverage, weekly COVID-19 reports). WHO's six regions (`AFR`, `AMR`, `EMR`, `EUR`, `SEAR`, `WPR`) also differ from UN SDG and World Bank regional groupings, and crude `TOTAL` mortality rates should not be compared across countries with differing age structures without age standardization.

### Design of `who-data-query`

`who-data-query` pairs a self-contained Python retrieval utility (using only Python's built-in standard library, with no extra package installations required, though internet connectivity, access to WHO's public servers, and external AI model access remain necessary) with structured epidemiological routing rules (**Figure 1**; filenames in *Code and data availability*). It enforces four domain safeguards:

1. **Automated stratification checks and country-code harmonization:** Checks whether GHO indicators are disaggregated by sex, age, residence, or severity to prevent blank tables or double-counting; harmonizes ISO-3, ISO-2, UN M49 numeric codes, and country names using WHO's master country registry (`REFMART`). Any locally computed regional summary is restricted strictly to **verified additive counts with complete country coverage**—explicitly prohibiting unweighted averaging of rates or proportions and naive pooling of uncertainty intervals.
2. **Authoritative programme routing:** Routes to the primary programme dataset whenever a cross-cutting GHO indicator omits a country (e.g., India TB incidence) or lacks programme detail (e.g., MDR-TB treatment cohorts, national TB budgets).
3. **Revision currency and reporting-cadence disclosure:** Keeps only the latest WUENIC revision year on immunization tables and mandates reporting exact cutoff dates and weekly-versus-daily schedules on WHDH COVID-19 feeds following WHO's August 2023 transition away from mandatory daily reporting [19] (exact field names in Table 1 footnote).
4. **Statistical and source-boundary fidelity:** Preserves published 95% uncertainty intervals, reports categorical policy responses verbatim without numeric averaging, and abstains cleanly when requests fall outside WHO's public feeds (individual-level ICD-9/ICD-10 vital-registration microdata in the WHO Mortality Database; external IHME Global Burden of Disease estimates).

### Three-arm paired evaluation across 30 tasks

After confirming six initial validation checks, we evaluated **all 30 unseen epidemiological tasks** (`H01–H30`; full prompts and grading criteria in **Supplementary Appendix S1**, per-task outcomes in **Supplementary Appendix S2**) spanning all four WHO data ecosystems:
- **Global Health Observatory (10 tasks):** age- and sex-specific life expectancy, road traffic deaths, malaria deaths, NCD premature mortality, health workforce density, catastrophic health expenditure, pulse surveys, sanitation, and Triple Billion counts.
- **Specialized WHO programme databases via xMart4 (9 tasks):** `WIISE`/WUENIC immunization coverage (`PCV3`, `Hib3`, `MCV2`), `FLUMART` influenza virology, `DATA_` multi-indicator and Triple Billion series, `MNCAH` adolescent mortality, `NUTRITION` childhood anaemia, `NTD` elimination status, and `SCORE` health data capacity.
- **Global TB Programme (5 tasks):** TB burden estimates, case notifications, MDR-TB treatment outcomes, programme budgets, and indicator dictionary definitions.
- **WHDH COVID-19 archives (3 tasks):** cumulative country summaries, daily versus weekly death peaks, and booster uptake.
- **Cross-ecosystem & analytical safeguards (2 tasks):** a multi-source Kenya epidemiological profile and locally computed additive regional aggregation (`H29`).
- **Out-of-scope boundary check (1 task):** microdata and IHME DALY requests requiring explicit abstention (`H30`).

We compared three paired arms using identical questions and reporting rules (mirroring real-world practice):
1. **Arm 1 — Standard AI Chatbot (no live WHO data):** A single-prompt, text-only conversational interface with no code-execution environment or live WHO database access, instructed to provide verified WHO figures or abstain cleanly rather than fabricate.
2. **Arm 2 — Unguided Database Access (raw Python + live WHO data):** Provided standard Python and live internet access to query WHO's public servers directly, without epidemiological SOPs (`who-data-query`).
3. **Arm 3 — Guided Epidemiological Tool (`who-data-query`):** Provided the same Python environment plus the `who-data-query` retrieval utility and epidemiological guide.

All arms were blinded to the reference snapshots (anchored `2026-12-19 UTC` with cryptographic SHA-256 checksum verification) and automated scoring scripts. Three distinct AI model families were evaluated in balanced triplicate across all 30 tasks and 3 arms (**30 tasks × 3 arms × 3 replicates × 3 models = 810 total runs; 270 per model**): `DeepSeek-V4.1-Flash` (low-cost commercial API), `GLM-5.2` (open-weight model, MIT license), and `Gemini Hydrogen` (frontier commercial model). Automated grading required multi-row numeric agreement (0.1% or 0.05 for rates; 0.1% or 1.0 for counts), intact 95% uncertainty intervals, demographic completeness, verbatim policy text, revision-year/cutoff disclosure, and explicit abstention on the out-of-scope boundary task (`H30`).

### Statistical analysis

Proportions are reported with 95% Wilson score confidence intervals [8]. Primary pooled inference across the 30 independent tasks used a **paired 30-task sign-flip permutation test** (200,000 random sign-flip permutations; resolution floor $p = 5.0 \times 10^{-6}$ when zero permutations exceed the observed statistic) on the model-averaged paired difference for both contrasts (Arm 3 vs. Arm 1, and Arm 3 vs. Arm 2). Per-model **query-level exact two-sided McNemar tests** [9] (*n* = 30 tasks per model; endpoints: query-level validity [$\ge 2/3$ valid] and complete 3-of-3 reproducibility) are reported with **raw** and **Holm-Bonferroni–adjusted *p*-values** across all 6 tests per contrast [20]. Replicate-level counts (*n* = 90 per arm; *n* = 270 pooled) are reported strictly as descriptive summaries. Right-skewed retrieval durations are summarized using **medians and interquartile ranges (IQRs)**.

---

## Results

### Navigating WHO's four scattered data ecosystems

All 36 anchored WHO snapshot queries resolved on `2026-12-19`, and all six initial validation checks passed live numeric verification. Mapping the four ecosystems identified five practical navigational hurdles addressed by `who-data-query` (Table 1; exact technical identifiers in the Table 1 footnote): (1) GHO tuberculosis incidence omits India, omitting roughly one-quarter of global burden unless routed to the Global TB Programme estimates table; (2) one immunization summary view stopped updating in July 2024 while the primary table already held 2025 WUENIC revisions and coded DTP3 as `DTPCV3`; (3) childhood anaemia counts conceal overlapping severity groups (mild, moderate, severe) without disaggregation metadata, whereas applying a standard "both sexes" filter returns zero rows for unstratified HIV, TB, or malaria indicators; (4) country and time keys conflict across ISO-3, ISO-2, UN numeric codes, text-formatted years, ISO weeks, and uncoded country names; and (5) WHDH COVID-19 vaccination uptake remains frozen in 2023 while the main time-series file shifted to **weekly** totals after WHO's August 2023 reporting transition [19], with true **daily** counts stored in a separate daily archive (so reporting drop-offs must not be read as epidemiological declines).

### Table 1. WHO's four public data ecosystems, epistemic provenance, navigational hurdles, and `who-data-query` safeguards

| WHO data ecosystem | Epistemic provenance & scope | Country & time coding | Navigational hurdle & verified `who-data-query` safeguard |
| :--- | :--- | :--- | :--- |
| **1. Global Health Observatory (GHO)** | Mixed (modelled estimates + country reports); 3,092 indicators | ISO-3, integer year, stratification fields | *Hurdle:* Hidden anaemia severity strata; empty returns on unstratified filters; omits India TB; unavailable WHO portal-level regional aggregation.<br>*Safeguard:* Automatic strata check; TB programme fallback; locally computed sums restricted **strictly to additive counts with complete country coverage** *(no unweighted rate averages or naive pooling of uncertainty intervals)*. |
| **2. Specialized WHO programme databases (×8)** | Modelled (WUENIC, GHE) + surveillance (FluNet, NTD, SCORE); 471 tables | Mixed: UN M49 + text year, ISO-3 variants, ISO weeks | *Hurdle:* Mismatched text vs. numeric year formats; `DTPCV3` code; overlapping WUENIC revisions; WPP denominator drift; summary view lag (`2024-07-15`).<br>*Safeguard:* Master country-registry crosswalk, standardized year filters, keeping only the latest WUENIC revision year. |
| **3. Global TB Programme tables** | Modelled estimates + empirical notifications/cohorts/budgets; 6 datasets (693 vars) | ISO-3, ISO-2, integer year | *Hurdle:* Case-sensitive dataset names; MDR-TB cohorts and budgets absent from GHO.<br>*Safeguard:* Validated dataset routing and primary India TB fallback. |
| **4. WHDH COVID-19 archives** | Empirical reported surveillance (subject to Aug 2023 reporting shift); 3 feeds | Country name (table); ISO-2 (series); ISO-3 (vax) | *Hurdle:* No ISO codes in summary table; vax frozen 2023; weekly vs. daily file split.<br>*Safeguard:* Master country-name matching; mandatory reporting-cutoff date and weekly-vs.-daily schedule disclosure. |

*Technical identifiers: GHO `SpatialDim`, `TimeDim`, `Dim1–Dim3` (`SEX_BTSX`, `SEVERITY_*`); WHO xMart4 OData (`DATA_/RELAY_WHS`, `WIISE/AD_COVERAGES` vs. `MT_AD_COV_LONG`, `FLUMART`, `REFMART`, `SCORE`, `MNCAH`, `NUTRITION`, `NTD`; `ISO_3_CODE`, `CODE`, `isocode`); TB `mdr_coh`; WHDH `WHO-COVID-19-global-data.csv` (weekly) vs. `WHO-COVID-19-global-daily-data.csv` (daily).*

![Figure 1. Structured who-data-query epidemiological retrieval workflow.](Figure1_Workflow.png)

### Three-arm evaluation across 30 tasks (*N* = 810 runs)

Across all 30 tasks and three AI families (Table 2, **Figure 2**), performance followed a clear three-step staircase:

1. **Arm 3 (`who-data-query`) versus Arm 1 (Standard AI Chatbot, no live WHO data):** Without Python or live WHO database access, all three models—including frontier `Gemini Hydrogen`—scored **1/30 (3.3%)** query-level validity and **0/30 (0.0%)** 3-of-3 reproducibility, passing only the out-of-scope boundary task (item `H30`), for which explicit abstention is the required response. Guided retrieval with `who-data-query` increased the pooled model-averaged pass rate from 3.0% (8/270 runs) to 85.2% (230/270 runs; **+82.2 pp**, 30-task permutation ***p* = $5.0 \times 10^{-6}$**): `DeepSeek-V4.1-Flash` rose to **22/30 (73.3%; +70.0 pp, 21 vs. 0, Holm *p* = $2.0 \times 10^{-6}$)**; `GLM-5.2` to **28/30 (93.3%; +90.0 pp, 27 vs. 0, Holm *p* < $10^{-6}$)**; and `Gemini Hydrogen` to **28/30 (93.3%; +90.0 pp, 27 vs. 0, Holm *p* < $10^{-6}$)**. Complete 3-of-3 reproducibility rose from **0.0%** to **63.3–86.7%** (all Holm *p* $\le 4.0 \times 10^{-6}$).
2. **Arm 3 (`who-data-query`) versus Arm 2 (Unguided Database Access):** Granting raw Python and live server access alone was insufficient for `DeepSeek-V4.1-Flash` (**8/30 [26.7%]** validity; **5/30 [16.7%]** 3-of-3) and `GLM-5.2` (**13/30 [43.3%]** validity; **10/30 [33.3%]** 3-of-3). Adding `who-data-query` increased the pooled model-averaged pass rate from 54.1% (146/270) to 85.2% (230/270; **+31.1 pp**, *p* = $5.0 \times 10^{-6}$): **+46.7 pp** on `DeepSeek-V4.1-Flash` (14 vs. 0, Holm *p* = 0.00061; median time 56.9 to 47.8 s, **−16.0%**) and **+50.0 pp** on `GLM-5.2` (15 vs. 0, Holm *p* = 0.00037; median time 59.5 to 29.2 s, **−50.9%**).
3. **Frontier ceiling and sensitivity to reporting-cadence and aggregation tasks (`Gemini Hydrogen`):** On `Gemini Hydrogen`, Arms 2 and 3 both achieved **28/30 (93.3%)** query-level validity and **26/30 (86.7%)** 3-of-3 reproducibility (median duration 30.5 s vs. 35.9 s). Arm 2 failed the COVID-19 reporting-cadence task (item `H26`, 0/3 replicates) because it retrieved daily rather than weekly archive counts, whereas Arm 3 passed `H26` (3/3 replicates) and **appropriately abstained across all 3 replicates on the regional rate-averaging task (item `H29`, 0/3)** because `who-data-query` prohibits unweighted averaging of country-level rates and instead directs analysts to official WHO regional estimates. In pooled sensitivity analyses comparing Arm 3 with Arm 2, excluding `H26` (*n* = 29 tasks) yielded **+29.1 pp** (*p* = $1.0 \times 10^{-5}$); excluding `H29` (*n* = 29) yielded **+33.0 pp** (*p* = $5.0 \times 10^{-6}$); and excluding both (*n* = 28) yielded **+31.0 pp** (*p* = $5.0 \times 10^{-6}$).

### Table 2. Three-arm paired evaluation across three AI model families (*N* = 810 runs; 30 unseen epidemiological tasks × 3 replicates per arm)

| AI model (accessibility & licensing tier) | Study arm | Query-level validity ($\ge 2/3$ runs), *n*/30 (%, 95% Wilson CI) | Complete 3-of-3 reproducibility, *n*/30 (%, 95% Wilson CI) | Replicate-level pass rate, *n*/90 (%)* | Median duration, s (IQR)‡ | Exact McNemar vs. Arm 3 (raw / Holm-Bonferroni†) |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`DeepSeek-V4.1-Flash`** *(Low-cost API)* | Arm 1: Standard AI Chatbot (no live WHO data) | 1/30 (3.3%, 0.6–16.7%) | 0/30 (0.0%, 0.0–11.4%) | 2/90 (2.2%) | 2.4 (2.0–2.9) | Validity: **+70.0 pp** (21 vs. 0, *p* = $9.5 \times 10^{-7}$ / $2.0 \times 10^{-6}$)<br>3-of-3 reproducibility: **+63.3 pp** (19 vs. 0, *p* = $3.8 \times 10^{-6}$ / $4.0 \times 10^{-6}$) |
| **`DeepSeek-V4.1-Flash`** *(Low-cost API)* | Arm 2: Unguided Database Access (raw Python + live WHO data) | 8/30 (26.7%, 14.2–44.4%) | 5/30 (16.7%, 7.3–33.6%) | 24/90 (26.7%) | 56.9 (44.3–78.4) | Validity: **+46.7 pp** (14 vs. 0, *p* = 0.00012 / 0.00061)<br>3-of-3 reproducibility: **+46.7 pp** (14 vs. 0, *p* = 0.00012 / 0.00061) |
| **`DeepSeek-V4.1-Flash`** *(Low-cost API)* | Arm 3: Guided Epidemiological Tool (`who-data-query`) | **22/30 (73.3%, 55.6–85.8%)** | **19/30 (63.3%, 45.5–78.1%)** | **67/90 (74.4%)** | 47.8 (32.4–62.8) *(−16.0% vs. Arm 2)* | — (Index intervention) |
| **`GLM-5.2`** *(Open-weight model, MIT)* | Arm 1: Standard AI Chatbot (no live WHO data) | 1/30 (3.3%, 0.6–16.7%) | 0/30 (0.0%, 0.0–11.4%) | 4/90 (4.4%) | 6.0 (5.4–7.2) | Validity: **+90.0 pp** (27 vs. 0, *p* = $1.5 \times 10^{-8}$ / $< 10^{-6}$)<br>3-of-3 reproducibility: **+76.7 pp** (23 vs. 0, *p* = $2.4 \times 10^{-7}$ / $1.0 \times 10^{-6}$) |
| **`GLM-5.2`** *(Open-weight model, MIT)* | Arm 2: Unguided Database Access (raw Python + live WHO data) | 13/30 (43.3%, 27.4–60.8%) | 10/30 (33.3%, 19.2–51.2%) | 39/90 (43.3%) | 59.5 (33.5–72.8) | Validity: **+50.0 pp** (15 vs. 0, *p* = $6.1 \times 10^{-5}$ / 0.00037)<br>3-of-3 reproducibility: **+43.3 pp** (13 vs. 0, *p* = 0.00024 / 0.00073) |
| **`GLM-5.2`** *(Open-weight model, MIT)* | Arm 3: Guided Epidemiological Tool (`who-data-query`) | **28/30 (93.3%, 78.7–98.2%)** | **23/30 (76.7%, 59.1–88.2%)** | **80/90 (88.9%)** | **29.2 (19.6–53.0)** *(−50.9% vs. Arm 2)* | — (Index intervention) |
| **`Gemini Hydrogen`** *(Frontier commercial)* | Arm 1: Standard AI Chatbot (no live WHO data) | 1/30 (3.3%, 0.6–16.7%) | 0/30 (0.0%, 0.0–11.4%) | 2/90 (2.2%) | 3.0 (3.0–3.0) | Validity: **+90.0 pp** (27 vs. 0, *p* = $1.5 \times 10^{-8}$ / $< 10^{-6}$)<br>3-of-3 reproducibility: **+86.7 pp** (26 vs. 0, *p* = $3.0 \times 10^{-8}$ / $< 10^{-6}$) |
| **`Gemini Hydrogen`** *(Frontier commercial)* | Arm 2: Unguided Database Access (raw Python + live WHO data) | 28/30 (93.3%, 78.7–98.2%)§ | 26/30 (86.7%, 70.3–94.7%)§ | 83/90 (92.2%)§ | 30.5 (18.5–60.0) | Validity: 0.0 pp (2 vs. 2, *p* = 1.000 / 1.000)<br>3-of-3 reproducibility: 0.0 pp (1 vs. 1, *p* = 1.000 / 1.000) |
| **`Gemini Hydrogen`** *(Frontier commercial)* | Arm 3: Guided Epidemiological Tool (`who-data-query`) | **28/30 (93.3%, 78.7–98.2%)** | **26/30 (86.7%, 70.3–94.7%)** | **83/90 (92.2%)** | 35.9 (17.5–73.0) *(+17.7% vs. Arm 2)* | — (Index intervention) |
| **Primary pooled inference (*n* = 30 tasks)** | Arm 3 vs. Arm 1 (Real-world gain)<br>Arm 3 vs. Arm 2 (Guidance gain) | — | — | 8/270 (3.0%) → **230/270 (85.2%)**<br>146/270 (54.1%) → **230/270 (85.2%)** | — | **+82.2 pp**; 30-task permutation ***p* = $5.0 \times 10^{-6}$**<br>**+31.1 pp**; 30-task permutation ***p* = $5.0 \times 10^{-6}$** |

*\*Descriptive replicate-level counts. †pp, percentage points; Holm-Bonferroni across 6 per-model tests per contrast; parentheses show discordant task pairs (Arm 3 pass / comparator fail vs. comparator pass / Arm 3 fail). ‡Arm 1 durations reflect single-prompt text generation without live WHO queries. §Arm 2 missed `H26` (0/3); Arm 3 passed `H26` (3/3) and abstained on `H29` (0/3). Complete per-task results across all 30 tasks are reported in Supplementary Appendix S2.*

![Figure 2. Three-arm paired evaluation across 30 epidemiological tasks: (A) per-model query-level validity and (B) pooled pass rates across arms (N = 810 runs).](Figure2_Three_Arm_Results.png)

### Table 3. Practical deployment requirements and equity boundaries for resource-constrained and ministry-of-health settings

| Operational dimension | Requirement / constraint | Practical implication for LMIC & ministry teams |
| :--- | :--- | :--- |
| **Local software footprint** | Standard Python (≥ 3.9) with no extra package installs required | Minimal workstation barrier; runs on standard institutional laptops without admin package installs. |
| **Network & firewall access** | Direct internet access from Python to WHO's public servers (GHO, xMart4, Global TB Programme, WHDH) | Corporate or ministry firewalls blocking Python HTTP requests may require IT allow-listing or proxy configuration *(hosts: `ghoapi.azureedge.net`, `xmart-api-public.who.int`, `extranet.who.int`, Azure blob storage)*. |
| **AI execution & billing** | Code-capable AI assistant; paid per-query API billing (USD/FX) unless hosted locally (`GLM-5.2`) | Excludes free browser-only chat tiers; API billing and foreign-exchange restrictions constrain routine ministry uptake.* |
| **Data governance & language** | Prompts routed to external cloud AI providers; English-language data-dictionary guide and indicator labels | Institutional policies may restrict external cloud routing of internal analytical workflows; non-English teams face added prompt-translation friction. |

*\*Note: Token usage was recorded directly for Arm 1 single-prompt interactions, whereas multi-step analytical sessions in Arms 2 and 3 did not log cumulative token counts.*

---

## Discussion

Public global health repositories achieve their full value when epidemiologists, clinicians, and policy analysts can retrieve and combine programme-level data reliably without hidden gaps. Our three-arm evaluation across 30 unseen tasks (*N* = 810 runs) demonstrates why **both direct WHO API access and structured epidemiological guidance are essential**: in routine browser-style chatbot use without API tooling (Arm 1), all three AI families achieved just 3.3% validity—cleanly abstaining rather than guessing, or failing verification—whereas `who-data-query` (Arm 3) lifted validity to **73.3–93.3%** (+82.2 pp pooled, *p* = $5.0 \times 10^{-6}$).

Crucially, Arm 2 proves this gain is not merely "giving an AI internet access." Even when provided live Python and direct access to WHO endpoints, unguided `DeepSeek-V4.1-Flash` (26.7%) and `GLM-5.2` (43.3%) struggled across WHO's scattered programme databases, while `who-data-query` lifted them by **+46.7 to +50.0 percentage points** (Holm-adjusted *p* $\le 0.00061$) to match frontier commercial performance (`GLM-5.2` 93.3% vs. `Gemini Hydrogen` 93.3%). At the same time, **cross-tier model convergence must not be conflated with real-world deployment equity** [10]: Table 3 highlights API billing, foreign-exchange, IT firewall, and English-language barriers that ministries still face. Positioning `who-data-query` alongside institutional SOPs—R (`DSIR`, `rgho`, `getTBinR`, GPW 13 packages), Stata, and dashboard exports—offers a practical bridge for routine public health workflows.

### Limitations

Four limitations apply. First, live WHO repositories evolve continuously, and our anchored snapshots (`2026-12-19`) represent a cross-sectional reference standard requiring periodic re-validation. Second, this evaluation covers open-access public feeds and excludes access-controlled or separately governed WHO registries (individual-level ICD-9/ICD-10 vital-registration microdata in the WHO Mortality Database; ICTRP clinical trials). Third, Arm 1 evaluated pure text-only chatbots without generic web-search plugins; future work could compare generic web search against structured API retrieval. Fourth, because `who-data-query` was evaluated as an integrated workflow combining written epidemiological rules with a Python retrieval utility, these findings apply to code-capable AI systems and do not isolate the standalone effect of the written guidance from the retrieval script.

---

## Declarations, Licensing, and Governance

- **Licensing, data governance, and WHO non-endorsement:** Original code and evaluation scripts (`who_query.py`, `score.py`, `make_figures.py`) are licensed under the **MIT License**. Raw WHO datasets are **not redistributed**. Structured epidemiological guidance documents derived from WHO schema documentation may be subject to WHO **CC BY-NC-SA 3.0 IGO** terms (including **NonCommercial [NC]** and **ShareAlike [SA]** obligations). This work is an independent academic evaluation and is **not endorsed by, affiliated with, or sponsored by the World Health Organization**.
- **Author contributions (CRediT) & funding:** *AF: Conceptualization, Methodology, Software, Formal analysis, Writing – original draft, Writing – review & editing. Funding, ICMJE competing interests, ORCID iD, and persistent Zenodo DOI to be finalized prior to submission.*
- **Ethics statement:** No human participants, patient records, or identifiable data were used; only publicly available aggregate WHO repositories were queried (institutional ethics exemption applies).
- **AI-use disclosure:** The three evaluated AI models are the subjects of this empirical study. AI coding and editorial assistants were also used during manuscript drafting, code verification, and editorial review; all quantitative analyses, scripts, references, and final manuscript text were verified and approved by the author.
- **Author reflexivity & inclusivity:** This study was conducted by a single author; across 30 tasks, countries span Latin America, Sub-Saharan Africa, South Asia, and Southeast Asia, though small island developing states (SIDS), fragile settings, and wealth/rural-urban equity stratifiers remain under-represented. An inclusivity-in-global-research checklist and SAGER note (sex disaggregation applies where WHO indicators stratify by `SEX`) will accompany submission.

---

## References

1. World Health Organization. Global Health Observatory (GHO) OData API. Geneva: WHO; [cited 2026-12-19]. Available from: https://www.who.int/data/gho/info/gho-odata-api
2. World Health Organization. World Health Data Hub and xMart4 Public OData APIs (`DATA_`, `WIISE`, `FLUMART`, `REFMART`, `SCORE`, `MNCAH`, `NUTRITION`, `NTD`). Geneva: WHO; [cited 2026-12-19]. Available from: https://data.who.int/
3. World Health Organization. Global Tuberculosis Programme: TB data CSV downloads. Geneva: WHO; [cited 2026-12-19]. Available from: https://www.who.int/teams/global-tuberculosis-programme/data
4. World Health Organization. WHO COVID-19 dashboard data feeds (World Health Data Hub). Geneva: WHO; [cited 2026-12-19]. Available from: https://data.who.int/dashboards/covid19/data
5. Ferguson C, Araújo D, Faulk L, Gou Y, Hamelers A, Huang Z, et al. Europe PMC in 2020. *Nucleic Acids Res*. 2021;49(D1):D1507–D1514.
6. Pierucci K. `rgho`: Access WHO Global Health Observatory data from R. CRAN; 2024 [cited 2026-12-19]. Available from: https://cran.r-project.org/package=rgho
7. Abbott S. `getTBinR`: Access and summarise World Health Organization tuberculosis data. *J Open Source Softw*. 2019;4(34):1260.
8. Wilson EB. Probable inference, the law of succession, and statistical inference. *J Am Stat Assoc*. 1927;22(158):209–212.
9. McNemar Q. Note on the sampling error of the difference between correlated proportions or percentages. *Psychometrika*. 1947;12(2):153–157.
10. Patel MS, Nanyonjo J, Mehta P, Friedman A, Celi LA. Before you build: Seven misconceptions health AI developers must confront in Global Public Health. *PLOS Glob Public Health*. 2026 Dec 9.
11. Stevens GA, Alkema L, Black RE, et al.; The GATHER Working Group. Guidelines for Accurate and Transparent Health Estimates Reporting: the GATHER statement. *Lancet*. 2016;388(10062):e19–e23. doi:10.1016/S0140-6736(16)30388-9.
12. Gallifant J, Afshar M, Ameen S, et al. The TRIPOD-LLM reporting guideline for studies using large language models. *Nat Med*. 2025;31(1):60–69. doi:10.1038/s41591-024-03425-5.
13. Chatbot Assessment Reporting Tool (CHART) Collaborative. The CHART Statement. *Ann Fam Med*. 2025. doi:10.1370/afm.250386; *Artif Intell Med*. 2025. doi:10.1016/j.artmed.2025.103222. Explanation and elaboration: *BMJ*. 2025. doi:10.1136/bmj-2024-083305.
14. Barker M, Chue Hong NP, Katz DS, et al. Introducing the FAIR Principles for research software. *Sci Data*. 2022;9:622. doi:10.1038/s41597-022-01710-x.
15. World Health Organization, Division of Data, Analytics and Delivery for Impact (GPW 13). `ghost`, `xmart4`, and `whoville` R packages. GitHub (`gpw13`); [cited 2026-12-20]. Available from: https://github.com/gpw13
16. `DSIR`: Data Science Infrastructure for Global Health. Comprehensive R Archive Network (CRAN); [cited 2026-12-20].
17. World Health Organization. Fourteenth General Programme of Work (GPW 14), 2025–2028. Geneva: WHO; [cited 2026-12-20]. Available from: https://www.who.int/about/what-we-do/general-programme-work
18. World Health Organization, UNICEF. WHO and UNICEF Estimates of National Immunization Coverage (WUENIC): methodology and World Population Prospects denominators. Geneva: WHO; [cited 2026-12-20].
19. World Health Organization. Transition from daily to weekly COVID-19 reporting (August 2023). Geneva: WHO; [cited 2026-12-20]. Available from: https://data.who.int/dashboards/covid19/data
20. Holm S. A simple sequentially rejective multiple test procedure. *Scand J Stat*. 1979;6(2):65–70.
