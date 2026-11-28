"""Watchable X-Kore 1 session without elevation.

The hidden bot waits for Ragnarok.exe and injects OpenKore's NetRedirect.dll;
the visible client then logs itself in through AutoLogin. Both keep running.
WinDivert-based redirection would need administrator rights, this does not.
"""
import os, socket, subprocess, sys, time
import config, zerolab
from bots import Bot, HELPERS

XKORE = [
    "XKore 1", "XKore_port 2350", "XKore_listenIp 127.0.0.1", "XKore_injectDLL 1",
    "XKore_lookForProcess 1", "XKore_autoAttachIfOneExe 1", "XKore_exeName Ragnarok.exe",
    "XKore_bypassBotDetection 0",
]
# OpenKore fights with its own AI: Water Ball, and Quagmire on a boss that is
# not standing in one. The safetyWall plugin keeps the walls and eventMacro
# drops Lord of Vermilion on the Golden Thief Bug for its eggs. A boss hit
# must not trigger a teleport or make the bot sit.
FIGHT = [
    "teleportAuto_maxDmg 0", "teleportAuto_deadly 0", "teleportAuto_atkMiss 0", "teleportAuto_hp 0",
    "sitAuto_hp_lower 0", "sitAuto_sp_lower 0",
    "attackAuto 2", "attackUseWeapon 0", "attackDistance 8", "attackMaxDistance 9",
    "attackSkillSlot WZ_QUAGMIRE {", "lvl 5", "dist 8", "maxDist 9", "target_whenNotGround Quagmire", "}",
    "attackSkillSlot WZ_WATERBALL {", "lvl 5", "dist 8", "maxDist 9", "}",
]
LAB_FILES = {
    "control/mon_control.txt": "wizard-mon_control.txt",
    "control/eventMacros.txt": "gtb-eventMacros.txt",
    "plugins/safetyWall/safetyWall.txt": "safetyWall.txt",
}


def listening(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def clients_running():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Ragnarok.exe", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    return any(line.startswith('"Ragnarok.exe"') for line in out.splitlines())


def wait_for(predicate, seconds, what):
    end = time.time() + seconds
    while time.time() < end:
        if predicate():
            return
        time.sleep(0.2)
    sys.exit("timed out waiting for " + what)


def main():
    if clients_running():
        sys.exit("a Ragnarok.exe is already running; close it first")
    if not all(listening(zerolab.PORTS[name]) for name in ("login", "char", "map")):
        sys.exit("the Zero lab servers are down; run zerolab.py up")
    if listening(2350):
        sys.exit("port 2350 is busy; another X-Kore 1 bot is running")

    bot = Bot("wizard", "xk1", extra_cfg=";".join(XKORE + FIGHT), tree_plugins=("eventMacro",),
              files={target: HELPERS / name for target, name in LAB_FILES.items()})
    wait_for(lambda: listening(2350), 60, "the X-Kore 1 server")
    config.AUTOLOGIN_LOG.unlink(missing_ok=True)
    env = dict(os.environ, __COMPAT_LAYER="RunAsInvoker")
    client = subprocess.Popen([str(config.CLIENT / "Ragnarok.exe")], cwd=config.CLIENT, env=env)
    print("bot pid", bot.proc.pid, "client pid", client.pid, flush=True)
    bot.wait_in_game(180)
    wait_for(lambda: config.AUTOLOGIN_LOG.exists() and "map mode reached" in config.AUTOLOGIN_LOG.read_text("utf8", "replace"),
             60, "AutoLogin map entry")
    print("in game; bot log:", bot.log, flush=True)


if __name__ == "__main__":
    main()
