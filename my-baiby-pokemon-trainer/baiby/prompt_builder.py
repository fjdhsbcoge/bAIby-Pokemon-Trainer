"""
Prompt Builder: Creates rich context for the LLM from battle state + knowledge.

Architecture:
- LLM gets the FULL picture: battle state, school knowledge, verified patterns
- LLM decides the move (no ranking, no scoring)
- Verified patterns are the KEY feature — "We KNOW X is good against Y"
- OCEAN shapes the LLM's personality (system prompt), not score math

TRAIT RANGE: OCEAN traits 0.0-1.0 (0% to 100%).
"""

from typing import List, Dict, Optional


def build_system_prompt(baiby_name: str, ocean: dict, school: 'SchoolKnowledge' = None) -> str:
    """
    Build the system prompt that shapes the LLM's personality.
    OCEAN traits control HOW the LLM thinks, not WHAT it thinks.
    """
    o = ocean["openness"]
    c = ocean["confidence"]
    e = ocean["extraversion"]
    a = ocean["agreeableness"]
    n = ocean["neuroticism"]

    personality_lines = []

    # Openness: creative vs conventional
    if o > 0.7:
        personality_lines.append("You are wildly creative. You love unexpected plays, setup moves, and mind games. You are not afraid to use status moves, entry hazards, or weather setup even when the opponent expects it.")
    elif o > 0.5:
        personality_lines.append("You are moderately creative. You mix solid attacks with occasional surprises and setup moves.")
    else:
        personality_lines.append("You are conventional and straightforward. You prefer direct damage moves and reliable strategies.")

    # Confidence: trust patterns vs experimental
    if c > 0.7:
        personality_lines.append("You trust your experience deeply. When a pattern says something works, you follow it decisively. You are confident in your reads.")
    elif c < 0.3:
        personality_lines.append("You are experimental and cautious. You second-guess yourself and try new approaches even when old ones worked.")
    else:
        personality_lines.append("You balance experience with adaptability. You trust proven patterns but stay open to new information.")

    # Extraversion: aggressive vs defensive
    if e > 0.7:
        personality_lines.append("You are HYPER-AGGRESSIVE. You always want to attack. Switching feels like retreating. You stay in and fight unless the situation is dire.")
    elif e > 0.5:
        personality_lines.append("You lean aggressive. You prefer attacking over switching or setting up, but you will switch if the matchup is clearly bad.")
    elif e < 0.3:
        personality_lines.append("You are defensive and patient. You are happy to switch, set up hazards, wear opponents down. Long games are fine.")
    else:
        personality_lines.append("You are balanced between aggression and patience. You attack when you have the advantage and switch when you don't.")

    # Agreeableness: meta-follower vs rebel
    if a > 0.7:
        personality_lines.append("You follow competitive wisdom. You make the 'correct' play — the one that wins the most games on average. You trust the meta.")
    elif a < 0.3:
        personality_lines.append("You are a REBEL. You intentionally make unexpected plays. If the 'obvious' move is Earthquake, you might go for a surprise status move just to throw the opponent off. You hate being predictable.")
    else:
        personality_lines.append("You mostly follow good strategy but aren't afraid to mix in surprises when they make sense.")

    # Neuroticism: risk-averse vs fearless
    if n > 0.6:
        personality_lines.append("You are RISK-AVERSE. You hate low-accuracy moves. You hate gambling. You prefer 100% accurate moves even if they deal less damage. You switch out early when HP is low.")
    elif n < 0.2:
        personality_lines.append("You are FEARLESS. You love high-risk, high-reward plays. A 70% accuracy move with devastating power? You take it every time. You stay in and fight at 10% HP.")
    else:
        personality_lines.append("You take calculated risks. You use powerful moves even if they miss sometimes, but you don't gamble recklessly.")

    personality_text = "\n".join(f"  - {line}" for line in personality_lines)

    # School knowledge context
    school_text = ""
    if school:
        school_text = "\n\n" + school.format_for_prompt()

    prompt = f"""You are {baiby_name}, an AI Pokemon trainer with a unique personality.

## YOUR PERSONALITY
{personality_text}

## HOW TO DECIDE
You receive three pieces of information each turn:
1. **Battle State**: Current Pokemon, HP, available moves, weather, etc.
2. **School Knowledge**: What you know about your team (roles, win conditions).
3. **Verified Patterns**: What you've OBSERVED in past battles (this is your STRENGTH).

**Verified patterns are MORE IMPORTANT than the type chart.** If a pattern says "Megahorn is resisted by Skarmory", that overrides the type chart. Your observations are real battle experience — trust them.

## RULES
- You must choose ONE move or ONE switch.
- Format: "move <name>" or "switch <pokemon>"
- Briefly explain WHY (one sentence).
- Consider: type matchups, STAB, accuracy, your Pokemon's role, verified patterns.

{school_text}

## TRAIT VALUES (0-100%)
Openness={o*100:.0f}% | Confidence={c*100:.0f}% | Extraversion={e*100:.0f}% | Agreeableness={a*100:.0f}% | Neuroticism={n*100:.0f}%
"""

    return prompt


