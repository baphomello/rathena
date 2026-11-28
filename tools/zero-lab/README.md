# Zero lab

A local, offline rAthena instance used to develop and watch
[openkore-safetyWall](https://github.com/baphomello/openkore-safetyWall)
against Ragnarok Zero Global content. It runs beside any other rAthena on the
machine: its own database, ports and credentials.

## Why this branch exists

rAthena has no Ragnarok Zero mechanics; `PACKETVER_ZERO` only changes the
packet layout, and this checkout supports Zero clients up to 2022-10-24. The
Zero Global client (2026) is not supported yet. So the lab runs in two steps:

1. **Now:** the Renewal build with the kRO 2021-11-03 client
   (`PACKETVER 20211103`, the default here), plus Zero Global content added as
   data: level cap 80, the memorial bosses and their arenas.
2. **Later:** a Zero client, once a supported one is chosen.

Every server-side change is a commit on the `zero-lab` branch.

## Ports

| Service | Port |
|---|---|
| MariaDB | 33358 |
| Login | 26900 |
| Char | 26121 |
| Map | 25121 |

All of them bind to `127.0.0.1`. Override any of them with a `ports` object in
`local.json`, for example `{"login": 16900, "char": 16121, "map": 15121}` so a
client whose login address is fixed at `127.0.0.1:16900` reaches this lab.

## Setup

1. Build `rAthena.sln` (Release, x64). The executables land in the repository
   root.
2. Create `tools/zero-lab/local.json` (git-ignored):

   ```json
   {
     "mariadb_bin": "C:/path/to/mariadb/bin",
     "runtime_dir": "C:/path/outside/the/repo/zero-lab"
   }
   ```

3. Run `python tools/zero-lab/zerolab.py init` once. It creates the database,
   a `gm` account (group 99) and a `wizard` account, and stores every secret in
   `<runtime_dir>/credentials.json`.

## Daily use

| Command | Effect |
|---|---|
| `python tools/zero-lab/zerolab.py up` | Writes `conf/import` from the credentials, then starts MariaDB, login, char and map hidden |
| `python tools/zero-lab/zerolab.py down` | Stops them |
| `python tools/zero-lab/zerolab.py status` | Shows which ports are listening |

Server logs go to `<runtime_dir>/logs`.

## Watching the bot (Windows)

The scripts in `lab/` run a visible client that logs itself in, with a hidden
OpenKore attached through X-Kore 1. Nothing needs administrator rights: OpenKore
injects its own `NetRedirect.dll` instead of a WinDivert redirector.

They read machine paths from a `lab` object in `local.json`:

| Key | Value |
|---|---|
| `client_source` | kRO RE Ragexe 2026-02-19 client folder, read only |
| `zero_global_grf` | Zero Global `data.grf`; only its skill tree layout is read |
| `forwarder_dll` | Stalkore Forwarder built with the embedded SDK and the sdkNative adapter |
| `autologin_dll`, `autologin_example` | stalkoreAutoLogin plugin and its example `.ini` |
| `openkore_tree` | OpenKore checkout the bots run from |
| `perl_root` | Perl 5.12 x86 folder with `perl/bin` and `c/bin` |
| `plugin_repo` | openkore-safetyWall checkout |
| `openkore_control_template` | OpenKore `config.txt` used for new control folders |

| Command | Effect |
|---|---|
| `python tools/zero-lab/lab/chars.py` | Creates ZeroGM and ZeroWizard, the OpenKore tables and the control folders |
| `python tools/zero-lab/lab/chars.py --fresh-wizard 70 70` | Offline ZeroWizard at base/job 70/70 with every stat at 1, the status and skill points of those levels, and only Basic Skill 9 and Energy Coat |
| `python tools/zero-lab/lab/zero_maps.py` | Builds the Zero memorial maps rAthena and the kRO client lack (`1@sewb2`, `1@ant01`) from the Zero client: server map cache and index, OpenKore fields in `<runtime_dir>/openkore/fields`. Run it before `client.py`, the bots and `zerolab.py up` |
| `python tools/zero-lab/lab/client.py` | Builds or refreshes `<runtime_dir>/client` |
| `python tools/zero-lab/lab/gear.py` | Gives an offline ZeroWizard a moderate Zero equipment set, equipped, with a few affixes and a Vitata Card |
| `python tools/zero-lab/lab/session.py` | Starts the bot and the visible client, and leaves both running |
| `python tools/zero-lab/lab/reconnect.py` | Kicks ZeroWizard with the GM bot and waits for AutoLogin to return |
| `python tools/zero-lab/lab/arenas.py` | Level cap, skills, items and `@zarena` checks with both characters |
| `python tools/zero-lab/lab/arena_check.py gtb [--practice] [--hit 20] [--watch 30]` | The GM bot, ignored by monsters, enters one arena without touching ZeroWizard; `--hit` prints its damage on the boss, `--watch` samples monsters and `@zarenainfo` |
| `python tools/zero-lab/lab/sql.py "<statement>"` | Runs one SQL statement |

- Run them with plain `python`, not `python -I`: they import their sibling modules.
- The client copy is muted only when the source client is.
- The copy binds Sit/Stand to Insert and lists `zero-lab.grf` first in its own
  `DATA.INI`, so the Mage and Wizard skill windows use the Zero layout.
- The lab client's ROenglishRE patch reads items from `SystemEN\itemInfo.lua`,
  not `System\iteminfo_true.lub`. The copy has its own `SystemEN` folder whose
  `itemInfo_C.lua` overrides the gear set's items with their Zero entries, and
  `zero-lab.grf` carries their missing icons. Subfolders stay junctions.
- OpenKore searches the server's table subfolders of its own `tables` first,
  so a copy in the lab tables folder is never read; `labcmd.pl` merges the gear
  set's names and slots from `<runtime_dir>/openkore/zero_item_names.txt`.
- AutoLogin gets the wizard's PIN and up to 20 attempts 10 s apart, enough for
  a lab server restart.
- The session bot fights with OpenKore's own AI (`FIGHT` in `session.py`:
  Water Ball, and Quagmire on a boss not standing in one; no sit or teleport
  on damage), the safetyWall plugin with `lab/openkore/safetyWall.txt` keeps
  the walls, and eventMacro (`lab/openkore/gtb-eventMacros.txt`) casts Lord of
  Vermilion on the Golden Thief Bug while its eggs are around.
  `lab/openkore/wizard-mon_control.txt` makes OpenKore attack the boss and
  leave the eggs to the macro. Inside the game, `@zarena gtb` opens the
  Prontera Culvert arena and `@zarena gtb practice` spawns the boss at 10% HP.
  Arenas give no EXP, so fights keep the test character's level.
