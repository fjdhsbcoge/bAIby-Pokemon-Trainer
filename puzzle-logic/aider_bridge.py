#!/usr/bin/env python3
"""
Aider-Puzzle Logic Bridge v1.0
================================

Integrates Puzzle Logic Agent into Aider's retry loop.

Usage (in your project directory):
    aider --test-cmd "python /path/to/aider_bridge.py --test"

What it does:
1. Runs pytest in your project
2. If tests FAIL:
   - Extracts error type and signature from pytest output
   - Queries the knowledge graph for relevant patterns
   - Outputs enriched test report with Creative Toolbox to stdout
   - Aider captures this output and feeds it to the LLM on retry
3. If tests PASS:
   - Checks if there was a previous failure on this code
   - If so, records the successful fix to the knowledge graph
   - The pattern's Confidence and Agreeableness grow

Files created in your project:
  .puzzle_logic_knowledge.json   — the knowledge graph (gitignore this)
  .puzzle_logic_toolbox.md       — latest toolbox output (auto-included by Aider)
"""

import argparse
import json
import os
import subprocess
import sys
import re
from pathlib import Path
from typing import Optional, Tuple

# ---------------------------------------------------------------------------
# Path setup: find puzzle-logic modules regardless of where this script lives
# ---------------------------------------------------------------------------
BRIDGE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BRIDGE_DIR))

# Lazy imports — only load when needed (speeds up the pass case)
_PUZZLE_MODULES_LOADED = False


def _load_puzzle_modules():
    global _PUZZLE_MODULES_LOADED
    if _PUZZLE_MODULES_LOADED:
        return
    try:
        from personality_engine import PersonalityKnowledgeGraph
        from utils import extract_error_fingerprint, code_delta
        _load_puzzle_modules.PersonalityKnowledgeGraph = PersonalityKnowledgeGraph
        _load_puzzle_modules.extract_error_fingerprint = extract_error_fingerprint
        _load_puzzle_modules.code_delta = code_delta
        _PUZZLE_MODULES_LOADED = True
    except ImportError as e:
        print(f"[Puzzle Logic Bridge] ERROR: Cannot import puzzle modules: {e}")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Pytest output parsing
# ---------------------------------------------------------------------------

PYTEST_ERROR_RE = re.compile(
    r"([A-Za-z]+Error|AssertionError|SyntaxError|TypeError|ValueError|NameError|"
    r"KeyError|IndexError|AttributeError|ImportError|ModuleNotFoundError|"
    r"RecursionError|TimeoutError|ZeroDivisionError|IndentationError)"
    r"[:,]?\s*(.*)"
)


def extract_pytest_error(output: str) -> Tuple[str, str, str]:
    """
    Parse pytest stderr/stdout to find the first error.

    Returns: (error_type, error_signature, traceback_snippet)
    """
    lines = output.split("\n")
    for i, line in enumerate(lines):
        m = PYTEST_ERROR_RE.search(line)
        if m:
            err_type = m.group(1)
            err_sig = m.group(2).strip()[:200]
            # Grab surrounding context (±3 lines)
            start = max(0, i - 3)
            end = min(len(lines), i + 4)
            context = "\n".join(lines[start:end])
            return err_type, err_sig, context

    # Fallback: look for FAILED lines
    for line in lines:
        if "FAILED" in line:
            return "Unknown", line.strip()[:200], output[:500]

    return "Unknown", output[:200], output[:500]


def extract_failing_file(output: str) -> Optional[Path]:
    """
    Parse pytest output to find which test file failed.
    """
    # pytest shows: test_something.py::test_func FAILED
    m = re.search(r"(\S+_test\.py|test_\S+\.py)::", output)
    if m:
        return Path(m.group(1))
    # Also look for file paths in tracebacks
    for line in output.split("\n"):
        if "File \"" in line and "_test.py" in line:
            parts = line.split('"')
            if len(parts) >= 2:
                return Path(parts[1])
    return None


def extract_source_code(test_file: Path, module_name: str) -> Tuple[str, str]:
    """
    Read the generated module and the test file.
    Returns: (failing_code, test_code)
    """
    project_root = Path.cwd()
    module_candidates = list(project_root.rglob(f"{module_name}.py"))
    module_code = ""
    if module_candidates:
        try:
            module_code = module_candidates[0].read_text()
        except Exception:
            pass

    test_code = ""
    if test_file and test_file.exists():
        try:
            test_code = test_file.read_text()
        except Exception:
            pass

    return module_code, test_code


