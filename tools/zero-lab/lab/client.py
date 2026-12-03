"""Build or refresh the watchable Zero client copy in <runtime_dir>/client.

Large files are hard links and asset folders are junctions of the lab client, so
the copy costs no disk and the source is never modified. The copy gets the
Stalkore Forwarder and AutoLogin, Sit/Stand on Insert, and zero-lab.grf, which
gives the Mage and Wizard skill windows Zero Global's layout, the icons of
Zero items and the Zero memorial maps the lab client lacks. The lab client is patched by the ROenglishRE translation to read
its items from SystemEN\\itemInfo.lua, so the copy gets its own SystemEN folder
whose itemInfo_C.lua overrides the lab gear set's items with their Zero
Global entries. OpenKore gets their names and slots through the labcmd plugin.
Files that are already identical are skipped, so a running client does not
block a refresh.
"""
import filecmp, json, os, re, shutil, subprocess
import config, gear, zero_maps
from client_text import PLUGIN as LAB_TEXT_PLUGIN
from grf import Grf, build_grf
from luadump import evaluate

LINK_SUFFIXES = {".grf", ".dll", ".asi", ".m3d", ".manifest"}
COPY_NAMES = {"DATA.INI", "tipOfTheDay.txt", "GuildTip.txt", "steam_appid.txt"}
JUNCTIONS = ["data", "System", "Skin", "AI", "BGM", "NavigationData"]
ICON_FOLDERS = ("data\\texture\\유저인터페이스\\item\\", "data\\texture\\유저인터페이스\\collection\\")
# The Zero client stores these icons DES-encrypted, which grf.py does not read;
# the lab client's generic icon stands in.
ICON_FALLBACKS = {"파이어링": "링"}
EMPTY_DIRS = ["Replay", "ScreenShot", "memo", "Plugins"]
SKILL_TREE = r"data\luafiles514\lua files\skillinfoz\skilltreeview.lub"
ZERO_TREE_JOBS = ("JT_MAGICIAN", "JT_WIZARD")
OVERLAY = "zero-lab.grf"
VK_INSERT = 45


def mirror(source, target):
    target.mkdir(parents=True, exist_ok=True)
    for item in source.iterdir():
        dest = target / item.name
        if not item.is_file() or item.name == "D3DX9_43.dll" or dest.exists():
            continue
        if item.name == "Ragnarok.exe" or item.suffix.lower() in LINK_SUFFIXES:
            os.link(item, dest)
        elif item.name in COPY_NAMES:
            shutil.copy2(item, dest)
    for name in JUNCTIONS:
        if (source / name).is_dir() and not (target / name).exists():
            subprocess.run(["cmd", "/c", "mklink", "/J", str(target / name), str(source / name)],
                           check=True, capture_output=True)
    if not (target / "savedata").exists():
        shutil.copytree(source / "savedata", target / "savedata")
    for name in EMPTY_DIRS:
        (target / name).mkdir(exist_ok=True)


def install(source, dest):
    if not (dest.exists() and filecmp.cmp(source, dest, shallow=False)):
        shutil.copy2(source, dest)


def write_if_changed(path, data):
    if not (path.exists() and path.read_bytes() == data):
        path.write_bytes(data)


def autologin_ini(account):
    ini = config.path("autologin_example").read_text(encoding="utf-8")
    for old, new in (("username =\n", f"username = {account['userid']}\n"),
                     ("password =\n", f"password = {account['password']}\n"),
                     ("pin =\n", f"pin = {account['pin']}\n"),
                     ("autologin_max_attempts = 3\n", "autologin_max_attempts = 20\n"),
                     ("autologin_retry_delay_seconds = 5\n", "autologin_retry_delay_seconds = 10\n")):
        assert ini.count(old) == 1, old
        ini = ini.replace(old, new)
    return ini.encode("utf-8")


def zero_skill_tree(source):
    text = Grf(source / "en.grf").read(SKILL_TREE).decode("cp949")
    zero = evaluate(Grf(config.path("zero_global_grf")).read(SKILL_TREE))["SKILL_TREEVIEW_FOR_JOB"]
    for job in ZERO_TREE_JOBS:
        cells = zero[f"JOBID.{job}"]
        rows = ",\r\n".join(f"\t\t[{cell}] = {skill}" for cell, skill in sorted(cells.items()))
        block = re.compile(rf"\t\[JOBID\.{job}\] = \{{.*?\r\n\t\}}", re.S)
        assert len(block.findall(text)) == 1, job
        text = block.sub(lambda _: f"\t[JOBID.{job}] = {{\r\n{rows}\r\n\t}}", text)
    return text.encode("cp949")


def list_first(ini_path, grf_name):
    names = [line.split("=", 1)[1] for line in ini_path.read_text(encoding="ascii").splitlines()
             if re.match(r"\d+=", line)]
    names = [grf_name] + [name for name in names if name != grf_name]
    data = ("[Data]\r\n" + "".join(f"{i}={name}\r\n" for i, name in enumerate(names))).encode("ascii")
    write_if_changed(ini_path, data)


