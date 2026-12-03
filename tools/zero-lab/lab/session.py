"""Watchable X-Kore 1 session without elevation.

The hidden bot waits for Ragnarok.exe and injects OpenKore's NetRedirect.dll;
the visible client then logs itself in through AutoLogin. Both keep running.
WinDivert-based redirection would need administrator rights, this does not.
"""
import argparse, os, socket, subprocess, sys, time
import config, zerolab
from bots import Bot, HELPERS, SAFETY_WALL_SETTINGS

XKORE = [
    "XKore 1", "XKore_port 2350", "XKore_listenIp 127.0.0.1", "XKore_injectDLL 1",
    "XKore_lookForProcess 1", "XKore_autoAttachIfOneExe 1", "XKore_exeName Ragnarok.exe",
    "XKore_bypassBotDetection 0",
]
MAGIC_POWER = [
    "useSelf_skill HW_MAGICPOWER {", "lvl 10", "notWhileCasting 1",
    "whenStatusInactive EFST_MAGICPOWER, EFST_POSTDELAY", "timeout 3", "}",
]
CISTERN_SUPPORT = [
    "useSelf_skill MG_ENERGYCOAT {", "lvl 1", "notWhileCasting 1",
    "whenStatusInactive EFST_ENERGYCOAT, EFST_POSTDELAY", "timeout 3", "}",
    "useSelf_skill AL_HEAL {", "lvl 1", "noSmartHeal 1", "hp < 85%", "sp > 35%",
    "notWhileCasting 1", "whenStatusInactive EFST_POSTDELAY", "timeout 2", "}",
]

# The ancient GTB uses database ID 3975 and can be sent as view ID 1086.
# Prioritize the eggs and their hatchlings, then alternate boss attacks.
FIGHT = [
    "teleportAuto_maxDmg 0", "teleportAuto_deadly 0", "teleportAuto_atkMiss 0", "teleportAuto_hp 0",
    "sitAuto_hp_lower 0", "sitAuto_sp_lower 0",
    "attackAuto 2", "attackUseWeapon 0", "attackDistance 8", "attackMaxDistance 9",
    "attackNoGiveup 1", "attackChangeTarget 1", "attackCanSnipe 1",
    "attackSkillSlot HW_NAPALMVULCAN {", "lvl 5", "dist 8", "maxDist 9", "monsters 3974, 1048, 3973, 1051, 1054",
    "notWhileCasting 1", "whenStatusInactive HW_NAPALMVULCAN_DELAY, EFST_POSTDELAY", "}",
    "attackSkillSlot WZ_QUAGMIRE {", "lvl 5", "dist 8", "maxDist 9", "monsters 3975, 1086",
    "notWhileCasting 1", "target_whenNotGround Quagmire", "whenStatusInactive WZ_QUAGMIRE_DELAY, EFST_POSTDELAY", "}",
    "attackSkillSlot WZ_STORMGUST {", "lvl 10", "dist 8", "maxDist 9", "monsters 3975, 1086",
    "notWhileCasting 1", "target_whenGround Quagmire", "whenStatusInactive WZ_STORMGUST_DELAY, EFST_POSTDELAY", "}",
    "attackSkillSlot WZ_WATERBALL {", "lvl 5", "dist 8", "maxDist 9", "monsters 3975, 1086", "whenWater 1",
    "notWhileCasting 1", "target_whenGround Quagmire", "whenStatusInactive WZ_WATERBALL_DELAY, EFST_POSTDELAY", "}",
    "useSelf_item 608 {", "hp < 70%", "timeout 0.3", "}",
    "useSelf_item 608 {", "sp < 28%", "timeout 0.3", "}",
] + MAGIC_POWER
LAB_FILES = {
    "control/mon_control.txt": "wizard-mon_control.txt",
    "control/priority.txt": "gtb-priority.txt",
    SAFETY_WALL_SETTINGS: "safetyWall.txt",
}

CISTERN_FIGHT = [
    "teleportAuto_maxDmg 0", "teleportAuto_deadly 0", "teleportAuto_atkMiss 0", "teleportAuto_hp 0",
    "sitAuto_hp_lower 0", "sitAuto_sp_lower 0",
    "attackAuto 2", "attackUseWeapon 0", "attackDistance 8", "attackMaxDistance 9",
    "attackChangeTarget 1", "attackCanSnipe 1", "attackRouteMaxPathDistance 9",
    "attackSkillSlot WZ_QUAGMIRE {", "lvl 5", "dist 8", "maxDist 9", "monsters 1086", "disabled 0",
    "notWhileCasting 1", "target_whenNotGround Quagmire", "whenStatusInactive WZ_QUAGMIRE_DELAY, EFST_POSTDELAY", "}",
    "attackSkillSlot WZ_STORMGUST {", "lvl 10", "dist 8", "maxDist 9", "monsters 1086", "disabled 0",
    "notWhileCasting 1", "target_whenGround Quagmire", "whenStatusInactive WZ_STORMGUST_DELAY, EFST_POSTDELAY", "}",
    "attackSkillSlot WZ_WATERBALL {", "lvl 5", "dist 8", "maxDist 9", "monsters 1086", "disabled 0", "whenWater 1",
    "notWhileCasting 1", "target_whenGround Quagmire", "whenStatusInactive WZ_WATERBALL_DELAY, EFST_POSTDELAY", "}",
    "attackSkillSlot HW_NAPALMVULCAN {", "lvl 5", "dist 8", "maxDist 9", "monsters 1048, 1051, 1054",
    "whenStatusInactive HW_NAPALMVULCAN_DELAY, EFST_POSTDELAY", "}",
    "useSelf_item 608 {", "hp < 55%", "timeout 0.3", "}",
    "useSelf_item 608 {", "sp < 28%", "timeout 0.3", "}",
] + MAGIC_POWER + CISTERN_SUPPORT
CISTERN_FILES = {
    "control/mon_control.txt": "cistern-mon_control.txt",
    "control/priority.txt": "cistern-priority.txt",
    SAFETY_WALL_SETTINGS: "cistern-safetyWall.txt",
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cistern", action="store_true", help="use the cistern's combat profile")
    args = parser.parse_args()
    if clients_running():
        sys.exit("a Ragnarok.exe is already running; close it first")
    if not all(listening(zerolab.PORTS[name]) for name in ("login", "char", "map")):
        sys.exit("the Zero lab servers are down; run zerolab.py up")
    if listening(2350):
        sys.exit("port 2350 is busy; another X-Kore 1 bot is running")

    fight, files = (CISTERN_FIGHT, CISTERN_FILES) if args.cistern else (FIGHT, LAB_FILES)
    bot = Bot("wizard", "xk1-cistern" if args.cistern else "xk1",
              extra_cfg=";".join(XKORE + fight), tree_plugins=() if args.cistern else ("eventMacro",),
              files={target: HELPERS / name for target, name in files.items()})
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
