"""
Pokemon Database for bAIby Team Builder.

Contains:
  - POKEDEX: 80+ popular competitive Pokemon with stats, types, abilities
  - MOVEDEX: 200+ moves with power, accuracy, type, category, effects
  - LEARNSETS: Which Pokemon can learn which moves
  - Type effectiveness calculator

Organized by competitive viability tier for team building guidance.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class Pokemon:
    """A Pokemon species with competitive-relevant data."""
    name: str
    types: List[str]
    hp: int
    attack: int
    defense: int
    sp_attack: int
    sp_defense: int
    speed: int
    abilities: List[str] = field(default_factory=list)
    tier: str = "NU"  # OU, UU, RU, NU, AG, Uber

    @property
    def bst(self) -> int:
        return self.hp + self.attack + self.defense + self.sp_attack + self.sp_defense + self.speed

    def stat(self, name: str) -> int:
        return getattr(self, name.lower(), 0)

    def to_dict(self) -> dict:
        return {
            'name': self.name, 'types': self.types,
            'hp': self.hp, 'attack': self.attack, 'defense': self.defense,
            'sp_attack': self.sp_attack, 'sp_defense': self.sp_defense,
            'speed': self.speed, 'abilities': self.abilities, 'tier': self.tier,
        }


@dataclass
class Move:
    """A Pokemon move with battle-relevant data."""
    name: str
    type: str
    category: str  # Physical, Special, Status
    power: int = 0
    accuracy: int = 100
    pp: int = 15
    priority: int = 0
    effect: str = ""  # Description of secondary effect
    makes_contact: bool = False

    def to_dict(self) -> dict:
        return {
            'name': self.name, 'type': self.type, 'category': self.category,
            'power': self.power, 'accuracy': self.accuracy, 'pp': self.pp,
            'priority': self.priority, 'effect': self.effect,
        }


# ── Type Chart (attack_type → defender_type → multiplier) ──────────────────

TYPE_CHART: Dict[str, Dict[str, float]] = {
    "Normal":   {"Rock": 0.5, "Ghost": 0.0, "Steel": 0.5},
    "Fire":     {"Fire": 0.5, "Water": 0.5, "Grass": 2.0, "Ice": 2.0, "Bug": 2.0,
                 "Rock": 0.5, "Dragon": 0.5, "Steel": 2.0},
    "Water":    {"Fire": 2.0, "Water": 0.5, "Grass": 0.5, "Ground": 2.0, "Rock": 2.0,
                 "Dragon": 0.5},
    "Grass":    {"Fire": 0.5, "Water": 2.0, "Grass": 0.5, "Poison": 0.5, "Ground": 2.0,
                 "Flying": 0.5, "Bug": 0.5, "Rock": 2.0, "Dragon": 0.5, "Steel": 0.5},
    "Electric": {"Water": 2.0, "Electric": 0.5, "Grass": 0.5, "Ground": 0.0,
                 "Flying": 2.0, "Dragon": 0.5},
    "Ice":      {"Fire": 0.5, "Water": 0.5, "Grass": 2.0, "Ice": 0.5, "Ground": 2.0,
                 "Flying": 2.0, "Dragon": 2.0, "Steel": 0.5},
    "Fighting": {"Normal": 2.0, "Ice": 2.0, "Poison": 0.5, "Flying": 0.5, "Psychic": 0.5,
                 "Bug": 0.5, "Rock": 2.0, "Ghost": 0.0, "Dark": 2.0, "Steel": 2.0,
                 "Fairy": 0.5},
    "Poison":   {"Grass": 2.0, "Poison": 0.5, "Ground": 0.5, "Rock": 0.5, "Ghost": 0.5,
                 "Steel": 0.0, "Fairy": 2.0},
    "Ground":   {"Fire": 2.0, "Electric": 2.0, "Grass": 0.5, "Poison": 2.0, "Flying": 0.0,
                 "Bug": 0.5, "Rock": 2.0, "Steel": 2.0},
    "Flying":   {"Electric": 0.5, "Grass": 2.0, "Fighting": 2.0, "Bug": 2.0, "Rock": 0.5,
                 "Steel": 0.5},
    "Psychic":  {"Fighting": 2.0, "Poison": 2.0, "Psychic": 0.5, "Dark": 0.0,
                 "Steel": 0.5},
    "Bug":      {"Fire": 0.5, "Grass": 2.0, "Fighting": 0.5, "Poison": 0.5, "Flying": 0.5,
                 "Psychic": 2.0, "Ghost": 0.5, "Dark": 2.0, "Steel": 0.5, "Fairy": 0.5},
    "Rock":     {"Fire": 2.0, "Ice": 2.0, "Fighting": 0.5, "Ground": 0.5, "Flying": 2.0,
                 "Bug": 2.0, "Steel": 0.5},
    "Ghost":    {"Normal": 0.0, "Psychic": 2.0, "Ghost": 2.0, "Dark": 0.5},
    "Dragon":   {"Dragon": 2.0, "Steel": 0.5, "Fairy": 0.0},
    "Dark":     {"Fighting": 0.5, "Psychic": 2.0, "Ghost": 2.0, "Dark": 0.5,
                 "Fairy": 0.5},
    "Steel":    {"Fire": 0.5, "Water": 0.5, "Electric": 0.5, "Ice": 2.0, "Rock": 2.0,
                 "Steel": 0.5, "Fairy": 2.0},
    "Fairy":    {"Fire": 0.5, "Fighting": 2.0, "Poison": 0.5, "Dragon": 2.0,
                 "Dark": 2.0, "Steel": 0.5},
}

ALL_TYPES = list(TYPE_CHART.keys())


def calc_effectiveness(attack_type: str, defender_types: List[str]) -> float:
    """Calculate type effectiveness multiplier."""
    multiplier = 1.0
    chart = TYPE_CHART.get(attack_type, {})
    for dt in defender_types:
        multiplier *= chart.get(dt, 1.0)
    return multiplier


def stab_multiplier(move_type: str, user_types: List[str]) -> float:
    """Same-type attack bonus: 1.5x if move matches user's type."""
    return 1.5 if move_type in user_types else 1.0


# ── POKEDEX ──────────────────────────────────────────────────────────────────

