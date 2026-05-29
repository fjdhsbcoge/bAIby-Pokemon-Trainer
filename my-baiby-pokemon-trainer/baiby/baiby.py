"""
The bAIby: An AI Pokemon trainer with personality.

Each bAIby has:
- Name and creation date
- OCEAN-C personality profile
- Battle experience knowledge graph
- Win/loss record
- Elo rating

bAIbies learn from every battle and develop unique playstyles over time.
"""

import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

try:
    from baiby.personality import OCEANProfile, create_profile
    from baiby.knowledge import BattleKnowledge
    from baiby.decision_engine import DecisionEngine
except ImportError:
    # Support running directly (python baiby.py) on Windows
    from personality import OCEANProfile, create_profile
    from knowledge import BattleKnowledge
    from decision_engine import DecisionEngine


@dataclass
class BattleRecord:
    """A single battle result."""
    opponent: str
    won: bool
    was_close: bool = False
    turns: int = 0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> 'BattleRecord':
        return cls(**d)


class bAIbyTrainer:
    """An AI Pokemon trainer with personality and memory."""

    def __init__(self, name: str, config_dir: str = "config"):
        self.name = name
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)

        self.profile: OCEANProfile = OCEANProfile()
        self.knowledge: BattleKnowledge = None
        self.decision_engine: DecisionEngine = None
        self.records: List[BattleRecord] = []
        self.elo = 1000
        self.created = datetime.now().isoformat()
        self.tips_received: List[str] = []  # Human coaching tips
        self.team: List[Dict] = []  # 6 Pokemon with moves

        self._load()

    # ── Persistence ──────────────────────────────────────────────────────

    @property
    def _config_path(self) -> Path:
        return self.config_dir / f"{self.name}.json"

    @property
    def _knowledge_path(self) -> Path:
        return self.config_dir / f"{self.name}_knowledge.json"

    def _load(self):
        path = self._config_path
        if path.exists():
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                self.profile = OCEANProfile.from_dict(data.get('profile', {}))
                self.elo = data.get('elo', 1000)
                self.created = data.get('created', self.created)
                self.records = [BattleRecord.from_dict(r) for r in data.get('records', [])]
                self.tips_received = data.get('tips', [])
                self.team = data.get('team', [])
            except Exception:
                pass

        self.knowledge = BattleKnowledge(str(self._knowledge_path))
        self.decision_engine = DecisionEngine(self.profile)

    def save(self):
        data = {
            'name': self.name,
            'profile': self.profile.to_dict(),
            '_birth_neuroticism': self.profile._birth_neuroticism,
            'elo': self.elo,
            'created': self.created,
            'records': [r.to_dict() for r in self.records],
            'tips': self.tips_received,
            'team': self.team,
            'stats': self.get_stats(),
        }
        with open(self._config_path, 'w') as f:
            json.dump(data, f, indent=2)
        self.knowledge.save()

    # ── Battle Results ───────────────────────────────────────────────────

    def record_battle(self, opponent: str, won: bool, was_close: bool = False,
                      turns: int = 0, key_situation: str = "", key_action: str = "",
                      tags: List[str] = None):
        """Record a completed battle."""
        tags = tags or []
        self.records.append(BattleRecord(
            opponent=opponent, won=won, was_close=was_close, turns=turns
        ))

        # Update Elo
        k = 32
        opponent_elo = 1000  # Default opponent Elo (will be parameterized later)
        expected = 1 / (1 + 10 ** ((opponent_elo - self.elo) / 400.0))
        actual = 1.0 if won else 0.0
        self.elo = int(self.elo + k * (actual - expected))

        # Update personality
        if won:
            self.profile.record_win(was_expected=not was_close)
        else:
            self.profile.record_loss(was_close=was_close)

        # Add to knowledge graph
        outcome = 'win' if won else 'loss'
        if was_close:
            outcome = 'close_win' if won else 'close_loss'
        self.knowledge.add_pattern(
            situation=key_situation,
            action=key_action,
            outcome=outcome,
            tags=tags,
        )

        self.save()

    def receive_tip(self, tip: str):
        """Receive a coaching tip from a human."""
        self.tips_received.append({
            'tip': tip,
            'timestamp': datetime.now().isoformat(),
        })
        # Boost confidence slightly (human trust)
        self.profile.confidence = min(1.0, self.profile.confidence + 0.02)
        self.save()

    # ── Queries ──────────────────────────────────────────────────────────

    def get_stats(self) -> dict:
        """Return bAIby statistics."""
        total = len(self.records)
        wins = sum(1 for r in self.records if r.won)
        losses = total - wins
        win_rate = wins / total if total > 0 else 0.0
        avg_turns = sum(r.turns for r in self.records) / total if total > 0 else 0

        return {
            'name': self.name,
            'personality': str(self.profile),
            'playstyle': self.decision_engine.describe_playstyle(),
            'elo': self.elo,
            'battles': total,
            'wins': wins,
            'losses': losses,
            'win_rate': f"{win_rate:.1%}",
            'avg_turns': round(avg_turns, 1),
            'knowledge_patterns': len(self.knowledge.patterns),
            'tips_received': len(self.tips_received),
        }

    def __str__(self) -> str:
        s = self.get_stats()
        return (f"bAIby '{s['name']}' | Elo: {s['elo']} | "
                f"Record: {s['wins']}-{s['losses']} ({s['win_rate']}) | "
                f"{s['personality']} | {s['playstyle']}")


# ── Factory ──────────────────────────────────────────────────────────────

def create_baiby(name: str, playstyle: str = "balanced", config_dir: str = "config",
                 **trait_overrides) -> bAIbyTrainer:
    """Create a new bAIby with a given playstyle."""
    trainer = bAIbyTrainer(name=name, config_dir=config_dir)
    trainer.profile = create_profile(playstyle=playstyle, **trait_overrides)
    trainer.decision_engine = DecisionEngine(trainer.profile)
    trainer.save()
    return trainer


def load_baiby(name: str, config_dir: str = "config") -> Optional[bAIbyTrainer]:
    """Load an existing bAIby by name."""
    path = Path(config_dir) / f"{name}.json"
    if not path.exists():
        return None
    return bAIbyTrainer(name=name, config_dir=config_dir)


def list_baibies(config_dir: str = "config") -> List[str]:
    """List all existing bAIby names."""
    config_path = Path(config_dir)
    if not config_path.exists():
        return []
    return [f.stem for f in config_path.glob("*.json")
            if not f.name.endswith("_knowledge.json")]