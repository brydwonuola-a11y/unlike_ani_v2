from core import config


def stat_key(raw: str) -> str | None:
    m = {
        "str": "str_stat", "strength": "str_stat",
        "end": "end_stat", "endurance": "end_stat",
        "agi": "agi_stat", "agility": "agi_stat",
        "hp":  "hp_stat",  "health": "hp_stat",
        "lck": "luck_stat","luck": "luck_stat",
        "int": "int_stat", "intelligence": "int_stat",
        "vit": "vit_stat", "vitality": "vit_stat",
    }
    return m.get(raw.lower().strip())


def slot(raw: str) -> int | None:
    try:
        s = int(raw)
        return s if 1 <= s <= config.MAX_EQUIPPED_SKILLS else None
    except (ValueError, TypeError):
        return None


def amount(raw: str, lo: int = 1, hi: int = 10_000_000) -> int | None:
    try:
        v = int(raw)
        return v if lo <= v <= hi else None
    except (ValueError, TypeError):
        return None
