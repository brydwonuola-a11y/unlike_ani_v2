from core import config


def get_max_hp(p: dict) -> int:
    return config.max_hp(p["hp_stat"])

def get_max_mp(p: dict) -> int:
    return config.max_mp(p["int_stat"])

def xp_required(level: int) -> int:
    return config.xp_for_level(level + 1)

def can_allocate(player: dict, stat: str, amount: int = 1) -> tuple[bool, str]:
    if player["stat_points"] < amount:
        return False, f"You only have **{player['stat_points']}** stat point(s)."
    cap = config.stat_cap(player["level"])
    if player.get(stat, 0) + amount > cap:
        return False, f"`{config.STAT_SHORT.get(stat, stat)}` is capped at **{cap}** for your level."
    return True, "ok"
