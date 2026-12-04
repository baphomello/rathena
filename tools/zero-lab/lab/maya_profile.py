"""OpenKore combat and Safety Wall configuration for the Maya memorial."""
from bots import SAFETY_WALL_SETTINGS
from session import CISTERN_SUPPORT, MAGIC_POWER

FIGHT = [
    "teleportAuto_maxDmg 0", "teleportAuto_deadly 0", "teleportAuto_atkMiss 0", "teleportAuto_hp 0",
    "sitAuto_hp_lower 0", "sitAuto_sp_lower 0",
    "attackAuto 2", "attackUseWeapon 0", "attackDistanceAuto 0", "attackDistance 8", "attackMaxDistance 9",
    "attackChangeTarget 1", "attackCanSnipe 1", "attackRouteMaxPathDistance 9",
    "attackSkillSlot HW_NAPALMVULCAN {", "lvl 5", "dist 8", "maxDist 9", "monsters 1105, 1176, 1095, 1160, 20077, 20078, 20079, 20080",
    "notWhileCasting 1", "whenStatusInactive HW_NAPALMVULCAN_DELAY, EFST_POSTDELAY", "}",
    "attackSkillSlot WZ_QUAGMIRE {", "lvl 5", "dist 8", "maxDist 9", "monsters 1147, 20076",
    "notWhileCasting 1", "target_whenNotGround Quagmire", "whenStatusInactive WZ_QUAGMIRE_DELAY, EFST_POSTDELAY", "}",
    "attackSkillSlot WZ_METEOR {", "lvl 10", "dist 8", "maxDist 9", "monsters 1147, 20076",
    "notWhileCasting 1", "whenStatusInactive WZ_METEOR_DELAY, EFST_POSTDELAY", "}",
    "attackSkillSlot HW_NAPALMVULCAN {", "lvl 5", "dist 8", "maxDist 9", "monsters 1147, 20076",
    "notWhileCasting 1", "whenStatusActive WZ_METEOR_DELAY", "whenStatusInactive HW_NAPALMVULCAN_DELAY, EFST_POSTDELAY", "}",
    "useSelf_item 506 {", "whenStatusActive HEALTHSTATE_SILENCE, HEALTHSTATE_BLIND", "timeout 1", "}",
    "useSelf_item 608 {", "hp < 55%", "timeout 3", "}",
    "useSelf_item 608 {", "sp < 28%", "timeout 3", "}",
] + MAGIC_POWER + [line.replace('hp < 85%', 'hp < 95%') for line in CISTERN_SUPPORT]

FILES = {
    "control/mon_control.txt": "maya-mon_control.txt",
    "control/priority.txt": "maya-priority.txt",
    SAFETY_WALL_SETTINGS: "maya-safetyWall.txt",
}

ROUTE = ((100, 248), (85, 102), (177, 32), (256, 230), (250, 40))
