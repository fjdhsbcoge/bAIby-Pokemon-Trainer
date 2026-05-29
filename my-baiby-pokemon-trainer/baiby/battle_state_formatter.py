"""
Battle State Formatter: Converts PokeEnv battle state into text.

Produces two formats:
1. Compact format (for bAIby decision engine)
2. Rich format (for LLM prompting)

Also parses LLM responses back into move choices.
"""

import re
from typing import List, Optional, Tuple

from poke_env import AccountConfiguration, Player, ShowdownServerConfiguration


# ── Format Battle State ──────────────────────────────────────────────

def format_battle_compact(battle) -> str:
    """Compact format for the bAIby decision engine."""
    lines = []

    # My active
    me = battle.active_pokemon
    if me:
        hp_pct = me.current_hp_fraction * 100
        lines.append(f"MY: {me.species} ({hp_pct:.0f}% HP, {me.type_1}/{me.type_2 or ''})")
        lines.append(f"  Stats: Atk{me.stats.get('atk',0)} Def{me.stats.get('def',0)} SpA{me.stats.get('spa',0)} SpD{me.stats.get('spd',0)} Spe{me.stats.get('spe',0)}")
        if me.item:
            lines.append(f"  Item: {me.item}")
        if me.ability:
            lines.append(f"  Ability: {me.ability}")
        if me.status:
            lines.append(f"  Status: {me.status}")
        # Boosts
        boosts = {k: v for k, v in me.boosts.items() if v != 0}
        if boosts:
            lines.append(f"  Boosts: {boosts}")

    # Opponent active
    opp = battle.opponent_active_pokemon
    if opp:
        hp_pct = opp.current_hp_fraction * 100
        lines.append(f"OPP: {opp.species} ({hp_pct:.0f}% HP, {opp.type_1}/{opp.type_2 or ''})")
        if opp.item:
            lines.append(f"  Item: {opp.item}")
        if opp.ability:
            lines.append(f"  Ability: {opp.ability}")
        if opp.status:
            lines.append(f"  Status: {opp.status}")

    # Available moves
    if battle.available_moves:
        lines.append("MOVES:")
        for move in battle.available_moves:
            # Calculate rough damage estimate
            lines.append(f"  [{move.type}] {move.id} | Pow:{move.base_power} | Acc:{move.accuracy}")
    else:
        lines.append("MOVES: (forced switch or struggle)")

    # Available switches
    if battle.available_switches:
        lines.append("SWITCH:")
        for pkmn in battle.available_switches:
            hp = pkmn.current_hp_fraction * 100
            lines.append(f"  {pkmn.species} ({hp:.0f}% HP)")

    # Field conditions
    if battle.weather:
        lines.append(f"WEATHER: {battle.weather}")
    if battle.fields:
        lines.append(f"FIELD: {', '.join(str(f) for f in battle.fields)}")
    if battle.side_conditions:
        lines.append(f"MY_SIDE: {', '.join(str(c) for c in battle.side_conditions)}")
    if battle.opponent_side_conditions:
        lines.append(f"OPP_SIDE: {', '.join(str(c) for c in battle.opponent_side_conditions)}")

    return "\n".join(lines)


