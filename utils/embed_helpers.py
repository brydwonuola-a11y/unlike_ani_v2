import discord
from core import config


# ── Base builders ─────────────────────────────────────────────

def embed(title=None, desc=None, color=config.COLOR_GOLD) -> discord.Embed:
    e = discord.Embed(title=title, description=desc, color=color)
    e.set_footer(text="⚔️ Unlike Ani  ·  MVP Testing Phase")
    return e

def ok(msg: str) -> discord.Embed:
    return embed(desc=f"✅  {msg}", color=config.COLOR_GREEN)

def err(msg: str) -> discord.Embed:
    return embed(desc=f"❌  {msg}", color=config.COLOR_RED)

def warn(msg: str) -> discord.Embed:
    return embed(desc=f"⚠️  {msg}", color=config.COLOR_ORANGE)

def info(msg: str) -> discord.Embed:
    return embed(desc=f"ℹ️  {msg}", color=config.COLOR_BLUE)


# ── Progress bars ─────────────────────────────────────────────

def bar(current: int, maximum: int, length: int = 10) -> str:
    if maximum <= 0:
        return "░" * length
    ratio = max(0.0, min(1.0, current / maximum))
    filled = round(ratio * length)
    return "█" * filled + "░" * (length - filled)


# ── Profile embed ─────────────────────────────────────────────

def profile_embed(player: dict, user: discord.User) -> discord.Embed:
    mhp  = config.max_hp(player["hp_stat"])
    mmp  = config.max_mp(player["int_stat"])
    xpreq = config.xp_for_level(player["level"] + 1)

    hp_bar  = bar(player["current_hp"], mhp)
    mp_bar  = bar(player["current_mp"], mmp)
    xp_bar  = bar(player["xp"], xpreq)

    zone_e = config.ZONE_EMOJI.get(player["zone"], "🗺️")
    zone_n = config.ZONE_NAME.get(player["zone"], f"Zone {player['zone']}")
    status = "💀 DOWNED" if player.get("is_downed") else "🟢 Active"
    pvp    = "⚔️ PvP ON" if player.get("pvp_enabled") else "🛡️ PvP OFF"

    e = discord.Embed(
        title=f"⚔️  {player['username']}",
        color=config.COLOR_GOLD
    )
    e.set_thumbnail(url=user.display_avatar.url)

    # Level + XP
    e.add_field(
        name="📈 Level",
        value=(
            f"**Level {player['level']}**\n"
            f"`{xp_bar}` {player['xp']:,}/{xpreq:,} XP"
        ),
        inline=True
    )

    # Gold + Zone
    e.add_field(
        name="💰 Gold & Zone",
        value=(
            f"**{player['gold']:,}g**\n"
            f"{zone_e} {zone_n}"
        ),
        inline=True
    )

    # Status
    e.add_field(
        name="📋 Status",
        value=f"{status}\n{pvp}\n🎯 **{player['stat_points']}** pts free",
        inline=True
    )

    # HP + MP
    e.add_field(
        name="❤️ HP",
        value=f"`{hp_bar}`\n{player['current_hp']:,}/{mhp:,}",
        inline=True
    )
    e.add_field(
        name="🔮 MP",
        value=f"`{mp_bar}`\n{player['current_mp']:,}/{mmp:,}",
        inline=True
    )

    # Stats
    stat_lines = []
    for key in ["str_stat","end_stat","agi_stat","hp_stat","luck_stat","int_stat","vit_stat"]:
        icon  = config.STAT_EMOJI[key]
        short = config.STAT_SHORT[key]
        val   = player.get(key, 5)
        cap   = config.stat_cap(player["level"])
        b     = bar(val, cap, 8)
        stat_lines.append(f"{icon} **{short}** `{b}` {val}/{cap}")

    e.add_field(name="📊 Stats", value="\n".join(stat_lines), inline=False)

    # Combat record
    e.add_field(
        name="⚔️ Record",
        value=(
            f"⚔️ Kills: **{player.get('kills',0):,}**  "
            f"💀 Deaths: **{player.get('deaths',0):,}**  "
            f"🏆 Bosses: **{player.get('bosses_killed',0):,}**"
        ),
        inline=False
    )

    e.set_footer(text="⚔️ Unlike Ani  ·  !allocate to spend stat points")
    return e


# ── Combat embed ──────────────────────────────────────────────

def combat_embed(log: list, title: str, color: int = config.COLOR_GOLD) -> discord.Embed:
    text = "\n".join(log)
    if len(text) > 3800:
        text = text[-3800:]
    return discord.Embed(title=title, description=text, color=color)


