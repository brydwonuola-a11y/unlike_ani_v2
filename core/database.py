import aiosqlite
import time
import json


class Database:
    def __init__(self, path: str):
        self.path = path
        self._db: aiosqlite.Connection = None

    async def init(self):
        self._db = await aiosqlite.connect(self.path)
        self._db.row_factory = aiosqlite.Row
        await self._db.execute("PRAGMA journal_mode=WAL")
        await self._db.execute("PRAGMA foreign_keys=ON")
        await self._create_tables()
        await self._db.commit()

    async def _create_tables(self):
        await self._db.executescript("""
            CREATE TABLE IF NOT EXISTS players (
                user_id      TEXT PRIMARY KEY,
                username     TEXT NOT NULL,
                level        INTEGER DEFAULT 1,
                xp           INTEGER DEFAULT 0,
                gold         INTEGER DEFAULT 150,
                str_stat     INTEGER DEFAULT 5,
                end_stat     INTEGER DEFAULT 5,
                agi_stat     INTEGER DEFAULT 5,
                hp_stat      INTEGER DEFAULT 5,
                luck_stat    INTEGER DEFAULT 5,
                int_stat     INTEGER DEFAULT 5,
                vit_stat     INTEGER DEFAULT 5,
                stat_points  INTEGER DEFAULT 0,
                current_hp   INTEGER DEFAULT 100,
                current_mp   INTEGER DEFAULT 25,
                zone         INTEGER DEFAULT 1,
                is_downed    INTEGER DEFAULT 0,
                death_time   REAL    DEFAULT 0,
                pvp_enabled  INTEGER DEFAULT 1,
                kills        INTEGER DEFAULT 0,
                deaths       INTEGER DEFAULT 0,
                bosses_killed INTEGER DEFAULT 0,
                created_at   REAL    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS player_skills (
                user_id   TEXT    NOT NULL,
                skill_id  TEXT    NOT NULL,
                slot      INTEGER DEFAULT 0,
                PRIMARY KEY (user_id, skill_id)
            );

            CREATE TABLE IF NOT EXISTS inventory (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     TEXT    NOT NULL,
                item_id     TEXT    NOT NULL,
                item_type   TEXT    NOT NULL,
                quantity    INTEGER DEFAULT 1,
                equipped    INTEGER DEFAULT 0,
                enhancement INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS boss_timers (
                zone_id         INTEGER PRIMARY KEY,
                last_killed     REAL    DEFAULT 0,
                respawn_seconds INTEGER DEFAULT 3600
            );

            CREATE TABLE IF NOT EXISTS bounties (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                poster_id  TEXT    NOT NULL,
                target_id  TEXT    NOT NULL,
                reward     INTEGER NOT NULL,
                deposit    INTEGER NOT NULL,
                posted_at  REAL    NOT NULL,
                expires_at REAL    NOT NULL,
                claimed_by TEXT    DEFAULT NULL,
                status     TEXT    DEFAULT 'active'
            );

            CREATE TABLE IF NOT EXISTS raids (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                boss_id      TEXT    NOT NULL,
                leader_id    TEXT    NOT NULL,
                status       TEXT    DEFAULT 'open',
                started_at   REAL    DEFAULT 0,
                participants TEXT    DEFAULT '[]',
                boss_hp      INTEGER NOT NULL,
                boss_max_hp  INTEGER NOT NULL,
                tier         TEXT    DEFAULT 'skirmish'
            );

            CREATE TABLE IF NOT EXISTS raid_damage (
                raid_id      INTEGER NOT NULL,
                user_id      TEXT    NOT NULL,
                damage_dealt INTEGER DEFAULT 0,
                PRIMARY KEY (raid_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS achievements (
                user_id        TEXT NOT NULL,
                achievement_id TEXT NOT NULL,
                unlocked_at    REAL NOT NULL,
                PRIMARY KEY (user_id, achievement_id)
            );

            CREATE TABLE IF NOT EXISTS cooldowns (
                user_id   TEXT NOT NULL,
                command   TEXT NOT NULL,
                last_used REAL NOT NULL,
                PRIMARY KEY (user_id, command)
            );
        """)

    # ── PLAYER ────────────────────────────────────────────────

    async def create_player(self, user_id: str, username: str) -> bool:
        from core.config import max_hp, max_mp
        try:
            hp = max_hp(5)
            mp = max_mp(5)
            await self._db.execute("""
                INSERT INTO players
                (user_id, username, current_hp, current_mp, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, username, hp, mp, time.time()))
            await self._db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False

    async def get_player(self, user_id: str) -> dict | None:
        async with self._db.execute(
            "SELECT * FROM players WHERE user_id = ?", (user_id,)
        ) as c:
            row = await c.fetchone()
            return dict(row) if row else None

    async def update_player(self, user_id: str, **kwargs):
        if not kwargs:
            return
        sets = ", ".join(f"{k} = ?" for k in kwargs)
        vals = list(kwargs.values()) + [user_id]
        await self._db.execute(
            f"UPDATE players SET {sets} WHERE user_id = ?", vals
        )
        await self._db.commit()

    async def add_gold(self, user_id: str, amount: int):
        await self._db.execute(
            "UPDATE players SET gold = MAX(0, gold + ?) WHERE user_id = ?",
            (amount, user_id)
        )
        await self._db.commit()

    async def add_xp(self, user_id: str, amount: int) -> dict:
        from core.config import xp_for_level, STAT_POINTS_PER_LVL
        p = await self.get_player(user_id)
        if not p:
            return {"leveled_up": False, "new_level": 1, "old_level": 1}

        new_xp = p["xp"] + amount
        old_level = p["level"]
        new_level = old_level
        xp_needed = xp_for_level(new_level + 1)

        while new_xp >= xp_needed:
            new_xp -= xp_needed
            new_level += 1
            xp_needed = xp_for_level(new_level + 1)

        sp_gained = (new_level - old_level) * STAT_POINTS_PER_LVL

        await self._db.execute("""
            UPDATE players
            SET xp = ?, level = ?, stat_points = stat_points + ?
            WHERE user_id = ?
        """, (new_xp, new_level, sp_gained, user_id))
        await self._db.commit()

        return {
            "leveled_up": new_level > old_level,
            "old_level":  old_level,
            "new_level":  new_level,
            "sp_gained":  sp_gained,
        }

    async def get_leaderboard(self, limit: int = 10) -> list:
        async with self._db.execute("""
            SELECT username, level, xp, gold, kills, bosses_killed
            FROM players ORDER BY level DESC, xp DESC LIMIT ?
        """, (limit,)) as c:
            return [dict(r) for r in await c.fetchall()]

    # ── SKILLS ────────────────────────────────────────────────

    async def get_player_skills(self, user_id: str) -> list:
        async with self._db.execute(
            "SELECT * FROM player_skills WHERE user_id = ?", (user_id,)
        ) as c:
            return [dict(r) for r in await c.fetchall()]

    async def get_equipped_skills(self, user_id: str) -> list:
        async with self._db.execute(
            "SELECT * FROM player_skills WHERE user_id = ? AND slot > 0 ORDER BY slot",
            (user_id,)
        ) as c:
            return [dict(r) for r in await c.fetchall()]

    async def add_skill(self, user_id: str, skill_id: str) -> bool:
        try:
            await self._db.execute(
                "INSERT INTO player_skills (user_id, skill_id) VALUES (?, ?)",
                (user_id, skill_id)
            )
            await self._db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False

    async def equip_skill(self, user_id: str, skill_id: str, slot: int) -> bool:
        async with self._db.execute(
            "SELECT * FROM player_skills WHERE user_id = ? AND skill_id = ?",
            (user_id, skill_id)
        ) as c:
            if not await c.fetchone():
                return False
        await self._db.execute(
            "UPDATE player_skills SET slot = 0 WHERE user_id = ? AND slot = ?",
            (user_id, slot)
        )
        await self._db.execute(
            "UPDATE player_skills SET slot = ? WHERE user_id = ? AND skill_id = ?",
            (slot, user_id, skill_id)
        )
        await self._db.commit()
        return True

    async def unequip_slot(self, user_id: str, slot: int):
        await self._db.execute(
            "UPDATE player_skills SET slot = 0 WHERE user_id = ? AND slot = ?",
            (user_id, slot)
        )
        await self._db.commit()

    # ── INVENTORY ─────────────────────────────────────────────

    async def add_item(self, user_id: str, item_id: str, item_type: str, qty: int = 1):
        async with self._db.execute(
            "SELECT id, quantity FROM inventory WHERE user_id=? AND item_id=? AND enhancement=0",
            (user_id, item_id)
        ) as c:
            existing = await c.fetchone()
        if existing:
            await self._db.execute(
                "UPDATE inventory SET quantity=quantity+? WHERE id=?",
                (qty, existing["id"])
            )
        else:
            await self._db.execute(
                "INSERT INTO inventory (user_id,item_id,item_type,quantity) VALUES(?,?,?,?)",
                (user_id, item_id, item_type, qty)
            )
        await self._db.commit()

    async def get_inventory(self, user_id: str) -> list:
        async with self._db.execute(
            "SELECT * FROM inventory WHERE user_id = ?", (user_id,)
        ) as c:
            return [dict(r) for r in await c.fetchall()]

    async def remove_item(self, user_id: str, item_id: str, qty: int = 1) -> bool:
        async with self._db.execute(
            "SELECT id, quantity FROM inventory WHERE user_id=? AND item_id=?",
            (user_id, item_id)
        ) as c:
            item = await c.fetchone()
        if not item or item["quantity"] < qty:
            return False
        if item["quantity"] == qty:
            await self._db.execute("DELETE FROM inventory WHERE id=?", (item["id"],))
        else:
            await self._db.execute(
                "UPDATE inventory SET quantity=quantity-? WHERE id=?",
                (qty, item["id"])
            )
        await self._db.commit()
        return True

    async def has_item(self, user_id: str, item_id: str) -> bool:
        async with self._db.execute(
            "SELECT id FROM inventory WHERE user_id=? AND item_id=? AND quantity>0",
            (user_id, item_id)
        ) as c:
            return await c.fetchone() is not None

    # ── BOSS TIMERS ───────────────────────────────────────────

    async def is_boss_available(self, zone_id: int) -> tuple[bool, float]:
        async with self._db.execute(
            "SELECT last_killed, respawn_seconds FROM boss_timers WHERE zone_id=?",
            (zone_id,)
        ) as c:
            row = await c.fetchone()
        if not row:
            return True, 0.0
        elapsed = time.time() - row["last_killed"]
        if elapsed >= row["respawn_seconds"]:
            return True, 0.0
        return False, row["respawn_seconds"] - elapsed

    async def set_boss_killed(self, zone_id: int, respawn: int = 3600):
        await self._db.execute("""
            INSERT INTO boss_timers (zone_id, last_killed, respawn_seconds)
            VALUES (?,?,?)
            ON CONFLICT(zone_id) DO UPDATE SET last_killed=?, respawn_seconds=?
        """, (zone_id, time.time(), respawn, time.time(), respawn))
        await self._db.commit()

    # ── BOUNTIES ──────────────────────────────────────────────

    async def create_bounty(self, poster_id: str, target_id: str,
                             reward: int, deposit: int) -> int:
        c = await self._db.execute("""
            INSERT INTO bounties
            (poster_id, target_id, reward, deposit, posted_at, expires_at)
            VALUES (?,?,?,?,?,?)
        """, (poster_id, target_id, reward, deposit,
              time.time(), time.time() + 172800))
        await self._db.commit()
        return c.lastrowid

    async def get_active_bounties(self, target_id: str = None) -> list:
        if target_id:
            async with self._db.execute(
                "SELECT * FROM bounties WHERE status='active' AND target_id=?",
                (target_id,)
            ) as c:
                return [dict(r) for r in await c.fetchall()]
        async with self._db.execute(
            "SELECT * FROM bounties WHERE status='active' ORDER BY reward DESC LIMIT 10"
        ) as c:
            return [dict(r) for r in await c.fetchall()]

    async def claim_bounty(self, bounty_id: int, claimer_id: str) -> dict | None:
        async with self._db.execute(
            "SELECT * FROM bounties WHERE id=? AND status='active'", (bounty_id,)
        ) as c:
            b = await c.fetchone()
        if not b:
            return None
        await self._db.execute(
            "UPDATE bounties SET status='claimed', claimed_by=? WHERE id=?",
            (claimer_id, bounty_id)
        )
        await self._db.commit()
        return dict(b)

    # ── RAIDS ─────────────────────────────────────────────────

    async def create_raid(self, boss_id: str, leader_id: str,
                           boss_hp: int, tier: str = "skirmish") -> int:
        c = await self._db.execute("""
            INSERT INTO raids
            (boss_id, leader_id, boss_hp, boss_max_hp, tier, participants)
            VALUES (?,?,?,?,?,?)
        """, (boss_id, leader_id, boss_hp, boss_hp, tier, json.dumps([leader_id])))
        await self._db.commit()
        return c.lastrowid

    async def get_raid(self, raid_id: int) -> dict | None:
        async with self._db.execute(
            "SELECT * FROM raids WHERE id=?", (raid_id,)
        ) as c:
            row = await c.fetchone()
        if not row:
            return None
        d = dict(row)
        d["participants"] = json.loads(d["participants"])
        return d

    async def get_open_raids(self) -> list:
        async with self._db.execute(
            "SELECT * FROM raids WHERE status='open' ORDER BY started_at DESC"
        ) as c:
            rows = [dict(r) for r in await c.fetchall()]
        for r in rows:
            r["participants"] = json.loads(r["participants"])
        return rows

    async def join_raid(self, raid_id: int, user_id: str) -> bool:
        raid = await self.get_raid(raid_id)
        if not raid or user_id in raid["participants"]:
            return False
        raid["participants"].append(user_id)
        await self._db.execute(
            "UPDATE raids SET participants=? WHERE id=?",
            (json.dumps(raid["participants"]), raid_id)
        )
        await self._db.commit()
        return True

    async def update_raid(self, raid_id: int, **kwargs):
        if not kwargs:
            return
        sets = ", ".join(f"{k}=?" for k in kwargs)
        vals = list(kwargs.values()) + [raid_id]
        await self._db.execute(f"UPDATE raids SET {sets} WHERE id=?", vals)
        await self._db.commit()

    async def add_raid_damage(self, raid_id: int, user_id: str, damage: int):
        await self._db.execute("""
            INSERT INTO raid_damage (raid_id, user_id, damage_dealt) VALUES (?,?,?)
            ON CONFLICT(raid_id, user_id)
            DO UPDATE SET damage_dealt = damage_dealt + ?
        """, (raid_id, user_id, damage, damage))
        await self._db.commit()

    async def get_raid_damage(self, raid_id: int) -> list:
        async with self._db.execute(
            "SELECT * FROM raid_damage WHERE raid_id=? ORDER BY damage_dealt DESC",
            (raid_id,)
        ) as c:
            return [dict(r) for r in await c.fetchall()]

    # ── ACHIEVEMENTS ──────────────────────────────────────────

    async def unlock_achievement(self, user_id: str, ach_id: str) -> bool:
        try:
            await self._db.execute(
                "INSERT INTO achievements (user_id, achievement_id, unlocked_at) VALUES(?,?,?)",
                (user_id, ach_id, time.time())
            )
            await self._db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False

    async def get_achievements(self, user_id: str) -> list:
        async with self._db.execute(
            "SELECT * FROM achievements WHERE user_id=?", (user_id,)
        ) as c:
            return [dict(r) for r in await c.fetchall()]

    # ── COOLDOWNS ─────────────────────────────────────────────

    async def check_cooldown(self, user_id: str, command: str, seconds: int) -> float:
        async with self._db.execute(
            "SELECT last_used FROM cooldowns WHERE user_id=? AND command=?",
            (user_id, command)
        ) as c:
            row = await c.fetchone()
        if not row:
            return 0.0
        elapsed = time.time() - row["last_used"]
        return max(0.0, seconds - elapsed)

    async def set_cooldown(self, user_id: str, command: str):
        await self._db.execute("""
            INSERT INTO cooldowns (user_id, command, last_used) VALUES (?,?,?)
            ON CONFLICT(user_id, command) DO UPDATE SET last_used=?
        """, (user_id, command, time.time(), time.time()))
        await self._db.commit()

    async def close(self):
        if self._db:
            await self._db.close()