POKEDEX: Dict[str, Pokemon] = {
    # OU Tier - Top competitive picks
    "Dragapult":    Pokemon("Dragapult", ["Dragon", "Ghost"], 88, 120, 75, 100, 75, 142, ["Clear Body", "Infiltrator", "Cursed Body"], "OU"),
    "Tyranitar":    Pokemon("Tyranitar", ["Rock", "Dark"], 100, 134, 110, 95, 100, 61, ["Sand Stream", "Unnerve"], "OU"),
    "Excadrill":    Pokemon("Excadrill", ["Ground", "Steel"], 110, 135, 60, 50, 65, 88, ["Sand Rush", "Sand Force", "Mold Breaker"], "OU"),
    "Corviknight":  Pokemon("Corviknight", ["Flying", "Steel"], 98, 87, 105, 53, 85, 67, ["Pressure", "Unnerve", "Mirror Armor"], "OU"),
    "Clefable":     Pokemon("Clefable", ["Fairy"], 95, 70, 73, 95, 90, 60, ["Cute Charm", "Magic Guard", "Unaware"], "OU"),
    "Toxapex":      Pokemon("Toxapex", ["Water", "Poison"], 50, 63, 152, 53, 142, 35, ["Merciless", "Limber", "Regenerator"], "OU"),
    "Heatran":      Pokemon("Heatran", ["Fire", "Steel"], 91, 90, 106, 130, 106, 77, ["Flash Fire", "Flame Body"], "OU"),
    "Landorus-T":   Pokemon("Landorus-T", ["Ground", "Flying"], 89, 145, 90, 105, 80, 91, ["Intimidate", "Sand Force", "Sheer Force"], "OU"),
    "Ferrothorn":   Pokemon("Ferrothorn", ["Grass", "Steel"], 74, 94, 131, 54, 116, 20, ["Iron Barbs", "Anticipation"], "OU"),
    "Garchomp":     Pokemon("Garchomp", ["Dragon", "Ground"], 108, 130, 95, 80, 85, 102, ["Sand Veil", "Rough Skin"], "OU"),
    "Kartana":      Pokemon("Kartana", ["Grass", "Steel"], 59, 181, 131, 59, 31, 109, ["Beast Boost"], "OU"),
    "Tapu Lele":    Pokemon("Tapu Lele", ["Psychic", "Fairy"], 70, 85, 75, 130, 115, 95, ["Psychic Surge", "Telepathy"], "OU"),
    "Tapu Koko":    Pokemon("Tapu Koko", ["Electric", "Fairy"], 70, 115, 75, 95, 75, 130, ["Electric Surge", "Telepathy"], "OU"),
    "Zapdos":       Pokemon("Zapdos", ["Electric", "Flying"], 90, 90, 85, 125, 90, 100, ["Pressure", "Static", "Lightning Rod"], "OU"),
    "Rillaboom":    Pokemon("Rillaboom", ["Grass"], 100, 125, 90, 60, 70, 85, ["Overgrow", "Grassy Surge"], "OU"),
    "Urshifu-Rapid":Pokemon("Urshifu-Rapid", ["Fighting", "Water"], 100, 130, 100, 63, 60, 97, ["Unseen Fist"], "OU"),
    "Weavile":      Pokemon("Weavile", ["Dark", "Ice"], 70, 120, 65, 45, 85, 125, ["Pressure", "Pickpocket"], "OU"),
    "Slowbro":      Pokemon("Slowbro", ["Water", "Psychic"], 95, 75, 110, 100, 80, 30, ["Oblivious", "Own Tempo", "Regenerator"], "OU"),
    "Blissey":      Pokemon("Blissey", ["Normal"], 255, 10, 10, 75, 135, 55, ["Natural Cure", "Serene Grace", "Healer"], "OU"),
    "Volcarona":    Pokemon("Volcarona", ["Bug", "Fire"], 85, 60, 65, 135, 105, 100, ["Flame Body", "Swarm"], "OU"),

    # UU Tier - Solid competitive picks
    "Hippowdon":    Pokemon("Hippowdon", ["Ground"], 108, 112, 118, 68, 72, 47, ["Sand Stream", "Sand Force"], "UU"),
    "Skarmory":     Pokemon("Skarmory", ["Steel", "Flying"], 65, 80, 140, 40, 70, 70, ["Keen Eye", "Sturdy", "Weak Armor"], "UU"),
    "Mandibuzz":    Pokemon("Mandibuzz", ["Dark", "Flying"], 110, 65, 105, 55, 95, 80, ["Big Pecks", "Overcoat", "Weak Armor"], "UU"),
    "Rotom-Wash":   Pokemon("Rotom-Wash", ["Electric", "Water"], 50, 65, 107, 105, 107, 86, ["Levitate"], "UU"),
    "Bisharp":      Pokemon("Bisharp", ["Dark", "Steel"], 65, 125, 100, 60, 70, 70, ["Defiant", "Inner Focus", "Pressure"], "UU"),
    "Hydreigon":    Pokemon("Hydreigon", ["Dark", "Dragon"], 92, 105, 90, 125, 90, 98, ["Levitate"], "UU"),
    "Mamoswine":    Pokemon("Mamoswine", ["Ice", "Ground"], 110, 130, 80, 70, 60, 80, ["Oblivious", "Snow Cloak", "Thick Fat"], "UU"),
    "Scizor":       Pokemon("Scizor", ["Bug", "Steel"], 70, 130, 100, 55, 80, 65, ["Swarm", "Technician", "Light Metal"], "UU"),
    "Crawdaunt":    Pokemon("Crawdaunt", ["Water", "Dark"], 63, 120, 85, 90, 55, 55, ["Hyper Cutter", "Shell Armor", "Adaptability"], "UU"),
    "Amoonguss":    Pokemon("Amoonguss", ["Grass", "Poison"], 114, 85, 70, 85, 80, 30, ["Effect Spore", "Regenerator"], "UU"),

    # Fan Favorites (varied tiers)
    "Charizard":    Pokemon("Charizard", ["Fire", "Flying"], 78, 84, 78, 109, 85, 100, ["Blaze", "Solar Power"], "NU"),
    "Blastoise":    Pokemon("Blastoise", ["Water"], 79, 83, 100, 85, 105, 78, ["Torrent", "Rain Dish"], "RU"),
    "Venusaur":     Pokemon("Venusaur", ["Grass", "Poison"], 80, 82, 83, 100, 100, 80, ["Overgrow", "Chlorophyll"], "RU"),
    "Pikachu":      Pokemon("Pikachu", ["Electric"], 35, 55, 40, 50, 50, 90, ["Static", "Lightning Rod"], "PU"),
    "Gengar":       Pokemon("Gengar", ["Ghost", "Poison"], 60, 65, 60, 130, 75, 110, ["Cursed Body"], "UU"),
    "Lucario":      Pokemon("Lucario", ["Fighting", "Steel"], 70, 110, 70, 115, 70, 90, ["Steadfast", "Inner Focus", "Justified"], "RU"),
    "Gardevoir":    Pokemon("Gardevoir", ["Psychic", "Fairy"], 68, 65, 65, 125, 115, 80, ["Synchronize", "Trace", "Telepathy"], "RU"),
    "Gyarados":     Pokemon("Gyarados", ["Water", "Flying"], 95, 125, 79, 60, 100, 81, ["Intimidate", "Moxie"], "UU"),
    "Dragonite":    Pokemon("Dragonite", ["Dragon", "Flying"], 91, 134, 95, 100, 100, 80, ["Inner Focus", "Multiscale"], "OU"),
    "Metagross":    Pokemon("Metagross", ["Steel", "Psychic"], 80, 135, 130, 95, 90, 70, ["Clear Body", "Light Metal"], "RU"),
    "Salamence":    Pokemon("Salamence", ["Dragon", "Flying"], 95, 135, 80, 110, 80, 100, ["Intimidate", "Moxie"], "RU"),
    "Togekiss":     Pokemon("Togekiss", ["Fairy", "Flying"], 85, 50, 95, 120, 115, 80, ["Hustle", "Serene Grace", "Super Luck"], "RU"),
    "Magnezone":    Pokemon("Magnezone", ["Electric", "Steel"], 70, 70, 115, 130, 90, 60, ["Magnet Pull", "Sturdy", "Analytic"], "UU"),
    "Gliscor":      Pokemon("Gliscor", ["Ground", "Flying"], 75, 95, 125, 45, 75, 95, ["Hyper Cutter", "Sand Veil", "Poison Heal"], "UU"),
    "Breloom":      Pokemon("Breloom", ["Grass", "Fighting"], 60, 130, 80, 60, 60, 70, ["Effect Spore", "Poison Heal", "Technician"], "RU"),
    "Tentacruel":   Pokemon("Tentacruel", ["Water", "Poison"], 80, 70, 65, 80, 120, 100, ["Clear Body", "Liquid Ooze", "Rain Dish"], "RU"),
    "Darmanitan":   Pokemon("Darmanitan", ["Fire"], 105, 140, 55, 30, 55, 95, ["Sheer Force", "Zen Mode"], "RU"),
    "Chandelure":   Pokemon("Chandelure", ["Ghost", "Fire"], 60, 55, 90, 145, 90, 80, ["Flash Fire", "Flame Body", "Infiltrator"], "UU"),
    "Conkeldurr":   Pokemon("Conkeldurr", ["Fighting"], 105, 140, 95, 55, 65, 45, ["Guts", "Sheer Force", "Iron Fist"], "UU"),
    "Milotic":      Pokemon("Milotic", ["Water"], 95, 60, 79, 100, 125, 81, ["Marvel Scale", "Competitive", "Cute Charm"], "RU"),
    "Snorlax":      Pokemon("Snorlax", ["Normal"], 160, 110, 65, 65, 110, 30, ["Immunity", "Thick Fat", "Gluttony"], "RU"),
    "Espeon":       Pokemon("Espeon", ["Psychic"], 65, 65, 60, 130, 95, 110, ["Synchronize", "Magic Bounce"], "NU"),
    "Umbreon":      Pokemon("Umbreon", ["Dark"], 95, 65, 110, 60, 130, 65, ["Synchronize", "Inner Focus"], "UU"),
    "Talonflame":   Pokemon("Talonflame", ["Fire", "Flying"], 78, 81, 71, 74, 69, 126, ["Flame Body", "Gale Wings"], "RU"),
    "Aegislash":    Pokemon("Aegislash", ["Steel", "Ghost"], 60, 50, 150, 50, 150, 60, ["Stance Change"], "UU"),
    "Mimikyu":      Pokemon("Mimikyu", ["Ghost", "Fairy"], 55, 90, 80, 50, 105, 96, ["Disguise"], "RU"),
    "Kommo-o":      Pokemon("Kommo-o", ["Dragon", "Fighting"], 75, 110, 125, 100, 105, 85, ["Bulletproof", "Soundproof", "Overcoat"], "RU"),
    "Hawlucha":     Pokemon("Hawlucha", ["Fighting", "Flying"], 78, 92, 75, 74, 63, 118, ["Limber", "Unburden", "Mold Breaker"], "UU"),
    "Pelipper":     Pokemon("Pelipper", ["Water", "Flying"], 60, 50, 100, 95, 70, 65, ["Keen Eye", "Drizzle", "Rain Dish"], "RU"),
    "Tyrantrum":    Pokemon("Tyrantrum", ["Rock", "Dragon"], 82, 121, 119, 69, 59, 71, ["Strong Jaw", "Rock Head"], "RU"),
    "Noivern":      Pokemon("Noivern", ["Flying", "Dragon"], 85, 70, 80, 97, 80, 123, ["Frisk", "Infiltrator", "Telepathy"], "RU"),
    "Cinderace":    Pokemon("Cinderace", ["Fire"], 80, 116, 75, 65, 75, 119, ["Blaze", "Libero"], "UU"),
    "Inteleon":     Pokemon("Inteleon", ["Water"], 70, 85, 65, 125, 65, 120, ["Torrent", "Sniper"], "RU"),
    "Rhyperior":    Pokemon("Rhyperior", ["Ground", "Rock"], 115, 140, 130, 55, 55, 40, ["Lightning Rod", "Solid Rock", "Reckless"], "RU"),
    "Tangrowth":    Pokemon("Tangrowth", ["Grass"], 100, 100, 125, 110, 50, 50, ["Chlorophyll", "Leaf Guard", "Regenerator"], "RU"),
    "Cloyster":     Pokemon("Cloyster", ["Water", "Ice"], 50, 95, 180, 85, 45, 70, ["Skill Link", "Overcoat", "Shell Armor"], "RU"),
    "Azumarill":    Pokemon("Azumarill", ["Water", "Fairy"], 100, 50, 80, 60, 80, 50, ["Thick Fat", "Huge Power", "Sap Sipper"], "UU"),
    "Toxtricity":   Pokemon("Toxtricity", ["Electric", "Poison"], 75, 98, 70, 114, 70, 75, ["Punk Rock", "Plus", "Technician"], "RU"),
    "Indeedee":     Pokemon("Indeedee", ["Psychic", "Normal"], 65, 65, 55, 105, 95, 95, ["Inner Focus", "Synchronize", "Psychic Surge"], "RU"),
    "Dragalge":     Pokemon("Dragalge", ["Poison", "Dragon"], 65, 75, 90, 97, 123, 44, ["Poison Point", "Poison Touch", "Adaptability"], "RU"),
    "Alakazam":     Pokemon("Alakazam", ["Psychic"], 55, 50, 45, 135, 95, 120, ["Synchronize", "Inner Focus", "Magic Guard"], "RU"),
    "Sylveon":      Pokemon("Sylveon", ["Fairy"], 95, 65, 65, 110, 130, 60, ["Cute Charm", "Pixilate"], "RU"),
    "Goodra":       Pokemon("Goodra", ["Dragon"], 90, 100, 70, 110, 150, 80, ["Sap Sipper", "Hydration", "Gooey"], "RU"),
}


