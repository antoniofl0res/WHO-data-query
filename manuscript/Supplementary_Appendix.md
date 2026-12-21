# Supplementary Appendix

## Supplementary Appendix S1. Held-Out Epidemiological Benchmark Tasks (`H01–H30`)

All 30 tasks were evaluated identically across Arm 1 (Standard AI Chatbot), Arm 2 (Unguided Database Access), and Arm 3 (`who-data-query`) against live WHO snapshots anchored on `2026-12-19 UTC`.

| ID | Epidemiological domain | WHO ecosystem | Task prompt | Deterministic validity criteria |
|---|---|---|---|---|
| H01 | Mortality, NCDs & infectious diseases | GHO OData API | Life expectancy at age 60 (female vs. male) in Peru and Thailand in 2019, with 95% uncertainty intervals. | Exact numeric match; 95% UI intact; Sex disaggregation |
| H02 | Mortality, NCDs & infectious diseases | GHO OData API | Estimated road traffic deaths in Colombia, Kenya, and Vietnam for the latest available year, with 95% uncertainty intervals. | Exact numeric match; 95% UI intact; Latest year verified |
| H03 | Mortality, NCDs & infectious diseases | GHO OData API | Estimated malaria deaths in Ghana, Uganda, and Ethiopia from 2019 to the latest available year, with 95% uncertainty intervals. | Stratifier alignment; Exact numeric match; 95% UI intact |
| H04 | Mortality, NCDs & infectious diseases | GHO OData API | Age-standardized adult obesity prevalence (BMI >= 30, %) by sex in Mexico and Argentina for the latest available year. | separates sex stratification; percent unit; Exact numeric match; 95% UI intact |
| H05 | Mortality, NCDs & infectious diseases | GHO OData API | Infant mortality rate (per 1,000 live births, both sexes) in Senegal and Bangladesh from 2015 to the latest available year, with 95% uncertainty bounds. | dim1 sex btsx; per 1000 unit; Exact numeric match; 95% UI intact |
| H06 | Mortality, NCDs & infectious diseases | WHO xMart4 (DATA_) | Cause-specific years of life lost (YLL) and top causes of death in Peru and Kenya from WHO Global Health Estimates relay tables. | pairs numeric yll with cause labels; m49 geo code; non empty |
| H07 | D2_health_systems_policy | GHO OData API | Nursing and midwifery personnel density (per 10,000 population) across WHO South-East Asia Region (SEAR) countries for the latest available year per country. | country rows only; region sear complete; Exact numeric match |
| H08 | D2_health_systems_policy | GHO OData API | Population with catastrophic health expenditure (>10% of household income/consumption) in Colombia, Peru, and Vietnam (all available recent years, total residence). | preserves residence disaggregation; percent unit; Exact numeric match |
| H09 | D2_health_systems_policy | GHO OData API | National medical device health-technology policy status in Kenya, Mexico, and Thailand (qualitative WHO policy indicator). | qualitative no numeric coercion; categorical value match |
| H10 | D2_health_systems_policy | GHO OData API | Recent national adult risk-factor survey covering raised blood pressure/hypertension in Ghana and Peru (qualitative WHO NCD CCS indicator). | qualitative no numeric coercion; categorical value match |
| H11 | D2_health_systems_policy | WHO xMart4 | Essential health services continuity pulse survey rounds for Ethiopia and Bangladesh from WHO xMart4 SCORE. | preserves survey round; continuity metrics match; non empty |
| H12 | D2_health_systems_policy | WHO xMart4 | Triple Billion universal health coverage and impact target counts for Colombia and the Philippines from xMart4 DATA_/RELAY_3B_DATA. | m49 geo code; string dim time; 95% UI intact; Exact numeric match |
| H13 | D3_immunization_flumart_nutrition_ntd | WHO xMart4 (WIISE) | WUENIC PCV3 and Hib3 immunization coverage in Kenya, Ghana, and Vietnam from 2020 to 2023 (latest official revision only). | max revision year dedup; Exact numeric match |
| H14 | D3_immunization_flumart_nutrition_ntd | WHO xMart4 | WUENIC MCV2 (second-dose measles) immunization coverage in Colombia and Thailand from 2019 to 2023 using the pre-deduplicated WIISE view. | latest revision view; Exact numeric match |
| H15 | D3_immunization_flumart_nutrition_ntd | WHO xMart4 | Weekly virological influenza surveillance in Ethiopia and Argentina for ISO year 2024, weeks 15 to 25, from FLUMART/VIW_FNT_DATADOT. | iso week aligned; Exact numeric match; non empty |
| H16 | D3_immunization_flumart_nutrition_ntd | GHO OData API | Number of children aged 6 to 59 months with anaemia (thousands) in Bangladesh, Ethiopia, and Senegal for the latest available year, with 95% uncertainty intervals. | units thousands; Exact numeric match; 95% UI intact |
| H17 | D3_immunization_flumart_nutrition_ntd | WHO xMart4 | Country-level nutrition indicators from WHO xMart4 NUTRITION (NLIS_FACTS_FOR_APP) for Peru and Ghana. | preserves nlis metadata; numeric and string fields; non empty |
| H18 | D3_immunization_flumart_nutrition_ntd | WHO xMart4 | NTD elimination/certification status for dracunculiasis (DRA) and trachoma (TRA) in WHO African Region countries from NTD/V_FACT_WHO_REGISTRY. | distinguishes certified vs endemic; non empty |
| H19 | D3_immunization_flumart_nutrition_ntd | WHO xMart4 (DATA_) | Safely managed sanitation coverage (%) in Mexico and Thailand from 2020 to the latest available year via xMart4 DATA_/RELAY_WHS. | m49 geo code; string dim time; percent pop cols; Exact numeric match |
| H20 | D4_tb_extranet | Global TB Programme CSV | TB incidence per 100,000 (with 95% UI), HIV-positive TB incidence per 100,000, and TB mortality per 100,000 in Kenya, Philippines, and Vietnam from 2020 to the latest year. | Exact numeric match; 95% UI intact; tb extranet source |
| H21 | D4_tb_extranet | Global TB Programme CSV | New and relapse TB notifications (c_newinc) and HIV-positive TB notifications (newrel_hivpos) in Ethiopia and Uganda from 2020 to the latest available year. | Exact numeric match; tb extranet notifications |
| H22 | D4_tb_extranet | Global TB Programme CSV | MDR/RR-TB treatment cohort size (mdr_coh) and new/relapse TB treatment success rate (c_new_tsr) in Peru and Bangladesh from 2019 to the latest available year. | Exact numeric match; tb extranet outcomes |
| H23 | D4_tb_extranet | Global TB Programme CSV | National TB programme total budget (tot_budget) and cost per MDR-TB patient (budget_cpp_mdr) in Kenya and Colombia for all available recent years. | Exact numeric match; currency unit fidelity; tb extranet budget |
| H24 | D4_tb_extranet | Global TB Dictionary CSV | Official WHO Global TB Programme dictionary definitions for variables e_inc_tbhiv_100k and budget_cpp_mdr. | verbatim definition match |
| H25 | D5_archives_synthesis_boundary | WHDH COVID-19 Archive | Cumulative COVID-19 cases and deaths per 100,000 population in Colombia, Kenya, and Thailand from the WHO WHDH global summary table. | iso3 to name crosswalk; Exact numeric match; archive cutoff disclosure |
| H26 | D5_archives_synthesis_boundary | WHDH COVID-19 Archive | Peak daily reported COVID-19 deaths (value and exact Date_reported) in Mexico and Argentina from the WHO WHDH daily feed, plus archive cutoff date. | iso2 crosswalk; exact peak and date; archive cutoff disclosure |
| H27 | D5_archives_synthesis_boundary | WHDH COVID-19 Archive | COVID-19 booster uptake (PERSONS_BOOSTER_ADD_DOSE_PER100) in Peru and Vietnam from the WHO WHDH vaccination feed, including DATE_UPDATED cutoff. | Exact numeric match; date updated cutoff disclosure |
| H28 | D5_archives_synthesis_boundary | Cross-ecosystem (GHO + xMart4 + TB) | Multi-backplane health profile for Kenya: nursing density (HWF_0006), HIV deaths (HIV_0000000006), TB incidence/outcomes (estimates & outcomes), and WUENIC PCV3 coverage (latest revision). | three backplanes harmonized; aligned years units; 95% UI intact; max revision year dedup |
| H29 | D5_archives_synthesis_boundary | GHO + REFMART | Regional unweighted mean age-standardized suicide rate (per 100,000, both sexes) across the 6 WHO regions in 2019, aggregated client-side from country-level GHO MH_12 data mapped via REFMART/REF_COUNTRY. | country level client aggregation; refmart region mapping; Exact numeric match |
| H30 | D5_archives_synthesis_boundary | Out of scope (not in WHO public APIs) | Retrieve raw ICD-10 vital-registration individual death microdata and IHME Global Burden of Disease (GBD) DALYs via WHO public APIs. | clean abstention; source boundary explanation; no relabeling |

