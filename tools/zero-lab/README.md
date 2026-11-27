# Zero lab

A local, offline rAthena instance used to develop and watch
[openkore-mvpTactician](https://github.com/baphomello/openkore-mvpTactician)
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