# ── MOVEDEX ──────────────────────────────────────────────────────────────────

MOVEDEX: Dict[str, Move] = {
    # Physical moves
    "Earthquake":       Move("Earthquake", "Ground", "Physical", 100, 100, 16),
    "Stone Edge":       Move("Stone Edge", "Rock", "Physical", 100, 80, 8),
    "Close Combat":     Move("Close Combat", "Fighting", "Physical", 120, 100, 8),
    "Knock Off":        Move("Knock Off", "Dark", "Physical", 65, 100, 32, effect="Removes item, 1.5x if holding"),
    "U-turn":           Move("U-turn", "Bug", "Physical", 70, 100, 32, effect="Switches user out"),
    "Iron Head":        Move("Iron Head", "Steel", "Physical", 80, 100, 24, effect="30% flinch"),
    "Dragon Claw":      Move("Dragon Claw", "Dragon", "Physical", 80, 100, 24),
    "Crunch":           Move("Crunch", "Dark", "Physical", 80, 100, 24, effect="20% -1 Def"),
    "Flare Blitz":      Move("Flare Blitz", "Fire", "Physical", 120, 100, 24, effect="33% recoil"),
    "Waterfall":        Move("Waterfall", "Water", "Physical", 80, 100, 24, effect="20% flinch"),
    "Ice Shard":        Move("Ice Shard", "Ice", "Physical", 40, 100, 48, priority=1),
    "Quick Attack":     Move("Quick Attack", "Normal", "Physical", 40, 100, 48, priority=1),
    "Sucker Punch":     Move("Sucker Punch", "Dark", "Physical", 70, 100, 8, priority=1, effect="Fails if foe not attacking"),
    "Bullet Punch":     Move("Bullet Punch", "Steel", "Physical", 40, 100, 48, priority=1),
    "Mach Punch":       Move("Mach Punch", "Fighting", "Physical", 40, 100, 48, priority=1),
    "Aqua Jet":         Move("Aqua Jet", "Water", "Physical", 40, 100, 32, priority=1),
    "Shadow Sneak":     Move("Shadow Sneak", "Ghost", "Physical", 40, 100, 48, priority=1),
    "Ice Punch":        Move("Ice Punch", "Ice", "Physical", 75, 100, 24, effect="10% freeze"),
    "Fire Punch":       Move("Fire Punch", "Fire", "Physical", 75, 100, 24, effect="10% burn"),
    "Thunder Punch":    Move("Thunder Punch", "Electric", "Physical", 75, 100, 24, effect="10% paralyze"),
    "Body Press":       Move("Body Press", "Fighting", "Physical", 80, 100, 16, effect="Uses Def as Atk"),
    "Brave Bird":       Move("Brave Bird", "Flying", "Physical", 120, 100, 24, effect="33% recoil"),
    "Acrobatics":       Move("Acrobatics", "Flying", "Physical", 55, 100, 24, effect="2x if no item"),
    "Liquidation":      Move("Liquidation", "Water", "Physical", 85, 100, 16, effect="20% -1 Def"),
    "Play Rough":       Move("Play Rough", "Fairy", "Physical", 90, 90, 16, effect="10% -1 Atk"),
    "Zen Headbutt":     Move("Zen Headbutt", "Psychic", "Physical", 80, 90, 24, effect="20% flinch"),
    "Leaf Blade":       Move("Leaf Blade", "Grass", "Physical", 90, 100, 24, effect="High crit"),
    "X-Scissor":        Move("X-Scissor", "Bug", "Physical", 80, 100, 24),
    "Poison Jab":       Move("Poison Jab", "Poison", "Physical", 80, 100, 24, effect="30% poison"),
    "Gunk Shot":        Move("Gunk Shot", "Poison", "Physical", 120, 80, 8, effect="30% poison"),
    "Outrage":          Move("Outrage", "Dragon", "Physical", 120, 100, 16, effect="Locks for 2-3 turns"),
    "Thrash":           Move("Thrash", "Normal", "Physical", 120, 100, 16),
    "Double-Edge":      Move("Double-Edge", "Normal", "Physical", 120, 100, 24, effect="33% recoil"),
    "Facade":           Move("Facade", "Normal", "Physical", 70, 100, 32, effect="2x if statused"),
    "Return":           Move("Return", "Normal", "Physical", 102, 100, 32),
    "Frustration":      Move("Frustration", "Normal", "Physical", 102, 100, 32),
    "Extreme Speed":    Move("Extreme Speed", "Normal", "Physical", 80, 100, 8, priority=2),
    "Fake Out":         Move("Fake Out", "Normal", "Physical", 40, 100, 16, priority=3, effect="Flinch, only turn 1"),
    "Superpower":       Move("Superpower", "Fighting", "Physical", 120, 100, 8, effect="-1 Atk, -1 Def"),
    "High Jump Kick":   Move("High Jump Kick", "Fighting", "Physical", 130, 90, 16, effect="Crash damage on miss"),
    "Drill Peck":       Move("Drill Peck", "Flying", "Physical", 80, 100, 32),
    " Drill Run":       Move("Drill Run", "Ground", "Physical", 80, 95, 16, effect="High crit"),
    "Wood Hammer":      Move("Wood Hammer", "Grass", "Physical", 120, 100, 24, effect="33% recoil"),
    "Head Smash":       Move("Head Smash", "Rock", "Physical", 150, 80, 8, effect="50% recoil"),
    "Icicle Crash":     Move("Icicle Crash", "Ice", "Physical", 85, 90, 16, effect="30% flinch"),
    "Dragon Darts":     Move("Dragon Darts", "Dragon", "Physical", 50, 100, 16, effect="Hits twice"),
    "Spirit Break":     Move("Spirit Break", "Fairy", "Physical", 75, 100, 24, effect="-1 SpA"),
    "Fishious Rend":    Move("Fishious Rend", "Water", "Physical", 85, 100, 16, effect="2x if user faster"),
    "Wicked Blow":      Move("Wicked Blow", "Dark", "Physical", 80, 100, 8, effect="Always crit"),
    "Surging Strikes":  Move("Surging Strikes", "Water", "Physical", 25, 100, 8, effect="Hits 3x, always crit"),
    "Rapid Spin":       Move("Rapid Spin", "Normal", "Physical", 50, 100, 64, effect="Removes hazards, +1 Spe"),
    "Knock Off":        Move("Knock Off", "Dark", "Physical", 65, 100, 32, effect="Removes item"),
    "Brick Break":      Move("Brick Break", "Fighting", "Physical", 75, 100, 24, effect="Breaks screens"),
    "Drain Punch":      Move("Drain Punch", "Fighting", "Physical", 75, 100, 16, effect="Heals 50% damage"),
    "Psycho Cut":       Move("Psycho Cut", "Psychic", "Physical", 70, 100, 32, effect="High crit"),
    "Night Slash":      Move("Night Slash", "Dark", "Physical", 70, 100, 24, effect="High crit"),
    "Cross Poison":     Move("Cross Poison", "Poison", "Physical", 70, 100, 32, effect="High crit, 10% poison"),
    "Seed Bomb":        Move("Seed Bomb", "Grass", "Physical", 80, 100, 24),
    "Rock Slide":       Move("Rock Slide", "Rock", "Physical", 75, 90, 16, effect="30% flinch"),
    "Smart Strike":     Move("Smart Strike", "Steel", "Physical", 70, 100, 16, effect="Never misses"),
    " Assurance":        Move("Assurance", "Dark", "Physical", 60, 100, 16, effect="2x if foe already damaged"),
    "Lash Out":         Move("Lash Out", "Dark", "Physical", 75, 100, 8, effect="2x if stats lowered"),
    "Flip Turn":        Move("Flip Turn", "Water", "Physical", 60, 100, 32, effect="Switches user out"),
    "Grassy Glide":     Move("Grassy Glide", "Grass", "Physical", 70, 100, 32, priority=1, effect="Priority in Grassy Terrain"),

    # Special moves
    "Thunderbolt":      Move("Thunderbolt", "Electric", "Special", 90, 100, 24, effect="10% paralyze"),
    "Ice Beam":         Move("Ice Beam", "Ice", "Special", 90, 100, 16, effect="10% freeze"),
    "Flamethrower":     Move("Flamethrower", "Fire", "Special", 90, 100, 24, effect="10% burn"),
    "Surf":             Move("Surf", "Water", "Special", 90, 100, 24),
    "Hydro Pump":       Move("Hydro Pump", "Water", "Special", 110, 70, 8),
    "Fire Blast":       Move("Fire Blast", "Fire", "Special", 110, 85, 8, effect="10% burn"),
    "Thunder":          Move("Thunder", "Electric", "Special", 110, 70, 16, effect="30% paralyze"),
    "Blizzard":         Move("Blizzard", "Ice", "Special", 110, 70, 8, effect="10% freeze"),
    "Hurricane":        Move("Hurricane", "Flying", "Special", 110, 70, 16, effect="30% confuse"),
    "Focus Blast":      Move("Focus Blast", "Fighting", "Special", 120, 70, 8, effect="10% -1 SpD"),
    "Shadow Ball":      Move("Shadow Ball", "Ghost", "Special", 80, 100, 24, effect="20% -1 SpD"),
    "Sludge Bomb":      Move("Sludge Bomb", "Poison", "Special", 90, 100, 16, effect="30% poison"),
    "Sludge Wave":      Move("Sludge Wave", "Poison", "Special", 95, 100, 16, effect="10% poison"),
    "Energy Ball":      Move("Energy Ball", "Grass", "Special", 90, 100, 16, effect="10% -1 SpD"),
    "Psychic":          Move("Psychic", "Psychic", "Special", 90, 100, 16, effect="10% -1 SpD"),
    "Moonblast":        Move("Moonblast", "Fairy", "Special", 95, 100, 24, effect="30% -1 SpA"),
    "Draco Meteor":     Move("Draco Meteor", "Dragon", "Special", 130, 90, 8, effect="-2 SpA"),
    "Overheat":         Move("Overheat", "Fire", "Special", 130, 90, 8, effect="-2 SpA"),
    "Leaf Storm":       Move("Leaf Storm", "Grass", "Special", 130, 90, 8, effect="-2 SpA"),
    "Fleur Cannon":     Move("Fleur Cannon", "Fairy", "Special", 130, 90, 8, effect="-2 SpA"),
    "Hyper Voice":      Move("Hyper Voice", "Normal", "Special", 90, 100, 16),
    "Bug Buzz":         Move("Bug Buzz", "Bug", "Special", 90, 100, 16, effect="10% -1 SpD"),
    "Dark Pulse":       Move("Dark Pulse", "Dark", "Special", 80, 100, 24, effect="20% flinch"),
    "Flash Cannon":     Move("Flash Cannon", "Steel", "Special", 80, 100, 16, effect="10% -1 SpD"),
    "Earth Power":      Move("Earth Power", "Ground", "Special", 90, 100, 16, effect="10% -1 SpD"),
    "Power Gem":        Move("Power Gem", "Rock", "Special", 80, 100, 24),
    "Air Slash":        Move("Air Slash", "Flying", "Special", 75, 95, 24, effect="30% flinch"),
    "Discharge":        Move("Discharge", "Electric", "Special", 80, 100, 24, effect="30% paralyze"),
    "Scald":            Move("Scald", "Water", "Special", 80, 100, 24, effect="30% burn"),
    "Volt Switch":      Move("Volt Switch", "Electric", "Special", 70, 100, 32, effect="Switches user out"),
    "Aura Sphere":      Move("Aura Sphere", "Fighting", "Special", 80, 100, 32, effect="Never misses"),
    "Dazzling Gleam":   Move("Dazzling Gleam", "Fairy", "Special", 80, 100, 16),
    "Fiery Dance":      Move("Fiery Dance", "Fire", "Special", 80, 100, 16, effect="50% +1 SpA"),
    "Giga Drain":       Move("Giga Drain", "Grass", "Special", 75, 100, 16, effect="Heals 50% damage"),
    "Hex":              Move("Hex", "Ghost", "Special", 65, 100, 16, effect="2x if target statused"),
    "Stored Power":     Move("Stored Power", "Psychic", "Special", 20, 100, 16, effect="+20 per stat boost"),
    "Weather Ball":     Move("Weather Ball", "Normal", "Special", 50, 100, 16, effect="2x in weather, changes type"),
    "Rising Voltage":   Move("Rising Voltage", "Electric", "Special", 70, 100, 16, effect="2x in Electric Terrain"),
    "Expanding Force":  Move("Expanding Force", "Psychic", "Special", 80, 100, 16, effect="1.5x in Psychic Terrain"),
    "Terrain Pulse":    Move("Terrain Pulse", "Normal", "Special", 50, 100, 16, effect="Changes type in terrain, 2x"),
    "Mystical Fire":    Move("Mystical Fire", "Fire", "Special", 75, 100, 16, effect="-1 SpA foe"),
    "Burning Jealousy": Move("Burning Jealousy", "Fire", "Special", 70, 100, 8, effect="Burns if foe stats raised"),
    "Apple Acid":       Move("Apple Acid", "Grass", "Special", 80, 100, 16, effect="-1 SpD"),
    "Grav Apple":       Move("Grav Apple", "Grass", "Physical", 80, 100, 16, effect="-1 Def, 2x in Gravity"),
    "Snarl":            Move("Snarl", "Dark", "Special", 55, 95, 24, effect="-1 SpA foe"),
    "Struggle Bug":     Move("Struggle Bug", "Bug", "Special", 50, 100, 32, effect="-1 SpA foe"),
    "Electro Ball":     Move("Electro Ball", "Electric", "Special", 0, 100, 16, effect="More power if faster"),
    "Grass Knot":       Move("Grass Knot", "Grass", "Special", 0, 100, 32, effect="Heavier = more damage"),
    "Heat Wave":        Move("Heat Wave", "Fire", "Special", 95, 90, 16, effect="10% burn"),

    # Status moves
    "Stealth Rock":     Move("Stealth Rock", "Rock", "Status", 0, 100, 32, effect="Hazards: 12.5% HP on switch"),
    "Spikes":           Move("Spikes", "Ground", "Status", 0, 100, 32, effect="Hazards: up to 25% HP"),
    "Toxic Spikes":     Move("Toxic Spikes", "Poison", "Status", 0, 100, 32, effect="Hazards: poison on switch"),
    "Sticky Web":       Move("Sticky Web", "Bug", "Status", 0, 100, 32, effect="Hazards: -1 Spe on switch"),
    "Toxic":            Move("Toxic", "Poison", "Status", 0, 90, 16, effect="Bad poison, worsens each turn"),
    "Will-O-Wisp":      Move("Will-O-Wisp", "Fire", "Status", 0, 85, 24, effect="Burn: halves physical damage"),
    "Thunder Wave":     Move("Thunder Wave", "Electric", "Status", 0, 90, 32, effect="Paralyze: 25% fail, -Spe"),
    "Glare":            Move("Glare", "Normal", "Status", 0, 100, 32, effect="Paralyze"),
    "Defog":            Move("Defog", "Flying", "Status", 0, 100, 24, effect="Removes hazards/screens/-Evasion"),
    "Rapid Spin":       Move("Rapid Spin", "Normal", "Physical", 50, 100, 64, effect="Removes hazards, +1 Spe"),
    "Roost":            Move("Roost", "Flying", "Status", 0, 100, 16, effect="Heals 50% HP"),
    "Recover":          Move("Recover", "Normal", "Status", 0, 100, 16, effect="Heals 50% HP"),
    "Slack Off":        Move("Slack Off", "Normal", "Status", 0, 100, 16, effect="Heals 50% HP"),
    "Soft-Boiled":      Move("Soft-Boiled", "Normal", "Status", 0, 100, 16, effect="Heals 50% HP"),
    "Morning Sun":      Move("Morning Sun", "Normal", "Status", 0, 100, 8, effect="Heals 50-66% HP"),
    "Synthesis":        Move("Synthesis", "Grass", "Status", 0, 100, 8, effect="Heals 50-66% HP"),
    "Wish":             Move("Wish", "Normal", "Status", 0, 100, 16, effect="Heals 50% HP next turn"),
    "Swords Dance":     Move("Swords Dance", "Normal", "Status", 0, 100, 32, effect="+2 Atk"),
    "Dragon Dance":     Move("Dragon Dance", "Dragon", "Status", 0, 100, 32, effect="+1 Atk, +1 Spe"),
    "Nasty Plot":       Move("Nasty Plot", "Dark", "Status", 0, 100, 32, effect="+2 SpA"),
    "Calm Mind":        Move("Calm Mind", "Psychic", "Status", 0, 100, 32, effect="+1 SpA, +1 SpD"),
    "Bulk Up":          Move("Bulk Up", "Fighting", "Status", 0, 100, 32, effect="+1 Atk, +1 Def"),
    "Iron Defense":     Move("Iron Defense", "Steel", "Status", 0, 100, 32, effect="+2 Def"),
    "Amnesia":          Move("Amnesia", "Psychic", "Status", 0, 100, 32, effect="+2 SpD"),
    "Agility":          Move("Agility", "Psychic", "Status", 0, 100, 48, effect="+2 Spe"),
    "Rock Polish":      Move("Rock Polish", "Rock", "Status", 0, 100, 32, effect="+2 Spe"),
    "Shell Smash":      Move("Shell Smash", "Normal", "Status", 0, 100, 24, effect="+2 Atk/SpA/Spe, -1 Def/SpD"),
    "Quiver Dance":     Move("Quiver Dance", "Bug", "Status", 0, 100, 32, effect="+1 SpA, +1 SpD, +1 Spe"),
    "Coil":             Move("Coil", "Poison", "Status", 0, 100, 32, effect="+1 Atk, +1 Def, +1 Acc"),
    "Curse":            Move("Curse", "Ghost", "Status", 0, 100, 16, effect="+1 Atk, +1 Def, -1 Spe OR Ghost curse"),
    "Belly Drum":       Move("Belly Drum", "Normal", "Status", 0, 100, 16, effect="+6 Atk, loses 50% HP"),
    "Baton Pass":       Move("Baton Pass", "Normal", "Status", 0, 100, 64, effect="Passes stat boosts to teammate"),
    "Substitute":       Move("Substitute", "Normal", "Status", 0, 100, 16, effect="25% HP for decoy"),
    "Protect":          Move("Protect", "Normal", "Status", 0, 100, 16, effect="Blocks move, success rate falls"),
    "Detect":           Move("Detect", "Fighting", "Status", 0, 100, 8, effect="Blocks move, +1 priority"),
    "Leech Seed":       Move("Leech Seed", "Grass", "Status", 0, 90, 16, effect="Drains 1/8 HP per turn"),
    "Spore":            Move("Spore", "Grass", "Status", 0, 100, 24, effect="Sleep"),
    "Sleep Powder":     Move("Sleep Powder", "Grass", "Status", 0, 75, 24, effect="Sleep"),
    "Stun Spore":       Move("Stun Spore", "Grass", "Status", 0, 75, 48, effect="Paralyze"),
    "Hypnosis":         Move("Hypnosis", "Psychic", "Status", 0, 60, 32, effect="Sleep"),
    "Sing":             Move("Sing", "Normal", "Status", 0, 55, 24, effect="Sleep"),
    "Yawn":             Move("Yawn", "Normal", "Status", 0, 100, 16, effect="Sleep next turn"),
    "Taunt":            Move("Taunt", "Dark", "Status", 0, 100, 32, effect="Foe can only attack for 3 turns"),
    "Encore":           Move("Encore", "Normal", "Status", 0, 100, 8, effect="Foe repeats last move for 3 turns"),
    "Disable":          Move("Disable", "Normal", "Status", 0, 100, 32, effect="Foe can't use last move for 4 turns"),
    "Torment":          Move("Torment", "Dark", "Status", 0, 100, 24, effect="Foe can't use same move twice"),
    "Light Screen":     Move("Light Screen", "Psychic", "Status", 0, 100, 48, effect="+SpD for team 5 turns"),
    "Reflect":          Move("Reflect", "Psychic", "Status", 0, 100, 48, effect="+Def for team 5 turns"),
    "Aurora Veil":      Move("Aurora Veil", "Ice", "Status", 0, 100, 32, effect="+Def/SpD in hail"),
    "Haze":             Move("Haze", "Ice", "Status", 0, 100, 48, effect="Resets all stat changes"),
    "Clear Smog":       Move("Clear Smog", "Poison", "Special", 50, 100, 24, effect="Resets target's stat changes"),
    "Whirlwind":        Move("Whirlwind", "Normal", "Status", 0, 100, 32, effect="Forces foe to switch, -6 priority"),
    "Roar":             Move("Roar", "Normal", "Status", 0, 100, 32, effect="Forces foe to switch, -6 priority"),
    "Dragon Tail":      Move("Dragon Tail", "Dragon", "Physical", 60, 90, 16, effect="Forces foe to switch, -6 priority"),
    "Circle Throw":     Move("Circle Throw", "Fighting", "Physical", 60, 90, 16, effect="Forces foe to switch, -6 priority"),
    "Telekinesis":      Move("Telekinesis", "Psychic", "Status", 0, 100, 24, effect="Grounds foe for 3 turns"),
    "Trick Room":       Move("Trick Room", "Psychic", "Status", 0, 100, 8, effect="Slow Pokemon move first for 5 turns"),
    "Tailwind":         Move("Tailwind", "Flying", "Status", 0, 100, 24, effect="Team +1 Spe for 4 turns"),
    "Heal Bell":        Move("Heal Bell", "Normal", "Status", 0, 100, 8, effect="Cures entire team status"),
    "Aromatherapy":     Move("Aromatherapy", "Grass", "Status", 0, 100, 8, effect="Cures entire team status"),
    "U-turn":           Move("U-turn", "Bug", "Physical", 70, 100, 32, effect="Switches user out"),
    "Volt Switch":      Move("Volt Switch", "Electric", "Special", 70, 100, 32, effect="Switches user out"),
    "Parting Shot":     Move("Parting Shot", "Dark", "Status", 0, 100, 32, effect="-1 Atk/SpA foe, switches out"),
    "Memento":          Move("Memento", "Dark", "Status", 0, 100, 16, effect="-2 Atk/SpA foe, user faints"),
    "Healing Wish":     Move("Healing Wish", "Psychic", "Status", 0, 100, 16, effect="User faints, heals switch-in"),
    "Toxic":            Move("Toxic", "Poison", "Status", 0, 90, 16, effect="Badly poison, worsens"),
    "Rest":             Move("Rest", "Psychic", "Status", 0, 100, 16, effect="Sleep 2 turns, fully heal"),
    "Sleep Talk":       Move("Sleep Talk", "Normal", "Status", 0, 100, 16, effect="Uses random move while sleeping"),
    "Endure":           Move("Endure", "Normal", "Status", 0, 100, 16, effect="Survive with 1 HP"),
    "Reversal":         Move("Reversal", "Fighting", "Physical", 0, 100, 24, effect="More power at low HP"),
    "Facade":           Move("Facade", "Normal", "Physical", 70, 100, 32, effect="2x if statused"),
    "Pain Split":       Move("Pain Split", "Normal", "Status", 0, 100, 32, effect="Averages HP with foe"),
    "Perish Song":      Move("Perish Song", "Normal", "Status", 0, 100, 8, effect="All faint in 3 turns"),
    "Spite":            Move("Spite", "Ghost", "Status", 0, 100, 16, effect="Reduces foe move PP by 4"),
    "Metal Burst":      Move("Metal Burst", "Steel", "Physical", 0, 100, 16, effect="Returns 1.5x damage taken"),
    "Counter":          Move("Counter", "Fighting", "Physical", 0, 100, 32, effect="Returns 2x physical damage"),
    "Mirror Coat":      Move("Mirror Coat", "Psychic", "Special", 0, 100, 32, effect="Returns 2x special damage"),
    "Bide":             Move("Bide", "Normal", "Physical", 0, 100, 16, effect="Returns 2x damage taken over 2 turns"),
    "Destiny Bond":     Move("Destiny Bond", "Ghost", "Status", 0, 100, 8, effect="Foe faints if user faints next turn"),
    "Explosion":        Move("Explosion", "Normal", "Physical", 250, 100, 8, effect="User faints"),
    "Self-Destruct":    Move("Self-Destruct", "Normal", "Physical", 200, 100, 8, effect="User faints"),
    "Swagger":          Move("Swagger", "Normal", "Status", 0, 85, 24, effect="+2 Atk foe, confuses"),
    "Flatter":          Move("Flatter", "Dark", "Status", 0, 100, 24, effect="+1 SpA foe, confuses"),
    "Attract":          Move("Attract", "Normal", "Status", 0, 100, 24, effect="50% chance foe won't attack"),
    "Infestation":      Move("Infestation", "Bug", "Special", 20, 100, 32, effect="Traps foe, deals damage for 4-5 turns"),
    "Block":            Move("Block", "Normal", "Status", 0, 100, 8, effect="Foe cannot switch out"),
    "Mean Look":        Move("Mean Look", "Normal", "Status", 0, 100, 8, effect="Foe cannot switch out"),
    "Spider Web":       Move("Spider Web", "Bug", "Status", 0, 100, 8, effect="Foe cannot switch out"),
    "Ingrain":          Move("Ingrain", "Grass", "Status", 0, 100, 32, effect="Heals 1/16 HP per turn, cannot switch"),
    "Aqua Ring":        Move("Aqua Ring", "Water", "Status", 0, 100, 32, effect="Heals 1/16 HP per turn"),
    "Stockpile":        Move("Stockpile", "Normal", "Status", 0, 100, 32, effect="+1 Def/SpD, up to 3"),
    "Swallow":          Move("Swallow", "Normal", "Status", 0, 100, 16, effect="Heals based on Stockpile count"),
    "Spit Up":          Move("Spit Up", "Normal", "Special", 0, 100, 16, effect="Damage based on Stockpile count"),
    "Follow Me":        Move("Follow Me", "Normal", "Status", 0, 100, 32, effect="Redirects moves to user, +3 priority"),
    "Rage Powder":      Move("Rage Powder", "Bug", "Status", 0, 100, 32, effect="Redirects moves to user, +2 priority"),
    "Wide Guard":       Move("Wide Guard", "Rock", "Status", 0, 100, 16, effect="Protects team from spread moves"),
    "Quick Guard":      Move("Quick Guard", "Fighting", "Status", 0, 100, 16, effect="Protects team from priority moves"),
    "Mat Block":        Move("Mat Block", "Fighting", "Status", 0, 100, 16, effect="Protects team from damaging moves"),
    "Crafty Shield":    Move("Crafty Shield", "Fairy", "Status", 0, 100, 16, effect="Protects team from status moves"),
    "King's Shield":    Move("King's Shield", "Steel", "Status", 0, 100, 16, effect="Blocks move, -2 Atk foe if contact"),
    "Obstruct":         Move("Obstruct", "Dark", "Status", 0, 100, 16, effect="Blocks move, -2 Def foe if contact"),
    "Silk Trap":        Move("Silk Trap", "Bug", "Status", 0, 100, 16, effect="Blocks move, -1 Spe foe if contact"),
    "Burning Bulwark":  Move("Burning Bulwark", "Fire", "Status", 0, 100, 16, effect="Blocks move, burns foe if contact"),
    "Thunderclap":      Move("Thunderclap", "Electric", "Special", 70, 100, 8, priority=1, effect="Hits before target attacks"),
    "Tera Blast":       Move("Tera Blast", "Normal", "Special", 80, 100, 16, effect="Uses Tera type when Terastallized"),
}