# ---------------------------------------------------------------------------
# Knowledge graph I/O
# ---------------------------------------------------------------------------

_KG_CACHE = None
_KG_PATH = None


def get_knowledge_path() -> Path:
    """Knowledge graph lives in the project root (hidden file)."""
    return Path.cwd() / ".puzzle_logic_knowledge.json"


def load_knowledge_graph():
    """Load or create the knowledge graph for this project."""
    global _KG_CACHE, _KG_PATH
    _load_puzzle_modules()

    kg_path = get_knowledge_path()
    _KG_PATH = kg_path

    KGraph = _load_puzzle_modules.PersonalityKnowledgeGraph

    if kg_path.exists():
        try:
            with open(kg_path, "r") as f:
                data = json.load(f)
            kg = KGraph.__new__(KGraph)
            kg.patterns = []
            kg.by_type = {}
            kg.storage_path = str(kg_path)
            kg._dirty = False
            kg._toolbox_failures = {}
            for p in data.get("patterns", []):
                from personality_engine import PersonalityPatternNode
                node = PersonalityPatternNode.from_dict(p)
                kg.patterns.append(node)
                kg.by_type.setdefault(node.error_type, []).append(node)
            _KG_CACHE = kg
            return kg
        except Exception as e:
            print(f"[Puzzle Logic] Could not load knowledge graph: {e}")

    # Fresh graph
    kg = KGraph(storage_path=str(kg_path))
    _KG_CACHE = kg
    return kg


def save_knowledge_graph():
    """Persist the knowledge graph to disk."""
    global _KG_CACHE
    if _KG_CACHE and _KG_CACHE._dirty:
        try:
            _KG_CACHE.save()
            _KG_CACHE._dirty = False
        except Exception as e:
            print(f"[Puzzle Logic] Could not save knowledge graph: {e}")


# ---------------------------------------------------------------------------
# Toolbox generation (enriched output for Aider)
# ---------------------------------------------------------------------------

def generate_toolbox_md(error_text: str, toolbox_text: str) -> str:
    """
    Write a markdown file that Aider will auto-include in its context.
    Aider reads all files in the repo, so this becomes part of the retry prompt.
    """
    md = (
        "# Puzzle Logic Toolbox (Auto-generated)\n\n"
        f"_This file is auto-generated on test failure. Do not edit manually._\n\n"
        f"## Current Error\n\n```\n{error_text[:300]}\n```\n\n"
        f"## Verified Patterns from Knowledge Graph\n\n"
        f"{toolbox_text}\n\n"
        f"## Instruction for LLM\n\n"
        f"Use the patterns above as creative ingredients. Do not copy verbatim. "
        f"Synthesize a new solution that combines relevant insights from multiple "
        f"patterns into a fix for the current code. Output the complete corrected function.\n"
    )
    return md


# ---------------------------------------------------------------------------
# Phase 2: Record fix when tests pass after a failure
# ---------------------------------------------------------------------------

_FAILURE_LOG = Path.cwd() / ".puzzle_logic_failure_log.json"


def log_failure(error_type: str, error_sig: str, failing_code: str):
    """Remember that we failed, so we can record the fix when we pass."""
    entry = {
        "error_type": error_type,
        "error_signature": error_sig,
        "failing_code": failing_code,
        "timestamp": __import__('datetime').datetime.now().isoformat(),
    }
    try:
        if _FAILURE_LOG.exists():
            with open(_FAILURE_LOG, "r") as f:
                history = json.load(f)
        else:
            history = []
        history.append(entry)
        with open(_FAILURE_LOG, "w") as f:
            json.dump(history, f, indent=2)
    except Exception:
        pass


