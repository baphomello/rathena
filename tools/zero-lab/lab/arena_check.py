"""Check one @zarena arena with the GM bot, leaving ZeroWizard's session alone:
the GM, ignored by monsters, enters the arena and reports what it sees. With
--hit SECONDS it attacks the boss and prints the damage of each hit, to
compare boss changes before and after a restart. --watch SECONDS samples the
monsters and @zarenainfo every 2 s, attacking --target NAME meanwhile.

Usage: arena_check.py [gtb|orc|maya] [--practice] [--reload] [--hit SECONDS]
       [--exposed SECONDS] [--target NAME] [--watch SECONDS]
"""
import re, sys
from bots import Bot, MONS, STATE

ARENAS = {"gtb": ("1@pump", "Ancient Golden Thief Bu"), "orc": ("2@orcs", "Fallen Orc Hero"), "maya": ("1@face", "Maya")}
INDEXES = r"""eval for (@{$monstersList->getItems}) { Log::message("IDX $_->{binID} $_->{name}\n") }"""
COUNTS = r"""eval my %n; my $hp = ''; for (@{$monstersList->getItems}) { $n{$_->{name}}++; $hp = " bossHP=$_->{hp}/$_->{hp_max}" if $_->{hp_max} && $_->{name} =~ /Hero|Golden/ } Log::message("COUNT " . join(', ', map { "$_=$n{$_}" } sort keys %n) . "$hp\n")"""


def attack(gm, name):
    index = next((i for i, seen in gm.grab(INDEXES, r"IDX (\d+) ([^\r\n]+)") if name in seen), None)
    if index is None:
        print(f"{name} not found to attack")
    else:
        gm.send(f"a {index}", wait=0.5)
    return index is not None


def hit(gm, boss, seconds):
    mark = len(gm.text())
    if not attack(gm, boss):
        return
    gm.send("eval 1", wait=seconds)
    damage = [int(d) for d in re.findall(r"You attack Monster [^\r\n]*?\(Dmg: (\d+)\)", gm.text()[mark:])]
    landed = [d for d in damage if d > 0]
    print(f"hits {len(damage)}, landed {len(landed)}, average landed damage "
          f"{sum(landed) / len(landed):.0f}" if landed else f"hits {len(damage)}, none landed")


def watch(gm, seconds):
    for elapsed in range(0, seconds, 2):
        counts = gm.grab(COUNTS, r"COUNT (.*)", wait=1)
        arena = gm.grab("c @zarenainfo", r"ARENA ([^\r\n]*)", wait=1)
        print(f"t+{elapsed:>3}s", counts[-1] if counts else "?", "|", arena[-1] if arena else "?", flush=True)


def main():
    key = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "gtb"
    arena_map, boss = ARENAS[key]
    gm = Bot("gm", "arena-check", extra_cfg="attackUseWeapon 1")
    try:
        gm.wait_in_game()
        gm.send("c @monsterignore", wait=1)
        if "--reload" in sys.argv:
            gm.send("c @reloadnpc npc/zero/arenas.txt", wait=2)
        mark = len(gm.text())
        gm.send(f"c @zarena {key}" + (" practice" if "--practice" in sys.argv else ""), wait=5)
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
        if "--exposed" in sys.argv:
            mark = len(gm.text())
            gm.send("c @monsterignore", wait=float(sys.argv[sys.argv.index("--exposed") + 1]))
            hits = re.findall(rf"{boss}[^\r\n]*attacks You[^\r\n]*?Dmg: (\d+)", gm.text()[mark:])
            print("boss hits on the GM:", hits)
        if "--target" in sys.argv:
            attack(gm, sys.argv[sys.argv.index("--target") + 1])
        if "--watch" in sys.argv:
            watch(gm, int(sys.argv[sys.argv.index("--watch") + 1]))
    finally:
        gm.stop()


if __name__ == "__main__":
    main()
