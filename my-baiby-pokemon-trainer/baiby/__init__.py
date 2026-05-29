"""
My-bAIby-Pokemon-Trainer: AI Pokemon trainers with personalities.

CLI:
    python -m baiby create --name "TobeeeRi" --playstyle wildcard
    python -m baiby ladder --name "TobeeeRi" --username X --password Y

Python:
    from baiby.baiby import create_baiby, load_baiby
    from baiby.bAIby_showdown_player import bAIbyShowdownPlayer, create_baiby_player
"""

__version__ = "0.2.0"
__all__ = [
    "bAIbyTrainer", "create_baiby", "load_baiby", "list_baibies",
    "OCEANProfile", "create_profile", "EPIGENETIC_PROFILES",
    "bAIbyShowdownPlayer", "create_baiby_player", "run_ladder_session",
    "LMStudioBridge",
]


def __getattr__(name):
    if name in ("bAIbyTrainer", "create_baiby", "load_baiby", "list_baibies"):
        from baiby.baiby import bAIbyTrainer, create_baiby, load_baiby, list_baibies
        return locals()[name]
    if name in ("OCEANProfile", "create_profile", "EPIGENETIC_PROFILES"):
        from baiby.personality import OCEANProfile, create_profile, EPIGENETIC_PROFILES
        return locals()[name]
    if name in ("bAIbyShowdownPlayer", "create_baiby_player", "run_ladder_session"):
        from baiby.bAIby_showdown_player import bAIbyShowdownPlayer, create_baiby_player, run_ladder_session
        return locals()[name]
    if name == "LMStudioBridge":
        from baiby.lm_studio_bridge import LMStudioBridge
        return LMStudioBridge
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