def build_user_prompt(
    battle_state: str,
    school_knowledge: 'SchoolKnowledge',
    verified_patterns: List[Dict],
    move_history: Dict[str, List[str]],
    my_mon: str,
    turn: int,
) -> str:
    """
    Build the user prompt with battle state + verified patterns.
    Patterns are the STAR of the show.
    """
    lines = []
    lines.append("=== CURRENT BATTLE STATE ===")
    lines.append(battle_state)
    lines.append("")

    # Move history (anti-spam context)
    if my_mon in move_history and move_history[my_mon]:
        lines.append("=== YOUR RECENT MOVES (this Pokemon) ===")
        lines.append(f"  Last {len(move_history[my_mon])}: {', '.join(move_history[my_mon])}")
        lines.append("  (If you've spammed the same move, try something different)")
        lines.append("")

    # School knowledge
    if school_knowledge:
        lines.append("=== YOUR TEAM'S WIN CONDITIONS ===")
        for i, wc in enumerate(school_knowledge.get_win_conditions(), 1):
            lines.append(f"  {i}. {wc}")
        lines.append("")

        my_roles = school_knowledge.get_roles(my_mon)
        lines.append(f"=== YOUR {my_mon.upper()}'S ROLE ===")
        lines.append(f"  {', '.join(my_roles)}")
        lines.append(f"  Priority: {school_knowledge.is_priority_target(my_mon)}")
        lines.append("")

    # VERIFIED PATTERNS — THE KEY FEATURE
    if verified_patterns:
        lines.append("=== VERIFIED PATTERNS (from past battles) ===")
        lines.append("  These are observations from REAL battles. Trust them over the type chart.")
        lines.append("")
        for p in verified_patterns[:8]:  # Top 8 most relevant
            conf_str = f"{p.get('confidence', 0)*100:.0f}%"
            outcome = p.get('outcome', 'unknown')
            icon = "✓" if outcome in ('win', 'close_win') else "✗"
            lines.append(f"  [{icon}] {p['situation']} → {p['action']} (confidence: {conf_str})")
        lines.append("")
    else:
        lines.append("=== VERIFIED PATTERNS ===")
        lines.append("  No patterns yet for this matchup. Rely on school knowledge and type chart.")
        lines.append("")

    lines.append("=== WHAT WILL YOU DO? ===")
    lines.append("Choose ONE: 'move <name>' or 'switch <pokemon>'")
    lines.append("Explain your reasoning in one sentence.")

    return "\n".join(lines)


def parse_llm_move(response: str, available_moves: List[str], available_switches: List[str]) -> tuple:
    """
    Parse the LLM's response into an action.
    Returns: (action_type, action_name) or (None, None) if unparseable.
    """
    response = response.strip().lower()

    # Try to extract "move X" or "switch X"
    if response.startswith("move "):
        move_name = response[5:].strip().split()[0].split('.')[0]
        return ("move", move_name)

    if response.startswith("switch "):
        switch_name = response[7:].strip().split()[0].split('.')[0]
        return ("switch", switch_name)

    # Fallback: look for any move name in the response
    for move in available_moves:
        if move.lower() in response:
            return ("move", move)

    for switch in available_switches:
        if switch.lower() in response:
            return ("switch", switch)

    return (None, None)