def format_battle_for_llm(battle, baiby_name: str = "bAIby", personality_hint: str = "") -> str:
    """Rich format for LLM prompt — includes strategic context."""
    me = battle.active_pokemon
    opp = battle.opponent_active_pokemon

    prompt = f"""You are {baiby_name}, a Pokemon trainer making a decision in a competitive battle.
{personality_hint}

## Battle State

### Your Active Pokemon
- Species: {me.species if me else "?"}
- HP: {me.current_hp_fraction * 100:.0f}%
- Type: {me.type_1}/{me.type_2 or "None" if me else "?"}
- Stats: ATK:{me.stats.get('atk', '?') if me else '?'} DEF:{me.stats.get('def', '?') if me else '?'} SPA:{me.stats.get('spa', '?') if me else '?'} SPD:{me.stats.get('spd', '?') if me else '?'} SPE:{me.stats.get('spe', '?') if me else '?'}
- Item: {me.item if me and me.item else "None"}
- Ability: {me.ability if me and me.ability else "None"}
- Status: {me.status if me and me.status else "None"}

### Opponent Active Pokemon
- Species: {opp.species if opp else "?"}
- HP: {opp.current_hp_fraction * 100:.0f}%
- Type: {opp.type_1}/{opp.type_2 or "None" if opp else "?"}
- Item: {opp.item if opp and opp.item else "Unknown"}
- Ability: {opp.ability if opp and opp.ability else "Unknown"}
- Status: {opp.status if opp and opp.status else "None"}

### Your Available Moves
"""

    if battle.available_moves:
        for move in battle.available_moves:
            prompt += f"- [{move.type}] {move.id} | Power:{move.base_power} | Acc:{move.accuracy} | Priority:{move.priority}\n"
    else:
        prompt += "- (no moves available, must switch)\n"

    prompt += "\n### Available Switches\n"
    if battle.available_switches:
        for pkmn in battle.available_switches:
            hp = pkmn.current_hp_fraction * 100
            prompt += f"- {pkmn.species} ({hp:.0f}% HP, {pkmn.type_1}/{pkmn.type_2 or 'None'})\n"
    else:
        prompt += "- (no switches available)\n"

    if battle.weather:
        prompt += f"\nWeather: {battle.weather}\n"
    if battle.fields:
        prompt += f"Field effects: {', '.join(str(f) for f in battle.fields)}\n"

    prompt += """
## Decision

Pick ONE action. Respond with ONLY the move name or switch target (format: "switch <species>").

Examples:
  earthquake
  switch charizard
  stealthrock
  closecombat

Your choice:"""

    return prompt


def parse_llm_response(response: str) -> Tuple[str, str]:
    """
    Parse LLM response into (action_type, action).
    action_type is 'move' or 'switch'
    action is the move id or pokemon species
    """
    response = response.strip().lower()

    # Handle "switch x" format
    if response.startswith("switch "):
        target = response.replace("switch ", "").strip()
        return ("switch", target)

    # Clean up the response — just take the first word
    # Remove punctuation
    cleaned = re.sub(r'[^a-z0-9]', '', response.split()[0] if response else "")
    if cleaned:
        return ("move", cleaned)

    # Fallback
    return ("move", "tackle")


# ── Teambuilder: Convert our team format to Showdown format ─────────

def team_to_showdown_format(team: List[dict]) -> str:
    """
    Convert bAIby team format to Pokemon Showdown team format.

    Input: [{"name": "Garchomp", "moves": ["Earthquake", "Stone Edge", "Swords Dance", "Stealth Rock"]}, ...]
    Output: Showdown importable format
    """
    lines = []
    for pokemon in team:
        name = pokemon.get("name", "Magikarp")
        moves = pokemon.get("moves", ["Splash", "Tackle"])

        lines.append(name)
        # Default EVs (252 in best stats)
        lines.append("Ability: Adaptability")
        lines.append("EVs: 252 Atk / 4 SpD / 252 Spe")
        lines.append("Adamant Nature")
        for move in moves[:4]:
            lines.append(f"- {move}")
        lines.append("")

    return "\n".join(lines)


def create_random_team() -> str:
    """Create a Gen 3 OU team in Showdown format."""
    return """Tyranitar @ Leftovers
Ability: Sand Stream
EVs: 252 HP / 4 Atk / 252 SpD
Careful Nature
- Rock Slide
- Earthquake
- Pursuit
- Roar

Swampert @ Leftovers
Ability: Torrent
EVs: 252 HP / 4 Atk / 252 Def
Relaxed Nature
- Earthquake
- Ice Beam
- Hydro Pump
- Protect

Skarmory @ Leftovers
Ability: Sturdy
EVs: 252 HP / 4 Atk / 252 Def
Impish Nature
- Drill Peck
- Whirlwind
- Spikes
- Rest

Gengar @ Leftovers
Ability: Levitate
EVs: 4 HP / 252 SpA / 252 Spe
Timid Nature
- Thunderbolt
- Ice Punch
- Giga Drain
- Explosion

Metagross @ Choice Band
Ability: Clear Body
EVs: 252 Atk / 4 SpD / 252 Spe
Adamant Nature
- Meteor Mash
- Earthquake
- Rock Slide
- Explosion

Zapdos @ Leftovers
Ability: Pressure
EVs: 252 HP / 4 SpA / 252 Spe
Timid Nature
- Thunderbolt
- Hidden Power
- Baton Pass
- Substitute
"""
