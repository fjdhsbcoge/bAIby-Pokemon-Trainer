"""
Battle Experience Knowledge Graph for bAIby.

Each battle teaches the bAIby something. Patterns are stored with:
- Situation: What was the board state?
- Action: What move did we make?
- Outcome: Did it work? (win/loss/close)
- Confidence: How reliable is this pattern?
- Context tags: weather, hazards, matchup type

The knowledge graph is per-bAIby (unique personality = unique experiences).
"""

import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class BattlePattern:
    """A learned pattern from a single battle experience."""
    situation: str      # e.g., "Lead matchup: Fire vs Water, rain active"
    action: str         # e.g., "Switched to Ground resist"
    outcome: str        # "win", "loss", "close_win", "close_loss"
    confidence: float = 0.50
    times_used: int = 1
    times_succeeded: int = 0
    tags: List[str] = field(default_factory=list)  # "rain", "hazard_sticky", "type_advantage"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def record_success(self):
        self.times_succeeded += 1
        self.times_used += 1
        self.confidence = min(1.0, self.confidence + 0.10)

    def record_failure(self):
        self.times_used += 1
        self.confidence *= 0.80  # Simple decay

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> 'BattlePattern':
        return cls(**{k: v for k, v in d.items()})


class BattleKnowledge:
    """Per-bAIby knowledge graph of battle experiences."""

    def __init__(self, storage_path: str):
        self.storage_path = storage_path
        self.patterns: List[BattlePattern] = []
        self._dirty = False
        self._load()

    def _load(self):
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                self.patterns = [BattlePattern.from_dict(p) for p in data.get('patterns', [])]
            except Exception:
                self.patterns = []
        else:
            self.patterns = []

    def save(self):
        if self._dirty:
            os.makedirs(os.path.dirname(self.storage_path) or '.', exist_ok=True)
            with open(self.storage_path, 'w') as f:
                json.dump({
                    'patterns': [p.to_dict() for p in self.patterns],
                    'count': len(self.patterns),
                    'last_saved': datetime.now().isoformat(),
                }, f, indent=2)
            self._dirty = False

    def _extract_matchup(self, situation: str) -> str:
        """Extract the core matchup from a situation string.
        
        'Turn 5: Heracross vs Skarmory' → 'Heracross vs Skarmory'
        'Battle: Aggron vs Hariyama, 12 turns' → 'Aggron vs Hariyama'
        """
        # Remove "Turn N: " prefix
        if situation.startswith("Turn "):
            parts = situation.split(": ", 1)
            if len(parts) > 1:
                return parts[1]
        # Remove "Battle: " prefix and ", N turns" suffix
        if situation.startswith("Battle: "):
            s = situation[8:]  # Remove "Battle: "
            if ", " in s:
                s = s.rsplit(", ", 1)[0]
            return s
        return situation

    def add_pattern(self, situation: str, action: str, outcome: str, tags: List[str] = None):
        """Add a new battle pattern (or strengthen existing similar one).
        
        Uses FUZZY matching on situation — 'Turn 5: X vs Y' matches
        'Turn 7: X vs Y' because the core matchup is the same.
        """
        tags = tags or []
        matchup = self._extract_matchup(situation)
        
        # Check for similar existing pattern (fuzzy match on matchup)
        for p in self.patterns:
            p_matchup = self._extract_matchup(p.situation)
            if p_matchup == matchup and p.action == action:
                if outcome in ('win', 'close_win'):
                    p.record_success()
                else:
                    p.record_failure()
                self._dirty = True
                return
        
        # New pattern
        bp = BattlePattern(
            situation=situation,
            action=action,
            outcome=outcome,
            confidence=0.50,
            times_succeeded=1 if outcome in ('win', 'close_win') else 0,
            tags=tags,
        )
        self.patterns.append(bp)
        self._dirty = True

    def find_patterns(self, situation_query: str, tags: List[str] = None, min_confidence: float = 0.30) -> List[BattlePattern]:
        """Find patterns matching a situation query.
        
        Uses fuzzy matching — 'Turn 5: Heracross vs Skarmory' will match
        patterns for 'Turn 3: Heracross vs Skarmory' because the core
        matchup 'Heracross vs Skarmory' is the same.
        """
        results = []
        query_matchup = self._extract_matchup(situation_query)
        
        for p in self.patterns:
            if p.confidence < min_confidence:
                continue
            if tags and not any(t in p.tags for t in tags):
                continue
            
            # Fuzzy match: check if core matchup matches
            p_matchup = self._extract_matchup(p.situation)
            if query_matchup == p_matchup:
                results.append(p)
                continue
            
            # Fallback: substring match for broader queries
            if situation_query.lower() in p.situation.lower() or p.situation.lower() in situation_query.lower():
                results.append(p)
        
        # Sort by confidence descending
        results.sort(key=lambda x: x.confidence, reverse=True)
        return results

    def get_toolbox(self, battle_state_description: str) -> str:
        """Generate a creative toolbox from relevant patterns."""
        patterns = self.find_patterns(battle_state_description)[:3]
        if not patterns:
            return ""

        lines = [
            "[bAIby Memory — Battle Experience]",
            f"Current situation: {battle_state_description[:100]}",
            "",
            "CREATIVITY RULE: Do not copy any single pattern. Combine insights "
            "from multiple experiences into a novel decision for THIS battle.",
            "",
        ]
        for i, p in enumerate(patterns, 1):
            lines.append(
                f"  Experience {i}:\n"
                f"    Situation: {p.situation}\n"
                f"    Action: {p.action}\n"
                f"    Confidence: {p.confidence:.2f} ({p.times_succeeded}/{p.times_used} successes)"
            )
        lines.append("")
        lines.append(
            "SYNTHESIZE: Combine the relevant experiences above into "
            "a decision for the current battle."
        )
        return "\n".join(lines)

    def get_stats(self) -> dict:
        """Return knowledge graph statistics."""
        if not self.patterns:
            return {'total': 0, 'avg_confidence': 0.0, 'top_situation': 'None'}
        total = len(self.patterns)
        avg_c = sum(p.confidence for p in self.patterns) / total
        top = max(self.patterns, key=lambda p: p.confidence)
        wins = sum(1 for p in self.patterns if p.outcome in ('win', 'close_win'))
        return {
            'total': total,
            'avg_confidence': round(avg_c, 3),
            'top_situation': top.situation[:60],
            'win_recorded': wins,
            'loss_recorded': total - wins,
        }
