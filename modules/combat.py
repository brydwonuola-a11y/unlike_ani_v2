import random
import json
import os
from core import config


def _load_json(rel_path: str) -> dict:
    full = os.path.join(os.path.dirname(os.path.dirname(__file__)), rel_path)
    with open(full) as f:
        return json.load(f)

_ACTIVE  = None
_PASSIVE = None

def active_skills() -> dict:
    global _ACTIVE
    if not _ACTIVE:
        _ACTIVE = _load_json("assets/skills/active_skills.json")
    return _ACTIVE

def passive_skills() -> dict:
    global _PASSIVE
    if not _PASSIVE:
        _PASSIVE = _load_json("assets/skills/passive_skills.json")
    return _PASSIVE


class Combatant:
    def __init__(self, name: str, stats: dict,
                 skills: list = None, is_player: bool = True):
        self.name       = name
        self.is_player  = is_player
        self.str_stat   = stats.get("str_stat",  5)
        self.end_stat   = stats.get("end_stat",  5)
        self.agi_stat   = stats.get("agi_stat",  5)
        self.hp_stat    = stats.get("hp_stat",   5)
        self.luck_stat  = stats.get("luck_stat", 5)
        self.int_stat   = stats.get("int_stat",  5)
        self.vit_stat   = stats.get("vit_stat",  5)

        self.max_hp = stats.get("max_hp",     config.max_hp(self.hp_stat))
        self.max_mp = stats.get("max_mp",     config.max_mp(self.int_stat))
        self.hp     = stats.get("current_hp", self.max_hp)
        self.mp     = stats.get("current_mp", self.max_mp)

        self.weapon_bonus  = stats.get("weapon_bonus",  0)
        self.spell_power   = stats.get("spell_power",   0)
        self.magic_resist  = stats.get("magic_resist",  0.0)

        self.skills         = skills or []
        self.status_effects = []
        self._survived_once = False   # for death_defiance passive

    def alive(self) -> bool:
        return self.hp > 0

    def apply_passives(self):
        ps = passive_skills()
        for sid in self.skills:
            if sid not in ps:
                continue
            s = ps[sid]
            self.max_hp      += s.get("hp_bonus",             0)
            self.hp          += s.get("hp_bonus",             0)
            self.max_mp      += s.get("mp_bonus",             0)
            self.magic_resist += s.get("magic_resist",        0.0)
            self.weapon_bonus += s.get("dmg_bonus",           0)
            if s.get("survive_fatal"):
                self._survived_once = False  # will trigger once

    def tick_effects(self) -> list[str]:
        logs   = []
        active = []
        for fx in self.status_effects:
            dmg = fx.get("damage", 0)
            if dmg > 0:
                self.hp = max(0, self.hp - dmg)
                logs.append(
                    f"  ☠️  **{self.name}** takes **{dmg}** {fx['type']} damage!"
                )
            fx["duration"] -= 1
            if fx["duration"] > 0:
                active.append(fx)
        self.status_effects = active
        return logs

    def take_damage(self, amount: int) -> int:
        """Apply damage, honouring death_defiance passive. Returns actual damage dealt."""
        ps = passive_skills()
        has_dd = any(
            sid in ps and ps[sid].get("survive_fatal")
            for sid in self.skills
        )
        if has_dd and not self._survived_once and self.hp > 0 and amount >= self.hp:
            self._survived_once = True
            self.hp = 1
            return amount  # show full amount but survive
        self.hp = max(0, self.hp - amount)
        return amount


