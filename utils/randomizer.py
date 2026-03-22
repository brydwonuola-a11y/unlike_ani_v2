import random
import json
import os


def _zone_path(zone_id: int) -> str:
    return os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets", "zones", f"zone_{zone_id}.json"
    )


def roll_encounter(zone_id: int) -> dict | None:
    try:
        with open(_zone_path(zone_id)) as f:
            data = json.load(f)
        monsters = data.get("monsters", [])
        return random.choice(monsters) if monsters else None
    except FileNotFoundError:
        return None


def roll_drop(zone: int, luck_stat: int, is_boss: bool = False) -> str | None:
    drop_chance = 0.15 + (luck_stat / (luck_stat + 100) * 0.25)
    if is_boss:
        drop_chance = min(0.95, drop_chance * 3)
    if random.random() > drop_chance:
        return None

    luck_bonus = luck_stat / (luck_stat + 200)
    roll = random.random() + luck_bonus * 0.2

    if   roll > 0.95: rarity = "epic"
    elif roll > 0.80: rarity = "rare"
    elif roll > 0.55: rarity = "uncommon"
    else:             rarity = "common"

    pool = {
        1: {"common":["rusty_sword","leather_cap"],     "uncommon":["short_bow","iron_shield"]},
        2: {"common":["iron_sword","chainmail_chest"],  "uncommon":["shadow_dagger","cloak"],    "rare":["hollow_staff"]},
        3: {"common":["flame_sword"],                   "uncommon":["fire_staff","ash_armor"],    "rare":["cinderblade"]},
        4: {"common":["bone_sword"],                    "uncommon":["vault_armor"],               "rare":["architects_key_fragment"]},
        5: {"common":["storm_blade"],                   "uncommon":["thunder_armor"],             "rare":["stormcaller_crest"]},
        6: {"common":["dragonbone_sword"],              "uncommon":["dragon_scale_armor"],        "rare":["kaelthas_fang"],"epic":["ancient_dragon_heart"]},
    }

    zone_pool = pool.get(zone, pool[1])
    if rarity not in zone_pool:
        rarity = "common"
    items = zone_pool.get(rarity, [])
    return random.choice(items) if items else None


def roll_skill_drop(is_boss: bool, luck_stat: int) -> str | None:
    if not is_boss:
        return None
    chance = 0.08 + (luck_stat / (luck_stat + 300) * 0.12)
    if random.random() > chance:
        return None
    pool = ["chain_lightning", "shadow_step", "berserker_rage", "fireball"]
    return random.choice(pool)
