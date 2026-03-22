# ⚔️ Unlike Ani — Discord RPG Bot
### MVP Testing Phase · Emoji Edition · No Images Required

A fully working turn-based RPG Discord bot. Create a character, fight monsters, level up, raid bosses, and hunt bounties — all inside Discord using emoji-rich embeds.

---

## 🚀 Quick Start (5 Steps)

### Step 1 — Create Your Discord Bot
1. Go to **https://discord.com/developers/applications**
2. Click **New Application** → name it `Unlike Ani`
3. Go to **Bot** tab → click **Add Bot**
4. Under **Privileged Gateway Intents** enable:
   - ✅ Server Members Intent
   - ✅ Message Content Intent
5. Click **Reset Token** → copy it (you only see it once)

### Step 2 — Invite Bot to Your Server
1. Still in Developer Portal → **OAuth2** → **URL Generator**
2. Check **Scopes:** `bot`
3. Check **Permissions:** Send Messages, Embed Links, Read Message History
4. Copy the URL → open in browser → select your server → Authorise

### Step 3 — Set Up Token
1. Find `.env.example` in this folder
2. Make a copy → rename it `.env`
3. Open `.env` and replace `your_bot_token_here` with your actual token:
```
DISCORD_TOKEN=MTIzNDU2Nzg5ABCDEFabcdef...
```

### Step 4 — Install & Run Locally
```bash
# Open terminal/command prompt in the unlike_ani folder
pip install -r requirements.txt
python main.py

# You should see:
# ✓ Database ready
# ✓ commands.profile
# ✓ commands.explore
# ...
# ⚔️  Unlike Ani — ONLINE
```

### Step 5 — Test It
Go to your Discord server and type:
```
!start
```
You'll get a welcome message and your character is created. Then try `!fight` to battle your first monster.

---

## 🌐 Deploy to Railway (Free Hosting)

1. Create a free account at **https://railway.app**
2. Push your code to GitHub first:
```bash
git init
git add .
git commit -m "Unlike Ani v2 — MVP"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/unlike-ani.git
git push -u origin main
```
3. In Railway → **New Project** → **Deploy from GitHub repo**
4. Select your repo
5. Click **Variables** → **Add Variable**:
   - Key: `DISCORD_TOKEN`
   - Value: your token
6. Railway auto-deploys. Bot stays online 24/7. ✅

---

## 📋 All Commands

### 🧙 Getting Started
| Command | Description |
|---------|-------------|
| `!start` | Create your character |
| `!profile` | View your profile card |
| `!stats` | Detailed stat breakdown |
| `!status` | Current HP, MP and combat state |
| `!allocate str 2` | Spend stat points |
| `!leaderboard` | Top 10 players |

### ⚔️ Combat & Zones
| Command | Description |
|---------|-------------|
| `!fight` | Battle a random monster (30s cooldown) |
| `!boss` | Challenge the zone boss |
| `!advance` | Move to the next zone |
| `!zoneinfo [n]` | View zone details |

### ✨ Skills
| Command | Description |
|---------|-------------|
| `!skills` | Your current skill loadout |
| `!skillshop` | Browse purchasable skills |
| `!buyskill <n>` | Purchase a skill |
| `!equip <skill> <1-3>` | Equip to a slot |
| `!unequip <1-3>` | Clear a slot |

### 🏪 Economy
| Command | Description |
|---------|-------------|
| `!shop` | Item shop |
| `!buy <item_id>` | Purchase item |
| `!sell <item_id>` | Sell item (40% value) |
| `!inventory` | View your items |
| `!use <item_id>` | Use a consumable |
| `!inn` | Full HP+MP restore for gold |

### 💀 Recovery
| Command | Description |
|---------|-------------|
| `!rest` | Free 20% regen / free revive after 10 min |
| `!revive` | Instant revive (costs gold) |

### 🛡️ Raids
| Command | Description |
|---------|-------------|
| `!bosslist` | View raid bosses |
| `!raidlist` | View open raids |
| `!startraid <boss> [tier]` | Create a raid |
| `!joinraid <id>` | Join a raid |
| `!launchraid <id>` | Start the fight (leader only) |

Tiers: `skirmish` · `strike` · `siege` · `cataclysm`

### 🎯 Bounties & PvP
| Command | Description |
|---------|-------------|
| `!bounties` | Bounty board |
| `!postbounty @user` | Post a bounty |
| `!claimbounty <id>` | Claim bounty reward |
| `!pvpon` / `!pvpoff` | Toggle PvP |

