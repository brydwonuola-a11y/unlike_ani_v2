# ═══════════════════════════════════════════════════════
#  Unlike Ani — Game Configuration
#  MVP Phase: Emoji-first, no images required
# ═══════════════════════════════════════════════════════

# ── Discord Embed Colors ────────────────────────────────
COLOR_GOLD   = 0xC9A84C
COLOR_RED    = 0xE85555
COLOR_GREEN  = 0x3DBA7A
COLOR_BLUE   = 0x4A8FC7
COLOR_PURPLE = 0x9B59B6
COLOR_DARK   = 0x0F1118
COLOR_ORANGE = 0xE67E22
COLOR_WHITE  = 0xD8D4C8

# ── Starting Values ─────────────────────────────────────
STARTING_GOLD       = 150
STAT_POINTS_PER_LVL = 3
BASE_STAT_VALUE     = 5

# ── Stat Caps ───────────────────────────────────────────
def stat_cap(level: int) -> int:
    return level * 4

# ── Derived Stats ───────────────────────────────────────
def max_hp(hp_stat: int) -> int:
    return 50 + (hp_stat * 10)

def max_mp(int_stat: int) -> int:
    return 10 + (int_stat * 3)

def phys_damage(str_stat: int, weapon_bonus: int = 0) -> float:
    return (str_stat * 1.5) + weapon_bonus

def magic_damage(int_stat: int, spell_power: int = 0) -> float:
    return (int_stat * 1.8) + spell_power

def damage_reduction(end_stat: int) -> float:
    return end_stat / (end_stat + 50)

def evasion_chance(agi_stat: int) -> float:
    return min(0.30, agi_stat / (agi_stat + 100) * 0.30)

def crit_chance(luck_stat: int) -> float:
    return luck_stat / (luck_stat + 200)

def xp_for_level(level: int) -> int:
    return int(100 * (level ** 1.5))

def revive_cost(level: int) -> int:
    return max(10, level * 5)

def inn_cost(level: int) -> int:
    return max(5, level * 3)

def monster_xp(zone: int, is_boss: bool = False) -> int:
    base = zone * 15
    return base * 5 if is_boss else base

def monster_gold(zone: int, is_boss: bool = False) -> int:
    base = zone * 8
    return base * 6 if is_boss else base

# ── Combat ──────────────────────────────────────────────
CRIT_MULTIPLIER    = 2.0
MIN_DAMAGE         = 1
MP_REGEN_PER_TURN  = 2
AGI_JITTER         = 5

# ── Death System ────────────────────────────────────────
DEATH_LOCKOUT_SECS     = 300    # 5 min
FREE_REVIVE_SECS       = 600    # 10 min
DEATH_GOLD_PENALTY_PCT = 0.03
DEATH_GOLD_PENALTY_CAP = 300

# ── Economy ─────────────────────────────────────────────
ITEM_SELL_RATIO        = 0.40
BOUNTY_MIN_DEPOSIT     = 100
BOUNTY_DEPOSIT_PER_LVL = 10
BOUNTY_REWARD_MULTI    = 1.5
BOUNTY_EXPIRY_SECS     = 172800  # 48h
BOUNTY_LEVEL_BRACKET   = 15
PVP_IMMUNITY_LEVEL     = 5
MAX_EQUIPPED_SKILLS    = 3

# ── Boss Timers ─────────────────────────────────────────
ZONE_BOSS_RESPAWN = 3600    # 1h
RAID_BOSS_RESPAWN = 21600   # 6h

# ── Zone Level Ranges ───────────────────────────────────
ZONE_LEVELS = {
    1: (1,  10),
    2: (11, 25),
    3: (26, 40),
    4: (41, 55),
    5: (56, 70),
    6: (71, 85),
}

# ── Raid Tiers ──────────────────────────────────────────
RAID_TIERS = {
    "skirmish":  {"min": 2,  "max": 5,  "hp_mult": 3,  "quality": "Uncommon–Rare"},
    "strike":    {"min": 5,  "max": 10, "hp_mult": 8,  "quality": "Rare–Epic"},
    "siege":     {"min": 10, "max": 20, "hp_mult": 20, "quality": "Epic–Legendary"},
    "cataclysm": {"min": 20, "max": 40, "hp_mult": 50, "quality": "Legendary (guaranteed)"},
}

# ── Cooldowns (seconds) ─────────────────────────────────
CD_EXPLORE = 30
CD_FIGHT   = 30
CD_SHOP    = 5
CD_PROFILE = 3

# ── Emoji Map ───────────────────────────────────────────
# Stats
STAT_EMOJI = {
    "str_stat":  "⚔️",
    "end_stat":  "🛡️",
    "agi_stat":  "💨",
    "hp_stat":   "❤️",
    "luck_stat": "🍀",
    "int_stat":  "🔮",
    "vit_stat":  "🌿",
}

STAT_SHORT = {
    "str_stat":  "STR",
    "end_stat":  "END",
    "agi_stat":  "AGI",
    "hp_stat":   "HP",
    "luck_stat": "LCK",
    "int_stat":  "INT",
    "vit_stat":  "VIT",
}

