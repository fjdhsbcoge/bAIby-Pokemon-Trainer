"""
Decision Engine: How bAIby's OCEAN personality maps to Pokemon battle strategy.

This is the core intelligence layer. It takes:
1. Battle state (from poke-env)
2. bAIby personality (OCEAN-C profile)
3. Knowledge graph (past experiences)

And produces a scored decision for each legal move.
"""

from typing import Dict, List, Tuple
import random

try:
    from baiby.personality import OCEANProfile
except ImportError:
    from personality import OCEANProfile


class DecisionEngine:
    """Scores battle decisions through the lens of bAIby's personality."""

    def __init__(self, personality: OCEANProfile):
        self.p = personality

    def score_move(self, move_name: str, move_power: int, type_effectiveness: float,
                   is_stab: bool, user_hp_percent: float, target_hp_percent: float,
                   is_speed_faster: bool, hazards_on_field: int) -> float:
        """
        Score a single move (0-100) based on personality.

        Parameters:
            move_name: Name of the move
            move_power: Base power (0 for status moves)
            type_effectiveness: 0.0 (immune), 0.25, 0.5, 1.0, 2.0, 4.0
            is_stab: Same-type attack bonus
            user_hp_percent: 0-100
            target_hp_percent: 0-100
            is_speed_faster: True if bAIby outspeeds
            hazards_on_field: Number of entry hazards (0-3)

        Returns: Score 0-100
        """
        score = 0.0

        # ── Base damage score ──────────────────────────────────────────
        damage_score = move_power * type_effectiveness
        if is_stab:
            damage_score *= 1.5
        score += min(40, damage_score / 10)

        # ── Personality modifiers ──────────────────────────────────────

        # OPENNESS: Rewards unexpected/unconventional moves
        if move_power < 60 and type_effectiveness > 1.0:
            # Low power but super-effective = "clever" play
            score += self.p.openness * 15
        if move_power == 0 and type_effectiveness >= 1.0:
            # Status move that isn't resisted = "creative setup"
            score += self.p.openness * 10

        # CONFIDENCE: Rewards high-power proven moves when healthy
        if user_hp_percent > 50 and move_power > 80:
            score += self.p.confidence * 10
        # Low confidence = play safer when damaged
        if user_hp_percent < 30:
            score *= (0.5 + self.p.confidence * 0.5)

        # EXTRAVERSION: Aggressive = rewards attacking, defensive = rewards switching
        if move_power > 0:
            score += self.p.extraversion * 10
        else:
            # Status move: extraverts prefer boosting their own stats
            score += self.p.extraversion * 5

        # AGREEABLENESS: Follows conventional wisdom
        if type_effectiveness >= 2.0:
            # Super-effective = "correct" play, agreeable bAIbies love this
            score += self.p.agreeableness * 10
        if type_effectiveness < 1.0:
            # Resisted = "wrong" play, penalize agreeable bAIbies
            score -= self.p.agreeableness * 15

        # NEUROTICISM: Risk tolerance
        if user_hp_percent < 25:
            # Low HP situation: low-N (calm) bAIbies play safer
            if move_power == 0:  # Status move = safer
                score += (1.0 - self.p.neuroticism) * 15
            else:  # Attack = riskier
                score -= self.p.neuroticism * 10

        # Speed advantage: extraverts press advantage, introverts play safe
        if is_speed_faster and move_power > 0:
            score += self.p.extraversion * 8

        # Hazards: high-N bAIbies worry about hazards
        if hazards_on_field > 0 and move_power == 0:
            # Setting up hazards appeals to cautious bAIbies
            score += self.p.neuroticism * 5

        return max(0, min(100, score))

    def score_switch(self, switch_target_name: str, switch_target_matchup: float,
                     user_hp_percent: float, is_revenge_kill: bool) -> float:
        """
        Score switching to a different Pokemon.

        Parameters:
            switch_target_name: Name of Pokemon to switch to
            switch_target_matchup: Type matchup score (-2 to +2, higher = better)
            user_hp_percent: Current Pokemon's HP %
            is_revenge_kill: True if switching into a known weak attacker

        Returns: Score 0-100
        """
        score = 50.0  # Base: switching is neutral

        # Better matchup = higher score
        score += switch_target_matchup * 20

        # Low HP on current Pokemon = more urgent to switch
        if user_hp_percent < 30:
            score += 20
        elif user_hp_percent > 70:
            score -= 15  # Healthy = why switch?

        # Extraversion: aggressive bAIbies don't like switching
        score -= self.p.extraversion * 15

        # Neuroticism: anxious bAIbies switch more to avoid risk
        score += self.p.neuroticism * 10

        # Revenge kill opportunity
        if is_revenge_kill:
            score += self.p.confidence * 15  # Confident bAIbies take the opportunity

        return max(0, min(100, score))

    def choose_action(self, options: List[Tuple[str, float]]) -> str:
        """
        Choose from scored options with slight randomness (personality-driven).

        High Openness = more randomness (unpredictable)
        High Confidence = less randomness (stick to best option)
        """
        if not options:
            return "default"

        # Sort by score descending
        options.sort(key=lambda x: -x[1])

        # Add noise based on personality
        noise_factor = self.p.openness * 0.3 - self.p.confidence * 0.1
        noisy_scores = [
            (name, score + random.gauss(0, max(1, score * noise_factor)))
            for name, score in options
        ]
        noisy_scores.sort(key=lambda x: -x[1])

        return noisy_scores[0][0]

    def describe_playstyle(self) -> str:
        """Generate a human-readable description of this bAIby's playstyle."""
        parts = []

        # Extraversion axis
        if self.p.extraversion > 0.7:
            parts.append("hyper-offensive")
        elif self.p.extraversion > 0.55:
            parts.append("aggressive")
        elif self.p.extraversion < 0.3:
            parts.append("defensive/stall")
        elif self.p.extraversion < 0.45:
            parts.append("cautious")
        else:
            parts.append("balanced")

        # Openness + Agreeableness
        if self.p.openness > 0.7 and self.p.agreeableness < 0.4:
            parts.append("wildcard")
        elif self.p.openness > 0.6:
            parts.append("creative")
        elif self.p.agreeableness > 0.7:
            parts.append("disciplined")

        # Neuroticism
        if self.p.neuroticism > 0.5:
            parts.append("risk-averse")
        elif self.p.neuroticism < 0.15:
            parts.append("fearless")

        return " | ".join(parts) if parts else "balanced"
