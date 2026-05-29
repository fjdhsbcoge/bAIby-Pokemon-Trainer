"""
bAIby Showdown Player: LLM-driven with verified pattern knowledge.

CORE PRINCIPLE: The LLM decides the move. ALL moves are situationally
relevant. No ranking, no scoring. The bAIby's strength is its verified
patterns — observed battle knowledge that overrides textbook theory.

Architecture:
1. LLM gets: battle state + school knowledge + verified patterns
2. LLM decides: the best move based on full context
3. Fallback: simple heuristic only if LLM unavailable
4. OCEAN: shapes the LLM's personality (system prompt), not score math

TRAIT RANGE: OCEAN traits 0.0-1.0 (0% to 100%).
"""

import asyncio
import random
from typing import Optional

from poke_env import (
    AccountConfiguration,
    Player,
    ShowdownServerConfiguration,
)
from poke_env.battle import AbstractBattle, Move

from baiby.battle_state_formatter import (
    format_battle_for_llm,
    create_random_team,
    team_to_showdown_format,
)
from baiby.lm_studio_bridge import LMStudioBridge

try:
    from baiby.battle_log_parser import BattleStateTracker
    HAS_TRACKER = True
except ImportError:
    HAS_TRACKER = False

try:
    from baiby.school_knowledge import SchoolKnowledge
    HAS_SCHOOL = True
except ImportError:
    HAS_SCHOOL = False

try:
    from baiby.prompt_builder import build_system_prompt, build_user_prompt
    HAS_PROMPT = True
except ImportError:
    HAS_PROMPT = False


