"""
Edit an existing bAIby's OCEAN personality.

Usage:
    python edit_personality.py
"""

import sys

try:
    from baiby.baiby import load_baiby, list_baibies
except ImportError:
    print("ERROR: Could not import baiby package.")
    sys.exit(1)


def show_bar(value: float, width: int = 20) -> str:
    filled = int(value * width)
    bar = "=" * filled + "-" * (width - filled)
    return f"[{bar}] {value*100:.0f}%"


def get_trait_input(name: str, description: str, current: float) -> float:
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


def main():
    print("=" * 60)
    print("  Edit bAIby Personality")
    print("=" * 60)
    print()

    # List available bAIbies
    names = list_baibies()
    if not names:
        print("  No bAIbies found. Create one first with create_baiby.bat!")
        return 1

    print("  Your bAIbies:")
    for i, name in enumerate(names, 1):
        b = load_baiby(name)
        if b:
            p = b.profile
            print(f"  [{i}] {name:<15} O={p.openness:.2f} C={p.confidence:.2f} "
                  f"E={p.extraversion:.2f} A={p.agreeableness:.2f} N={p.neuroticism:.2f}")

    print()
    choice = input("  Which bAIby to edit (name or number): ").strip()

    # Resolve choice
    selected_name = None
    if choice.isdigit() and 1 <= int(choice) <= len(names):
        selected_name = names[int(choice) - 1]
    elif choice in names:
        selected_name = choice
    else:
        print(f"  '{choice}' not found.")
        return 1

    baiby = load_baiby(selected_name)
    if not baiby:
        print(f"  Error loading '{selected_name}'.")
        return 1

    p = baiby.profile
    print(f"\n  Editing '{selected_name}'")
    print(f"  Current traits:")
    print(f"    O={p.openness:.2f} C={p.confidence:.2f} E={p.extraversion:.2f} "
          f"A={p.agreeableness:.2f} N={p.neuroticism:.2f}")
    print()
    print("  Enter new values (0-100) or press Enter to keep current.")

    # Edit each trait
    p.openness = get_trait_input("OPENNESS", "Creative (high) vs Safe (low)", p.openness)
    p.confidence = get_trait_input("CONFIDENCE", "Trusts patterns (high) vs Experimental (low)", p.confidence)
    p.extraversion = get_trait_input("EXTRAVERSION", "Aggressive (high) vs Defensive (low)", p.extraversion)
    p.agreeableness = get_trait_input("AGREEABLENESS", "Follows meta (high) vs Rebel (low)", p.agreeableness)
    p.neuroticism = get_trait_input("NEUROTICISM", "Risk-averse (high) vs Fearless (low)", p.neuroticism)

    # Save
    baiby.save()
    print(f"\n  '{selected_name}' updated!")
    print(f"  New: O={p.openness:.2f} C={p.confidence:.2f} E={p.extraversion:.2f} "
          f"A={p.agreeableness:.2f} N={p.neuroticism:.2f}")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