# ── Zone embed ────────────────────────────────────────────────

def zone_embed(zone_data: dict, player_level: int) -> discord.Embed:
    zid   = zone_data["id"]
    emoji = config.ZONE_EMOJI.get(zid, "🗺️")
    color = [config.COLOR_GREEN, config.COLOR_BLUE, config.COLOR_ORANGE,
             config.COLOR_BLUE, config.COLOR_PURPLE, config.COLOR_RED,
             config.COLOR_PURPLE].pop(min(zid - 1, 6))

    e = discord.Embed(
        title=f"{emoji}  Zone {zid} — {zone_data['name']}",
        description=zone_data.get("description", ""),
        color=color
    )
    e.add_field(
        name="📊 Level Range",
        value=f"Lv **{zone_data['level_min']}** – **{zone_data['level_max']}**",
        inline=True
    )
    e.add_field(name="🧙 Your Level", value=f"**{player_level}**", inline=True)

    if zone_data.get("monsters"):
        lines = []
        for m in zone_data["monsters"]:
            me = config.get_monster_emoji(m["name"])
            lines.append(f"{me} {m['name']}  ❤️{m['hp']}")
        e.add_field(name="👾 Enemies", value="\n".join(lines), inline=False)

    if zone_data.get("boss"):
        boss = zone_data["boss"]
        be   = config.get_monster_emoji(boss["name"])
        e.add_field(
            name="💀 Zone Boss",
            value=f"{be} **{boss['name']}**  ❤️{boss['hp']:,}",
            inline=False
        )
    e.set_footer(text="⚔️ Unlike Ani  ·  !fight to battle  ·  !boss to challenge the boss")
    return e


# ── Skills embed ──────────────────────────────────────────────

def skills_embed(player_skills: list, all_skills: dict) -> discord.Embed:
    e = discord.Embed(title="✨  Your Skills", color=config.COLOR_PURPLE)

    equipped   = {s["slot"]: s["skill_id"] for s in player_skills if s["slot"] > 0}
    unequipped = [s["skill_id"] for s in player_skills if s["slot"] == 0]

    for slot in [1, 2, 3]:
        sid = equipped.get(slot)
        if sid and sid in all_skills:
            sd = all_skills[sid]
            re = config.RARITY_EMOJI.get(sd.get("rarity","common"),"⬜")
            te = config.COMBAT_EMOJI.get(sd.get("type","physical"),"⚔️")
            e.add_field(
                name=f"Slot {slot} {te} {re} {sd['name']}",
                value=(
                    f"*{sd['description']}*\n"
                    f"🔮 MP Cost: **{sd.get('mp_cost',0)}**  "
                    f"📌 Type: **{sd.get('type','physical').title()}**"
                ),
                inline=False
            )
        else:
            e.add_field(
                name=f"Slot {slot} — *(empty)*",
                value="Use `!equip <skill_name> <1-3>` to fill this slot",
                inline=False
            )

    if unequipped:
        names = []
        for sid in unequipped:
            if sid in all_skills:
                re = config.RARITY_EMOJI.get(all_skills[sid].get("rarity","common"),"⬜")
                names.append(f"{re} {all_skills[sid]['name']}")
        if names:
            e.add_field(
                name=f"📦 Unequipped ({len(unequipped)})",
                value="  ".join(names),
                inline=False
            )

    e.set_footer(text="⚔️ Unlike Ani  ·  !skillshop to buy more  ·  !equip <name> <slot>")
    return e


# ── Encounter header ──────────────────────────────────────────

def encounter_header(zone_data: dict, enemy: dict, is_boss: bool) -> str:
    zone_e   = config.ZONE_EMOJI.get(zone_data["id"], "🗺️")
    enemy_e  = config.get_monster_emoji(enemy["name"])
    boss_tag = "  💀 **BOSS FIGHT**" if is_boss else ""
    return (
        f"{zone_e} **{zone_data['name']}**{boss_tag}\n"
        f"{'─'*32}\n"
        f"{enemy_e} **{enemy['name']}** appears!\n"
        f"❤️ HP: **{enemy['hp']:,}**  "
        f"⚔️ STR: **{enemy.get('str',5)}**  "
        f"💨 AGI: **{enemy.get('agi',5)}**  "
        f"🔮 INT: **{enemy.get('int',3)}**\n"
        f"{'─'*32}"
    )
