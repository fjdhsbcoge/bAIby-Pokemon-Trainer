"""
School Knowledge: Fixed textbook knowledge for the bAIby's team.

This is the "education" the bAIby receives about its own team before
battling. It includes:
- Type chart (Fire beats Grass, etc.)
- Each team member's role (sweeper, tank, lead, support)
- Team synergies (Sun team, weather, entry hazards)
- Win conditions (what needs to happen for this team to win)
- Priority targets (which Pokemon must stay alive)

TRAIT RANGE: All OCEAN traits are 0.0-1.0 (0% to 100%).
"""

from typing import Dict, List, Optional, Tuple

# ── Type Chart (Gen 3) ──────────────────────────────────────────────

TYPE_CHART = {
    'normal': {'rock': 0.5, 'ghost': 0.0, 'steel': 0.5},
    'fire': {'fire': 0.5, 'water': 0.5, 'grass': 2.0, 'ice': 2.0, 'bug': 2.0,
             'rock': 0.5, 'dragon': 0.5, 'steel': 2.0},
    'water': {'fire': 2.0, 'water': 0.5, 'grass': 0.5, 'ground': 2.0, 'rock': 2.0,
              'dragon': 0.5, 'steel': 0.5},
    'electric': {'water': 2.0, 'electric': 0.5, 'grass': 0.5, 'ground': 0.0,
                 'flying': 2.0, 'dragon': 0.5, 'steel': 0.5},
    'grass': {'fire': 0.5, 'water': 2.0, 'grass': 0.5, 'poison': 0.5, 'ground': 2.0,
              'flying': 0.5, 'bug': 0.5, 'rock': 2.0, 'dragon': 0.5, 'steel': 0.5},
    'ice': {'fire': 0.5, 'water': 0.5, 'grass': 2.0, 'ice': 0.5, 'ground': 2.0,
            'flying': 2.0, 'dragon': 2.0, 'steel': 0.5},
    'fighting': {'normal': 2.0, 'ice': 2.0, 'poison': 0.5, 'flying': 0.5,
                 'psychic': 0.5, 'bug': 0.5, 'rock': 2.0, 'ghost': 0.0,
                 'dark': 2.0, 'steel': 2.0},
    'poison': {'grass': 2.0, 'poison': 0.5, 'ground': 0.5, 'rock': 0.5,
               'ghost': 0.5, 'steel': 0.0},
    'ground': {'fire': 2.0, 'electric': 2.0, 'grass': 0.5, 'poison': 2.0,
               'flying': 0.0, 'bug': 0.5, 'rock': 2.0, 'steel': 2.0},
    'flying': {'electric': 0.5, 'grass': 2.0, 'fighting': 2.0, 'bug': 2.0,
               'rock': 0.5, 'steel': 0.5},
    'psychic': {'fighting': 2.0, 'poison': 2.0, 'psychic': 0.5,
                'dark': 0.0, 'steel': 0.5},
    'bug': {'fire': 0.5, 'grass': 2.0, 'fighting': 0.5, 'poison': 0.5,
            'flying': 0.5, 'psychic': 2.0, 'ghost': 0.5, 'dark': 2.0,
            'steel': 0.5},
    'rock': {'fire': 2.0, 'ice': 2.0, 'fighting': 0.5, 'ground': 0.5,
             'flying': 2.0, 'bug': 2.0, 'steel': 0.5},
    'ghost': {'normal': 0.0, 'psychic': 2.0, 'ghost': 2.0, 'dark': 0.5,
              'steel': 0.5},
    'dragon': {'dragon': 2.0, 'steel': 0.5},
    'dark': {'fighting': 0.5, 'psychic': 2.0, 'ghost': 2.0, 'dark': 0.5,
             'steel': 0.5},
    'steel': {'fire': 0.5, 'water': 0.5, 'electric': 0.5, 'ice': 2.0,
              'rock': 2.0, 'steel': 0.5},
}


def get_effectiveness(move_type: str, defender_types: List[str]) -> float:
    """Get type effectiveness multiplier. School-level knowledge."""
    move_type = move_type.lower()
    total = 1.0
    for def_type in defender_types:
        def_type = def_type.lower()
        if move_type in TYPE_CHART and def_type in TYPE_CHART[move_type]:
            total *= TYPE_CHART[move_type][def_type]
    return total


# ── Pokemon Roles ────────────────────────────────────────────────────