### 🔧 Admin Only
| Command | Description |
|---------|-------------|
| `!givegold @user <n>` | Give gold |
| `!givexp @user <n>` | Give XP |
| `!setlevel @user <n>` | Set level |
| `!giveskill @user <id>` | Give a skill |
| `!resetboss <zone>` | Reset boss timer |
| `!resetplayer @user` | Wipe a character |
| `!botinfo` | Server stats |

---

## 🗂️ File Structure

```
unlike_ani/
├── main.py                    ← Run this to start the bot
├── requirements.txt           ← pip install -r requirements.txt
├── Procfile                   ← Railway/Render deployment
├── runtime.txt                ← Python version
├── .env.example               ← Copy → rename .env → add token
├── .gitignore                 ← Keeps secrets off GitHub
│
├── core/
│   ├── bot.py                 ← Bot class, cog loader, error handler
│   ├── database.py            ← All SQLite operations (aiosqlite)
│   └── config.py              ← Game constants, formulas, emoji maps
│
├── modules/                   ← Pure game logic (no Discord code here)
│   ├── combat.py              ← Full turn-based combat engine
│   ├── progression.py         ← XP, leveling, stat allocation
│   ├── economy.py             ← Shop, gold, consumables
│   └── bounty.py              ← Bounty validation rules
│
├── commands/                  ← Discord command cogs
│   ├── profile.py             ← !start, !profile, !allocate
│   ├── explore.py             ← !fight, !boss, !advance, !zoneinfo
│   ├── skills.py              ← !skills, !equip, !skillshop, !buyskill
│   ├── economy.py             ← !shop, !buy, !sell, !inventory, !inn
│   ├── recovery.py            ← !rest, !revive, !status
│   ├── raids.py               ← !startraid, !joinraid, !launchraid
│   ├── bounty.py              ← !postbounty, !claimbounty, !bounties
│   └── admin.py               ← Admin commands + !help
│
├── utils/
│   ├── embed_helpers.py       ← All Discord embed builders (emoji-first)
│   ├── randomizer.py          ← RNG, drop tables, encounters
│   └── validators.py          ← Input validation helpers
│
└── assets/
    ├── zones/                 ← zone_1.json through zone_6.json
    ├── skills/                ← active_skills.json, passive_skills.json
    └── items/                 ← weapons.json, armor.json, consumables.json
```

---

## 🎮 Zones Overview

| Zone | Name | Level | Boss |
|------|------|-------|------|
| 🌲 1 | Forest Glade | 1–10 | 🌳 Elder Treant |
| 🕳️ 2 | Shadow Caverns | 11–25 | 👻 Hollow Wraith |
| 🔥 3 | Ashfield Wastes | 26–40 | 🔥 Cinderlord Mael |
| 💧 4 | The Sunken Vaults | 41–55 | ⚙️ The Architect |
| ⚡ 5 | Storm Peak | 56–70 | ⚡ Stormcaller Rhen |
| 🐉 6 | Dragon's Keep | 71–85 | 🐉 Kaelthas the Undying |

---

## 📊 Stat System

| Stat | Short | Effect |
|------|-------|--------|
| ⚔️ Strength | STR | Physical damage: (STR × 1.5) + weapon |
| 🛡️ Endurance | END | Damage reduction: END/(END+50) |
| 💨 Agility | AGI | Turn order + evasion (max 30%) |
| ❤️ Health | HP | Max HP = 50 + (HP × 10) |
| 🍀 Luck | LCK | Crit chance + item drops |
| 🔮 Intelligence | INT | Magic damage + MP pool |
| 🌿 Vitality | VIT | HP regen rate + status resist |

---

## 💡 MVP Notes

This is the emoji-first MVP build — **no images required** to run.

Everything uses Discord emojis instead of image files:
- `🐺` Forest Wolf instead of wolf portrait
- `🔥` for fire skills and zones
- `💥` for critical hits
- `📦` for item drops

When you're ready to add images, update the URL slots in `core/config.py`. The bot handles missing URLs gracefully — it just shows the emoji version.

---

## 🐛 Common Issues

**Bot is online but not responding**
→ Developer Portal → Bot → enable **Message Content Intent**

**`ModuleNotFoundError`**
→ Run `pip install -r requirements.txt` again

**`DISCORD_TOKEN not found`**
→ Make sure your file is named `.env` (not `.env.example`) and has the real token

**Commands work but database errors appear**
→ Delete `unlike_ani.db` and restart — it rebuilds automatically

---

*Unlike Ani · MVP Testing Phase · Built with discord.py + aiosqlite*
