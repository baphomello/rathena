"""Build or refresh the watchable Zero client copy in <runtime_dir>/client.

Large files are hard links and asset folders are junctions of the lab client, so
the copy costs no disk and the source is never modified. The copy gets the
Stalkore Forwarder and AutoLogin, Sit/Stand on Insert, and zero-lab.grf, which
gives the Mage and Wizard skill windows Zero Global's layout. Files that are
already identical are skipped, so a running client does not block a refresh.
"""
import filecmp, os, re, shutil, subprocess
import config
from grf import Grf, build_grf
from luadump import evaluate

LINK_SUFFIXES = {".grf", ".dll", ".asi", ".m3d", ".manifest"}
COPY_NAMES = {"DATA.INI", "tipOfTheDay.txt", "GuildTip.txt", "steam_appid.txt"}
JUNCTIONS = ["data", "System", "SystemEN", "Skin", "AI", "BGM", "NavigationData"]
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
    write_if_changed(target / "plugins.json", b'{"plugins": ["Plugins/autoLogin.dll"]}\n')
    write_if_changed(target / "Plugins" / "autoLogin.ini", autologin_ini(config.credentials()["accounts"]["wizard"]))
    write_if_changed(target / OVERLAY, build_grf({SKILL_TREE: zero_skill_tree(source)}))
    list_first(target / "DATA.INI", OVERLAY)
    bind_sit_to_insert(target / "savedata" / "UserKeys.lua")
    print("client ready:", target)


if __name__ == "__main__":
    main()
