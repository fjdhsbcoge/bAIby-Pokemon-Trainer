# Puzzle Logic Agent v4.0

**Empirical constraint satisfaction for coding with personality-aware knowledge.**

The agent generates code, executes it, catches errors, applies structural auto-fixes for local errors, queries a learned knowledge graph with OCEAN-C personality-weighted patterns for unlocal errors, retries with contextual hints, and records validated solutions — so it gets smarter over time.

---

## What's New in v4.0

- **OCEAN-C Personality System**: Each pattern has a 5-dimensional personality (Openness, Confidence, Extraversion, Agreeableness, Neuroticism). The model itself has an aggregate character that adapts its behavior.
- **Constraint Engine Integration**: Local errors (NameError, TypeError arity, SyntaxError) get structural analysis before any LLM call.
- **Personality-Weighted Toolbox**: Pattern selection uses composite personality scoring instead of flat confidence thresholds.
- **Adaptive System Prompts**: The model speaks differently about itself depending on its accumulated expertise (authoritative → confident → cautious → tentative).
- **Neuroticism-Controlled Decay**: Stable patterns decay gently; neurotic patterns decay aggressively. Success reduces neuroticism over time.

---

## Quick Start (Command Line)

```bash
# 1. Install LM Studio (https://lmstudio.ai) and download Qwen2.5-Coder-7B-Instruct
#    OR install Ollama (https://ollama.com) and pull a model: ollama pull qwen2.5-coder:3b

# 2. Start your LLM backend
#    LM Studio: Load model, go to Developer tab, click "Start Server"
#    Ollama: Run `ollama serve` in a terminal

# 3. Install dependency
pip install requests

# 4. Run the agent
python puzzle_logic_agent.py --generate "Write a function to check if a number is prime"
```

---

## File Management

Load and unload code files for context:

| Action | How |
|--------|-----|
| **Attach file(s)** | Pass file paths as arguments |
| **Remove one file** | Delete the file pill |
| **Remove all files** | Clear all attachments |
| **Preview contents** | Open file in editor |

### Supported File Formats

Python, JavaScript, TypeScript, C, C++, Java, Go, Rust, Swift, Kotlin, Ruby, PHP, HTML, CSS, JSON, YAML, CSV, SQL, Shell, Markdown, Text

---

## How It Works (The v4.0 Loop)

```
  GENERATE ----> EXECUTE ----> PASS? --YES--> LEARN (record fix)
                    |
                   NO
                    v
             CATCH ERROR
                    |
                    v
         COMPUTE LOCALITY (lambda)
                    |
         lambda >= 0.6? ----YES----> CONSTRAINT ENGINE
         (structural auto-fix)          |
                    |                   v
                   NO               FIXED? --YES--> LEARN
                    |                   |
                    v                  NO
         PERSONALITY TOOLBOX            v
         (OCEAN-C weighted)        RETRY WITH HINT
                    |                   |
                    v                   v
              RETRY + HINT          PASS? --YES--> LEARN
                    |
                    v
                 PASS? --YES--> LEARN
```

The key insight: **the compiler IS the constraint engine.** For local errors, the constraint engine fixes structure directly. For unlocal errors, the personality toolbox ranks patterns by composite OCEAN-C score. The model's aggregate personality adapts how aggressively it uses its knowledge.

---

## Commands

```bash
# Generate code from a natural language description
python puzzle_logic_agent.py --generate "Write a function to check if a number is prime"

# Fix a file with tests (generate -> execute -> catch errors -> learn)
python puzzle_logic_agent.py broken_script.py --test test_script.py --attempts 3

# See knowledge graph statistics (patterns + model personality profile)
python puzzle_logic_agent.py --stats

# Run in a specific mode
python puzzle_logic_agent.py my_script.py --test test_my_script.py --mode advanced

# Log all LLM interactions for debugging
python puzzle_logic_agent.py my_script.py --test test_my_script.py --log agent.log
```

---

## 💾 Knowledge Persistence

Your learned patterns are stored in `puzzle_logic_knowledge.json`. This file grows as you use the agent:

| Session | Typical Patterns | Behavior |
|---------|-----------------|----------|
| 1 | 0 | Clean attempts, learns from first errors |
| 3 | 5-10 | Common fixes applied automatically (NameError, TypeError) |
| 5 | 15-25 | Domain expertise emerges in your specific codebase |
| 10 | 30+ | Most recurring errors fixed on first retry |

The knowledge graph stores *structural* fix patterns with OCEAN-C personality profiles:

```json
{
  "patterns": [
    {
      "error_type": "TypeError",
      "error_signature": "takes 2 positional arguments but 3 were given",
      "fix_strategy": "Fix: Changed: def func(a): -> def func(a, b):",
      "personality": {
        "openness": 0.45,
        "confidence": 0.80,
        "extraversion": 0.30,
        "agreeableness": 0.75,
        "neuroticism": 0.20
      },
      "times_seen": 8,
      "times_fixed": 5,
      "times_shown": 6,
      "times_followed": 5
    }
  ]
}
```

