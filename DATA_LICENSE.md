# Data Licensing & Attribution Notice

This repository separates **software licensing** from **data licensing**:

- **Code, skill instructions, reference catalog, and benchmark harness** are released under the [MIT License](LICENSE).
- **World Health Organization (WHO) datasets** accessed by `scripts/who_query.py` and `benchmark/fetch_ground_truth.py` are **NOT redistributed** in this repository and are **NOT covered** by the MIT License.

## WHO Terms and Attribution

Public WHO data retrieved from:
- Global Health Observatory (GHO): `https://ghoapi.azureedge.net/api/`
- WHO xMart4 Public Data Marts: `https://xmart-api-public.who.int/`
- WHO Global Tuberculosis Programme: `https://extranet.who.int/tme/`
- WHO World Health Data Hub (WHDH) COVID-19 Archive: `https://srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/`

are published by the World Health Organization. Users retrieving or republishing WHO datasets should consult the official WHO terms of use and attribute data under **CC BY-NC-SA 3.0 IGO** (https://creativecommons.org/licenses/by-nc-sa/3.0/igo/) or the specific dataset license stated on the corresponding WHO portal.

## Verification Without Redistribution

To support reproducibility without redistributing raw WHO data tables, this repository archives:
1. Reproducible fetch scripts (`benchmark/fetch_ground_truth.py`).
2. Anchored SHA-256 verification manifests (`benchmark/manifest_sha256.json`) recording retrieval timestamps, endpoint URLs, row counts, and SHA-256 checksums of the local snapshot payloads stored in gitignored `benchmark/_snapshots/`.
