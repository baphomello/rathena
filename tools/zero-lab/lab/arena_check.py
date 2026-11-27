"""Check one @zarena arena with the GM bot, leaving ZeroWizard's session alone:
the GM enters the arena and reports the boss and the monsters it sees. With
--hit SECONDS, monsters ignore the GM while it attacks the boss and the damage
of each hit is printed, to compare boss changes before and after a restart.

Usage: arena_check.py [gtb|orc|maya] [--hit SECONDS]
"""
import re, sys
from bots import Bot, MONS, STATE

ARENAS = {"gtb": ("1@pump", "Ancient Golden Thief Bu"), "orc": ("2@orcs", "Fallen Orc Hero"), "maya": ("1@face", "Maya")}
INDEXES = r"""eval for (@{$monstersList->getItems}) { Log::message("IDX $_->{binID} $_->{name}\n") }"""


def hit(gm, boss, seconds):
    gm.send("c @monsterignore", wait=1)
    index = next((i for i, name in gm.grab(INDEXES, r"IDX (\d+) ([^\r\n]+)") if boss in name), None)
    if index is None:
        return print("boss not found to attack")
    mark = len(gm.text())
    gm.send(f"a {index}", wait=seconds)
    damage = [int(d) for d in re.findall(r"You attack Monster [^\r\n]*?\(Dmg: (\d+)\)", gm.text()[mark:])]
    landed = [d for d in damage if d > 0]
    print(f"hits {len(damage)}, landed {len(landed)}, average landed damage "
          f"{sum(landed) / len(landed):.0f}" if landed else f"hits {len(damage)}, none landed")


def main():
    key = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "gtb"
    arena_map, boss = ARENAS[key]
    gm = Bot("gm", "arena-check", extra_cfg="attackUseWeapon 1")
    try:
        gm.wait_in_game()
        mark = len(gm.text())
        gm.send(f"c @zarena {key}", wait=5)
        ready = re.findall(r"Arena ready: ([^\r\n]*)", gm.text()[mark:])
        state = gm.grab(STATE, r"STATE (.*)")
        monsters = gm.grab(MONS, r"MONS (.*)")
        names = sorted({m.split(":")[1] for m in monsters[-1].split(";") if m}) if monsters else []
        print("ready:", ready)
        print("gm state:", state[-1] if state else None)
        print("monsters seen:", names)
        print("PASS" if ready and state and f"map={arena_map} " in state[-1] and boss in names else "FAIL")
        if "--hit" in sys.argv:
            hit(gm, boss, float(sys.argv[sys.argv.index("--hit") + 1]))
    finally:
        gm.stop()


if __name__ == "__main__":
    main()
