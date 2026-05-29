"""
OCEAN-C Personality System for bAIby Pokemon Trainers.

Each bAIby has a 5-dimensional personality that shapes how it plays:
  O - Openness:      Willingness to use unexpected moves and strategies
  C - Confidence:    Trust in proven competitive patterns (earned through wins)
  E - Extraversion:  Aggressive (offensive) vs defensive playstyle
  A - Agreeableness: Tendency to follow competitive wisdom vs rebel
  N - Neuroticism:   Risk tolerance / emotional stability

All traits range [0.0, 1.0].
Birth values define a ±50% envelope that N cannot escape.
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional
import json


@dataclass
class OCEANProfile:
    """Five-dimensional personality profile for a bAIby trainer."""
    openness:      float = 0.50  # O: willingness to surprise
    confidence:    float = 0.50  # C: trust in proven patterns
    extraversion:  float = 0.50  # E: aggressive vs defensive
    agreeableness: float = 0.50  # A: follow wisdom vs rebel
    neuroticism:   float = 0.20  # N: risk tolerance (low = stable)

    # Birth values define the N envelope (±50%)
    _birth_neuroticism: float = field(default=-1.0, repr=False)

    def __post_init__(self):
        # Clamp all traits to [0, 1]
        for attr in ['openness', 'confidence', 'extraversion', 'agreeableness', 'neuroticism']:
            val = getattr(self, attr)
            setattr(self, attr, max(0.0, min(1.0, val)))
        # Set birth N if not already set
        if self._birth_neuroticism < 0:
            self._birth_neuroticism = self.neuroticism

    # ── N Envelope (v4.4) ──────────────────────────────────────────────

    @property
    def n_min(self) -> float:
        return max(0.05, self._birth_neuroticism * 0.5)

    @property
    def n_max(self) -> float:
        return min(1.0, self._birth_neuroticism * 1.5)

    @property
    def decay_rate(self) -> float:
        """Confidence decay per loss. N=0.2 → 0.80, N=0.3 → 0.70."""
        return 1.0 - self.neuroticism

    # ── Personality Updates ──────────────────────────────────────────────

    def record_win(self, was_expected: bool = True):
        """Call when bAIby wins a battle."""
        # Confidence grows with success
        self.confidence = min(1.0, self.confidence + 0.10)
        # Openness grows when unexpected strategies work
        if not was_expected:
            self.openness = min(1.0, self.openness + 0.05)
        # N calms down (within envelope)
        self.neuroticism = max(self.n_min, self.neuroticism - 0.01)

    def record_loss(self, was_close: bool = False):
        """Call when bAIby loses a battle."""
        # Confidence decays by personality-controlled rate
        self.confidence *= self.decay_rate
        # N increases slightly (within envelope)
        self.neuroticism = min(self.n_max, self.neuroticism + 0.01)
        # If it was a close loss, openness grows (near-miss encourages experimentation)
        if was_close:
            self.openness = min(1.0, self.openness + 0.03)

    # ── Serialization ──────────────────────────────────────────────────

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop('_birth_neuroticism', None)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> 'OCEANProfile':
        birth_n = d.pop('_birth_neuroticism', -1.0)
        p = cls(**{k: v for k, v in d.items() if k in ['openness', 'confidence', 'extraversion', 'agreeableness', 'neuroticism']})
        if birth_n >= 0:
            p._birth_neuroticism = birth_n
        return p

    def __str__(self) -> str:
        return (f"O={self.openness:.2f} C={self.confidence:.2f} "
                f"E={self.extraversion:.2f} A={self.agreeableness:.2f} "
                f"N={self.neuroticism:.2f}")


# ── Epigenetic Defaults (starting personalities per playstyle) ─────────

EPIGENETIC_PROFILES = {
    # Name: (O, C, E, A, N)
    "aggressive":   (0.60, 0.50, 0.90, 0.40, 0.20),  # High E: hyper-offensive
    "defensive":    (0.40, 0.60, 0.20, 0.70, 0.15),  # Low E: stall/bulk
    "balanced":     (0.50, 0.50, 0.50, 0.50, 0.20),  # Middle of the road
    "wildcard":     (0.90, 0.30, 0.70, 0.20, 0.25),  # High O, Low A: surprise!
    "disciplined":  (0.30, 0.80, 0.50, 0.80, 0.15),  # High C, High A: meta-follower
    "rebel":        (0.80, 0.40, 0.60, 0.20, 0.30),  # High O, Low A: innovator
}


def create_profile(playstyle: str = "balanced", **overrides) -> OCEANProfile:
    """Create a personality profile from a named playstyle."""
    o, c, e, a, n = EPIGENETIC_PROFILES.get(playstyle, EPIGENETIC_PROFILES["balanced"])
    # Apply overrides
    o = overrides.get('openness', o)
    c = overrides.get('confidence', c)
    e = overrides.get('extraversion', e)
    a = overrides.get('agreeableness', a)
    n = overrides.get('neuroticism', n)
    return OCEANProfile(openness=o, confidence=c, extraversion=e, agreeableness=a, neuroticism=n)
