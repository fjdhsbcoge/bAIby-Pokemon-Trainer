"""
Battle Observer: Tracks state changes between turns to learn from battle outcomes.

Instead of parsing text logs (which are pipe-delimited protocol messages),
we observe HP changes, status changes, and faints between turns.

This is more reliable than text parsing because:
1. We compare actual game state (before vs after)
2. No regex ambiguity or format differences
3. Calculates real damage percentages
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
from datetime import datetime


@dataclass
class TurnObservation:
    """What happened on a single turn."""
    turn: int
    my_pokemon: str = ""
    opp_pokemon: str = ""
    action_type: str = ""  # 'move', 'switch'
    move_used: str = ""
    # What happened to OPPONENT after our action
    opp_hp_before: float = 0.0  # 0.0 to 1.0
    opp_hp_after: float = 0.0
    damage_dealt_pct: float = 0.0  # How much % we knocked off
    effectiveness: str = ""  # inferred from damage ratio
    opp_fainted: bool = False
    # What happened to US (opponent's retaliation)
    my_hp_before: float = 0.0
    my_hp_after: float = 0.0
    damage_taken_pct: float = 0.0
    my_fainted: bool = False
    # Status
    status_applied: str = ""  # Did we burn/paralyze them?
    # Inferences
    is_miss: bool = False  # Inferred: move used but 0 damage when expected > 0
    is_immune: bool = False  # Inferred: 0 damage against non-ghost type
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def __str__(self):
        parts = [f"T{self.turn}: {self.my_pokemon} -> {self.move_used or self.action_type}"]
        if self.damage_dealt_pct > 0:
            parts.append(f"dealt {self.damage_dealt_pct:.0%}")
        if self.effectiveness:
            parts.append(f"({self.effectiveness})")
        if self.is_miss:
            parts.append("MISSED")
        if self.is_immune:
            parts.append("IMMUNE")
        if self.opp_fainted:
            parts.append("KO!")
        if self.damage_taken_pct > 0:
            parts.append(f"| took {self.damage_taken_pct:.0%}")
        return " ".join(parts)


class BattleStateTracker:
    """Tracks battle state across turns to infer what happened."""

    def __init__(self):
        self.observations: List[TurnObservation] = []
        self._pending: Optional[TurnObservation] = None
        self._last_opp_hp: float = 1.0
        self._last_my_hp: float = 1.0
        self._last_opp_mon: str = ""
        self._last_my_mon: str = ""

    def record_action(self, turn: int, my_mon: str, opp_mon: str,
                      move_id: str = "", action_type: str = "move"):
        """Call this BEFORE the action resolves — records what we chose."""
        # Save the state BEFORE the action
        self._pending = TurnObservation(
            turn=turn,
            my_pokemon=my_mon,
            opp_pokemon=opp_mon,
            action_type=action_type,
            move_used=move_id,
            opp_hp_before=self._last_opp_hp,
            my_hp_before=self._last_my_hp,
        )
        self._last_my_mon = my_mon
        self._last_opp_mon = opp_mon

    def record_state_after(self, my_hp: float, opp_hp: float,
                           my_mon: str = "", opp_mon: str = "",
                           my_fainted: bool = False, opp_fainted: bool = False):
        """Call this AFTER the turn resolves — records the outcome."""
        if self._pending is None:
            return

        self._pending.opp_hp_after = opp_hp
        self._pending.my_hp_after = my_hp
        self._pending.opp_fainted = opp_fainted
        self._pending.my_fainted = my_fainted

        # Calculate damage dealt (what we did to opponent)
        if self._pending.opp_hp_before > opp_hp:
            self._pending.damage_dealt_pct = self._pending.opp_hp_before - opp_hp
        elif opp_fainted and self._pending.damage_dealt_pct == 0:
            self._pending.damage_dealt_pct = self._pending.opp_hp_before

        # Calculate damage taken (what opponent did to us)
        if self._pending.my_hp_before > my_hp:
            self._pending.damage_taken_pct = self._pending.my_hp_before - my_hp
        elif my_fainted and self._pending.damage_taken_pct == 0:
            self._pending.damage_taken_pct = self._pending.my_hp_before

        # Infer effectiveness from damage ratio
        # If we dealt >30% = probably super effective
        # If we dealt 0% when move has power = probably immune/resisted/missed
        if self._pending.move_used and self._pending.damage_dealt_pct > 0.3:
            self._pending.effectiveness = 'super_effective'
        elif self._pending.move_used and self._pending.damage_dealt_pct > 0.15:
            self._pending.effectiveness = 'neutral'
        elif self._pending.move_used and self._pending.damage_dealt_pct > 0:
            self._pending.effectiveness = 'resisted'

        # Infer miss: 0 damage but move has power and opponent didn't faint
        if (self._pending.move_used and
            self._pending.damage_dealt_pct == 0 and
            not opp_fainted and
            self._pending.opp_hp_before > 0):
            self._pending.is_miss = True

        # Store updated HP for next turn
        self._last_opp_hp = opp_hp
        self._last_my_hp = my_hp
        if opp_mon:
            self._last_opp_mon = opp_mon
        if my_mon:
            self._last_my_mon = my_mon

        self.observations.append(self._pending)
        self._pending = None

    def get_observed_effectiveness(self, move_id: str, opp_mon: str = "") -> str:
        """Check if we've seen this move against this opponent before."""
        for obs in reversed(self.observations):
            if obs.move_used and move_id.lower() in obs.move_used.lower():
                if not opp_mon or opp_mon.lower() in obs.opp_pokemon.lower():
                    return obs.effectiveness
        return ""

    def was_move_immuned(self, move_id: str, opp_mon: str = "") -> bool:
        """Check if this move did 0 damage (immune/resisted/protected)."""
        for obs in reversed(self.observations):
            if (obs.move_used and move_id.lower() in obs.move_used.lower() and
                obs.damage_dealt_pct == 0 and not obs.is_miss and
                obs.opp_hp_before > 0 and not obs.opp_fainted):
                return True
        return False

    def to_knowledge_entries(self) -> List[Dict]:
        """Convert observations to knowledge graph entries."""
        entries = []
        for obs in self.observations:
            if not obs.move_used:
                continue

            situation = f"Turn {obs.turn}: {obs.my_pokemon} vs {obs.opp_pokemon}"
            action = obs.move_used

            # Outcome based on what actually happened
            if obs.opp_fainted:
                outcome = 'win'
            elif obs.damage_dealt_pct > 0.25:
                outcome = 'win'  # Good damage
            elif obs.damage_dealt_pct > 0:
                outcome = 'close_win'  # Some damage
            elif obs.is_miss:
                outcome = 'close_loss'
            elif obs.is_immune:
                outcome = 'loss'
            else:
                outcome = 'close_loss'

            tags = []
            if obs.effectiveness:
                tags.append(obs.effectiveness)
            if obs.is_miss:
                tags.append('missed')
            if obs.is_immune:
                tags.append('immune')
            if obs.opp_fainted:
                tags.append('ko')

            entries.append({
                'situation': situation,
                'action': action,
                'outcome': outcome,
                'tags': tags,
            })
        return entries

    def reset(self):
        """Clear all state for a new battle."""
        self.observations.clear()
        self._pending = None
        self._last_opp_hp = 1.0
        self._last_my_hp = 1.0
        self._last_opp_mon = ""
        self._last_my_mon = ""