def _attack(attacker: Combatant, defender: Combatant,
            skill_id: str = None) -> dict:
    """Execute one attack. Returns result dict."""
    # Evasion
    if random.random() < config.evasion_chance(defender.agi_stat):
        return {
            "damage": 0, "evaded": True, "crit": False,
            "skill_used": None, "mp_cost": 0, "status": None,
            "log": f"  💨  **{defender.name}** evaded the attack!",
        }

    # Passive lifesteal bonus
    ps = passive_skills()
    lifesteal = 0.0
    for sid in attacker.skills:
        if sid in ps:
            lifesteal += ps[sid].get("lifesteal_pct", 0.0)

    # Skill selection
    aS         = active_skills()
    skill_data = None
    mp_cost    = 0
    sname      = "Basic Attack"
    atype      = "physical"

    if skill_id and skill_id in aS:
        sd   = aS[skill_id]
        cost = sd.get("mp_cost", 0)
        if attacker.mp >= cost:
            skill_data = sd
            mp_cost    = cost
            attacker.mp -= cost
            sname      = sd["name"]
            atype      = sd.get("type", "physical")

    # Crit
    crit_bonus = sum(
        ps[sid].get("crit_bonus", 0.0)
        for sid in attacker.skills if sid in ps
    )
    is_crit   = random.random() < (config.crit_chance(attacker.luck_stat) + crit_bonus)
    crit_mult = config.CRIT_MULTIPLIER if is_crit else 1.0

    # Damage
    if skill_data and atype == "magic":
        raw = config.magic_damage(attacker.int_stat,
                                   skill_data.get("power", 0) + attacker.spell_power)
        dr  = max(0.0, 1.0 - defender.magic_resist)
        dmg = max(config.MIN_DAMAGE, int(raw * crit_mult * dr))
    elif skill_data and atype == "physical":
        raw = config.phys_damage(attacker.str_stat,
                                  attacker.weapon_bonus + skill_data.get("power", 0))
        dr  = 1.0 - config.damage_reduction(defender.end_stat)
        dmg = max(config.MIN_DAMAGE, int(raw * crit_mult * dr))
    else:
        raw = config.phys_damage(attacker.str_stat, attacker.weapon_bonus)
        dr  = 1.0 - config.damage_reduction(defender.end_stat)
        dmg = max(config.MIN_DAMAGE, int(raw * crit_mult * dr))

    # Apply
    actual = defender.take_damage(dmg)

    # Lifesteal
    if lifesteal > 0 and actual > 0 and attacker.alive():
        heal = max(1, int(actual * lifesteal))
        attacker.hp = min(attacker.max_hp, attacker.hp + heal)

    # Status effect
    status_name = None
    if skill_data and "status" in skill_data:
        fx = {
            "type":     skill_data["status"]["type"],
            "damage":   skill_data["status"].get("damage", 0),
            "duration": skill_data["status"].get("duration", 1),
        }
        defender.status_effects.append(fx)
        status_name = fx["type"]

    # Log line
    te        = config.COMBAT_EMOJI.get(atype, "⚔️")
    crit_tag  = "  💥 **CRIT!**" if is_crit else ""
    s_tag     = f"  [{status_name}]" if status_name else ""
    skill_tag = f"*{sname}*" if skill_data else "basic attack"
    log = (
        f"  {te}  **{attacker.name}** uses {skill_tag} → "
        f"**{actual}** dmg on **{defender.name}**{crit_tag}{s_tag}"
    )

    return {
        "damage": actual, "evaded": False, "crit": is_crit,
        "skill_used": skill_id, "mp_cost": mp_cost,
        "status": status_name, "log": log,
    }


def run_combat(player: Combatant, enemy: Combatant,
               max_rounds: int = 20) -> dict:
    """
    Run full automated combat.
    Returns winner, rounds, log, remaining hp/mp.
    """
    player.apply_passives()

    enemy_e = config.get_monster_emoji(enemy.name)
    log = [
        f"{'─'*34}",
        f"  ❤️  {player.name}: **{player.hp}**/{player.max_hp} HP"
        f"  🔮 **{player.mp}**/{player.max_mp} MP",
        f"  {enemy_e}  {enemy.name}: **{enemy.hp}**/{enemy.max_hp} HP",
        f"{'─'*34}",
        "",
    ]

    skill_queue = [s for s in player.skills if s in active_skills()]
    round_num   = 0

    while player.alive() and enemy.alive() and round_num < max_rounds:
        round_num += 1
        log.append(f"**— Round {round_num} —**")

        p_speed = player.agi_stat + random.randint(0, config.AGI_JITTER)
        e_speed = enemy.agi_stat  + random.randint(0, config.AGI_JITTER)
        first   = player if p_speed >= e_speed else enemy
        second  = enemy  if first is player    else player

        # Choose skill for this round
        use_skill = skill_queue[round_num % len(skill_queue)] if skill_queue else None

        # Turn 1
        if first is player:
            r1 = _attack(player, enemy, use_skill)
        else:
            r1 = _attack(enemy, player)
        log.append(r1["log"])

        if not second.alive():
            break

        # Turn 2
        if second is player:
            r2 = _attack(player, enemy, use_skill)
        else:
            r2 = _attack(enemy, player)
        log.append(r2["log"])

        # Status ticks
        for c in (player, enemy):
            if c.alive():
                log.extend(c.tick_effects())

        # MP regen
        if player.alive():
            # Passive mp regen bonus
            mp_bonus = sum(
                passive_skills()[sid].get("mp_regen_bonus", 0)
                for sid in player.skills if sid in passive_skills()
            )
            player.mp = min(
                player.max_mp,
                player.mp + config.MP_REGEN_PER_TURN + mp_bonus
            )

        log.append(
            f"  📊  {player.name}: **{max(0,player.hp)}** HP  |  "
            f"{enemy_e} {enemy.name}: **{max(0,enemy.hp)}** HP"
        )
        log.append("")

    # Result
    if player.alive() and not enemy.alive():
        winner = "player"
        log.append(f"{'═'*34}")
        log.append(f"🏆  **{player.name}** defeated **{enemy.name}**!")
    elif enemy.alive() and not player.alive():
        winner = "enemy"
        log.append(f"{'═'*34}")
        log.append(f"💀  **{player.name}** was defeated by **{enemy.name}**...")
    else:
        winner = "draw"
        log.append(f"{'═'*34}")
        log.append("⚖️  Draw — both combatants exhausted!")

    return {
        "winner":              winner,
        "rounds":              round_num,
        "log":                 log,
        "player_hp_remaining": max(0, player.hp),
        "enemy_hp_remaining":  max(0, enemy.hp),
        "player_mp_remaining": player.mp,
    }
