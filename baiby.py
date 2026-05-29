"""
CLI entry point for My-bAIby-Pokemon-Trainer.

TESTED commands:
    python -m baiby create --name "TobeeeRi" --playstyle wildcard
    python -m baiby ladder --name "TobeeeRi" --username USER --password PASS
    python -m baiby list
    python -m baiby show --name "TobeeeRi"
"""

import argparse
import asyncio
import sys
from pathlib import Path

from baiby.baiby import create_baiby, load_baiby, list_baibies
from baiby.personality import EPIGENETIC_PROFILES

# Showdown support (requires poke-env)
HAS_SHOWDOWN = False
try:
    from baiby.bAIby_showdown_player import (
        bAIbyShowdownPlayer, create_baiby_player, run_ladder_session,
    )
    from baiby.battle_state_formatter import (
        format_battle_compact, create_random_team, team_to_showdown_format,
    )
    HAS_SHOWDOWN = True
except ImportError:
    pass


# --- Commands ---

def cmd_create(args):
    if load_baiby(args.name, config_dir=args.config_dir) is not None:
        print(f"Error: A bAIby named '{args.name}' already exists.")
        return 1

    overrides = {}
    if args.openness is not None: overrides['openness'] = args.openness
    if args.confidence is not None: overrides['confidence'] = args.confidence
    if args.extraversion is not None: overrides['extraversion'] = args.extraversion
    if args.agreeableness is not None: overrides['agreeableness'] = args.agreeableness
    if args.neuroticism is not None: overrides['neuroticism'] = args.neuroticism

    baiby = create_baiby(name=args.name, playstyle=args.playstyle, config_dir=args.config_dir, **overrides)
    print(f"\n{'='*50}")
    print(f"  bAIby '{args.name}' created!")
    print(f"{'='*50}")
    print(f"  Playstyle: {args.playstyle}")
    print(f"  {baiby.profile}")
    print(f"  Style: {baiby.decision_engine.describe_playstyle()}")
    print(f"{'='*50}\n")
    return 0


def cmd_list(args):
    names = list_baibies(config_dir=args.config_dir)
    if not names:
        print("No bAIbies found. Create one with:")
        print('  python -m baiby create --name "MyBabysName"')
        return 0
    print(f"\n  {'Name':<20} {'OCEAN-C':<30} {'Record':<10} {'Elo':>5}")
    print(f"  {'-'*20} {'-'*30} {'-'*10} {'-'*5}")
    for name in sorted(names):
        b = load_baiby(name, config_dir=args.config_dir)
        if b:
            total = len(b.records)
            wins = sum(1 for r in b.records if r.won)
            print(f"  {name:<20} {str(b.profile):<30} {wins}-{total-wins:<7} {b.elo:>5}")
    print()
    return 0


def cmd_show(args):
    baiby = load_baiby(args.name, config_dir=args.config_dir)
    if baiby is None:
        print(f"Error: No bAIby named '{args.name}' found.")
        return 1
    stats = baiby.get_stats()
    print(f"\n{'='*55}")
    print(f"  bAIby: {stats['name']}")
    print(f"{'='*55}")
    print(f"  Personality:  {stats['personality']}")
    print(f"  Playstyle:    {stats['playstyle']}")
    print(f"  Elo Rating:   {stats['elo']}")
    print(f"  Record:       {stats['wins']}-{stats['losses']} ({stats['win_rate']})")
    print(f"  Avg Turns:    {stats['avg_turns']}")
    print(f"  Knowledge:    {stats['knowledge_patterns']} patterns")
    print(f"  Created:      {baiby.created[:10]}")
    print(f"{'='*55}\n")
    return 0


