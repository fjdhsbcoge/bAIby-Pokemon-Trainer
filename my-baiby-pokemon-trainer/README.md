# My-bAIby-Pokemon-Trainer

**Raise your own AI Pokemon trainer.** Create a unique personality, build your team, and let it grind the ranked ladder on Pokemon Showdown.

![Python](https://img.shields.io/badge/Python-3.9%2B-green)

---

## What is this?

bAIby is an **AI Pokemon trainer** with its own personality that battles on the real [Pokemon Showdown](https://pokemonshowdown.com) ranked ladder using your account and your custom-built team.

Every decision your bAIby makes — which move to use, when to switch, how aggressive to play — is shaped by its **personality**.

---

## Powered by Puzzle Logic

This project uses the **OCEAN-C personality system** from [Puzzle Logic](https://github.com/YOUR_USERNAME/puzzle-logic), a behavioral modeling framework for AI agents.

### What is OCEAN-C?

A 5-trait personality model adapted from psychology:

| Trait | High | Low |
|---|---|---|
| **O**penness | Creative, unpredictable | Plays it safe |
| **C**onfidence | Trusts proven patterns | Experimental |
| **E**xtraversion | Aggressive attacks | Defensive, patient |
| **A**greeableness | Follows the meta | Rebel, unexpected |
| **N**euroticism | Risk-averse | Fearless |

These traits combine into **presets** like `wildcard`, `aggressive`, `defensive`, `balanced`, `disciplined`, and `rebel` — each producing visibly different playstyles.

> **Want to learn more?** Puzzle Logic explores how personality models can make AI agents feel unique and adaptive. Check it out if you're interested in AI behavior design.

---

## Your Custom Team

Edit `my_team.txt` with your Pokemon in Showdown format:

```
Charizard @ Leftovers
Ability: Blaze
EVs: 252 Atk / 4 SpD / 252 Spe
Jolly Nature
- Flare Blitz
- Earthquake
- Dragon Dance
- Roost

(5 more Pokemon...)
```

The default is a **Gen 3 OU Sun team**. Replace it entirely or keep it.

---

## Quick Start (Windows)

### 1. Install Python

1. Go to https://www.python.org/downloads/
2. Download **Python 3.12** (or newer)
3. During installation, check:
   - [x] "Add Python to PATH"
   - [x] "Use admin privileges"
4. Click "Install Now"

### 2. Download this project

- Click the green **"Code"** button
- Click **"Download ZIP"**
- Extract the ZIP to a folder (e.g., `C:\Users\You\bAIby`)

### 3. Run the installer

**Double-click `setup.bat`** — it installs everything automatically.

### 4. Edit your team (optional)

Open `my_team.txt` and edit with your team. Keep the same format.

### 5. Create your bAIby and battle!

| Step | Action |
|---|---|
| 1 | **Double-click `create_baiby.bat`** — pick a name and personality |
| 2 | **Double-click `grind_ladder.bat`** — enter Showdown login, start battling |
| 3 | **Double-click `show_baiby.bat`** — view stats and learned patterns |

Check your rating at: https://pokemonshowdown.com/ladder/gen3ou

---

## How the AI Thinks

Your bAIby doesn't spam moves anymore. Each turn it:

1. **Remembers** what moves it used recently (anti-spam system)
2. **Scores** every available move considering power, accuracy, type effectiveness, STAB
3. **Consults** its knowledge graph — did a similar situation work before?
4. **Applies** personality: Wildcards pick creative moves, Disciplined picks optimal, Rebels pick surprises
5. **Switches** intelligently when the matchup is bad or HP is low
6. **Records** the outcome to learn for next time

The knowledge graph grows with every battle. Over time your bAIby develops genuine battle experience.

---

## Commands (Command Line)

```bash
# Create a bAIby
python -m baiby create --name "TobeeeRi" --playstyle wildcard

# View stats
python -m baiby show --name "TobeeeRi"

# Grind the ladder
python -m baiby ladder --name "TobeeeRi" --username YourName --password YourPass --battles 50

# List all your bAIbies
python -m baiby list
```

Options for ladder:
- `--battles 50` — Number of battles (default: 50)
- `--format gen3ou` — Battle format (default: gen3ou)
- `--no-llm` — Disable LLM, use heuristic only (faster)

---

## Files

```
my-baiby-pokemon-trainer/
|
|---- setup.bat              # Installer (run once)
|---- create_baiby.bat       # Create your AI trainer
|---- grind_ladder.bat       # Battle on Showdown
|---- show_baiby.bat         # View stats and patterns
|---- my_team.txt            # YOUR Pokemon team (edit this!)
|
|---- baiby/                 # Core engine
|   |---- __main__.py        # CLI entry point
|   |---- bAIby_showdown_player.py  # Showdown bot
|   |---- baiby.py           # Trainer class + save/load
|   |---- personality.py     # OCEAN-C system
|   |---- decision_engine.py # Move scoring
|   |---- knowledge.py       # Battle memory / patterns
|   |---- battle_state_formatter.py  # State formatting
|   |---- lm_studio_bridge.py        # LLM (optional)
|   |---- pokemon_data.py    # Type effectiveness
|
|---- pyproject.toml
|---- requirements.txt
|---- README.md
|---- .gitignore
```

---

## Requirements

- **Python 3.9+** (3.12 recommended)
- **Windows 10/11** (Mac/Linux should work, not tested)
- **Free Pokemon Showdown account** (for ranked ladder)
- **poke-env** (installed automatically by setup.bat)

---

## Manual Install

If `setup.bat` fails:

```bash
python -m venv venv
venv\Scripts\activate
pip install -e .
pip install poke-env
```

---

## License

MIT License — free for personal and commercial use.

Pokemon is a trademark of Nintendo. This project is not affiliated with Nintendo, Game Freak, or The Pokemon Company.

The OCEAN-C personality system is adapted from [Puzzle Logic](https://github.com/YOUR_USERNAME/puzzle-logic).
