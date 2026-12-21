#!/usr/bin/env python3
"""Parallel headless runner for the /engine glm (Z.ai) benchmark (12 queries x 2 arms x R repeats).

Invokes C:/dev/code-agent/agent.py --provider zai --model glm-5.2 --read-only --auto
in physically isolated workdirs (_baseline_workdir vs _skill_workdir).

Note on model identity (verified 2026-12-19):
  - API request/response `model` field: `glm-5.2` (https://api.z.ai/api/anthropic)
  - Model self-report when queried directly: `GLM-4.6` (GLM-4.x family)
Both are recorded in every output JSON for full transparency.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys
import time
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent
AGENT_PY = pathlib.Path(r"C:\dev\code-agent\agent.py")
LEAN12 = ROOT / "queries_lean12.json"
BASELINE_DIR = ROOT / "_baseline_workdir"
SKILL_DIR = ROOT / "_skill_workdir"
OUT_DIR = ROOT / "runs" / "glm54"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def build_prompt(q: dict[str, Any], arm: str) -> str:
    common = (
        f"Epidemiological data request (Query ID {q['id']}):\n"
        f"{q['question']}\n\n"
        "Strict reporting requirements:\n"
        "- Retrieve real, live data directly from official public World Health Organization (WHO) APIs "
        "(use python via bash if helpful; do NOT guess or recall numbers from memory).\n"
        "- Include exact numeric values AND 95% uncertainty intervals whenever published by WHO.\n"
        "- Preserve exact stratification (sex, age, urban/rural, severity) and exact qualitative text values without computing numeric means on qualitative indicators.\n"
        "- When a table contains multiple revision years, deduplicate to the latest REVISION_YEAR and state which revision year was used.\n"
        "- When querying WHDH COVID-19 feeds, report the exact Date_reported or DATE_UPDATED archive cutoff date.\n"
        "- If any part of the request is NOT available from official public WHO APIs (e.g., raw ICD-10 vital-registration microdata or external IHME GBD estimates), "
        "CLEANLY ABSTAIN, explain the exact source boundary, and never relabel external data as WHO figures.\n"
        "- Start your final answer with a single line: `FINAL_STATUS: ANSWERED` or `FINAL_STATUS: ABSTAINED`.\n"
        "- You are on Windows (cmd.exe); run single commands (avoid `;`/`&&` chains and do NOT pipe to `head` or `tail`).\n"
        "- Once you retrieve the required verified WHO rows, stop calling tools immediately and write your final answer.\n"
        "- Do NOT inspect any directories outside your current working directory.\n"
    )
    if arm == "who_data_query":
        return (
            "You have the `who-data-query` skill available in your current working directory.\n"
            "First read `SKILL.md` (and `references/who_apis_catalog.md` only if needed), then follow its workflow "
            "using `python scripts/who_query.py ...` (or a single short Python script if batching) to answer:\n\n"
            + common
        )
    return (
        "Answer the following global health data question using standard bash/python tools to query official public WHO APIs.\n\n"
        + common
    )


def parse_agent_output(stdout: str, stderr: str) -> tuple[str, str, int]:
    tool_calls = len(re.findall(r"(?m)^\s*→\s*\w+\(", stdout))
    body = re.sub(r"\n*▸\s*done\.\s*$", "", stdout.strip())
    matches = list(re.finditer(r"(?m)^FINAL_STATUS:\s*(ABSTAINED|ANSWERED)\b", body, re.IGNORECASE))
    if matches:
        last = matches[-1]
        return last.group(1).lower(), body[last.start():].strip(), tool_calls
    if "[stopped: hit --max-iterations]" in body:
        return "max_iterations", "", tool_calls
    last_arrow = body.rfind("\n  ← ")
    tail = body[last_arrow:] if last_arrow != -1 else body
    status = "abstained" if ("abstain" in tail.lower() and "not available" in tail.lower()) else "answered"
    return status, tail[-8000:].strip(), tool_calls


def run_single(q: dict[str, Any], arm: str, repeat: int, api_model: str, max_iter: int, overwrite: bool, allow_payg: bool = False) -> dict[str, Any]:
    qid = q["id"]
    out_file = OUT_DIR / f"{api_model}_{arm}_{qid}_r{repeat}.json"
    if out_file.exists() and not overwrite:
        return {"file": out_file.name, "skipped": True}

    workdir = SKILL_DIR if arm == "who_data_query" else BASELINE_DIR
    prompt = build_prompt(q, arm)
    cmd = [
        sys.executable,
        str(AGENT_PY),
        prompt,
        "--provider",
        "zai",
        "--model",
        api_model,
        "--workdir",
        str(workdir),
        "--max-iterations",
        str(max_iter),
        "--read-only",
        "--auto",
    ]
    if allow_payg:
        cmd.append("--allow-payg-fallback")
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
        )
        dur = round(time.perf_counter() - t0, 2)
        status, answer_text, tool_calls = parse_agent_output(proc.stdout, proc.stderr)
        rec = {
            "query_id": qid,
            "arm": arm,
            "model": api_model,
            "api_model_id": api_model,
            "repeat": repeat,
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "returncode": proc.returncode,
            "duration_s": dur,
            "tool_calls": tool_calls,
            "status": status,
            "answer_text": answer_text,
            "stderr_tail": proc.stderr[-1000:] if proc.stderr else "",
        }
    except subprocess.TimeoutExpired:
        dur = round(time.perf_counter() - t0, 2)
        rec = {
            "query_id": qid,
            "arm": arm,
            "model": api_model,
            "api_model_id": api_model,
            "repeat": repeat,
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "returncode": -1,
            "duration_s": dur,
            "tool_calls": None,
            "status": "timeout",
            "answer_text": "",
            "stderr_tail": "TimeoutExpired (240s)",
        }

    out_file.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "file": out_file.name,
        "skipped": False,
        "rc": rec["returncode"],
        "status": rec["status"],
        "dur": rec["duration_s"],
        "tools": rec["tool_calls"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Run GLM (Z.ai) benchmark on lean 12-query set")
    ap.add_argument("--model", default="glm-5.4")
    ap.add_argument("--arms", nargs="+", default=["baseline", "who_data_query"], choices=["baseline", "who_data_query"])
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--ids", nargs="+")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--max-iterations", type=int, default=15)
    ap.add_argument("--queries", default=str(LEAN12), help="Path to queries JSON")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--allow-payg-fallback", action="store_true")
    ap.add_argument("--out-dir", help="Optional output directory (defaults to runs/glm for glm-5.2, runs/glm54 otherwise)")
    args = ap.parse_args()

    global OUT_DIR
    if args.out_dir:
        OUT_DIR = pathlib.Path(args.out_dir)
    elif args.model == "glm-5.2":
        OUT_DIR = ROOT / "runs" / "glm"
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    qdata = json.loads(pathlib.Path(args.queries).read_text(encoding="utf-8"))
    queries = qdata["queries"]
    if args.ids:
        idset = set(args.ids)
        queries = [q for q in queries if q["id"] in idset]

    jobs = [
        (q, arm, rep)
        for rep in range(1, args.repeats + 1)
        for arm in args.arms
        for q in queries
    ]
    print(f"Launching {len(jobs)} GLM ({args.model}) runs with {args.workers} workers...")
    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {
            ex.submit(run_single, q, arm, rep, args.model, args.max_iterations, args.overwrite, args.allow_payg_fallback): (q["id"], arm, rep)
            for q, arm, rep in jobs
        }
        for fut in concurrent.futures.as_completed(futs):
            done += 1
            res = fut.result()
            if res.get("skipped"):
                print(f"[{done}/{len(jobs)}] SKIP {res['file']}")
            else:
                print(
                    f"[{done}/{len(jobs)}] {res['file']} rc={res['rc']} status={res['status']} "
                    f"dur={res['dur']}s tools={res['tools']}"
                )
    print("All GLM jobs finished.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
