"""Machine paths for the lab scripts, read from the "lab" object in local.json."""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import zerolab

MARIADB_BIN, RUNTIME = zerolab.load_local_config()
_LAB = json.loads(zerolab.LOCAL_CONFIG.read_text(encoding="utf-8")).get("lab", {})

CLIENT = pathlib.Path(_LAB.get("client_dir", RUNTIME / "client"))
RUNS = RUNTIME / "runs"
OPENKORE = RUNTIME / "openkore"
AUTOLOGIN_LOG = CLIENT / "Plugins" / "autoLogin.log"
ITEM_NAMES = OPENKORE / "zero_item_names.txt"


def path(key):
    if key not in _LAB:
        sys.exit(f'Missing "lab.{key}" in {zerolab.LOCAL_CONFIG}; see tools/zero-lab/README.md.')
    return pathlib.Path(_LAB[key])


def credentials():
    return json.loads((RUNTIME / "credentials.json").read_text(encoding="utf-8"))


def database():
    return zerolab.Database(MARIADB_BIN, RUNTIME, credentials()["root_password"])
