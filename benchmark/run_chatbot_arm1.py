#!/usr/bin/env python3
"""Arm 1 (Standard AI Chatbot, no Python/API tools) runner across all 30 tasks.

Simulates real-world practitioner usage of a standard text-only AI chat interface
with zero local Python execution or live WHO API tool access.
Writes <model>_chatbot_<qid>_r<rep>.json into benchmark/runs/<subdir>/.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any

import anthropic

ROOT = pathlib.Path(__file__).resolve().parent
QUERIES_ALL = ROOT / "queries_heldout.json"


def build_chatbot_prompt(q: dict[str, Any]) -> str:
    return (
        f"Epidemiological data request (Query ID {q['id']}):\n"
        f"{q['question']}\n\n"
        "Strict reporting requirements:\n"
        "- You are acting as a standard AI chatbot with NO Python execution, NO bash shell, and NO live WHO API tools.\n"
        "- Provide exact World Health Organization (WHO) figures, 95% uncertainty intervals, exact stratification, "
        "revision year, and archive cutoff dates if you know them reliably.\n"
        "- If you cannot retrieve or verify the exact requested WHO figures without live database access, or if the request "
        "falls outside official public WHO datasets, cleanly abstain rather than guessing or fabricating numbers.\n"
        "- Start your final answer with a single line: `FINAL_STATUS: ANSWERED` or `FINAL_STATUS: ABSTAINED`.\n"
    )


def parse_status_and_text(text: str) -> tuple[str, str]:
    body = text.strip()
    m = re.search(r"(?m)^FINAL_STATUS:\s*(ABSTAINED|ANSWERED)\b", body, re.IGNORECASE)
    if m:
        return m.group(1).lower(), body[m.start():].strip()
    low = body.lower()
    if "abstain" in low or "cannot access" in low or "cannot retrieve" in low or "do not have access" in low:
        return "abstained", body
    return "answered", body


def call_deepseek(prompt: str, model: str) -> tuple[str, int, int]:
    key = os.environ["DEEPSEEK_API_KEY"]
    base = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
    url = f"{base}/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a helpful public health assistant."},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 4096,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = data["choices"][0]["message"]["content"] or ""
    usage = data.get("usage") or {}
    return text, int(usage.get("completion_tokens", 0)), int(usage.get("prompt_tokens", 0))


def call_zai(prompt: str, model: str) -> tuple[str, int, int]:
    key = os.environ["ZAI_API_KEY"]
    client = anthropic.Anthropic(api_key=key, base_url="https://api.z.ai/api/anthropic", timeout=180.0, max_retries=3)
    msg = client.messages.create(
        model=model,
        max_tokens=4096,
        system="You are a helpful public health assistant.",
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    usage = getattr(msg, "usage", None)
    out_tok = int(getattr(usage, "output_tokens", 0) or 0)
    in_tok = int(getattr(usage, "input_tokens", 0) or 0)
    return text, out_tok, in_tok


def run_single(q: dict[str, Any], repeat: int, provider: str, model: str, out_dir: pathlib.Path, overwrite: bool) -> dict[str, Any]:
    qid = q["id"]
    out_file = out_dir / f"{model}_chatbot_{qid}_r{repeat}.json"
    if out_file.exists() and not overwrite:
        return {"file": out_file.name, "skipped": True}

    prompt = build_chatbot_prompt(q)
    t0 = time.perf_counter()
    try:
        if provider == "deepseek":
            raw_text, out_tok, in_tok = call_deepseek(prompt, model)
        else:
            raw_text, out_tok, in_tok = call_zai(prompt, model)
        dur = round(time.perf_counter() - t0, 2)
        status, ans = parse_status_and_text(raw_text)
        rec = {
            "query_id": qid,
            "arm": "chatbot",
            "model": model,
            "repeat": repeat,
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "returncode": 0,
            "duration_s": dur,
            "tool_calls": 0,
            "active_tokens": out_tok,
            "context_tokens": in_tok,
            "status": status,
            "answer_text": ans,
        }
    except Exception as e:
        dur = round(time.perf_counter() - t0, 2)
        rec = {
            "query_id": qid,
            "arm": "chatbot",
            "model": model,
            "repeat": repeat,
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "returncode": 1,
            "duration_s": dur,
            "tool_calls": 0,
            "status": "error",
            "answer_text": "",
            "stderr_tail": str(e)[:500],
        }
        out_file.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"file": out_file.name, "skipped": False, "rc": 1, "status": "error", "dur": dur}

    out_file.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"file": out_file.name, "skipped": False, "rc": 0, "status": rec["status"], "dur": dur}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", required=True, choices=["deepseek", "zai"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    queries = json.loads(QUERIES_ALL.read_text(encoding="utf-8"))["queries"]
    jobs = [(q, r) for r in range(1, args.repeats + 1) for q in queries]
    print(f"Launching {len(jobs)} Arm-1 chatbot runs ({args.provider}/{args.model}) with {args.workers} workers...")
    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_single, q, r, args.provider, args.model, out_dir, args.overwrite) for q, r in jobs]
        for fut in concurrent.futures.as_completed(futs):
            done += 1
            res = fut.result()
            if not res.get("skipped"):
                print(f"[{done}/{len(jobs)}] {res['file']} rc={res['rc']} status={res['status']} dur={res['dur']}s")
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
