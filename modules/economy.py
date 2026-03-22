import json
import os
from core import config

_CACHE = None

def all_items() -> dict:
    global _CACHE
    if _CACHE:
        return _CACHE
    base = os.path.dirname(os.path.dirname(__file__))
    result = {}
    for fname in ["weapons.json", "armor.json", "consumables.json"]:
        path = os.path.join(base, "assets", "items", fname)
        try:
            with open(path) as f:
                result.update(json.load(f))
        except FileNotFoundError:
            pass
    _CACHE = result
    return result

def get_item(item_id: str) -> dict | None:
    return all_items().get(item_id)

def sell_price(item_id: str) -> int:
    item = get_item(item_id)
    if not item:
        return 0
    return int(item.get("price", 0) * config.ITEM_SELL_RATIO)

def shop_items(shop_type: str = "general") -> list:
    return [
        {**v, "id": k}
        for k, v in all_items().items()
        if v.get("shop") in (shop_type, "all")
    ]

def apply_consumable(player: dict, item_id: str) -> tuple[dict, str]:
    item = get_item(item_id)
    if not item or item.get("item_type") != "consumable":
        return player, "Not a consumable item."
    effect = item.get("effect", {})
    parts  = []
    if "heal_hp" in effect:
        mhp = config.max_hp(player["hp_stat"])
        old = player["current_hp"]
        player["current_hp"] = min(mhp, old + effect["heal_hp"])
        parts.append(f"+{player['current_hp'] - old} ❤️ HP")
    if "heal_mp" in effect:
        mmp = config.max_mp(player["int_stat"])
        old = player["current_mp"]
        player["current_mp"] = min(mmp, old + effect["heal_mp"])
        parts.append(f"+{player['current_mp'] - old} 🔮 MP")
    msg = f"Used **{item['name']}**: {', '.join(parts) or 'No effect'}"
    return player, msg