STAT_DESC = {
    "str_stat":  "Strength   — Physical damage",
    "end_stat":  "Endurance  — Damage reduction",
    "agi_stat":  "Agility    — Speed & evasion",
    "hp_stat":   "Health     — Max hit points",
    "luck_stat": "Luck       — Crits & drops",
    "int_stat":  "Intelligence — Magic damage & MP",
    "vit_stat":  "Vitality   — HP regen & status resist",
}

# Zones
ZONE_EMOJI = {
    1: "🌲",
    2: "🕳️",
    3: "🔥",
    4: "💧",
    5: "⚡",
    6: "🐉",
    7: "🌀",
}

ZONE_NAME = {
    1: "Forest Glade",
    2: "Shadow Caverns",
    3: "Ashfield Wastes",
    4: "The Sunken Vaults",
    5: "Storm Peak",
    6: "Dragon's Keep",
    7: "Void Rift",
}

# Rarity
RARITY_EMOJI = {
    "common":    "⬜",
    "uncommon":  "🟩",
    "rare":      "🟦",
    "epic":      "🟪",
    "legendary": "🟨",
}

RARITY_COLOR = {
    "common":    COLOR_WHITE,
    "uncommon":  COLOR_GREEN,
    "rare":      COLOR_BLUE,
    "epic":      COLOR_PURPLE,
    "legendary": COLOR_GOLD,
}

# Combat
COMBAT_EMOJI = {
    "physical":  "⚔️",
    "magic":     "🔮",
    "heal":      "💚",
    "buff":      "✨",
    "utility":   "⏱️",
}

# Item types
ITEM_TYPE_EMOJI = {
    "weapon":     "⚔️",
    "armor":      "🛡️",
    "consumable": "🧪",
    "material":   "🪨",
}

# Events
EVENT_EMOJI = {
    "level_up":       "🎉",
    "death":          "💀",
    "boss_killed":    "🏆",
    "item_drop":      "📦",
    "skill_drop":     "✨",
    "bounty_posted":  "🎯",
    "bounty_claimed": "💰",
    "raid_victory":   "🏆",
    "legendary_drop": "🌟",
    "crit":           "💥",
    "evade":          "💨",
    "merchant":       "🎪",
}

# Monster emojis
MONSTER_EMOJI = {
    "Forest Wolf":          "🐺",
    "Goblin Scout":         "👺",
    "Slime":                "🟢",
    "Giant Spider":         "🕷️",
    "Goblin Warrior":       "👹",
    "Cave Bat":             "🦇",
    "Shadow Lurker":        "👤",
    "Stone Golem":          "🗿",
    "Dark Elf Rogue":       "🧝",
    "Venomfang Snake":      "🐍",
    "Ember Hound":          "🔥",
    "Ash Revenant":         "👻",
    "Molten Crawler":       "🦂",
    "Flame Imp":            "😈",
    "Scorched Knight":      "⚔️",
    "Vault Sentinel":       "🤖",
    "Drowned Specter":      "💧",
    "Bone Colossus":        "💀",
    "Rune Golem":           "🔵",
    "Cursed Archivist":     "📚",
    "Thunder Hawk":         "🦅",
    "Storm Warden":         "🌩️",
    "Gale Wraith":          "🌪️",
    "Fallen Templar":       "⚔️",
    "Lightning Elemental":  "⚡",
    "Dragonkin Brute":      "🐲",
    "Dragon Cultist":       "🧙",
    "Elite Dragon Knight":  "🐉",
    "Wyvern Guard":         "🦎",
    "Draconic Mage":        "🔮",
    "Elder Treant":         "🌳",
    "Hollow Wraith":        "👻",
    "Cinderlord Mael":      "🔥",
    "The Architect":        "⚙️",
    "Stormcaller Rhen":     "⚡",
    "Kaelthas the Undying": "🐉",
    "Shadow Titan":         "🌑",
    "Fire Wyrm":            "🔥",
    "Void Lich":            "💜",
}

def get_monster_emoji(name: str) -> str:
    return MONSTER_EMOJI.get(name, "👾")

# Weather
WEATHER_DATA = {
    "clear":    {"emoji": "☀️",  "name": "Clear Skies",   "desc": "Normal conditions. No bonuses.",                         "color": COLOR_GOLD},
    "rain":     {"emoji": "🌧️",  "name": "Heavy Rain",    "desc": "Magic users gain +15% spell power.",                     "color": COLOR_BLUE},
    "storm":    {"emoji": "⛈️",  "name": "Thunderstorm",  "desc": "Lightning skills deal +30% dmg. Physical -10%.",         "color": COLOR_PURPLE},
    "heatwave": {"emoji": "🌡️",  "name": "Heatwave",      "desc": "Fire skills deal +25% dmg. All players get +5 fire res.","color": COLOR_ORANGE},
    "blizzard": {"emoji": "❄️",  "name": "Blizzard",      "desc": "Ice skills deal +25% dmg. AGI reduced by 10% for all.",  "color": COLOR_BLUE},
    "foggy":    {"emoji": "🌫️",  "name": "Dense Fog",     "desc": "Evasion +10% for everyone. Ranged skills -15% accuracy.","color": COLOR_WHITE},
}
