"""
Interactive bAIby Personality Creator.

This script guides users through creating a custom OCEAN-C personality
for their bAIby Pokemon trainer. Each trait ranges from 0.0 to 1.0 (0% to 100%).

Usage:
    python create_personality.py
"""

import sys
from pathlib import Path

# Ensure baiby package is importable
try:
    from baiby.baiby import create_baiby, load_baiby
    from baiby.personality import EPIGENETIC_PROFILES, OCEANProfile
except ImportError:
    print("ERROR: Could not import baiby package.")
    print("       Make sure you're running from the project folder.")
    sys.exit(1)


def show_bar(value: float, width: int = 20) -> str:
    """Visual slider bar for a trait value."""
    filled = int(value * width)
    bar = "=" * filled + "-" * (width - filled)
    return f"[{bar}] {value*100:.0f}%"


def get_trait_input(name: str, description: str, current: float) -> float:
    """Ask user to set a trait value (0-100%)."""
    print(f"\n  {name}: {description}")
    print(f"  Current: {show_bar(current)}")
    print(f"  Enter a value 0-100 (or press Enter to keep {current*100:.0f}%):")
    while True:
        try:
            user_input = input("  > ").strip()
            if user_input == "":
                return current
            val = float(user_input)
            if 0 <= val <= 100:
                return val / 100.0
            print("  Please enter a number between 0 and 100.")
        except ValueError:
            print("  Invalid input. Enter a number 0-100 or press Enter to skip.")


def describe_playstyle(ocean: dict) -> str:
    """Generate a human-readable playstyle description."""
    o = ocean["openness"]
    c = ocean["confidence"]
    e = ocean["extraversion"]
    a = ocean["agreeableness"]
    n = ocean["neuroticism"]

    parts = []

    # Extraversion axis
    if e > 0.75:
        parts.append("hyper-aggressive")
    elif e > 0.6:
        parts.append("aggressive")
    elif e < 0.3:
        parts.append("defensive/stall")
    elif e < 0.45:
        parts.append("cautious")
    else:
        parts.append("balanced")

    # Openness + Agreeableness combination
    if o > 0.7 and a < 0.35:
        parts.append("wildcard (unpredictable)")
    elif o > 0.65 and a < 0.5:
        parts.append("creative/rebel")
    elif o > 0.6:
        parts.append("creative")
    elif a > 0.7:
        parts.append("disciplined (meta-follower)")
    elif a < 0.3:
        parts.append("rebel")

    # Confidence
    if c > 0.75:
        parts.append("highly confident")
    elif c < 0.3:
        parts.append("experimental/cautious")

    # Neuroticism
    if n > 0.5:
        parts.append("risk-averse")
    elif n < 0.15:
        parts.append("fearless")

    return " | ".join(parts) if parts else "balanced"