class bAIbyShowdownPlayer(Player):
    """LLM-driven Pokemon Showdown player with verified pattern knowledge."""

    def __init__(
        self,
        baiby_name: str = "bAIby",
        ocean: dict = None,
        use_llm: bool = True,
        llm_temperature: float = 0.7,
        save_replay: bool = False,
        baiby_trainer=None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self.baiby_name = baiby_name
        self.ocean = ocean or {
            "openness": 0.50,
            "confidence": 0.50,
            "extraversion": 0.50,
            "agreeableness": 0.50,
            "neuroticism": 0.20,
        }
        self.use_llm = use_llm
        self.llm_temperature = llm_temperature
        self.save_replay = save_replay
        self.baiby_trainer = baiby_trainer

        # LLM bridge
        self.llm = LMStudioBridge() if use_llm else None
        self.llm_available = False

        # Stats
        self.battles_played = 0
        self.battles_won = 0
        self.battles_lost = 0
        self.elo = 1000
        self.current_thought = "Ready to battle!"

        # Battle log
        self.last_battle_log = []
        self.last_move_used = ""
        self.last_decision_method = ""

        # Move history (anti-spam context for LLM)
        self.move_history = {}  # {species: [move_id, ...]}
        self.max_history = 4

        # Battle state tracker
        self._tracker = BattleStateTracker() if HAS_TRACKER else None

        # School knowledge
        self._school = None

        # System prompt cache
        self._cached_system_prompt = None

        # Remember state between turns
        self._prev_opp_hp = 1.0
        self._prev_my_hp = 1.0
        self._prev_turn = 0

    # ── Main Decision Entry Point ──────────────────────────────────────

    async def choose_move(self, battle: AbstractBattle):
        """
        Called each turn.

        PRIMARY: LLM decides based on battle state + verified patterns + school
        FALLBACK: Simple heuristic if LLM unavailable
        """
        my_mon = battle.active_pokemon.species if battle.active_pokemon else "unknown"
        opp_mon = battle.opponent_active_pokemon.species if battle.opponent_active_pokemon else "unknown"
        turn = battle.turn

        # === OBSERVE: Record what happened last turn ===
        if self._tracker and turn > self._prev_turn:
            try:
                opp_hp = battle.opponent_active_pokemon.current_hp_fraction if battle.opponent_active_pokemon else 1.0
                my_hp = battle.active_pokemon.current_hp_fraction if battle.active_pokemon else 1.0
                opp_fainted = battle.opponent_active_pokemon.fainted if battle.opponent_active_pokemon else False
                my_fainted = battle.active_pokemon.fainted if battle.active_pokemon else False
                self._tracker.record_state_after(
                    my_hp=my_hp, opp_hp=opp_hp,
                    my_mon=my_mon, opp_mon=opp_mon,
                    my_fainted=my_fainted, opp_fainted=opp_fainted
                )
            except Exception:
                pass

        self._prev_opp_hp = battle.opponent_active_pokemon.current_hp_fraction if battle.opponent_active_pokemon else 1.0
        self._prev_my_hp = battle.active_pokemon.current_hp_fraction if battle.active_pokemon else 1.0
        self._prev_turn = turn

        # === PRIMARY: LLM Decision ===
        if self.use_llm:
            if not self.llm_available and self.llm:
                self.llm_available = self.llm.is_available()

            if self.llm_available and self.llm and HAS_PROMPT:
                decision = await self._llm_decide(battle, my_mon, opp_mon, turn)
                if decision:
                    self.last_decision_method = "llm"
                    self._record_action_for_next_turn(turn, my_mon, opp_mon)
                    return decision

        # === FALLBACK: Simple Heuristic ===
        self.last_decision_method = "heuristic"
        decision = self._simple_fallback(battle)
        self._record_action_for_next_turn(turn, my_mon, opp_mon)
        return decision

    # ── LLM Decision (The Brain) ──────────────────────────────────────

    async def _llm_decide(self, battle: AbstractBattle, my_mon: str, opp_mon: str, turn: int):
        """Build rich prompt with verified patterns, let LLM decide."""
        try:
            # Build system prompt (personality) — cache it
            if self._cached_system_prompt is None and HAS_PROMPT:
                self._cached_system_prompt = build_system_prompt(
                    self.baiby_name, self.ocean, self._school
                )

            # Get verified patterns for this matchup
            verified_patterns = []
            if self.baiby_trainer:
                situation = f"{my_mon} vs {opp_mon}"
                patterns = self.baiby_trainer.knowledge.find_patterns(situation, min_confidence=0.2)
                verified_patterns = [
                    {
                        'situation': p.situation,
                        'action': p.action,
                        'outcome': p.outcome,
                        'confidence': p.confidence,
                    }
                    for p in patterns[:10]  # Top 10 most relevant
                ]

            # Build battle state description
            battle_state = self._format_battle_state(battle, my_mon, opp_mon, turn)

            # Build user prompt
            user_prompt = build_user_prompt(
                battle_state=battle_state,
                school_knowledge=self._school,
                verified_patterns=verified_patterns,
                move_history=self.move_history,
                my_mon=my_mon,
                turn=turn,
            )

            # Call LLM
            system_prompt = self._cached_system_prompt or self._build_basic_system()
            response = self.llm.ask(system_prompt, user_prompt, temperature=self.llm_temperature)

            if response.startswith("ERROR:"):
                self.current_thought = f"LLM error: {response}"
                self.llm_available = False
                return None

            # Parse response
            action_type, action_name = self._parse_llm_response(response, battle)
            if action_type and action_name:
                self.current_thought = f"LLM: {action_name} ({action_type}) — {response[:80]}"
                self.last_move_used = action_name
                return self._action_to_order(battle, action_type, action_name)

            # Couldn't parse — fallback
            self.current_thought = f"LLM response unclear: {response[:60]}..."
            return None

        except Exception as e:
            self.current_thought = f"LLM exception: {str(e)}"
            return None

    # ── Simple Fallback (No Ranking, Quick Pick) ──────────────────────

    def _simple_fallback(self, battle: AbstractBattle):
        """
        SIMPLE fallback when LLM is unavailable.
        No complex scoring. Just type chart + quick anti-spam.
        """
        moves = list(battle.available_moves) if battle.available_moves else []
        switches = list(battle.available_switches) if battle.available_switches else []

        if not moves:
            if switches:
                return self.create_order(random.choice(switches))
            return self.choose_random_move(battle)

        my_mon = battle.active_pokemon.species if battle.active_pokemon else "unknown"

        # Quick anti-spam: don't repeat the exact same move
        history = self.move_history.get(my_mon, [])
        candidates = moves[:]
        if len(candidates) > 1 and history:
            last_move = history[-1]
            # Filter out the exact same move if we have alternatives
            alternatives = [m for m in candidates if m.id != last_move]
            if alternatives:
                candidates = alternatives

        # Pick based on type effectiveness (simple, no complex scoring)
        best_move = max(candidates, key=lambda m: self._quick_effectiveness(m, battle))

        # If everything is immune, switch
        if self._quick_effectiveness(best_move, battle) <= 0 and switches:
            return self.create_order(random.choice(switches))

        self.current_thought = f"Fallback: {best_move.id} (LLM unavailable)"
        self.last_move_used = best_move.id

        # Record in history
        if my_mon not in self.move_history:
            self.move_history[my_mon] = []
        self.move_history[my_mon].append(best_move.id)
        if len(self.move_history[my_mon]) > self.max_history:
            self.move_history[my_mon].pop(0)

        return self.create_order(best_move)

    # ── Battle State Formatter ────────────────────────────────────────

    def _format_battle_state(self, battle: AbstractBattle, my_mon: str, opp_mon: str, turn: int) -> str:
        """Format current battle state for the LLM."""
        lines = []
        lines.append(f"Turn {turn}")
        lines.append("")

        # Your active Pokemon
        me = battle.active_pokemon
        if me:
            hp_pct = int(me.current_hp_fraction * 100)
            lines.append(f"YOUR ACTIVE: {me.species} ({hp_pct}% HP)")
            lines.append(f"  Types: {[t.name for t in me.types if t]}")
            lines.append(f"  Item: {me.item or 'none'}")
            lines.append(f"  Ability: {me.ability or 'unknown'}")
            lines.append("")
            lines.append("  Available moves:")
            for move in battle.available_moves or []:
                eff = self._quick_effectiveness(move, battle)
                eff_label = ""
                if eff >= 2.0: eff_label = " [SUPER EFFECTIVE]"
                elif eff < 1.0 and eff > 0: eff_label = " [resisted]"
                elif eff == 0: eff_label = " [IMMUNE]"
                acc = move.accuracy if move.accuracy else 100
                lines.append(f"    - {move.id}: power={move.base_power}, acc={acc}%{eff_label}")
            lines.append("")

        # Opponent's active Pokemon
        opp = battle.opponent_active_pokemon
        if opp:
            opp_hp = int(opp.current_hp_fraction * 100)
            lines.append(f"OPPONENT: {opp.species} ({opp_hp}% HP)")
            lines.append(f"  Types: {[t.name for t in opp.types if t]}")
            lines.append(f"  Item: {opp.item or 'unknown'}")
            lines.append(f"  Ability: {opp.ability or 'unknown'}")
            lines.append("")

        # Weather
        if battle.weather:
            lines.append(f"Weather: {battle.weather}")
            lines.append("")

        # Available switches
        if battle.available_switches:
            lines.append("Your team (can switch to):")
            for switch in battle.available_switches:
                hp = int(switch.current_hp_fraction * 100)
                lines.append(f"  - {switch.species} ({hp}% HP)")
            lines.append("")

        # Recent observations from this battle
        if self._tracker and self._tracker.observations:
            lines.append("What happened this battle:")
            for obs in self._tracker.observations[-5:]:  # Last 5
                lines.append(f"  {obs}")
            lines.append("")

        return "\n".join(lines)

    # ── Helpers ───────────────────────────────────────────────────────

    def _quick_effectiveness(self, move: Move, battle: AbstractBattle) -> float:
        """Quick type effectiveness lookup."""
        opp = battle.opponent_active_pokemon
        if not opp or not move.type:
            return 1.0
        try:
            from baiby.pokemon_data import calc_effectiveness
            opp_types = [t.name for t in opp.types if t]
            if not opp_types:
                return 1.0
            return calc_effectiveness(move.type.name, opp_types)
        except Exception:
            return 1.0

    def _parse_llm_response(self, response: str, battle: AbstractBattle) -> tuple:
        """Parse LLM response into action."""
        response = response.strip().lower()

        # Extract move
        if response.startswith("move "):
            name = response[5:].strip().split()[0].split('.')[0].split('(')[0]
            return ("move", name)

        # Extract switch
        if response.startswith("switch "):
            name = response[7:].strip().split()[0].split('.')[0].split('(')[0]
            return ("switch", name)

        # Fallback: search for any available move name
        moves = list(battle.available_moves) if battle.available_moves else []
        switches = list(battle.available_switches) if battle.available_switches else []

        for move in moves:
            if move.id.lower() in response:
                return ("move", move.id)

        for switch in switches:
            if switch.species.lower() in response:
                return ("switch", switch.species)

        return (None, None)

    def _action_to_order(self, battle: AbstractBattle, action_type: str, action: str):
        """Convert action string to BattleOrder."""
        moves = list(battle.available_moves) if battle.available_moves else []
        switches = list(battle.available_switches) if battle.available_switches else []

        if action_type == "switch":
            for switch in switches:
                if action.lower() in switch.species.lower():
                    return self.create_order(switch)
            if switches:
                return self.create_order(random.choice(switches))
            return self.choose_random_move(battle)

        for move in moves:
            clean = move.id.lower().replace(" ", "").replace("-", "").replace("_", "")
            if action.lower() == clean or action.lower() in move.id.lower():
                return self.create_order(move)

        return self._simple_fallback(battle)

    def _build_basic_system(self) -> str:
        """Basic system prompt if prompt_builder unavailable."""
        return f"You are {self.baiby_name}, a Pokemon trainer. Choose moves or switches. Format: 'move <name>' or 'switch <pokemon>'. Explain briefly."

    def _record_action_for_next_turn(self, turn: int, my_mon: str, opp_mon: str):
        """Record that we took an action, for next turn's observation."""
        if self._tracker:
            self._tracker.record_action(turn, my_mon, opp_mon, move_id=self.last_move_used)

    # ── Team Preview ──────────────────────────────────────────────────

    def teampreview(self, battle):
        if not battle.team:
            return self.random_teampreview(battle)
        mons = list(battle.team.values())
        if not mons:
            return self.random_teampreview(battle)
        if self.ocean["extraversion"] > 0.6:
            lead = max(mons, key=lambda m: m.stats.get("spe", 0))
        else:
            lead = max(mons, key=lambda m: m.stats.get("hp", 0) + m.stats.get("def", 0) + m.stats.get("spd", 0))
        lead_idx = mons.index(lead)
        ordering = [lead_idx + 1] + [i + 1 for i in range(len(mons)) if i != lead_idx]
        return "/team " + " ".join(str(n) for n in ordering)

    # ── Battle End ────────────────────────────────────────────────────

    async def _battle_finished(self, battle: AbstractBattle, won: bool, saved_replay: bool = False):
        self.battles_played += 1
        if won:
            self.battles_won += 1
            self.current_thought = "Victory!"
        else:
            self.battles_lost += 1
            self.current_thought = "Defeat... learning."

        # Update Elo
        k = 32
        expected = 1 / (1 + 10 ** ((1500 - self.elo) / 400))
        actual = 1.0 if won else 0.0
        self.elo = max(1, int(self.elo + k * (actual - expected)))

        # Record observations to knowledge graph
        if self.baiby_trainer:
            try:
                # Parse remaining log lines
                self._parse_new_log_lines(battle)

                # Save turn observations
                if self._tracker and self._tracker.observations:
                    entries = self._tracker.to_knowledge_entries()
                    for entry in entries:
                        self.baiby_trainer.knowledge.add_pattern(
                            situation=entry['situation'],
                            action=entry['action'],
                            outcome=entry['outcome'],
                            tags=entry['tags'],
                        )

                # Save battle result
                self.baiby_trainer.record_battle(
                    opponent=battle.opponent_username or "Unknown",
                    won=won,
                    was_close=battle.turn > 20,
                    turns=battle.turn,
                    key_situation=f"Battle: {battle.turn} turns",
                    key_action=self.last_move_used or "unknown",
                    tags=[f"format_{getattr(battle, 'format', 'unknown')}"],
                )

                total = len(self.baiby_trainer.knowledge.patterns)
                print(f"  [LEARN] {total} verified patterns in knowledge graph")
            except Exception as e:
                print(f"  [LEARN ERROR] {e}")

        self.last_battle_log.append(
            f"Battle vs {battle.opponent_username}: {'WON' if won else 'LOST'} "
            f"(turns: {battle.turn}) | Elo: {self.elo}"
        )

        # Reset per-battle state
        if self._tracker:
            self._tracker.reset()
        self.move_history = {}
        self._cached_system_prompt = None
        self._prev_opp_hp = 1.0
        self._prev_my_hp = 1.0
        self._prev_turn = 0

        if self.save_replay:
            try:
                await self.save_replay(battle)
            except Exception:
                pass

        print(f"  [{self.baiby_name}] Battle finished: {'WON' if won else 'LOST'} vs {battle.opponent_username} | "
              f"Elo: {self.elo}")

    def _parse_new_log_lines(self, battle):
        """Parse any new battle log messages."""
        if not self._tracker or not hasattr(battle, '_incoming_messages'):
            return
        messages = battle._incoming_messages
        # Tracker handles this in choose_move flow

    @property
    def win_rate(self):
        if self.battles_played == 0:
            return 0.0
        return self.battles_won / self.battles_played


# ── Factory ───────────────────────────────────────────────────────────

def create_baiby_player(
    baiby_name: str,
    ocean: dict = None,
    account_config: AccountConfiguration = None,
    team_str: str = None,
    use_llm: bool = True,
    format_id: str = "gen3ou",
    baiby_trainer=None,
) -> bAIbyShowdownPlayer:
    if team_str is None:
        team_str = create_random_team()

    player = bAIbyShowdownPlayer(
        baiby_name=baiby_name,
        ocean=ocean or {"openness": 0.50, "confidence": 0.50, "extraversion": 0.50, "agreeableness": 0.50, "neuroticism": 0.20},
        use_llm=use_llm,
        baiby_trainer=baiby_trainer,
        account_configuration=account_config,
        server_configuration=ShowdownServerConfiguration,
        team=team_str,
        battle_format=format_id,
    )

    if HAS_SCHOOL:
        player._school = SchoolKnowledge(team_str)

    return player


async def run_ladder_session(player: bAIbyShowdownPlayer, battles: int = 10) -> dict:
    print(f"\n{'='*55}")
    print(f"  bAIby '{player.baiby_name}' joining ladder!")
    print(f"  Format: {player.format} | Battles: {battles}")
    print(f"  LLM: {'ON' if player.use_llm else 'OFF (fallback)'}")
    print(f"  O={player.ocean['openness']:.2f} C={player.ocean['confidence']:.2f} "
          f"E={player.ocean['extraversion']:.2f} A={player.ocean['agreeableness']:.2f} "
          f"N={player.ocean['neuroticism']:.2f}")
    print(f"{'='*55}\n")

    try:
        await player.ladder(battles)
    except KeyboardInterrupt:
        print("\n  Stopped by user.")
    except KeyError as e:
        if "assertion" in str(e):
            print("\n  LOGIN FAILED: Check your Showdown password/account.")
            print("  Register at https://pokemonshowdown.com first.")
        else:
            raise

    return {
        "baiby_name": player.baiby_name,
        "battles_played": player.battles_played,
        "wins": player.battles_won,
        "losses": player.battles_lost,
        "win_rate": f"{player.win_rate * 100:.1f}%",
        "elo": player.elo,
    }
