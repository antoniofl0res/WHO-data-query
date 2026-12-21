# Installation & Usage Tutorial: `who-data-query` AI Skill

**Companion to:** *Optimizing AI-assisted retrieval and analysis of scattered World Health Organization global health data (`who-data-query`): a three-arm evaluation across thirty epidemiological tasks*  
**Repository:** https://github.com/antoniofl0res/WHO-data-query

---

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