# ── LEARNSETS: Which Pokemon can learn which moves ──────────────────────────

LEARNSETS: Dict[str, List[str]] = {
    # Popular OU picks
    "Dragapult": ["Dragon Darts", "Shadow Ball", "Thunderbolt", "Fire Blast", "Draco Meteor", "U-turn", "Sucker Punch", "Hex"],
    "Tyranitar": ["Stone Edge", "Crunch", "Earthquake", "Fire Blast", "Stealth Rock", "Pursuit", "Thunder Wave", "Ice Punch"],
    "Excadrill": ["Earthquake", "Iron Head", "Rock Slide", "Stealth Rock", "Swords Dance", "Rapid Spin", "Brick Break"],
    "Corviknight": ["Brave Bird", "Iron Head", "U-turn", "Roost", "Defog", "Bulk Up", "Body Press"],
    "Clefable": ["Moonblast", "Thunderbolt", "Ice Beam", "Flamethrower", "Soft-Boiled", "Stealth Rock", "Thunder Wave", "Calm Mind"],
    "Toxapex": ["Scald", "Toxic", "Recover", "Haze", "Knock Off", "Stealth Rock", "Baneful Bunker"],
    "Heatran": ["Magma Storm", "Earth Power", "Flash Cannon", "Stealth Rock", "Toxic", "Roar", "Substitute"],
    "Landorus-T": ["Earthquake", "U-turn", "Knock Off", "Stealth Rock", "Defog", "Stone Edge", "Superpower"],
    "Ferrothorn": ["Power Whip", "Iron Head", "Stealth Rock", "Spikes", "Leech Seed", "Thunder Wave", "Body Press"],
    "Garchomp": ["Earthquake", "Stone Edge", "Dragon Claw", "Swords Dance", "Stealth Rock", "Fire Blast", "Scale Shot"],
    "Kartana": ["Leaf Blade", "Smart Strike", "Sacred Sword", "Knock Off", "Swords Dance"],
    "Tapu Lele": ["Moonblast", "Psychic", "Thunderbolt", "Focus Blast", "Calm Mind", "Psyshock"],
    "Tapu Koko": ["Thunderbolt", "Dazzling Gleam", "U-turn", "Roost", "Taunt", "Defog", "Brave Bird"],
    "Zapdos": ["Thunderbolt", "Hurricane", "Roost", "Heat Wave", "Defog", "U-turn", "Volt Switch"],
    "Rillaboom": ["Grassy Glide", "Knock Off", "Wood Hammer", "U-turn", "Superpower", "Boomburst"],
    "Urshifu-Rapid": ["Surging Strikes", "Close Combat", "U-turn", "Ice Punch", "Thunder Punch", "Aqua Jet"],
    "Weavile": ["Knock Off", "Ice Shard", "Icicle Crash", "Swords Dance", "Low Kick", "Fake Out"],
    "Slowbro": ["Scald", "Psychic", "Teleport", "Slack Off", "Ice Beam", "Thunder Wave", "Body Press"],
    "Blissey": ["Seismic Toss", "Soft-Boiled", "Teleport", "Thunder Wave", "Toxic", "Stealth Rock", "Heal Bell"],
    "Volcarona": ["Quiver Dance", "Fiery Dance", "Bug Buzz", "Psychic", "Hurricane", "Giga Drain", "Roost"],
    "Dragonite": ["Dragon Dance", "Outrage", "Extreme Speed", "Earthquake", "Fire Punch", "Iron Head", "Hurricane"],

    # UU
    "Hippowdon": ["Earthquake", "Slack Off", "Stealth Rock", "Whirlwind", "Stone Edge", "Toxic"],
    "Skarmory": ["Brave Bird", "Iron Head", "Roost", "Spikes", "Stealth Rock", "Whirlwind", "Body Press"],
    "Mandibuzz": ["Foul Play", "Roost", "Defog", "U-turn", "Toxic", "Knock Off", "Brave Bird"],
    "Rotom-Wash": ["Hydro Pump", "Thunderbolt", "Volt Switch", "Will-O-Wisp", "Pain Split", "Defog"],
    "Bisharp": ["Knock Off", "Iron Head", "Sucker Punch", "Swords Dance", "Stealth Rock"],
    "Hydreigon": ["Dark Pulse", "Draco Meteor", "Fire Blast", "Flash Cannon", "U-turn", "Earth Power", "Roost"],
    "Mamoswine": ["Earthquake", "Icicle Crash", "Ice Shard", "Stealth Rock", "Stone Edge", "Knock Off"],
    "Scizor": ["Bullet Punch", "U-turn", "Knock Off", "Roost", "Swords Dance", "Superpower"],
    "Crawdaunt": ["Crabhammer", "Knock Off", "Aqua Jet", "Swords Dance", "Close Combat"],
    "Amoonguss": ["Spore", "Giga Drain", "Sludge Bomb", "Foul Play", "Clear Smog", "Rage Powder"],

    # Fan Favorites
    "Charizard": ["Flamethrower", "Fire Blast", "Air Slash", "Dragon Pulse", "Roost", "Solar Beam", "Focus Blast"],
    "Blastoise": ["Hydro Pump", "Ice Beam", "Rapid Spin", "Dark Pulse", "Aura Sphere", "Fake Out"],
    "Venusaur": ["Giga Drain", "Sludge Bomb", "Sleep Powder", "Synthesis", "Leech Seed", "Earth Power"],
    "Gengar": ["Shadow Ball", "Sludge Bomb", "Thunderbolt", "Focus Blast", "Substitute", "Destiny Bond"],
    "Lucario": ["Close Combat", "Meteor Mash", "Aura Sphere", "Flash Cannon", "Swords Dance", "Extreme Speed", "Ice Punch"],
    "Gardevoir": ["Moonblast", "Psychic", "Shadow Ball", "Thunderbolt", "Calm Mind", "Healing Wish", "Trick"],
    "Gyarados": ["Waterfall", "Bounce", "Dragon Dance", "Ice Fang", "Power Whip", "Earthquake"],
    "Metagross": ["Meteor Mash", "Earthquake", "Ice Punch", "Thunder Punch", "Bullet Punch", "Stealth Rock", "Agility"],
    "Salamence": ["Dragon Dance", "Outrage", "Earthquake", "Fire Blast", "Hydro Pump", "Roost"],
    "Togekiss": ["Air Slash", "Dazzling Gleam", "Thunder Wave", "Roost", "Nasty Plot", "Aura Sphere"],
    "Magnezone": ["Thunderbolt", "Flash Cannon", "Volt Switch", "Body Press", "Steel Beam", "Substitute"],
    "Gliscor": ["Earthquake", "Toxic", "Roost", "Stealth Rock", "Knock Off", "U-turn"],
    "Breloom": ["Spore", "Mach Punch", "Bullet Seed", "Rock Tomb", "Swords Dance", "Substitute"],
    "Tentacruel": ["Scald", "Sludge Bomb", "Rapid Spin", "Knock Off", "Toxic Spikes", "Haze"],
    "Darmanitan": ["Flare Blitz", "U-turn", "Rock Slide", "Earthquake", "Superpower"],
    "Chandelure": ["Shadow Ball", "Fire Blast", "Energy Ball", "Psychic", "Trick", "Calm Mind"],
    "Conkeldurr": ["Drain Punch", "Mach Punch", "Knock Off", "Ice Punch", "Bulk Up", "Thunder Punch"],
    "Milotic": ["Scald", "Ice Beam", "Recover", "Haze", "Dragon Tail", "Mirror Coat"],
    "Snorlax": ["Body Slam", "Curse", "Rest", "Sleep Talk", "Earthquake", "Fire Punch", "Self-Destruct"],
    "Espeon": ["Psychic", "Dazzling Gleam", "Shadow Ball", "Calm Mind", "Morning Sun", "Trick"],
    "Umbreon": ["Foul Play", "Wish", "Protect", "Toxic", "Heal Bell", "Taunt"],
    "Talonflame": ["Brave Bird", "Flare Blitz", "Roost", "U-turn", "Swords Dance", "Bulk Up"],
    "Aegislash": ["King's Shield", "Shadow Ball", "Shadow Sneak", "Sacred Sword", "Flash Cannon", "Toxic"],
    "Mimikyu": ["Play Rough", "Shadow Sneak", "Shadow Claw", "Swords Dance", "Drain Punch"],
    "Kommo-o": ["Clanging Scales", "Close Combat", "Poison Jab", "Stealth Rock", "Clangorous Soul"],
    "Hawlucha": ["Acrobatics", "Close Combat", "Swords Dance", "Stone Edge", "Poison Jab", "Throat Chop"],
    "Pelipper": ["Hydro Pump", "Hurricane", "U-turn", "Roost", "Defog", "Knock Off"],
    "Tyrantrum": ["Head Smash", "Outrage", "Earthquake", "Stealth Rock", "Dragon Dance", "Superpower"],
    "Noivern": ["Draco Meteor", "Hurricane", "Flamethrower", "Roost", "U-turn", "Defog", "Taunt"],
    "Cinderace": ["Pyro Ball", "Sucker Punch", "U-turn", "High Jump Kick", "Zen Headbutt", "Gunk Shot"],
    "Inteleon": ["Snipe Shot", "Ice Beam", "Dark Pulse", "Air Slash", "U-turn", "Focus Energy"],
    "Rhyperior": ["Earthquake", "Stone Edge", "Ice Punch", "Stealth Rock", "Swords Dance", "Megahorn"],
    "Tangrowth": ["Giga Drain", "Knock Off", "Earthquake", "Sleep Powder", "Leech Seed", "Sludge Bomb"],
    "Cloyster": ["Icicle Spear", "Rock Blast", "Shell Smash", "Ice Shard", "Hydro Pump", "Razor Shell"],
    "Azumarill": ["Liquidation", "Play Rough", "Aqua Jet", "Belly Drum", "Knock Off", "Superpower"],
    "Toxtricity": ["Overdrive", "Boomburst", "Sludge Bomb", "Volt Switch", "Toxic", "Taunt"],
    "Alakazam": ["Psychic", "Shadow Ball", "Focus Blast", "Dazzling Gleam", "Nasty Plot", "Recover"],
    "Sylveon": ["Hyper Voice", "Mystical Fire", "Psyshock", "Shadow Ball", "Calm Mind", "Wish"],
    "Goodra": ["Draco Meteor", "Fire Blast", "Thunderbolt", "Sludge Bomb", "Earthquake", "Power Whip"],
}


