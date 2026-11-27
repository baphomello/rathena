"""Arena acceptance: Zero level cap, lab skills and items, and each @zarena
memorial with only its boss and slaves. Needs both lab characters offline."""
import re, time
from bots import Bot, STATE, MONS, SKILL, INV

results = []


def check(name, cond, detail=''):
    results.append(cond)
    print('CHECK %-48s %s %s' % (name, 'PASS' if cond else 'FAIL', detail), flush=True)


bots = []
try:
    gm = Bot('gm', 'arenas'); bots.append(gm); gm.wait_in_game()
    wiz = Bot('wizard', 'arenas'); bots.append(wiz); wiz.wait_in_game()
    time.sleep(2)

    gm.send('c #allskill ZeroWizard', 'c #questskill ZeroWizard 157', 'c #item ZeroWizard 717 300', wait=3)
    st = wiz.grab(STATE, r'STATE (.*)')
    print('wizard', st[-1] if st else None)
    sk = dict(wiz.grab(SKILL, r'SKILL (\w+)=(\d+)'))
    print('skills', sk)
    check('wizard got Safety Wall/Meteor/Energy Coat', sk.get('MG_SAFETYWALL', '0') != '0' and sk.get('WZ_METEOR', '0') != '0' and sk.get('MG_ENERGYCOAT', '0') != '0', str(sk))
    gem = wiz.grab(INV, r'BLUEGEM (\d+)')
    check('wizard has Blue Gemstones', gem and int(gem[-1]) >= 300, str(gem))

    mark = len(gm.text())
    gm.send('c #blvl ZeroWizard 5', wait=3)
    st = wiz.grab(STATE, r'STATE job=\d+ lv=(\d+)/')
    reply = [l for l in gm.text()[mark:].splitlines() if 'blvl' not in l and re.search(r'level|Level', l)]
    print('   gm reply:', [l[:120] for l in reply[:3]])
    check('base level stays at the cap 80', st and st[-1] == '80', str(st))

    arenas = (('gtb', 'Ancient Golden Thief Bu', '1@pump', {'Thief Bug Male'}),
              ('orc', 'Fallen Orc Hero', '2@orcs', {'High Orc'}),
              ('maya', 'Maya', '1@face', {'Arclouse'}))
    for key, boss, arena_map, slaves in arenas:
        mark = len(wiz.text())
        wiz.send(f'c @zarena {key} practice', wait=4)
        seg = wiz.text()[mark:]
        ready = re.findall(r'Arena ready: ([^\r\n]*)', seg)
        st = wiz.grab(STATE, r'STATE (.*)')
        mons = wiz.grab(MONS, r'MONS (.*)')
        names = [m.split(':')[1] for m in mons[-1].split(';') if m] if mons else []
        strangers = sorted(set(n for n in names if n != boss and n not in slaves))
        print(f'== {key}: ready={ready} state={st[-1] if st else None}')
        print('   monsters seen:', sorted(set(names)))
        check(f'{key}: player is on {arena_map}', bool(st) and f'map={arena_map} ' in st[-1], '')
        check(f'{key}: boss present', bool(ready) and boss in names, '')
        check(f'{key}: only the boss and its own slaves', not strangers, str(strangers))
        gm.send('c #heal ZeroWizard', wait=1)

    mark = len(wiz.text())
    wiz.send('c @zarena dragon', wait=3)
    usage = re.findall(r'Usage: @zarena[^\r\n]*', wiz.text()[mark:])
    check('unknown arena prints the usage', bool(usage), '')

    for b in bots:
        w = b.warnings()
        print(f'[{b.name}] perl warnings: {len(w)}')
    print('SUMMARY pass=%d fail=%d' % (sum(results), len(results) - sum(results)))
finally:
    for b in bots:
        b.stop()