# Standard competitive roles (Gen 3 OU context)
ROLE_DEFINITIONS = {
    'physical_sweeper': {
        'description': 'Fast physical attacker. Needs speed, hits hard.',
        'synergies': [' appreciates_paralysis_support', 'wants_sticky_web'],
        'threats': ['physical_walls', 'priority_users'],
    },
    'special_sweeper': {
        'description': 'Fast special attacker. Needs speed, hits hard with special moves.',
        'synergies': [' appreciates_paralysis_support'],
        'threats': ['special_walls', 'priority_users'],
    },
    'mixed_sweeper': {
        'description': 'Attacks from both sides. Hard to wall.',
        'synergies': [],
        'threats': ['fast_revenge_killers'],
    },
    'physical_wall': {
        'description': 'Takes physical hits. High HP + Defense.',
        'synergies': [' appreciates_heal_support', 'needs_hazard_removal'],
        'threats': ['special_sweepers', 'setup_users'],
    },
    'special_wall': {
        'description': 'Takes special hits. High HP + SpDef.',
        'synergies': [' appreciates_heal_support'],
        'threats': ['physical_sweepers'],
    },
    'hazard_setter': {
        'description': 'Sets up entry hazards (Stealth Rock, Spikes).',
        'synergies': ['works_with_stall', 'punishes_switches'],
        'threats': ['rapid_spin_users', 'taunt_users'],
    },
    'hazard_remover': {
        'description': 'Removes entry hazards.',
        'synergies': ['supports_defensive_teams'],
        'threats': [],
    },
    'revenge_killer': {
        'description': 'Comes in after a teammate dies to pick off weakened threats.',
        'synergies': ['needs_pivot_support'],
        'threats': [],
    },
    'pivot': {
        'description': 'Switches in and out to gain momentum.',
        'synergies': ['works_with_all_roles'],
        'threats': ['entry_hazards'],
    },
    'sun_setter': {
        'description': 'Sets up sunny weather for Chlorophyll/Fire Blast.',
        'synergies': ['chlorophyll_sweepers', 'fire_types'],
        'threats': ['rain_setters', 'tyranitar'],
    },
    'chlorophyll_sweeper': {
        'description': 'Doubles speed in sun. Devastating under sunny day.',
        'synergies': ['needs_sun_support'],
        'threats': ['priority', 'weather_changers'],
    },
    'status_spreader': {
        'description': 'Inflicts status (sleep, paralysis, burn, toxic).',
        'synergies': ['wears_down_defensive_teams'],
        'threats': ['substitute_users', 'heal_bell_users'],
    },
    'phazer': {
        'description': 'Forces opponent to switch (Roar, Whirlwind).',
        'synergies': ['works_with_hazards', 'wears_down_teams'],
        'threats': [],
    },
}

# Role assignments for the default Gen 3 OU Sun team
# NOTE: Roles are assigned based on moveset + team strategy.
# If a Pokemon carries Sunny Day, it's a sun setter (primary or backup).
DEFAULT_TEAM_ROLES = {
    'aggron': ['physical_wall', 'phazer', 'sun_setter'],  # Backup sun setter (carries Sunny Day)
    'dugtrio': ['revenge_killer', 'trapper'],
    'heracross': ['physical_sweeper', 'status_spreader'],
    'victreebel': ['chlorophyll_sweeper', 'status_spreader'],
    'houndoom': ['special_sweeper', 'sun_setter'],  # Primary sun setter
    'magneton': ['trapper', 'pivot'],
}

# Key win conditions for the default team
DEFAULT_WIN_CONDITIONS = [
    "Get Sunny Day up (Houndoom or Aggron)",
    "Sweep with Victreebel under sun (2x speed)",
    "Trap steel types with Magneton so Heracross/Victreebel can sweep",
    "Use Dugtrio to revenge kill faster threats",
    "Keep Houndoom alive — it's the sun setter AND a sweeper",
]

# Priority targets (which Pokemon must survive for the team to work)
DEFAULT_PRIORITY_TARGETS = {
    'high': ['houndoom', 'victreebel'],  # Sun core
    'medium': ['magneton', 'dugtrio'],   # Support
    'low': ['aggron', 'heracross'],      # Can be sacrificed
}


# ── School Knowledge Engine ──────────────────────────────────────────