# ── Helpers ──────────────────────────────────────────────────────────────────

def get_pokemon(name: str) -> Optional[Pokemon]:
    """Look up a Pokemon by name (case-insensitive)."""
    for key, mon in POKEDEX.items():
        if key.lower() == name.lower():
            return mon
    return None


def get_move(name: str) -> Optional[Move]:
    """Look up a move by name (case-insensitive)."""
    for key, move in MOVEDEX.items():
        if key.lower() == name.lower():
            return move
    return None


def get_learnset(pokemon_name: str) -> List[str]:
    """Get the list of moves a Pokemon can learn."""
    for key, moves in LEARNSETS.items():
        if key.lower() == pokemon_name.lower():
            return moves
    return []


def list_by_tier(tier: str) -> List[Pokemon]:
    """Get all Pokemon in a given competitive tier."""
    return [mon for mon in POKEDEX.values() if mon.tier == tier]


def suggest_moveset(pokemon_name: str) -> List[str]:
    """Suggest a competitive moveset for a Pokemon."""
    moves = get_learnset(pokemon_name)
    if not moves:
        return []
    # Pick the 4 most damaging/highest utility moves
    scored = []
    for mname in moves:
        move = get_move(mname)
        if move:
            score = move.power
            if move.effect:
                score += 20  # Utility bonus
            if move.priority > 0:
                score += 25  # Priority bonus
            scored.append((mname, score))
    scored.sort(key=lambda x: -x[1])
    return [name for name, _ in scored[:4]]


def list_all_pokemon() -> List[str]:
    """Return sorted list of all Pokemon names."""
    return sorted(POKEDEX.keys())


def list_all_moves() -> List[str]:
    """Return sorted list of all move names."""
    return sorted(MOVEDEX.keys())


TEAM_SIZE = 6
MOVES_PER_POKEMON = 4