- The arenas use the Zero Global memorial maps: `1@sewb2` (Prontera Culvert;
  the fight starts in its water room, where Water Ball can be cast) and
  `1@ant01` (Ant Hell). The Orc arena stays on `2@orcs`, where the classic
  Orc's Memory puts the Orc Hero, until the Zero map is confirmed.
- The lab bots read fields from `<runtime_dir>/openkore/fields`, which holds
  the OpenKore tree's fields plus the generated Zero maps. Their water cells
  follow rAthena's map cache rule, so the bot and the server agree on where
  Water Ball can be cast; OpenKore's shipped fields disagree with rAthena on
  about 15% of the water cells of some maps.
- Arena mechanics (lab values at the top of `npc/zero/arenas.txt`, since Zero
  publishes none): the GTB lays 3 Ancient Thief Bug Eggs around itself every
  20 s, and an egg alive 15 s later hatches into a Sewer Thief Bug. The Fallen
  Orc Hero has 5 Shaman's Flowers that return 5 s after being destroyed; each
  living flower gives it +10% ATK, DEF and MDEF and heals 0.5% of its HP every
  5 s. Eggs and flowers take 1 damage per hit, but eggs take full magic damage
  so Lord of Vermilion breaks them. GMs can read the live state with
  `@zarenainfo`.
- Each bot runs in `<runtime_dir>/runs/<tag>-<who>`: write commands to
  `cmd.txt` and read `lab.log`.

## Rules

- Secrets never enter git: they live in `<runtime_dir>/credentials.json` and in
  the git-ignored `conf/import` files.
- Game and inter-server passwords stay at 16 characters, because the login
  packets carry them in 24-byte NUL-terminated fields.
- The login PIN is on. Each account gets a random 4-digit PIN in
  `credentials.json`; `up` writes it to the database, so labs created before
  PINs existed get one on their next start.
- `db/zero/import/skill_tree.yml` gives Mage and Wizard the Zero Global trees:
  Earth Spike in the Mage tree and the High Wizard skills in the Wizard tree.
  The skills keep their Renewal effects.
- The Wizard reaches job level 70 with Zero's job EXP and job bonus stats
  (`db/zero/import/job_stats.yml`). Status points per level and the cost of
  each raise already match Zero up to 99.
- `player_skillup_limit` stays on: Wizard skills unlock after the 49 first
  class skill points are spent.
- `db/zero/import/skill_db.yml` gives the Mage and Wizard skills Zero's cast,
  fixed cast, after-cast delay and cooldown. `python tools/zero-lab/lab/skill_timings.py`
  regenerates it from the Zero Global client; pass other `JT_` job names to
  cover more trees.
- `db/zero/import/item_db.yml` adds Zero equipment rAthena lacks and replaces
  the kRO Renewal Witch's Broom with the Zero one, following the Zero client's
  descriptions.