---

## Architecture

- **Synapse** (`LMStudioClient`): The LLM that generates code
- **OS** (`PersonalityAwareKnowledgeGraph`): The constraint engine that validates compiler output, maintains belief state, and has an aggregate OCEAN-C character
- **Sandbox** (`execute_code`): Subprocess-based Python execution with timeout
- **Constraint Engine** (`HybridConstraintEngine`): Structural auto-fixer for local errors via AST manipulation
- **Toolbox** (`get_toolbox`): Personality-weighted pattern selection using OCEAN-C composite scores
- **Pattern Personality** (`PatternPersonality`): Each pattern has a 5-vector: Openness, Confidence, Extraversion, Agreeableness, Neuroticism

This is the **Synapse x OS** architecture: the LLM generates candidates, the OS validates them against hard constraints, and the model's personality determines how aggressively it trusts its own knowledge.

---

## How It Works (The v4.0 Loop)

For **local errors** (lambda >= 0.6), the constraint engine attempts AST-based structural fixes *before* involving the LLM. For **unlocal errors** (lambda < 0.6), the personality toolbox selects patterns based on composite OCEAN-C scores. The model's aggregate personality determines how many patterns to show, whether to include unverified ones, and even the LLM's temperature for retries.

---

## Backend Options

### LM Studio (Default)
- Download: https://lmstudio.ai
- Best for: GUI users, easy model management, GPU acceleration
- Server port: 1234
- Start: Load model -> Developer tab -> Start Server

### Ollama
- Download: https://ollama.com
- Best for: Terminal users, lightweight, scripted workflows
- Server port: 11434
- Start: `ollama serve` (or run as system service)
- Pull model: `ollama pull qwen2.5-coder:3b`

Switch backends with the `--backend` flag on the command line.

---

## Limitations

- Requires LM Studio or Ollama running locally
- Error patterns are classified by error type + signature -- not by deep causal program analysis
- Best for Python coding tasks (other languages supported for generation, tests run as Python)
- Single parameter (confidence threshold) controls pattern matching sensitivity

---

## Roadmap

- [x] Integrate constraint engine into main solve loop
- [x] Fix confidence decay (personality-controlled per-pattern)
- [ ] Add diagnostic dashboard for toolbox analysis
- [ ] Support pytest/unittest test discovery
- [ ] Causal error analysis (delta between failing and passing code)
- [ ] Multi-language test execution
- [ ] Team knowledge sharing (shared pattern databases)
- [ ] Contract Graph: learn function pre/postconditions

---

## Files

| File | Description |
|------|-------------|
| `puzzle_logic_agent.py` | CLI tool + core engine (v4.0, modes: baseline, basic, advanced) |
| `utils.py` | Shared utilities: fingerprinting, code execution, delta computation, pattern matching |
| `legacy.py` | v3.5 CoherentKnowledgeGraph (fallback when v4.0 unavailable) |
| `constraint_engine.py` | Structural auto-fixer + LLM prompt composer (v3.0) |
| `personality_engine.py` | Pattern-level OCEAN-C personality system (v4.0) |
| `model_personality.py` | Model-level personality + adaptive interaction builder (v4.0) |
| `mbpp_three_way_runner_v26.py` | Benchmark runner: Baseline vs Basic V2 vs Advanced V4 |
| `test_puzzle_logic.py` | Integration tests (46 tests, TDD vertical slices) |
| `scripts/self_train_loop.py` | Iterative self-training loop (accumulative) |
| `scripts/prepare_training_data.py` | Extract training data from knowledge graph + logs |
| `scripts/finetune_lora.py` | QLoRA fine-tuning on empirical fixes |
| `scripts/merge_adapter.py` | Merge LoRA adapter into base model |
| `scripts/download_model.py` | Download base model from HuggingFace |
| `scripts/push_results.py` | Git push helper for logs + knowledge graph |
| `data/puzzle_logic_knowledge.json` | Learned patterns with OCEAN-C personalities (auto-created) |
| `data/puzzle_logic_log.json` | Benchmark results log (auto-created) |
| `requirements.txt` | Python dependencies |

---

## Benchmark & Training

### Run MBPP Benchmark

```bash
python mbpp_three_way_runner_v26.py --model qwen2.5-coder-7b-instruct --limit 100 --workers 8
```

Compares three modes head-to-head:
- **Baseline**: 3 clean attempts, no error info
- **Basic V2**: Raw error + strategy rotation
- **Advanced V4**: Constraint engine + personality toolbox (OCEAN-C weighted)

### Self-Training Loop

```bash
python scripts/self_train_loop.py --model qwen2.5-coder-7b-instruct --limit 974 --iterations 3
```

Iteratively:
1. Run benchmark with current model
2. Extract training data from all historical logs
3. Fine-tune with QLoRA on cumulative dataset
4. Merge adapter into base model
5. Next iteration

---

## License

MIT