class SchoolKnowledge:
    """
    Fixed textbook knowledge for the bAIby's team.

    This is NOT learned — it's "taught" before the bAIby ever battles.
    It provides context so the bAIby understands:
    - What each team member does
    - How they work together
    - What needs to happen to win
    """

    def __init__(self, team_str: str = None):
        """
        Args:
            team_str: Showdown-format team string. If None, uses default.
        """
        self.team_str = team_str or ""
        self.pokemon_roles = {}
        self.win_conditions = []
        self.priority_targets = {}
        self._analyze_team()

    def _analyze_team(self):
        """Analyze the team string to extract roles and synergies."""
        if not self.team_str:
            self.pokemon_roles = DEFAULT_TEAM_ROLES.copy()
            self.win_conditions = DEFAULT_WIN_CONDITIONS.copy()
            self.priority_targets = DEFAULT_PRIORITY_TARGETS.copy()
            return

        # Parse team to identify Pokemon
        team_pokemon = []
        for line in self.team_str.strip().split('\n'):
            line = line.strip()
            if not line or line.startswith('-') or line.startswith('Ability:') or line.startswith('EVs:') or line.startswith('Nature') or line.startswith('IVs:'):
                continue
            if '@' in line:
                name = line.split('@')[0].strip().lower()
                team_pokemon.append(name)

        # Assign roles (heuristic — could be smarter)
        for name in team_pokemon:
            clean_name = name.replace(' (f)', '').replace(' (m)', '').strip()
            if clean_name in DEFAULT_TEAM_ROLES:
                self.pokemon_roles[clean_name] = DEFAULT_TEAM_ROLES[clean_name]
            else:
                # Guess role from common patterns
                self.pokemon_roles[clean_name] = self._guess_role(clean_name)

        # Use default win conditions and priorities as baseline
        self.win_conditions = DEFAULT_WIN_CONDITIONS.copy()
        self.priority_targets = DEFAULT_PRIORITY_TARGETS.copy()

    def _guess_role(self, pokemon_name: str) -> List[str]:
        """Guess a Pokemon's role from common patterns."""
        name = pokemon_name.lower()
        # Common patterns
        if any(w in name for w in ['blissey', 'skarmory', 'weezing', 'forretress']):
            return ['physical_wall']
        if any(w in name for w in ['starmie', 'celebi', 'jirachi', 'metagross']):
            return ['mixed_sweeper', 'pivot']
        if any(w in name for w in ['tyranitar', 'salamence', 'gyarados']):
            return ['physical_sweeper']
        if any(w in name for w in ['gengar', 'alakazam', 'gardevoir']):
            return ['special_sweeper']
        if any(w in name for w in ['blaziken', 'swampert']):
            return ['mixed_sweeper']
        if 'charm' in name:
            return ['physical_sweeper']
        if any(w in name for w in ['saur', 'venusaur']):
            return ['status_spreader', 'physical_wall']
        # Default
        return ['balanced']

    def get_roles(self, pokemon_name: str) -> List[str]:
        """Get the roles for a specific Pokemon."""
        name = pokemon_name.lower().strip()
        return self.pokemon_roles.get(name, ['balanced'])

    def is_priority_target(self, pokemon_name: str) -> str:
        """Check if a Pokemon is a priority target to keep alive."""
        name = pokemon_name.lower().strip()
        for priority, mons in self.priority_targets.items():
            if name in [m.lower() for m in mons]:
                return priority
        return 'low'

    def should_switch_out(self, pokemon_name: str, hp_fraction: float) -> bool:
        """
        School knowledge: should this Pokemon switch out at this HP?
        High-priority targets should switch earlier to stay alive.
        """
        priority = self.is_priority_target(pokemon_name)
        if priority == 'high' and hp_fraction < 0.5:
            return True  # Keep the sun setter alive!
        if priority == 'medium' and hp_fraction < 0.3:
            return True
        if priority == 'low' and hp_fraction < 0.15:
            return True
        return False

    def get_win_conditions(self) -> List[str]:
        """Return the team's win conditions."""
        return self.win_conditions

    def get_role_description(self, pokemon_name: str) -> str:
        """Get a human-readable description of a Pokemon's role."""
        roles = self.get_roles(pokemon_name)
        descriptions = []
        for role in roles:
            if role in ROLE_DEFINITIONS:
                descriptions.append(ROLE_DEFINITIONS[role]['description'])
        return " | ".join(descriptions) if descriptions else "Balanced"

    def format_for_prompt(self) -> str:
        """Format school knowledge for LLM prompt context."""
        lines = ["=== TEAM COMPOSITION (School Knowledge) ===", ""]
        for name, roles in self.pokemon_roles.items():
            role_str = ", ".join(roles)
            priority = self.is_priority_target(name)
            lines.append(f"  {name.title()}: {role_str} (priority: {priority})")
        lines.append("")
        lines.append("=== WIN CONDITIONS ===")
        for i, wc in enumerate(self.win_conditions, 1):
            lines.append(f"  {i}. {wc}")
        lines.append("")
        lines.append("=== KEY PRINCIPLES ===")
        lines.append("  - Keep high-priority Pokemon alive")
        lines.append("  - Execute win conditions in order")
        lines.append("  - Switch to resist opponent's type")
        lines.append("")
        return "\n".join(lines)


def get_school_knowledge(team_str: str = None) -> SchoolKnowledge:
    """Factory function to create school knowledge for a team."""
    return SchoolKnowledge(team_str)
