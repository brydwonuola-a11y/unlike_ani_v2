from core import config


def can_post(poster: dict, target: dict) -> tuple[bool, str]:
    if not poster.get("pvp_enabled"):
        return False, "You have PvP disabled. Use `!pvpon` first."
    if not target.get("pvp_enabled"):
        return False, "That player has PvP disabled."
    if target["level"] <= config.PVP_IMMUNITY_LEVEL:
        return False, f"Players at level {config.PVP_IMMUNITY_LEVEL} and below are immune."
    diff = abs(poster["level"] - target["level"])
    if diff > config.BOUNTY_LEVEL_BRACKET:
        return False, (
            f"Target is outside your hunting range.\n"
            f"You can only target players within **±{config.BOUNTY_LEVEL_BRACKET} levels** of you."
        )
    return True, "ok"


def deposit_amount(target_level: int) -> int:
    return config.BOUNTY_MIN_DEPOSIT + (target_level * config.BOUNTY_DEPOSIT_PER_LVL)


def reward_amount(deposit: int) -> int:
    return int(deposit * config.BOUNTY_REWARD_MULTI)