def main():
    print("=" * 60)
    print("  bAIby Personality Creator")
    print("=" * 60)
    print()
    print("  Every bAIby has a unique personality that shapes how it battles.")
    print("  Each trait ranges from 0% to 100%.")
    print()

    # --- Step 1: Name ---
    print("-" * 60)
    print("  Step 1: Choose a name")
    print("-" * 60)
    name = input("\n  Name your bAIby: ").strip()
    if not name:
        print("  Name cannot be empty!")
        return 1

    # Check if already exists
    existing = load_baiby(name)
    if existing:
        print(f"\n  A bAIby named '{name}' already exists!")
        overwrite = input("  Overwrite? (y/n): ").strip().lower()
        if overwrite != 'y':
            print("  Cancelled.")
            return 0

    # --- Step 2: Pick Preset ---
    print()
    print("-" * 60)
    print("  Step 2: Pick a starting personality")
    print("-" * 60)
    print()

    presets = {
        '1': ('wildcard', 'Unpredictable, creative, ignores the meta. High risk, high reward.'),
        '2': ('aggressive', 'Always attacks, never backs down. Fast battles.'),
        '3': ('defensive', 'Patient, stalls, wears opponents down. Longer battles.'),
        '4': ('balanced', 'Middle ground, adapts to any situation.'),
        '5': ('disciplined', 'Follows competitive wisdom. Consistent and reliable.'),
        '6': ('rebel', 'Tries weird strategies, learns from failures. Most entertaining.'),
        '7': ('custom', 'Start from scratch (all traits at 50%).'),
    }

    for key, (style, desc) in presets.items():
        print(f"  [{key}] {style.upper():12} - {desc}")

    choice = input("\n  Choose (1-7) [4]: ").strip() or '4'
    if choice not in presets:
        choice = '4'

    preset_name = presets[choice][0]

    if preset_name == 'custom':
        ocean = {'openness': 0.5, 'confidence': 0.5, 'extraversion': 0.5,
                 'agreeableness': 0.5, 'neuroticism': 0.5}
    else:
        o, c, e, a, n = EPIGENETIC_PROFILES[preset_name]
        ocean = {'openness': o, 'confidence': c, 'extraversion': e,
                 'agreeableness': a, 'neuroticism': n}

    # --- Step 3: Fine-Tune Traits ---
    print()
    print("-" * 60)
    print("  Step 3: Fine-tune traits (0-100%)")
    print("-" * 60)
    print("  Press Enter to keep the preset value, or type a new number.")

    ocean["openness"] = get_trait_input(
        "OPENNESS",
        "Creative/unpredictable (high) vs Safe/reliable (low)",
        ocean["openness"]
    )
    ocean["confidence"] = get_trait_input(
        "CONFIDENCE",
        "Trusts proven patterns (high) vs Experimental (low)",
        ocean["confidence"]
    )
    ocean["extraversion"] = get_trait_input(
        "EXTRAVERSION",
        "Aggressive/attacks (high) vs Defensive/patient (low)",
        ocean["extraversion"]
    )
    ocean["agreeableness"] = get_trait_input(
        "AGREEABLENESS",
        "Follows the meta (high) vs Rebel/surprise (low)",
        ocean["agreeableness"]
    )
    ocean["neuroticism"] = get_trait_input(
        "NEUROTICISM",
        "Risk-averse/anxious (high) vs Fearless (low)",
        ocean["neuroticism"]
    )

    # --- Step 4: Review ---
    print()
    print("-" * 60)
    print("  Step 4: Review your bAIby")
    print("-" * 60)
    print(f"\n  Name: {name}")
    print(f"  Style: {describe_playstyle(ocean)}")
    print()
    print(f"  OPENNESS:      {show_bar(ocean['openness'])}")
    print(f"  CONFIDENCE:    {show_bar(ocean['confidence'])}")
    print(f"  EXTRAVERSION:  {show_bar(ocean['extraversion'])}")
    print(f"  AGREEABLENESS: {show_bar(ocean['agreeableness'])}")
    print(f"  NEUROTICISM:   {show_bar(ocean['neuroticism'])}")

    print()
    confirm = input("  Create this bAIby? (y/n) [y]: ").strip().lower()
    if confirm == 'n':
        print("  Cancelled.")
        return 0

    # --- Step 5: Create ---
    print()
    print("  Creating bAIby...")

    baiby = create_baiby(
        name=name,
        playstyle='balanced',  # We override traits below
        openness=ocean["openness"],
        confidence=ocean["confidence"],
        extraversion=ocean["extraversion"],
        agreeableness=ocean["agreeableness"],
        neuroticism=ocean["neuroticism"],
    )

    print(f"\n  {'='*60}")
    print(f"  bAIby '{name}' created!")
    print(f"  Playstyle: {describe_playstyle(ocean)}")
    print(f"  Knowledge graph: empty (will fill during battles)")
    print(f"  {'='*60}")
    print()
    print("  Next step: Double-click grind_ladder.bat to battle!")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
