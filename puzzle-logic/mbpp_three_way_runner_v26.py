"""
MBPP Three-Way Benchmark Runner v4.0 — Creative Chaos Edition
==============================================================

Three modes per problem:
  1. BASELINE    — 3 clean attempts, no error information
  2. BASIC V2    — 3 attempts; raw error + strategy rotation on retry
  3. ADVANCED V4 — 3 attempts; constraint engine + personality toolbox + creative chaos

Creative Chaos (v4.1):
  - Attempt 1: temp=0.0 (deterministic, clean)
  - Attempt 2: temp=0.2 (slight exploration, diverse toolbox)
  - Attempt 3: temp=0.4 (high exploration, exclude failed patterns, force divergence)

Usage:
    python mbpp_three_way_runner_v26.py --model qwen2.5-coder-7b-instruct --limit 50 --workers 8
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from typing import Dict, List
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _SCRIPT_DIR)

try:
    from utils import (
        execute_code, extract_code, extract_error_fingerprint,
        extract_func_name, compute_locality,
    )
    from puzzle_logic_agent import (
        LMStudioClient, AttemptTracker, StrategyExtractor,
        green, red, yellow, bold, cyan,
    )
    from personality_engine import PersonalityKnowledgeGraph
    from model_personality import PersonalityAwareKnowledgeGraph
    from constraint_engine import HybridConstraintEngine
    V4_AVAILABLE = True
except ImportError:
    from puzzle_logic_agent import (
        execute_code, extract_code, extract_error_fingerprint,
        LMStudioClient, AttemptTracker, StrategyExtractor,
        green, red, yellow, bold, cyan,
        CoherentKnowledgeGraph,
    )
    V4_AVAILABLE = False
    PersonalityKnowledgeGraph = None
    PersonalityAwareKnowledgeGraph = None
    HybridConstraintEngine = None

DATASET_URL = "https://huggingface.co/datasets/Muennighoff/mbpp/resolve/main/data/mbpp.jsonl"
MBPP_CACHE  = ".mbpp_cache.json"
TIMEOUT     = 5


def download_mbpp():
    if os.path.exists(MBPP_CACHE):
        return
    print("Downloading MBPP dataset...")
    try:
        urllib.request.urlretrieve(DATASET_URL, MBPP_CACHE)
        print("Done.")
    except Exception as e:
        print(red(f"Download failed: {e}"))
        sys.exit(1)


def load_problems(limit=300):
    """Load MBPP problems from JSONL cache (one JSON object per line)."""
    problems = []
    with open(MBPP_CACHE, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i >= limit:
                break
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not r or not r.get("text"):
                continue
            problems.append({
                "task_id": str(r.get("task_id", len(problems) + 1)),
                "text": r["text"],
                "code": r.get("code", ""),
                "test_list": r.get("test_list", []),
                "test": r.get("test", ""),
            })
    return problems


def infer_function_name(reference_code: str, test_list: List[str]) -> str:
    """Extract expected function name from reference code or tests."""
    if reference_code:
        for line in reference_code.split("\n"):
            m = re.search(r"^def\s+(\w+)\s*\(", line.strip())
            if m:
                return m.group(1)
    if test_list:
        for test in test_list:
            m = re.search(r"(\w+)\s*\(", test)
            if m:
                return m.group(1)
    return None


def extract_generated_name(code: str) -> str:
    """Extract function name from generated code."""
    if not code:
        return None
    for line in code.split("\n"):
        m = re.search(r"^def\s+(\w+)\s*\(", line.strip())
        if m:
            return m.group(1)
    return None


def fix_function_name(code: str, expected: str) -> str:
    """Rename first function in code to match expected name."""
    lines = code.split("\n")
    for i, line in enumerate(lines):
        m = re.search(r"^(\s*def\s+)(\w+)(\s*\()", line)
        if m:
            lines[i] = m.group(1) + expected + m.group(3) + line[m.end():]
            break
    return "\n".join(lines)


def build_test_program(problem: Dict, generated_code: str) -> str:
    """Build a single executable Python file from prompt + generated code + tests."""
    tests = problem.get("test_list", [])
    test_code = "\n".join(tests) if isinstance(tests, list) else tests

    parts = [
        generated_code.strip(),
        "",
        "if __name__ == '__main__':",
    ]
    if test_code.strip():
        # Indent each line of test code under __main__
        indented = "\n".join("    " + line for line in test_code.split("\n"))
        parts.append(indented)
    else:
        parts.append("    # No tests provided")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Mode 1: Baseline
# ---------------------------------------------------------------------------

def run_baseline(problem: Dict, llm: LMStudioClient,
                 n_attempts: int = 3, debug: bool = False) -> Dict:
    """Mode 1: BASELINE — 3 clean attempts, no error information."""

    expected = infer_function_name(problem["code"], problem["test_list"])
    base_prompt = (
        f"{problem['text']}\n\n"
        f"Write a Python function{f' named {expected!r}' if expected else ''} that solves this. "
        f"Output only the function code in a markdown code block."
    )

    for attempt in range(1, n_attempts + 1):
        raw_list = llm.generate(prompt=base_prompt, temperature=0.0,
                                max_tokens=1024, n=1)
        raw  = raw_list[0] if raw_list else ""
        code = extract_code(raw)

        if not code:
            continue

        if expected:
            gen = extract_generated_name(code)
            if gen and gen != expected:
                code = fix_function_name(code, expected)

        result = execute_code(build_test_program(problem, code), timeout=TIMEOUT)
        if result["passed"]:
            return {"passed": True, "attempts": attempt, "code": code, "error": None}

    return {"passed": False, "attempts": n_attempts,
            "code": code, "error": result.get("error", "failed")}


# ---------------------------------------------------------------------------
# Mode 2: Basic V2
# ---------------------------------------------------------------------------

def run_basic_v2(problem: Dict, llm: LMStudioClient,
                 n_attempts: int = 3, debug: bool = False) -> Dict:
    """Mode 2: BASIC V2 — raw error + strategy rotation."""
    expected = infer_function_name(problem["code"], problem["test_list"])
    base_prompt = (
        f"{problem['text']}\n\n"
        f"Write a Python function{f' named {expected!r}' if expected else ''} that solves this. "
        f"Output only the function code in a markdown code block."
    )

    tracker = AttemptTracker()
    last_error = ""
    last_code = ""
    used_error = False

    for attempt in range(1, n_attempts + 1):
        full_prompt = base_prompt
        if last_error:
            rotation = tracker.get_rotation_hint()
            full_prompt = (
                base_prompt + "\n\n"
                f"[Previous attempt FAILED with this error:]\n"
                f"```\n{last_error}\n```\n"
                f"Fix the code based on this error message.{rotation}"
            )
            used_error = True

        raw_list = llm.generate(prompt=full_prompt, temperature=0.0,
                                max_tokens=1024, n=1)
        raw  = raw_list[0] if raw_list else ""
        code = extract_code(raw)

        if not code:
            last_error = "extraction failed"
            continue

        if expected:
            gen = extract_generated_name(code)
            if gen and gen != expected:
                code = fix_function_name(code, expected)

        result = execute_code(build_test_program(problem, code), timeout=TIMEOUT)
        if result["passed"]:
            return {"passed": True, "attempts": attempt, "code": code,
                    "error": None, "used_error_info": used_error}

        last_error = result.get("error", "unknown")
        if last_code:
            tracker.record(extract_error_fingerprint(last_error)[0], last_code, code, False)
        last_code = code

    return {"passed": False, "attempts": n_attempts, "code": code,
            "error": last_error, "used_error_info": used_error}


# ---------------------------------------------------------------------------
# Mode 3: Advanced V4 — Creative Chaos
# ---------------------------------------------------------------------------

def run_advanced_v2(problem: Dict, llm: LMStudioClient, kg,
                    kg_lock: threading.Lock,
                    constraint_engine=None,
                    n_attempts: int = 3, debug: bool = False) -> Dict:
    """
    Mode 3: ADVANCED V4 — Creative Chaos edition.

    Temperature escalation:
      Attempt 1: temp=0.0  (deterministic, clean)
      Attempt 2: temp=0.2  (slight exploration, diverse toolbox)
      Attempt 3: temp=0.4  (high exploration, force divergence)

    Pattern exclusion: once a pattern is shown and fails for a problem,
    it's NEVER shown again for that problem. This prevents the LLM
    from repeatedly trying the same failed approach.

    Divergence injection: on attempt 3, explicit text tells the LLM
    to try something completely different.
    """

    expected = infer_function_name(problem["code"], problem["test_list"])
    base_prompt = (
        f"{problem['text']}\n\n"
        f"Write a Python function{f' named {expected!r}' if expected else ''} that solves this. "
        f"Output only the function code in a markdown code block."
    )

    last_error = ""
    last_code = ""
    used_toolbox = False
    used_constraint = False
    tracker = AttemptTracker()
    prompt_log = []

    # Creative Chaos: track excluded patterns per problem
    # Once a pattern is shown and fails, never show it again
    excluded_sigs = set()  # error_signature + fix_strategy fingerprints

    # Adaptive system prompt from model personality
    system_prompt = None
    if V4_AVAILABLE and hasattr(kg, 'model_personality'):
        system_prompt = kg.model_personality.orientation_instruction()

    for attempt in range(1, n_attempts + 1):
        full_prompt = base_prompt
        shown_patterns = []
        ce_hint = ""
        divergence_text = ""

        # ── Creative Chaos: temperature escalation ──────────────────────────
        if attempt == 1:
            temperature = 0.0
        elif attempt == 2:
            temperature = 0.2
        else:
            temperature = 0.4

        if last_error:
            if attempt == 1:
                pass
            elif attempt >= 2:
                # v4.0: Constraint Engine — structural hints for local errors
                if V4_AVAILABLE and constraint_engine:
                    from utils import extract_error_fingerprint, compute_locality
                    err_fp = extract_error_fingerprint(last_error)
                    err_type = err_fp[0]
                    loc = compute_locality(err_type, None)
                    if loc >= 0.6:
                        ce_prompt = constraint_engine.build_toolbox_prompt(
                            error_type=err_type, error_sig=err_fp[1],
                            failing_code=last_code, test_code="",
                            locality=loc, pattern_fix="", pattern_context="",
                        )
                        if ce_prompt:
                            ce_hint = f"\n[Structural Analysis] {ce_prompt}\n"
                            used_constraint = True

                # ── Creative Chaos: force divergence on attempt 3 ──────────
                if attempt == 3 and excluded_sigs:
                    divergence_text = (
                        "\n[CRITICAL: Try Something Completely Different]\n"
                        "The previous toolbox suggestions did NOT resolve the error. "
                        "DO NOT repeat any approach you have already tried. "
                        "Step back and think about the problem from first principles. "
                        "Consider: is there a fundamentally different algorithm? "
                        "What edge cases might the tests be checking for?"
                    )

                with kg_lock:
                    # Get toolbox
                    if hasattr(kg, 'get_toolbox'):
                        toolbox_text, shown_patterns = kg.get_toolbox(
                            last_error, failing_code=last_code, top_k=5
                        )
                    else:
                        toolbox_text, shown_patterns = kg.get_coherent_toolbox(
                            last_error, failing_code=last_code, top_k=3,
                            min_confidence=0.5, max_confidence=1.0,
                            llm_client=llm
                        )

                # ── Creative Chaos: exclude previously failed patterns ──────
                if attempt == 3 and shown_patterns:
                    # Attempt 3: filter out any patterns shown in attempt 2
                    original_count = len(shown_patterns)
                    filtered = []
                    for p in shown_patterns:
                        sig_key = p.error_signature[:80] + p.fix_strategy[:40]
                        if sig_key not in excluded_sigs:
                            filtered.append(p)
                        else:
                            excluded_sigs.add(sig_key)  # track exclusion

                    if filtered:
                        shown_patterns = filtered
                        # v4.5: Rebuild toolbox text with filtered patterns, keeping format
                        orient_text = ""
                        if V4_AVAILABLE and hasattr(kg, 'model_personality'):
                            orient_text = kg.model_personality.orientation_instruction()

                        lines = [
                            "[Creative Toolbox — Synthesis Ingredients]",
                            f"Your current error: {last_error[:120]}",
                            "",
                        ]
                        if orient_text:
                            lines.append(orient_text)
                            lines.append("")
                        lines.append(
                            "CREATIVITY RULE: Do not copy any single fix below. "
                            "Instead, combine insights from multiple ingredients into a "
                            "solution that has never been tried before in this exact form."
                        )
                        lines.append("")
                        lines.append(
                            "LEGEND:\n"
                            "  C (Confidence) = How many times this fix has worked before.\n"
                            "  A (Agreeableness) = How often the model followed this advice and it worked.\n"
                            "  Source = Which error type this insight comes from (cross-domain = creative)."
                        )
                        lines.append("")
                        lines.append(
                            "SYNTHESIZE: Scan YOUR current code. Find the structural problem. "
                            "Then blend the relevant ingredients into a NEW solution. "
                            "Output the complete fixed function."
                        )
                        lines.append("")

                        for i, p in enumerate(shown_patterns[:3], 1):
                            pers = p.personality if hasattr(p, 'personality') else None
                            c_str = f"C={pers.confidence:.2f}" if pers else "C=?.??"
                            a_str = f"A={pers.agreeableness:.2f}" if pers else "A=?.??"
                            fd = p.fix_strategy[:200] if p.fix_strategy else "(no description)"
                            lines.append(
                                f"  Ingredient {i} [{p.error_type}]:\n"
                                f"    Principle: {fd}\n"
                                f"    Trust: {c_str} {a_str} (proven {p.times_fixed}x)"
                            )

                        lines.append("")
                        lines.append(
                            "CREATE: Combine ingredients above into a solution for YOUR code. "
                            "Do not copy verbatim — synthesize something new. "
                            "Output the complete fixed function."
                        )
                        toolbox_text = "\n".join(lines)
                    else:
                        # No fresh patterns — force raw error only
                        toolbox_text = ""
                        shown_patterns = []

                # ── Creative Chaos: attempt 2 diversity ──────────────────────
                elif attempt == 2 and shown_patterns:
                    # On attempt 2, pick the LOWEST-confidence patterns that pass
                    # the floor — this gives different advice than what the model
                    # would normally pick (high-confidence = same old advice)
                    shown_patterns.sort(
                        key=lambda p: p.personality.composite_score if hasattr(p, 'personality') else p.confidence
                    )
                    shown_patterns = shown_patterns[:3]
                    # v4.5: Rebuild toolbox text to match the low-confidence patterns
                    orient_text = ""
                    if V4_AVAILABLE and hasattr(kg, 'model_personality'):
                        orient_text = kg.model_personality.orientation_instruction()
                    lines = [
                        "[Creative Toolbox — Synthesis Ingredients]",
                        f"Your current error: {last_error[:120]}",
                        "",
                    ]
                    if orient_text:
                        lines.append(orient_text)
                        lines.append("")
                    lines.append(
                        "CREATIVITY RULE: Do not copy any single fix below. "
                        "Instead, combine insights from multiple ingredients into a "
                        "solution that has never been tried before in this exact form."
                    )
                    lines.append("")
                    lines.append(
                        "LEGEND:\n"
                        "  C (Confidence) = How many times this fix has worked before.\n"
                        "  A (Agreeableness) = How often the model followed this advice and it worked.\n"
                        "  Source = Which error type this insight comes from (cross-domain = creative)."
                    )
                    lines.append("")
                    lines.append(
                        "SYNTHESIZE: Scan YOUR current code. Find the structural problem. "
                        "Then blend the relevant ingredients into a NEW solution. "
                        "Output the complete fixed function."
                    )
                    lines.append("")
                    for i, p in enumerate(shown_patterns[:3], 1):
                        pers = p.personality if hasattr(p, 'personality') else None
                        c_str = f"C={pers.confidence:.2f}" if pers else "C=?.??"
                        a_str = f"A={pers.agreeableness:.2f}" if pers else "A=?.??"
                        fd = p.fix_strategy[:200] if p.fix_strategy else "(no description)"
                        lines.append(
                            f"  Ingredient {i} [{p.error_type}]:\n"
                            f"    Principle: {fd}\n"
                            f"    Trust: {c_str} {a_str} (proven {p.times_fixed}x)"
                        )
                    lines.append("")
                    lines.append(
                        "CREATE: Combine ingredients above into a solution for YOUR code. "
                        "Do not copy verbatim — synthesize something new. "
                        "Output the complete fixed function."
                    )
                    toolbox_text = "\n".join(lines)

                if toolbox_text and shown_patterns:
                    full_prompt = (
                        base_prompt + "\n\n" + toolbox_text + ce_hint
                        + divergence_text + "\n"
                    )
                    used_toolbox = True

                    # Track which patterns we're showing for exclusion
                    for p in shown_patterns:
                        sig_key = p.error_signature[:80] + p.fix_strategy[:40]
                        if sig_key not in excluded_sigs:
                            excluded_sigs.add(sig_key)
                else:
                    # No toolbox — raw error with divergence on attempt 3
                    rotation = tracker.get_rotation_hint()
                    full_prompt = (
                        base_prompt + "\n\n"
                        f"[Previous attempt FAILED with this error:]\n"
                        f"```\n{last_error}\n```\n"
                        f"Fix the code based on this error message.{rotation}{ce_hint}"
                        f"{divergence_text}\n"
                    )

        raw_list = llm.generate(
            prompt=full_prompt,
            system_message=system_prompt,
            temperature=temperature,
            max_tokens=1024, n=1
        )
        raw  = raw_list[0] if raw_list else ""
        code = extract_code(raw)

        prompt_log.append({
            "attempt": attempt,
            "prompt": full_prompt,
            "response_raw": raw,
            "response_code": code,
            "toolbox_shown": bool(shown_patterns),
            "toolbox_text": toolbox_text if shown_patterns else None,
            "temperature": temperature,
        })

        if not code:
            last_error = "extraction failed"
            with kg_lock:
                kg.record_error("extraction failed")
            continue

        if expected:
            gen = extract_generated_name(code)
            if gen and gen != expected:
                code = fix_function_name(code, expected)

        result = execute_code(build_test_program(problem, code), timeout=TIMEOUT)
        if result["passed"]:
            if last_error:
                with kg_lock:
                    kg.record_fix(last_error, failing_code=last_code, fixed_code=code, llm_client=llm, ingredients=shown_patterns)
            return {"passed": True, "attempts": attempt, "code": code,
                    "error": None, "used_toolbox": used_toolbox,
                    "used_constraint": used_constraint, "prompt_log": prompt_log}

        error_text = result.get("error", "unknown")
        with kg_lock:
            kg.record_error(error_text, context=base_prompt[:200], code=code)
            if used_toolbox and shown_patterns:
                kg.record_toolbox_failure(shown_patterns)
        if last_code:
            tracker.record(extract_error_fingerprint(error_text)[0], last_code, code, False)
        last_error = error_text
        last_code = code

    return {"passed": False, "attempts": n_attempts, "code": code,
            "error": last_error, "used_toolbox": used_toolbox,
            "used_constraint": used_constraint, "prompt_log": prompt_log}


# ---------------------------------------------------------------------------
# Worker: one problem end-to-end (Baseline + Basic + Advanced)
# ---------------------------------------------------------------------------

def process_problem(problem: Dict, llm: LMStudioClient,
                    kg, kg_lock: threading.Lock,
                    constraint_engine=None,
                    n_attempts: int = 3, debug: bool = False) -> Dict:
    """Process one problem through all three modes. Runs in a worker thread."""
    r0 = run_baseline(problem, llm, n_attempts=n_attempts, debug=debug)
    r1 = run_basic_v2(problem, llm, n_attempts=n_attempts, debug=debug)
    r2 = run_advanced_v2(problem, llm, kg, kg_lock,
                         constraint_engine=constraint_engine,
                         n_attempts=n_attempts, debug=debug)
    return {
        "task_id": problem["task_id"],
        "baseline": r0,
        "basic": r1,
        "advanced": r2,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="MBPP Three-Way Benchmark v4.1 — Creative Chaos")
    parser.add_argument("--model",     type=str,  default=None)
    parser.add_argument("--limit",     type=int,  default=50)
    parser.add_argument("--attempts",  type=int,  default=3)
    parser.add_argument("--resume",    type=str,  default=None)
    parser.add_argument("--debug",     action="store_true")
    parser.add_argument("--workers",   type=int,  default=8,
                        help="Number of concurrent worker threads (default: 8)")
    args = parser.parse_args()

    kg_path = "puzzle_logic_knowledge.json"
    log_path = "puzzle_logic_log.json"

    print(bold("=" * 70))
    print(bold("  MBPP Three-Way Benchmark — v4.1 CREATIVE CHAOS"))
    print(bold("  Baseline | Basic V2 | Advanced V4 (Constraint + Personality + Chaos)"))
    print(bold(f"  Worker threads: {args.workers}"))
    print(bold("  Temperature: 0.0 → 0.2 → 0.4 per attempt"))
    print(bold("  Pattern exclusion: failed patterns never repeated"))
    print(bold("=" * 70))

    download_mbpp()

    import requests
    try:
        r = requests.get("http://localhost:1234/v1/models", timeout=5)
        detected_model = r.json()["data"][0]["id"]
        model = args.model or detected_model
        print(f"LM Studio detected: {bold(model)}")
    except Exception:
        model = args.model
        if not model:
            print(red("No model specified and LM Studio not detected."))
            sys.exit(1)
        print(f"Using model: {bold(model)}")

    llm = LMStudioClient(model=model)

    if V4_AVAILABLE and PersonalityKnowledgeGraph:
        kg = PersonalityKnowledgeGraph(storage_path=kg_path)
        print(f"Knowledge graph (v4.1): {len(kg.patterns)} existing patterns | Omega={kg.omega:.3f}")
    else:
        kg = CoherentKnowledgeGraph(storage_path=kg_path)
        print(f"Knowledge graph (v3.5): {len(kg.patterns)} existing patterns | Omega={kg.omega}")

    constraint_engine = None
    if V4_AVAILABLE and HybridConstraintEngine:
        constraint_engine = HybridConstraintEngine()
        print("Constraint engine: v4.1 structural auto-fixer + creative chaos enabled")

    kg_lock = threading.Lock()
    print(bold("=" * 70))

    # Resume support
    if args.resume and os.path.exists(args.resume):
        with open(args.resume, "r", encoding="utf-8") as f:
            state = json.load(f)
        problems = state.get("remaining_problems", [])
        if not problems:
            print("All problems completed in resume file.")
            return
    else:
        problems = load_problems(args.limit)

    # For results aggregation
    baseline_results = []
    basic_results    = []
    advanced_results = []
    result_problems  = []  # Track which problem each result corresponds to

    n_completed = 0
    start_time = time.time()

    def save_progress():
        elapsed = time.time() - start_time
        avg_per_prob = elapsed / max(n_completed, 1)
        remaining = max(args.limit - n_completed, 0) * avg_per_prob

        omega_val = kg.omega if hasattr(kg, 'omega') else 0.5
        summary = {
            "n_problems": n_completed,
            "model": model,
            "omega": round(omega_val, 4),
            "baseline_results": baseline_results,
            "basic_results": basic_results,
            "advanced_results": advanced_results,
            "problems": result_problems if result_problems else problems[:n_completed],
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

        # Also save knowledge graph
        kg.flush()

        print(f"\n>>> Saved ({elapsed/60:.1f}m elapsed, ~{remaining/60:.1f}m remaining)")

    def on_complete(future, problem=None):
        nonlocal n_completed
        try:
            res = future.result()
            baseline_results.append(res["baseline"])
            basic_results.append(res["basic"])
            advanced_results.append(res["advanced"])
            # Track which problem this result is for
            if problem:
                result_problems.append(problem)
            n_completed += 1

            # ── Per-problem progress print ──────────────────────────────
            idx = n_completed
            r0, r1, r2 = res["baseline"], res["basic"], res["advanced"]
            pid = res.get("task_id", f"#{idx}")

            s0 = green("PASS") if r0["passed"] else red("FAIL")
            s1 = green("PASS") if r1["passed"] else red("FAIL")
            s2 = green("PASS") if r2["passed"] else red("FAIL")

            err1 = "+err" if r1.get("used_error_info") else "    "
            adv_mode = ""
            if r2.get("used_constraint"):
                adv_mode = "+CE"
            elif r2.get("used_toolbox"):
                adv_mode = "+TB"
            else:
                adv_mode = "    "

            bp  = sum(1 for r in baseline_results if r["passed"])
            ba = sum(1 for r in basic_results    if r["passed"])
            ad = sum(1 for r in advanced_results if r["passed"])

            print(f"  [{idx}] {bold(pid[:10])}: "
                  f"Base={s0}({r0['attempts']}) "
                  f"Basic={s1}({r1['attempts']}){err1} "
                  f"Adv={s2}({r2['attempts']}){adv_mode} | "
                  f"B={bp}/{idx} V2={ba}/{idx} Adv={ad}/{idx}",
                  flush=True)

            # Periodic save every 10 problems
            if idx % 10 == 0:
                save_progress()

        except Exception as e:
            print(red(f"Worker error: {e}"), flush=True)

    batch_size = args.workers
    pending_futures = []
    problem_idx = 0

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        # Seed initial batch
        for _ in range(min(batch_size, len(problems))):
            prob = problems[problem_idx]
            future = executor.submit(
                process_problem, prob, llm, kg, kg_lock,
                constraint_engine, args.attempts, args.debug
            )
            future.add_done_callback(lambda fut, p=prob: on_complete(fut, p))
            pending_futures.append(future)
            problem_idx += 1

        # Main loop: as tasks complete, submit new ones
        while problem_idx < len(problems):
            done_futures = [f for f in pending_futures if f.done()]
            for f in done_futures:
                pending_futures.remove(f)
                if f.exception():
                    print(red(f"Worker error: {f.exception()}"))
            while len(pending_futures) < batch_size and problem_idx < len(problems):
                prob = problems[problem_idx]
                future = executor.submit(
                    process_problem, prob, llm, kg, kg_lock,
                    constraint_engine, args.attempts, args.debug
                )
                future.add_done_callback(lambda fut, p=prob: on_complete(fut, p))
                pending_futures.append(future)
                problem_idx += 1
            time.sleep(0.05)

    # Wait for all remaining futures
    for future in pending_futures:
        try:
            future.result()
        except Exception as e:
            print(red(f"Worker error: {e}"))

    save_progress()

    # Print final summary
    b_pass  = sum(1 for r in baseline_results if r["passed"])
    ba_pass = sum(1 for r in basic_results    if r["passed"])
    a_pass  = sum(1 for r in advanced_results if r["passed"])

    print("\n" + bold("=" * 70))
    print(bold(f"  Final results saved to:"))
    print(bold(f"    Knowledge: {kg_path}"))
    print(bold(f"    Log:       {log_path}"))
    print(bold(f"  Elapsed: {(time.time() - start_time)/60:.1f} minutes"))
    print(bold(f"  Baseline:    {b_pass}/{n_completed}  ({b_pass/n_completed*100:.1f}%)"))
    print(bold(f"  Basic V2:    {ba_pass}/{n_completed}  ({ba_pass/n_completed*100:.1f}%)"))
    print(bold(f"  Advanced V4: {a_pass}/{n_completed}  ({a_pass/n_completed*100:.1f}%)"))
    print(bold("=" * 70))


if __name__ == "__main__":
    main()