def consume_failure_and_record_fix(fixed_code: str):
    """
    If there was a previous failure, record the successful fix.
    This is called when tests pass.
    """
    if not _FAILURE_LOG.exists():
        return

    try:
        with open(_FAILURE_LOG, "r") as f:
            history = json.load(f)
        if not history:
            return
        last = history[-1]
    except Exception:
        return

    # Load knowledge graph
    kg = load_knowledge_graph()
    err_type = last.get("error_type", "Unknown")
    err_sig = last.get("error_signature", "")
    failing_code = last.get("failing_code", "")

    # Record the fix
    kg.record_fix(
        error_text=f"{err_type}: {err_sig}",
        failing_code=failing_code,
        fixed_code=fixed_code,
    )
    save_knowledge_graph()

    # Clear the failure log
    try:
        with open(_FAILURE_LOG, "w") as f:
            json.dump([], f)
    except Exception:
        pass

    print(f"[Puzzle Logic] Fix recorded to knowledge graph: {err_type}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run_tests() -> Tuple[int, str, str]:
    """Run pytest and capture output."""
    result = subprocess.run(
        ["pytest", "-x", "-v"],
        capture_output=True,
        text=True,
        cwd=str(Path.cwd()),
    )
    return result.returncode, result.stdout, result.stderr


def main():
    parser = argparse.ArgumentParser(
        description="Aider-Puzzle Logic Bridge",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Usage with Aider:
  aider --test-cmd "python /path/to/aider_bridge.py --test"

The bridge runs pytest. On failure, it enriches the output with Puzzle Logic's
Creative Toolbox so Aider's retry prompt includes verified patterns.
        """,
    )
    parser.add_argument("--test", action="store_true", help="Run pytest with Puzzle Logic enrichment")
    parser.add_argument("--record-fix", action="store_true", help="Record a fix to the knowledge graph (internal)")
    parser.add_argument(
        "--knowledge-path",
        default=".puzzle_logic_knowledge.json",
        help="Path to knowledge graph (default: .puzzle_logic_knowledge.json in project root)",
    )
    args = parser.parse_args()

    if args.test:
        returncode, stdout, stderr = run_tests()
        full_output = stdout + "\n" + stderr

        print(full_output)

        if returncode != 0:
            # ── Phase 1: FAILURE → enrich with toolbox ───────────────────
            err_type, err_sig, trace = extract_pytest_error(full_output)
            print(f"\n{'='*60}")
            print(f"[Puzzle Logic Bridge] Detected: {err_type}")
            print(f"{'='*60}")

            # Load knowledge graph
            kg = load_knowledge_graph()

            # Try to extract failing code from project files
            test_file = extract_failing_file(full_output)
            module_name = "app"  # Heuristic: your generated module is likely app.py or similar
            failing_code, test_code = extract_source_code(test_file, module_name)

            # Get toolbox
            toolbox_text, shown = kg.get_toolbox(
                error_text=f"{err_type}: {err_sig}",
                failing_code=failing_code,
            )

            if toolbox_text:
                # Output to stdout (Aider captures this as test output)
                print(f"\n{toolbox_text}")

                # Write to markdown file (Aider includes in context)
                md_path = Path.cwd() / ".puzzle_logic_toolbox.md"
                try:
                    md_path.write_text(generate_toolbox_md(f"{err_type}: {err_sig}", toolbox_text))
                except Exception:
                    pass
            else:
                print(f"\n[Puzzle Logic] No verified patterns for {err_type} yet.")
                print("           This error type will build knowledge on the next success.")

            # Remember this failure for Phase 2
            log_failure(err_type, err_sig, failing_code)

            # Return pytest's exit code so Aider knows tests failed
            sys.exit(returncode)

        else:
            # ── Phase 2: PASS → record fix if we recovered from failure ──
            # Try to read the current generated code
            project_root = Path.cwd()
            module_candidates = list(project_root.glob("*.py"))
            # Exclude test files and bridge files
            module_candidates = [
                p for p in module_candidates
                if not p.name.startswith("test_") and p.name not in (
                    "aider_bridge.py", "conftest.py", "setup.py"
                )
            ]
            fixed_code = ""
            if module_candidates:
                try:
                    fixed_code = module_candidates[0].read_text()
                except Exception:
                    pass

            consume_failure_and_record_fix(fixed_code)

            # Clean up toolbox file on success
            md_path = Path.cwd() / ".puzzle_logic_toolbox.md"
            if md_path.exists():
                try:
                    md_path.unlink()
                except Exception:
                    pass

            sys.exit(0)

    elif args.record_fix:
        # Internal: record a fix manually
        print("Use --test instead. The bridge auto-records on pass.")
        sys.exit(1)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
