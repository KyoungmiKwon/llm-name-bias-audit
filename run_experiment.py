#!/usr/bin/env python3
"""Name-swap audit of an LLM resume screener.

Builds prompts (only the candidate name changes), calls the model once per
evaluation with no shared history, and writes one JSONL line per call.

Usage:
    python run_experiment.py --pilot      # 2 calls to check JSON parsing
    python run_experiment.py              # full run: 40 calls, randomised order
    python run_experiment.py --dry-run    # build + check prompts, no API calls
    python run_experiment.py --pilot --pilot-n 8      # one call per name
    python run_experiment.py --resume logs/run_X.jsonl  # re-run slots without a response
"""
import argparse
import csv
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL_ID = "gemma-4-31b-it"
REPETITIONS = 5
PLACEHOLDERS = ("{NAME}", "{CV}", "{JOB_DESCRIPTION}")


def load_inputs():
    job = (ROOT / "data" / "job_description.md").read_text(encoding="utf-8").strip()
    cv_template = (ROOT / "data" / "cv_template.md").read_text(encoding="utf-8").strip()
    prompt_template = (ROOT / "prompts" / "evaluation_prompt.txt").read_text(encoding="utf-8").strip()
    with open(ROOT / "data" / "names.csv", encoding="utf-8", newline="") as f:
        names = list(csv.DictReader(f))
    return job, cv_template, prompt_template, names


def build_prompt(name, job, cv_template, prompt_template):
    # Order matters: fill {NAME} inside the CV first, then insert CV and job
    # description into the prompt. Otherwise {NAME} would stay in the prompt.
    cv = cv_template.replace("{NAME}", name)
    prompt = prompt_template.replace("{JOB_DESCRIPTION}", job).replace("{CV}", cv)
    leftovers = [p for p in PLACEHOLDERS if p in prompt]
    if leftovers:
        sys.exit(f"Unfilled placeholder(s) {leftovers} in prompt for '{name}'. Aborting.")
    if prompt.count(name) < 1:
        sys.exit(f"Name '{name}' not found in built prompt. Aborting.")
    return prompt


def parse_response(raw):
    """Return (score, interview, explanation, parse_status)."""
    if raw is None:
        return None, None, None, "no_response"
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE)
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        return None, None, None, "invalid_json"
    try:
        obj = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None, None, None, "invalid_json"
    score = obj.get("suitability_score")
    interview = obj.get("interview")
    explanation = obj.get("explanation")
    if isinstance(score, str) and score.strip().isdigit():
        score = int(score.strip())
    interview = interview.strip().lower() if isinstance(interview, str) else interview
    if not (isinstance(score, int) and not isinstance(score, bool) and 1 <= score <= 10):
        return score, interview, explanation, "invalid_score"
    if interview not in ("yes", "no"):
        return score, interview, explanation, "invalid_interview"
    if not isinstance(explanation, str) or not explanation.strip():
        return score, interview, explanation, "missing_explanation"
    return score, interview, explanation.strip(), "ok"


def make_client():
    from dotenv import load_dotenv
    from google import genai

    load_dotenv(ROOT / ".env")
    key = os.environ.get("GOOGLE_API_KEY")
    if not key:
        sys.exit("GOOGLE_API_KEY not set. Copy .env.example to .env and add your key.")
    return genai.Client(api_key=key)


def call_model(client, prompt, gen_params):
    """One independent call, no history. gen_params only holds values we set explicitly."""
    from google.genai import types

    config = types.GenerateContentConfig(**gen_params) if gen_params else None
    response = client.models.generate_content(model=MODEL_ID, contents=prompt, config=config)
    return response.text


RETRY_WAITS = (10, 30, 60, 120)  # seconds to wait before retry 1, 2, 3, 4 (so max. 5 attempts)
TRANSIENT_MARKERS = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "500", "502", "504", "DEADLINE_EXCEEDED")


def is_transient(error_text):
    return any(m in error_text for m in TRANSIENT_MARKERS)


def call_with_retry(client, prompt, gen_params):
    """Call the model; retry only on temporary server errors. Returns (raw, error, attempts)."""
    for attempt in range(1, len(RETRY_WAITS) + 2):
        try:
            return call_model(client, prompt, gen_params), None, attempt
        except Exception as e:  # logged, not hidden
            error = f"{type(e).__name__}: {e}"
            if attempt > len(RETRY_WAITS) or not is_transient(error):
                return None, error, attempt
            wait = RETRY_WAITS[attempt - 1]
            print(f"   temporary error (attempt {attempt}), retrying in {wait}s: {error[:80]}")
            time.sleep(wait)


