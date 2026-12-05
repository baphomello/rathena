# Zero lab

A local, offline rAthena instance used to develop and watch
[Smarter Safety Wall](https://github.com/baphomello/openkore_smarterSafetyWall)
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
| `client_dir` | Optional isolated client copy on the same drive as `client_source`; defaults to `<runtime_dir>/client` |
| `zero_global_grf` | Zero Global `data.grf`, used for map data, skill layouts and item assets |
| `forwarder_dll` | Stalkore Forwarder built with the embedded SDK and the sdkNative adapter |
| `autologin_dll`, `autologin_example` | stalkoreAutoLogin plugin and its example `.ini` |
| `openkore_tree` | OpenKore checkout the bots run from |
| `perl_root` | Perl 5.12 x86 folder with `perl/bin` and `c/bin` |
| `plugin_repo` | Smarter Safety Wall checkout with `smarterSafetyWall.pl` and its sample settings |
| `openkore_control_template` | OpenKore `config.txt` used for new control folders |

| Command | Effect |
|---|---|
| `python tools/zero-lab/lab/chars.py` | Creates ZeroGM and ZeroWizard, the OpenKore tables and the control folders |
| `python tools/zero-lab/lab/chars.py --fresh-wizard 70 70` | Offline ZeroWizard at base/job 70/70 with every stat at 1, the status and skill points of those levels, and only Basic Skill 9 and Energy Coat |
| `python tools/zero-lab/lab/zero_maps.py` | Builds the Zero memorial maps rAthena and the kRO client lack (`1@sewb2`, `1@ant01`) from the Zero client: server map cache and index, OpenKore fields in `<runtime_dir>/openkore/fields`. Run it before `client.py`, the bots and `zerolab.py up` |
| `python tools/zero-lab/lab/client.py` | Builds or refreshes the isolated client copy |
| `python tools/zero-lab/lab/gear.py` | Gives an offline ZeroWizard a moderate Zero equipment set, equipped, with a few affixes and a Vitata Card |
| `python tools/zero-lab/lab/session.py` | Starts the bot and the visible client, and leaves both running |
| `python tools/zero-lab/lab/session.py --cistern` | Starts the visible Wizard with the Cisterna combat profile |
| `python tools/zero-lab/lab/maya_session.py` | Opens the client and a small, colored OpenKore console side by side; leaves combat and movement paused |
| `python tools/zero-lab/lab/maya_route.py` | Starts combat and walks a prepared Maya session from Prontera to the boss |
| `python tools/zero-lab/lab/maya_finish.py` | While the fight is ongoing, waits for victory, claims the chest, and returns to the field |
| `python tools/zero-lab/lab/test_maya_memorial.py` | Runs the Maya integration checks with the GM character; includes a full walking test |
| `python tools/zero-lab/lab/test_maya_isolation.py` | Checks party isolation and reconnect using ZeroGM and an offline ZeroWizard |
| `python tools/zero-lab/lab/test_maya_portals.py` | Checks the Maya-only OpenKore portal table overlay |
| `python tools/zero-lab/lab/probe_safety_wall_step.py` | Checks an interrupted wall step, protected arrival, and automatic attack in a hidden local arena |
| `python tools/zero-lab/lab/reconnect.py` | Kicks ZeroWizard with the GM bot and waits for AutoLogin to return |
| `python tools/zero-lab/lab/arenas.py` | Level cap, skills, items and `@zarena` checks with both characters |
| `python tools/zero-lab/lab/arena_check.py gtb [--practice] [--hit 20] [--watch 30]` | The GM bot, ignored by monsters, enters one arena without touching ZeroWizard; `--hit` prints its damage on the boss, `--watch` samples monsters and `@zarenainfo` |
| `python tools/zero-lab/lab/sql.py "<statement>"` | Runs one SQL statement |

### Ant Hell Memorial: Maya Hard

The leader of a party, including a party of one, reserves the memorial with
the association member at `prt_fild06 (37,197)`. Characters level 70 or
higher enter through the portal near `(42,197)` and arrive at `1@ant01
(35,263)`. Choose Hard inside. Five separate geyser events are triggered by
approaching their centers; each counts once. Ten seconds after the fifth,
one Maya appears near `(254,31)`. The boss drops a chest and a return guide.
Each character can claim the lab chest once. Instances last one hour and time
out after ten empty minutes; GM command `@mayareset` resets the caller's party.
Base and job experience are disabled in this lab map to preserve test builds.

This is a reconstruction, not an authoritative copy of Global. The trigger
radius (12 cells), spawn point, boss HP (2,200,000), HIT (246), silence level
and 20-second interval, Grand Cross of Darkness at level 5 every 30 seconds,
and weakening every 45 seconds for 10 seconds with
20% less physical attack are provisional. The lab initially places six each
of Deniro, Vitata, Andre and Piere in six areas, without respawns. Aura
selection, their stats, the chest contents (one Rough Oridecon, Crystal Blue
and Elunium), and all reward probabilities are also lab choices. Normal is
not implemented. Classic visual IDs are sent to the lab client while the
server retains the Memorial monster IDs. The server assigns and sends green
and blue aura effects, but their appearance on monsters in the lab client has
not yet been confirmed against the videos. The [Maya Hard analysis and route
map](docs/maya-hard-plan.md) record the video references and open questions.

Grand Cross of Darkness uses a provisional 90% reduction against players on
this instance's lab-only restricted zone. The unadjusted Renewal server dealt
roughly 7,500 damage per hit to the test character; a reference video shows a
level 70 Wizard taking hits around 648. Different gear and server mechanics
make this an approximation, not a confirmed Global damage formula.

The Maya profile keeps Magic Power and Energy Coat active, uses Heal from a
Vitata Card below 95% HP, Quagmire 5 on Maya, Napalm Vulcan 5 on the smaller
monsters, and Meteor Storm 10 on Maya, with Napalm Vulcan 5 during its cooldown.
Green Potions remove Silence or Blind when either is active.
The Maya launcher builds a per-run portal table from OpenKore's table, with
the lab's field arrival cells and memorial entrance. It does not edit the
OpenKore checkout or change the tables used by other lab bots.
The Safety Wall profile uses `around`, guards Meteor Storm, and budgets 20
observed attacks for this lab's 380 Flee build. This provisional estimate was
chosen to make wall transitions easier to record and can be adjusted per boss.
The map has no water cells. The console launcher
installs the pinned `Win32::Console` module into `<runtime_dir>/dependencies`
on its first use; its x86 Perl toolchain and internet access are needed then.
The launcher checks that no other Ragnarok or XKore 1 session is running. The
route is a separate command so recording can start before the run.

The Safety Wall step probe requires both lab characters to be offline and the
Wizard to have Heal and Blue Gemstones. It uses a private practice arena,
starts an engagement, injects attack observations to age a wall, and sends
Heal immediately after the server acknowledges the next step. The movement
interruption, recovery, and subsequent automatic attack use the live server;
arrival is determined from OpenKore's movement state. Character position,
HP, SP, and gemstone quantities are restored afterwards. Pass
`--compare REV` to compare the current checkout with an earlier plugin commit.

### Cisterna das Comportas

This original lab instance uses party registration, eggs that summon the
boss, and a bonus chest for clearing the arena eggs before the boss dies.
Normal and Hard use the same route. Egg HP, placement, spawn intervals, and
rewards are lab settings. [Official Zero reference](https://roz.gnjoy.com/news/update/View.asp?curpage=1&seq=3).

1. Form a party of one or more characters at Base Level 60 or above. The leader
   leaves Prontera through the west gate and speaks to **Mira da Cisterna**
   at `prt_fild05 (351, 205)`. The leader picks **Normal** or **Difícil**.
   Other members can enter through Mira. Everyone arrives at `(20, 19)`.
   The guard at `(21, 19)` reports progress and offers a return to Mira.
2. Walk north through the west gallery and take the portal at `(19, 175)`.
   In the central gallery, follow the east branch south to the egg at
   `(100, 27)`, then backtrack north to the portal at `(100, 176)`.
   Both internal portals work in both directions. There are seven fixed
   eggs in the west, seven in the center, and eight in the east. Three
   Tunnel Thief Bugs and two Thief Bug Sentries patrol the galleries.
   Leave **Ovo da Camara** at `(151, 69)` alive, clear the rest of the
   eastern gallery, then return to break it as egg 22. The aggressive
   Sluice Golden Thief Bug spawns at `(153, 67)` as soon as the last egg dies.
3. The fight starts with four arena eggs. The boss lays up to three more
   every 20 seconds on free cells near its current position and places
   telegraphed poison clouds. The arena must be clear of eggs when the boss
   dies to unlock the bonus chest. Hard doubles boss HP from 160,000 to
   320,000 and casts poison more frequently.
4. Claim the supply chest once per character (20 Blue Gemstones in Normal,
   30 in Hard). The bonus chest gives 4 or 8 Seeds, respectively. Exit through
   the supply chest or the guard at the entrance. The leader can close a run
   by speaking to Mira. Runs last up to 30 minutes with a 10-minute idle limit
   and can be restarted for repeated lab trials.

The `--cistern` preset leaves the named chamber egg for the player to break
manually. It prepares Mystical Amplification 10 in Prontera. The
server applies it for 300 seconds, and the OpenKore slot uses the same
interval. OpenKore renews Energy Coat when it is inactive and uses Heal 1
from the Vitata Card below 85% HP when SP is above 35%. Yggdrasil Seeds remain
available below 55% HP or 28% SP.
The preset uses Napalm Vulcan 5 on eggs and gallery monsters. Its
`mon_control.txt` lets OpenKore switch to the higher-priority eggs as
soon as they appear, including while the boss is attacking. Target
selection is limited to nine cells to match the cast range used by this
profile. An egg farther away can be picked up after the next wall move.
It casts Quagmire 5 when the boss is outside one. While the boss is in
Quagmire, it opens with Storm Gust 10 and uses Water Ball 5 while Storm
Gust is on cooldown. Water Ball uses the server's timing and can start
while the Storm Gust field still deals damage. Both spells require enough
Safety Wall coverage. The boss profile budgets 100 attack attempts per
Safety Wall for the 330 Flee lab build.
Running `zero_maps.py` prepares the fields for `prt_fild05` and `prt_sewb2`
from the server's map cache for OpenKore routing and water-cell checks.

- Run them with plain `python`, not `python -I`: they import their sibling modules.
- The client copy is muted only when the source client is.
- With the isolated client closed, run `python tools/zero-lab/lab/client_text.py <client-copy>`
  for larger small text. The installer uses the lab's x86 compiler, verifies
  the client build, and adds two pixels to font requests between 10 and 16
  pixels. Remove `Plugins/labText.dll` from `plugins.json` to restore the
  default size on the next launch.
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
- The standard session uses OpenKore's combat profile in `FIGHT` and installs
  the wall profile in `control/smarterSafetyWall.txt`. Napalm Vulcan 5 targets
  eggs and hatchlings first. Quagmire 5, Storm Gust 10, and Water Ball 5 handle
  the boss. Mystical Amplification 10 is refreshed when its status expires,
  including inside the arena. The water preference belongs to the boss's
  placement profile.
- `@zarena gtb` opens a fresh, full-health arena for the Ancient Golden Thief
  Bug. From the south entrance at (139, 93), `move 147 73` approaches it through
  the water room. `@zarenainfo` reports the spawned monster's ID, HP, and
  element. Expect ID 3975, 1,200,000 HP, and Fire 2. The lab's physical attack
  range with base attack is 771–1,091. Its Renewal magic formula gives 577–967.
  The [Divine Pride reference](https://www.divine-pride.net/database/monster/3975)
  lists 576–967 MATK. Add `practice` to start with 10% of the boss's HP.
  Use `@zarena leave` to end the arena and return to the save point. Arenas
  give no EXP.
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
  so Napalm Vulcan can break them. Players can read their own live arena with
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
