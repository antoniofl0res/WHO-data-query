# Companion Guide: Plain-Language Summary & Installation Tutorial for `who-data-query`

**Companion to:** *Optimizing AI-assisted retrieval and analysis of scattered World Health Organization global health data (`who-data-query`): a three-arm evaluation across thirty epidemiological tasks*  
**Repository:** https://github.com/antoniofl0res/WHO-data-query

---

## Part 1. Plain-Language Summary

### Why is getting official World Health Organization data so hard?

Every year, ministries of health, researchers, humanitarian agencies, and journalists rely on World Health Organization (WHO) statistics to answer urgent public health questions: *How many people died of malaria in Uganda last year? Did routine childhood vaccination recover after the pandemic? What is India's tuberculosis incidence, including uncertainty bounds?*

Most people assume these numbers live in one tidy, unified database. In reality, WHO's open-access public data are spread across **four separate data systems** built over different eras and managed by different teams:

1. **The Global Health Observatory (GHO):** Over 3,000 high-level indicators covering mortality, noncommunicable diseases, health workforce, and Sustainable Development Goals.
2. **Eight specialized WHO programme databases (xMart4):** Deeper programme-level tables for immunization (WUENIC), influenza surveillance (FluNet), maternal and child health, nutrition, neglected tropical diseases, and health-data capacity.
3. **The Global Tuberculosis Programme datasets:** Six detailed tables covering TB burden estimates, case notifications, drug-resistant treatment outcomes, programme budgets, and indicator definitions.
4. **The World Health Data Hub (WHDH) COVID-19 archives:** Historical pandemic case, death, and vaccination feeds.

Each system uses different country identifiers (three-letter codes, two-letter codes, United Nations numeric codes, or plain country names), different time formats, and different statistical conventions. Some indicators silently omit major countries—for example, GHO tuberculosis incidence omits India, leaving out roughly a quarter of the global TB burden unless the analyst knows to switch to the Global TB Programme tables. Others conceal overlapping severity groups (such as mild, moderate, and severe childhood anaemia) or retroactively revise entire historical series when United Nations population denominators are updated.

Because navigating these technical interfaces is not routine training for most public health professionals, published research overwhelmingly cites static annual PDF reports rather than primary datasets.

### Why standard AI chatbots fall short

Increasingly, practitioners turn to artificial intelligence (AI) chatbots for quick answers. Yet a standard browser chatbot cannot connect to WHO's live databases. When asked for specific, multi-country WHO figures with 95% uncertainty intervals, it must either refuse to answer or risk guessing outdated or fabricated numbers.

Even giving an AI assistant direct Python and internet access to WHO's servers is not enough on its own. Without domain-specific rules, AI models frequently filter unstratified indicators by "both sexes" and get empty tables, average country-level immunization revisions across multiple years instead of keeping the latest revision, or pull daily rather than weekly COVID-19 files without realizing WHO shifted away from mandatory daily reporting in August 2023.

### What is `who-data-query`?

To bridge this gap, we built **`who-data-query`** as a portable **AI skill**. Rather than retraining or modifying an AI model, an AI skill works like giving a research assistant two things:

1. **A written epidemiological standard operating procedure (`SKILL.md` and `who_apis_catalog.md`):** Clear rules explaining which WHO system holds which data, how country and time codes align, when to check for hidden demographic strata, and which calculations are epidemiologically invalid (such as taking a simple unweighted average of country-level rates to estimate a regional rate).
2. **A self-contained retrieval utility (`scripts/who_query.py`):** A lightweight Python command-line tool that uses only Python's built-in standard library—requiring no extra software installations—to query all four WHO ecosystems cleanly.

### How we tested it—and what we found

We evaluated `who-data-query` across **30 realistic, previously unseen epidemiological tasks** spanning all four WHO ecosystems, plus a cross-ecosystem country profile, a regional aggregation check, and an out-of-scope request (individual vital-registration microdata and external IHME estimates) where the correct behaviour is to decline rather than fabricate.

To separate the value of **database access** from the value of **epidemiological guidance**, we tested three distinct AI models—a low-cost commercial API (`DeepSeek-V4.1-Flash`), an open-weight model that can be hosted locally (`GLM-5.2`), and a frontier commercial model (`Gemini Hydrogen`)—across **three study arms** in triplicate (**810 total runs**):

- **Arm 1 — Standard AI Chatbot:** Text-only chat with no code execution or live WHO access.
- **Arm 2 — Unguided Database Access:** Python and live internet access to WHO servers, without `who-data-query`.
- **Arm 3 — Guided Epidemiological AI Skill (`who-data-query`):** Python plus the `who-data-query` skill and retrieval utility.

The results showed a clear three-step staircase:

- **Standard AI chatbots failed almost everywhere (Arm 1):** All three models passed only **1 of 30 tasks (3.3%)**—and that single pass was the out-of-scope task where declining to answer was the right call. Across all 270 Arm 1 runs, only **3.0%** (8/270) succeeded.
- **Adding `who-data-query` transformed reliability (Arm 3 vs. Arm 1):** Overall pass rates jumped from **3.0% to 85.2%** (+82.2 percentage points, *p* = 5.0 × 10⁻⁶). Query-level validity rose from **3.3%** to **73.3%** on `DeepSeek-V4.1-Flash`, **93.3%** on `GLM-5.2`, and **93.3%** on `Gemini Hydrogen`, while 3-of-3 repeatability rose from **0.0%** to **63.3–86.7%**.
- **Epidemiological guidance mattered most for accessible and open-weight models (Arm 3 vs. Arm 2):** Giving raw Python access alone left `DeepSeek-V4.1-Flash` at **26.7%** and `GLM-5.2` at **43.3%**. Adding `who-data-query` lifted them by **+46.7** and **+50.0 percentage points**—bringing the open-weight `GLM-5.2` model up to **93.3%**, matching the frontier commercial model while cutting retrieval time in half (−50.9%).
- **Frontier models still benefited from safeguards:** On `Gemini Hydrogen`, raw database access and `who-data-query` both reached **93.3%**, but for telling reasons: the unguided model failed the COVID-19 reporting-cadence task (0/3) by mixing daily and weekly files, whereas `who-data-query` passed it (3/3) and deliberately abstained on an unweighted regional rate-averaging task (0/3) to avoid producing a methodologically invalid estimate.

### What this means in practice

`who-data-query` shows that structured epidemiological rules can make smaller, lower-cost, or locally hostable AI models perform as accurately as frontier commercial models when retrieving WHO data. At the same time, real-world adoption in ministries of health and low- and middle-income settings still depends on practical infrastructure: internet and firewall permissions for WHO servers, API billing or local compute for open-weight models, and institutional data-governance policies. Used alongside established analytical workflows in R, Stata, or DHIS2, `who-data-query` offers a transparent, reproducible way to turn scattered WHO repositories into reliable, audit-ready public health evidence.

---

## Part 2. Installation & Usage Tutorial

### 1. Prerequisites

- **Python 3.9 or newer** (standard installation only; **zero** third-party `pip` packages are required).
- **Internet access** to WHO's public servers (`ghoapi.azureedge.net`, `xmart-api-public.who.int`, `extranet.who.int`, and `srhdpeuwpubsa.blob.core.windows.net`).
- **Optional:** Any code-capable AI assistant that supports modular skills or tool use (such as Antigravity, Claude Code, Codex, or Gemini CLI). You can also run the retrieval utility directly from your terminal without AI.

### 2. Download the skill

Clone the repository or download it as a ZIP archive from GitHub:

```bash
git clone https://github.com/antoniofl0res/WHO-data-query.git
cd WHO-data-query
```

Verify that the utility runs cleanly with your Python installation:

```bash
python scripts/who_query.py --help
```

### 3. Option A — Install as an AI Skill (recommended for AI-assisted analysis)

Copy the skill folder (`SKILL.md`, `scripts/who_query.py`, and `references/who_apis_catalog.md`) into your AI assistant's skills directory:

- **Antigravity:** `~/.gemini/config/skills/who-data-query/`
- **Claude Code:** `~/.claude/skills/who-data-query/` (or `.claude/skills/who-data-query/` inside a project)
- **Codex / Gemini CLI:** Place in your configured skills directory or keep `WHO-data-query/` as your active workspace so the assistant reads `SKILL.md` automatically.

Once installed, ask your AI assistant epidemiological questions in plain language—for example:
> *"Retrieve life expectancy at age 60 by sex for Peru and Thailand in 2019 from WHO GHO, including 95% uncertainty intervals."*

The assistant will read `SKILL.md`, check stratification dimensions before filtering, execute `scripts/who_query.py`, and return verified figures with source provenance.

### 4. Option B — Use the Python Utility Directly (no AI required)

You can run the exact same retrieval commands directly in your terminal:

```bash
# 1. Search Global Health Observatory (GHO) indicators
python scripts/who_query.py gho-search "life expectancy"

# 2. Check stratification dimensions before querying
python scripts/who_query.py gho-dims WHOSIS_000015 --show-values

# 3. Fetch GHO data (handles Dim1 stratifiers and 95% uncertainty intervals)
python scripts/who_query.py gho-data WHOSIS_000015 --countries PER,THA --start-year 2019 --end-year 2019

# 4. Query WHO xMart4 (e.g., WUENIC immunization coverage, latest revision)
python scripts/who_query.py xmart-query WIISE AD_COVERAGES --filter "COUNTRY eq 'BRA' and YEAR eq 2023 and COVERAGE_CATEGORY eq 'WUENIC'" --select "COUNTRY,YEAR,REVISION_YEAR,VACCINECODE,PERCENTAGE" --top 30

# 5. Query Global Tuberculosis Programme estimates (authoritative source incl. India)
python scripts/who_query.py tb-data estimates --countries IND,BRA,ZAF --start-year 2020 --cols country,iso3,year,e_inc_100k,e_inc_100k_lo,e_inc_100k_hi

# 6. Query WHDH COVID-19 historical archive (weekly vs. daily feeds)
python scripts/who_query.py whdh-covid table --countries MEX,KEN,IND
```

### 5. Reproducing the Benchmark & Verification Checks

To verify that all 6 deterministic sanity checks pass against live WHO servers on your workstation:

```bash
python benchmark/fetch_ground_truth.py
python benchmark/score.py --verify-sanity
```

### 6. Licensing & Attribution Reminder

- **Software & skill files:** MIT License (`LICENSE`).
- **WHO data:** Outputs retrieved from public WHO APIs are **not** covered by the MIT License; they remain subject to WHO's **CC BY-NC-SA 3.0 IGO** terms and attribution requirements (see `DATA_LICENSE.md`).