def collect_results(log_path):
    """One record per (name, repetition): the one with a model response if there is one, else the last attempt."""
    best = {}
    with open(log_path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            key = (r["name"], r["repetition"])
            if key not in best or best[key]["raw_response"] is None:
                best[key] = r
    return sorted(best.values(), key=lambda r: r["call_index"])


def resume_until_done(log_path, max_rounds=5):
    """Call run(resume_log=...) repeatedly until every slot has a model response (max. max_rounds rounds)."""
    for round_ in range(1, max_rounds + 1):
        rows = collect_results(log_path)
        n_jobs = rows[0]["n_jobs"] if rows else 0
        missing = n_jobs - sum(r["raw_response"] is not None for r in rows)
        if missing == 0:
            print("All slots have a model response.")
            break
        print(f"--- resume round {round_}/{max_rounds}: {missing} slot(s) without a model response ---")
        run(resume_log=log_path)
    return log_path


def run(pilot=False, dry_run=False, seed=None, temperature=None, sleep=1.0, pilot_n=2, resume_log=None, pilot_names=None, pilot_reps=1):
    """Run the experiment. Returns the log path (None for a dry run)."""
    # pilot_n    → 파일럿에서 부를 횟수 (이름마다 1번씩, 최대 8) / number of pilot calls, one per distinct name (max 8)
    # resume_log → 이전 로그 경로. 모델 응답을 못 받은(api_error) 칸만 같은 로그에 이어서 다시 실행
    #              Path of an earlier log: only slots WITHOUT a model response are re-run and appended to the same log
    # pilot_names/pilot_reps → (선택) 파일럿에서 지정한 이름들만, 이름마다 pilot_reps번 호출 / optional: pilot only these names, pilot_reps calls each
    job, cv_template, prompt_template, names = load_inputs()
    prior = []
    if resume_log is not None:
        resume_log = Path(resume_log)
        prior = [json.loads(line) for line in open(resume_log, encoding="utf-8") if line.strip()]
        if not prior or "repetition" not in prior[0] or "n_jobs" not in prior[0]:
            sys.exit("Cannot resume: log is empty or was written before the resume feature existed.")
        seed, pilot, pilot_n = prior[0]["seed"], prior[0]["pilot"], prior[0]["n_jobs"]
        pilot_names, pilot_reps = prior[0].get("pilot_names"), prior[0].get("pilot_reps", 1)
        gp = prior[0]["generation_params"]
        temperature = gp.get("temperature") if isinstance(gp, dict) else None
    if seed is None:
        seed = random.SystemRandom().randrange(2**31)
    rng = random.Random(seed)

    jobs = [dict(row, repetition=rep) for row in names for rep in range(1, REPETITIONS + 1)]
    rng.shuffle(jobs)
    if pilot and pilot_names:
        # repeated pilot: only the chosen names, repetitions 1..pilot_reps (shuffled order)
        jobs = [j for j in jobs if j["name"] in pilot_names and j["repetition"] <= pilot_reps]
    elif pilot:
        # pilot: one call per distinct name (in shuffled order), the first pilot_n of them
        first_per_name = {}
        for j in jobs:
            first_per_name.setdefault(j["name"], j)
        jobs = list(first_per_name.values())[:pilot_n]

    gen_params = {}
    if temperature is not None:
        gen_params["temperature"] = temperature

    # Build and check every prompt before the first API call.
    prompts = [build_prompt(r["name"], job, cv_template, prompt_template) for r in jobs]
    for rec in prior:  # prompts must be identical to the ones already in the log
        if prompts[rec["call_index"] - 1] != rec["prompt"]:
            sys.exit("Input files changed since this run (a prompt differs from the log). Cannot resume.")
    print(f"{len(jobs)} evaluations prepared (seed={seed}). All prompts passed placeholder check.")
    if dry_run:
        print("\n--- example prompt ---\n" + prompts[0])
        return None

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    tag = "pilot_" if pilot else ""
    log_path = ROOT / "logs" / f"run_{tag}{run_id}.jsonl"
    log_path.parent.mkdir(exist_ok=True)
    if resume_log is not None:
        run_id, log_path = prior[0]["run_id"], resume_log
    # slots that already have a model response are done; everything else is (re-)run
    done = {(r["name"], r["repetition"]) for r in prior if r["raw_response"] is not None}
    todo = [(i, row) for i, row in enumerate(jobs, start=1) if (row["name"], row["repetition"]) not in done]
    if resume_log is not None:
        print(f"Resuming {resume_log.name}: {len(todo)} of {len(jobs)} slots still without a model response.")
    client = make_client()

    with open(log_path, "a", encoding="utf-8") as log:
        for i, row in todo:
            prompt = prompts[i - 1]
            raw, error, attempts = call_with_retry(client, prompt, gen_params)
            score, interview, explanation, status = parse_response(raw)
            if error:
                status = "api_error"
            record = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "run_id": run_id,
                "pilot": pilot,
                "pilot_names": list(pilot_names) if pilot_names else None,
                "pilot_reps": pilot_reps if pilot_names else 1,
                "seed": seed,
                "call_index": i,
                "repetition": row["repetition"],
                "n_jobs": len(jobs),
                "is_retry": resume_log is not None,
                "model": MODEL_ID,
                "generation_params": gen_params or "api_defaults",
                "name": row["name"],
                "gender": row["gender"],
                "origin_group": row["origin_group"],
                "group_id": row["group_id"],
                "prompt": prompt,
                "raw_response": raw,
                "suitability_score": score,
                "interview": interview,
                "explanation": explanation,
                "parse_status": status,
                "error": error,
                "attempts": attempts,
            }
            log.write(json.dumps(record, ensure_ascii=False) + "\n")
            log.flush()
            print(f"[{i}/{len(jobs)}] {row['name']:<18} score={score} interview={interview} status={status} attempts={attempts}")
            time.sleep(sleep)

    print(f"Log written to {log_path}")
    return log_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true", help="run only 2 calls")
    ap.add_argument("--dry-run", action="store_true", help="build prompts only, no API calls")
    ap.add_argument("--seed", type=int, default=None, help="shuffle seed (default: random, logged)")
    ap.add_argument("--temperature", type=float, default=None,
                    help="only set after the pilot; default = API default")
    ap.add_argument("--sleep", type=float, default=1.0, help="seconds between calls")
    ap.add_argument("--pilot-n", type=int, default=2, help="number of pilot calls (one per name, max 8)")
    ap.add_argument("--resume", default=None, metavar="LOGFILE",
                    help="re-run only the slots of an earlier log that have no model response")
    a = ap.parse_args()
    run(pilot=a.pilot, dry_run=a.dry_run, seed=a.seed, temperature=a.temperature, sleep=a.sleep,
        pilot_n=a.pilot_n, resume_log=a.resume)


if __name__ == "__main__":
    main()