def own_system_en_folder(source, target):
    folder = target / "SystemEN"
    if folder.is_junction():
        os.rmdir(folder)
    folder.mkdir(exist_ok=True)
    for item in (source / "SystemEN").iterdir():
        dest = folder / item.name
        if dest.exists():
            continue
        if item.is_dir():
            subprocess.run(["cmd", "/c", "mklink", "/J", str(dest), str(item)], check=True, capture_output=True)
        else:
            shutil.copy2(item, dest)
    loader = (folder / "itemInfo.lua").read_bytes()
    assert loader.count(b"DisplayCustomServer = 1") <= 1
    write_if_changed(folder / "itemInfo.lua", loader.replace(b"DisplayCustomServer = 1", b"DisplayCustomServer = 0"))


def lua_text(value):
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "\\n")
    return f'"{escaped}"'


def zero_items():
    system = config.path("zero_global_grf").parent / "System"
    strings = evaluate((system / "iteminfo_enUS.lub").read_bytes(), "utf-8")["tbl_string"]
    data = evaluate((system / "itemInfo_data.lub").read_bytes(), "utf-8")["tbl_data"]
    items = {}
    for item_id in gear.ITEM_IDS:
        text, numbers = strings[item_id], data[item_id]
        items[item_id] = {
            "unidentifiedDisplayName": text["unidentifiedDisplayName"],
            "unidentifiedResourceName": numbers["unidentifiedResourceName"],
            "unidentifiedDescriptionName": [text["unidentifiedDescriptionName"][k]
                                            for k in sorted(text.get("unidentifiedDescriptionName") or {})],
            "identifiedDisplayName": text["identifiedDisplayName"],
            "identifiedResourceName": numbers["identifiedResourceName"],
            "identifiedDescriptionName": [text["identifiedDescriptionName"][k]
                                          for k in sorted(text.get("identifiedDescriptionName") or {})],
            "slotCount": numbers.get("slotCount", 0),
            "ClassNum": numbers.get("ClassNum", 0),
        }
        for key in ("identifiedResourceName", "unidentifiedResourceName"):
            items[item_id][key] = ICON_FALLBACKS.get(items[item_id][key], items[item_id][key])
    return items


def item_overrides(items):
    lines = ["tbl_custom = {", "}", "tbl_override = {"]
    for item_id, entry in sorted(items.items()):
        fields = []
        for key, value in entry.items():
            if isinstance(value, list):
                value = "{ " + ", ".join(lua_text(line) for line in value) + " }"
            elif isinstance(value, str):
                value = lua_text(value)
            fields.append(f"{key} = {value}")
        lines.append(f"\t[{item_id}] = {{ " + ", ".join(fields) + ", costume = false },")
    lines.append("}")
    return ("\r\n".join(lines) + "\r\n").encode("cp949", "replace")


def openkore_item_names(items):
    lines = [f"{item_id}#{entry['identifiedDisplayName']}#{entry['slotCount']}#" for item_id, entry in sorted(items.items())]
    config.ITEM_NAMES.parent.mkdir(parents=True, exist_ok=True)
    write_if_changed(config.ITEM_NAMES, ("\n".join(lines) + "\n").encode("utf-8"))


def missing_icons(source, items):
    lab = [Grf(source / name) for name in ("openkore-lab.grf", "en.grf", "data.grf", "official_data.grf", "new.grf")
           if (source / name).exists()]
    zero = Grf(config.path("zero_global_grf"))
    files = {}
    for entry in items.values():
        for resource in {entry["identifiedResourceName"], entry["unidentifiedResourceName"]}:
            for folder in ICON_FOLDERS:
                path = f"{folder}{resource}.bmp"
                if not any(path.lower() in grf.entries for grf in lab) and path.lower() in zero.entries:
                    files[path] = zero.read(path)
    return files


def bind_sit_to_insert(keys_path):
    text = keys_path.read_bytes()
    pattern = re.compile(rb'(EXE = "Sit/Stand", KEY1 = )\d+')
    assert len(pattern.findall(text)) == 1
    write_if_changed(keys_path, pattern.sub(rb"\g<1>" + str(VK_INSERT).encode(), text))


def main():
    source, target = config.path("client_source"), config.CLIENT
    mirror(source, target)
    install(config.path("forwarder_dll"), target / "D3DX9_43.dll")
    install(config.path("autologin_dll"), target / "Plugins" / "autoLogin.dll")
    registry = target / "plugins.json"
    plugins = ["Plugins/autoLogin.dll"]
    if (target / LAB_TEXT_PLUGIN).is_file() and registry.is_file() and LAB_TEXT_PLUGIN in json.loads(
        registry.read_text(encoding="utf-8")
    ).get("plugins", []):
        plugins.append(LAB_TEXT_PLUGIN)
    write_if_changed(registry, (json.dumps({"plugins": plugins}) + "\n").encode("utf-8"))
    write_if_changed(target / "Plugins" / "autoLogin.ini", autologin_ini(config.credentials()["accounts"]["wizard"]))
    own_system_en_folder(source, target)
    items = zero_items()
    write_if_changed(target / "SystemEN" / "itemInfo_C.lua", item_overrides(items))
    openkore_item_names(items)
    overlay = {SKILL_TREE: zero_skill_tree(source), **missing_icons(source, items),
               **zero_maps.client_files(Grf(config.path("zero_global_grf")))}
    write_if_changed(target / OVERLAY, build_grf(overlay))
    list_first(target / "DATA.INI", OVERLAY)
    bind_sit_to_insert(target / "savedata" / "UserKeys.lua")
    print("client ready:", target)


if __name__ == "__main__":
    main()