def cmd_ladder(args):
    if not HAS_SHOWDOWN:
        print()
        print("  ERROR: Pokemon Showdown support is not installed.")
        print()
        print("  Fix: venv\\Scripts\\activate ^&^& pip install poke-env")
        print()
        return 1

    baiby = load_baiby(args.name, config_dir=args.config_dir)
    if baiby is None:
        print(f"Error: No bAIby named '{args.name}' found.")
        print(f"       Create one first: python -m baiby create --name \"{args.name}\"")
        return 1

    ocean = {
        "openness": baiby.profile.openness,
        "confidence": baiby.profile.confidence,
        "extraversion": baiby.profile.extraversion,
        "agreeableness": baiby.profile.agreeableness,
        "neuroticism": baiby.profile.neuroticism,
    }

    import os
    possible_paths = [
        "my_team.txt",
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "my_team.txt"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "my_team.txt"),
    ]

    team_str = None
    team_source = ""
    team_file_path = None
    for p in possible_paths:
        if os.path.exists(p):
            team_file_path = p
            break

    if team_file_path:
        print(f"  Loading custom team from: {team_file_path}")
        with open(team_file_path, encoding="utf-8") as f:
            team_str = f.read()
        team_source = "my_team.txt (YOUR CUSTOM TEAM)"
    elif baiby.team:
        team_str = team_to_showdown_format(baiby.team)
        team_source = f"saved team ({len(baiby.team)} Pokemon)"
    else:
        team_str = create_random_team()
        team_source = "default Gen 3 OU team"

    try:
        mons = [line.strip() for line in team_str.strip().split('\n') if line.strip() and '@' in line and not line.strip().startswith('-') and not line.strip().startswith('Ability:') and not line.strip().startswith('EVs:') and not line.strip().startswith('Nature') and not line.strip().startswith('IVs:')]
        if mons:
            print(f"  Team: {', '.join(m.split('@')[0].strip() for m in mons)}")
    except Exception:
        pass

    account_config = None
    try:
        from poke_env import AccountConfiguration
        account_config = AccountConfiguration(args.username, args.password)
    except ImportError:
        print("Error: poke-env not installed.")
        return 1

    use_llm = not args.no_llm

    print(f"\n{'='*55}")
    print(f"  LADDER GRIND SESSION")
    print(f"  bAIby: {args.name}")
    print(f"  Account: {args.username}")
    print(f"  Format: {args.format}")
    print(f"  Battles: {args.battles}")
    print(f"  Team: {team_source}")
    print(f"  LLM: {'ON' if use_llm else 'OFF (heuristic only)'}")
    print(f"{'='*55}\n")

    async def run():
        try:
            result = await run_ladder_session_from_args(
                baiby_name=args.name,
                ocean=ocean,
                account_config=account_config,
                team_str=team_str,
                use_llm=use_llm,
                battles=args.battles,
                format_id=args.format,
                baiby_trainer=baiby,
            )
            baiby.elo = result.get("elo", baiby.elo)
            baiby.save()
            print(f"\n  Knowledge patterns: {len(baiby.knowledge.patterns)}")
        except Exception as e:
            print(f"\n  Error: {e}")
            return 1
        return 0

    try:
        return asyncio.run(run())
    except KeyboardInterrupt:
        print("\n  Stopped. Saving...")
        baiby.save()
        return 0


async def run_ladder_session_from_args(baiby_name, ocean, account_config, team_str, use_llm, battles, format_id, baiby_trainer=None):
    player = create_baiby_player(
        baiby_name=baiby_name,
        ocean=ocean,
        account_config=account_config,
        team_str=team_str,
        use_llm=use_llm,
        format_id=format_id,
        baiby_trainer=baiby_trainer,
    )
    return await run_ladder_session(player, battles=battles)


def main():
    parser = argparse.ArgumentParser(
        prog="python -m baiby",
        description="My-bAIby-Pokemon-Trainer: AI trainer for Pokemon Showdown",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Create bAIby:   python -m baiby create --name "TobeeeRi" --playstyle wildcard
  Grind ladder:   python -m baiby ladder --name "TobeeeRi" --username X --password Y
  Show stats:     python -m baiby show --name "TobeeeRi"
        """
    )
    subparsers = parser.add_subparsers(dest="command", help="Command")

    p_create = subparsers.add_parser("create", help="Create a new bAIby")
    p_create.add_argument("--name", required=True)
    p_create.add_argument("--playstyle", default="balanced", choices=list(EPIGENETIC_PROFILES.keys()))
    p_create.add_argument("--openness", type=float)
    p_create.add_argument("--confidence", type=float)
    p_create.add_argument("--extraversion", type=float)
    p_create.add_argument("--agreeableness", type=float)
    p_create.add_argument("--neuroticism", type=float)
    p_create.add_argument("--config-dir", default="config", dest="config_dir")

    p_list = subparsers.add_parser("list", help="List saved bAIbies")
    p_list.add_argument("--config-dir", default="config", dest="config_dir")

    p_show = subparsers.add_parser("show", help="Show bAIby stats")
    p_show.add_argument("--name", required=True)
    p_show.add_argument("--config-dir", default="config", dest="config_dir")

    p_ladder = subparsers.add_parser("ladder", help="Grind the Showdown ranked ladder")
    p_ladder.add_argument("--name", required=True)
    p_ladder.add_argument("--battles", type=int, default=50)
    p_ladder.add_argument("--format", default="gen3ou")
    p_ladder.add_argument("--username", required=True)
    p_ladder.add_argument("--password", required=True)
    p_ladder.add_argument("--no-llm", action="store_true")
    p_ladder.add_argument("--config-dir", default="config", dest="config_dir")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 0

    commands = {
        "create": cmd_create,
        "list": cmd_list,
        "show": cmd_show,
        "ladder": cmd_ladder,
    }

    handler = commands.get(args.command)
    if handler:
        return handler(args)

    print(f"Error: Unknown command '{args.command}'")
    return 1


if __name__ == "__main__":
    sys.exit(main())