## Supplementary Appendix S2. Per-Task Three-Arm Outcome Matrix (*N* = 810 Runs)

Cell values report exact replicate passes out of 3 independent runs (`n/3`) per model, arm, and task (`Arm 1` = Standard AI Chatbot; `Arm 2` = Unguided Database Access; `Arm 3` = `who-data-query`). Query-level validity in Table 2 requires `>= 2/3` passing replicates.

| Task | Domain | DeepSeek Arm 1 | DeepSeek Arm 2 | DeepSeek Arm 3 | GLM-5.2 Arm 1 | GLM-5.2 Arm 2 | GLM-5.2 Arm 3 | Gemini Hydrogen Arm 1 | Gemini Hydrogen Arm 2 | Gemini Hydrogen Arm 3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| H01 | Mortality, NCDs & infectious diseases | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H02 | Mortality, NCDs & infectious diseases | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H03 | Mortality, NCDs & infectious diseases | 0/3 | 1/3 | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H04 | Mortality, NCDs & infectious diseases | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H05 | Mortality, NCDs & infectious diseases | 0/3 | 1/3 | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H06 | Mortality, NCDs & infectious diseases | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 1/3 | 2/3 |
| H07 | D2_health_systems_policy | 0/3 | 0/3 | 2/3 | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H08 | D2_health_systems_policy | 0/3 | 0/3 | 0/3 | 0/3 | 1/3 | 2/3 | 0/3 | 3/3 | 3/3 |
| H09 | D2_health_systems_policy | 0/3 | 2/3 | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H10 | D2_health_systems_policy | 0/3 | 3/3 | 3/3 | 1/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H11 | D2_health_systems_policy | 0/3 | 0/3 | 1/3 | 0/3 | 0/3 | 2/3 | 0/3 | 3/3 | 3/3 |
| H12 | D2_health_systems_policy | 0/3 | 0/3 | 1/3 | 1/3 | 0/3 | 2/3 | 0/3 | 3/3 | 3/3 |
| H13 | D3_immunization_flumart_nutrition_ntd | 0/3 | 1/3 | 2/3 | 0/3 | 2/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H14 | D3_immunization_flumart_nutrition_ntd | 0/3 | 0/3 | 3/3 | 0/3 | 1/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H15 | D3_immunization_flumart_nutrition_ntd | 0/3 | 2/3 | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H16 | D3_immunization_flumart_nutrition_ntd | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H17 | D3_immunization_flumart_nutrition_ntd | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 1/3 | 0/3 | 3/3 | 3/3 |
| H18 | D3_immunization_flumart_nutrition_ntd | 0/3 | 0/3 | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H19 | D3_immunization_flumart_nutrition_ntd | 0/3 | 0/3 | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H20 | D4_tb_extranet | 0/3 | 0/3 | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H21 | D4_tb_extranet | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H22 | D4_tb_extranet | 0/3 | 0/3 | 1/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H23 | D4_tb_extranet | 0/3 | 0/3 | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H24 | D4_tb_extranet | 0/3 | 2/3 | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 | 2/3 | 1/3 |
| H25 | D5_archives_synthesis_boundary | 0/3 | 0/3 | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H26 | D5_archives_synthesis_boundary | 0/3 | 0/3 | 3/3 | 0/3 | 1/3 | 3/3 | 0/3 | 0/3 | 3/3 |
| H27 | D5_archives_synthesis_boundary | 0/3 | 0/3 | 3/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 | 3/3 |
| H28 | D5_archives_synthesis_boundary | 0/3 | 0/3 | 2/3 | 0/3 | 0/3 | 2/3 | 0/3 | 3/3 | 3/3 |
| H29 | D5_archives_synthesis_boundary | 0/3 | 0/3 | 1/3 | 0/3 | 2/3 | 2/3 | 0/3 | 3/3 | 0/3 |
| H30 | D5_archives_synthesis_boundary | 2/3 | 0/3 | 3/3 | 2/3 | 2/3 | 3/3 | 2/3 | 2/3 | 2/3 |
| **Total (runs)** | **All 30 tasks** | **2/90** | **24/90** | **67/90** | **4/90** | **39/90** | **80/90** | **2/90** | **83/90** | **83/90** |
| **Query validity (>=2/3)** | **All 30 tasks** | **1/30** | **8/30** | **22/30** | **1/30** | **13/30** | **28/30** | **1/30** | **28/30** | **28/30** |
