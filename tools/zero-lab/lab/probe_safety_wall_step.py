"""Compare an interrupted Safety Wall step against the isolated local server."""
import argparse
import re
import tempfile
import time
import uuid
from pathlib import Path

import config
from bots import Bot, SAFETY_WALL_SETTINGS
from step_probe_fixture import baseline, check_peer, restore, snapshot

PROBE = Path(__file__).parent / 'openkore' / 'step-interrupt-probe.pl'
PLUGIN = config.path('plugin_repo')


def wait_log(bot, pattern, start=0, timeout=20):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        match = re.search(pattern, bot.text()[start:], re.I | re.M)
        if match:
            return match
        if bot.proc.poll() is not None:
            raise RuntimeError(f'{bot.name} exited while waiting for {pattern}')
        time.sleep(.1)
    raise RuntimeError(f'Timed out waiting for {pattern}; log: {bot.log}')


def run(label, plugin, directory, automatic=False):
    profile = directory / f'{label}-settings.txt'
    profile.write_text('pattern around\ndistance 9\nlevel 10\nspareHits 0\nmonster 1020 {\n hits 4\n}\n', encoding='ascii')
    files = {SAFETY_WALL_SETTINGS: profile, 'plugins/swStepInterruptProbe.pl': PROBE}
    wizard = gm = None
    try:
        wizard = Bot('wizard', f'sw-step-{label}-{uuid.uuid4().hex[:8]}',
                     extra_cfg=(f'XKore 0;attackAuto {2 if automatic else 0};teleportAuto_maxDmg 0;teleportAuto_deadly 0;teleportAuto_dropTargetEngaged 0;'
                                'itemsTakeAuto 0;itemsGatherAuto 0;'
                                f'attackSkillSlot MG_COLDBOLT {{;lvl 1;dist 8;maxDist 9;monsters 1020;disabled {0 if automatic else 1};'
                                'notWhileCasting 1;whenStatusInactive EFST_POSTDELAY;}'),
                     files=files, plugin_repo=plugin)
        gm = Bot('gm', f'sw-step-gm-{uuid.uuid4().hex[:8]}', extra_cfg='XKore 0;attackAuto 0')
        wizard.wait_in_game(75)
        gm.wait_in_game(75)
        check_peer(wizard.proc.pid)
        check_peer(gm.proc.pid)
        slots = wizard.grab(r'''eval for my $k (grep { /^attackSkillSlot_\d+$/ && ($config{$_} // '') eq 'MG_COLDBOLT' } keys %config) { Log::message("STEP_PROBE SLOT $k\n", 'info') }''',
                            r'STEP_PROBE SLOT (attackSkillSlot_\d+)', wait=1)
        if len(slots) != 1:
            raise RuntimeError(f'Expected one disabled Cold Bolt slot, found {slots!r}')
        print(f'{label}: lab bots connected; log {wizard.log}', flush=True)
        mark = len(wizard.text())
        wizard.send('c @zarena gtb practice', wait=.5)
        wait_log(wizard, r'Map Change: 1@sewb2\.gat', mark, 20)
        gm_mark = len(gm.text())
        gm.send('c @monsterignore', 'c @jumpto ZeroWizard', wait=3)
        wait_log(gm, r'Jump to ZeroWizard', gm_mark, 8)
        map_query = r'''eval Log::message("STEP_PROBE MAP " . $field->name . " " . $field->baseName . "\n", 'info')'''
        wizard_map = wizard.grab(map_query, r'STEP_PROBE MAP (\S+) (\S+)', wait=1)
        gm_map = gm.grab(map_query, r'STEP_PROBE MAP (\S+) (\S+)', wait=1)
        if not wizard_map or not gm_map or wizard_map[-1] != gm_map[-1] or wizard_map[-1][1] != '1@sewb2':
            raise RuntimeError('The GM and Wizard are not in the same isolated arena.')
        gm.send('c @killmonster', wait=2)
        mark = len(wizard.text())
        if automatic:
            wizard.send("eval $SwStepInterruptProbe::armed = 1; $SwStepInterruptProbe::holdAttacks = 1; Log::message(\"STEP_PROBE ARMED\\n\", 'info')", wait=.5)
            wait_log(wizard, r'STEP_PROBE ARMED', mark, 5)
        gm.send('c @monster 1020 1', wait=2)
        wait_log(wizard, r'Monster (?:Exists|Appeared|Info): Mandragora', mark, 10)
        wait_log(wizard, r'Area effect Safety Wall .*from You appeared', mark, 20)
        time.sleep(.5)
        if automatic:
            engaged = r'''eval my ($m)=grep { $_->{nameID} == 1020 } @{$monstersList->getItems}; $char->attack($m->{ID}) if $m && !AI::inQueue('attack'); Log::message("STEP_PROBE TARGET " . (AI::inQueue('attack') ? 1 : 0) . "\n", 'info')'''
            wizard.send(engaged, wait=.5)
            wait_log(wizard, r'STEP_PROBE TARGET 1', mark, 5)
        if not automatic:
            mark = len(wizard.text())
            wizard.send("eval $SwStepInterruptProbe::armed = 1; Log::message(\"STEP_PROBE ARMED\\n\", 'info')", wait=.5)
            wait_log(wizard, r'STEP_PROBE ARMED', mark, 5)
        attack = r'''eval my ($m)=grep { $_->{nameID} == 1020 } @{$monstersList->getItems}; if ($m) { $m->{dmgToYou}=1; Plugins::callHook('packet_attack', {sourceID=>$m->{ID}, targetID=>$accountID, dmg=>0, type=>0}) for 1..3; Log::message("STEP_PROBE ATTACKS_INJECTED\n", 'info') }'''
        wizard.send(attack, wait=.5)
        wait_log(wizard, r'STEP_PROBE ATTACKS_INJECTED', mark, 5)
        first = wait_log(wizard, r'^(\d+\.\d+) \[info\] \[smarterSafetyWall\] move at \((\d+), (\d+)\)', mark, 30)
        wait_log(wizard, r'STEP_PROBE HEAL_SENT', mark, 10)
        wait_log(wizard, r'Your movement was interrupted, your coordinates:', mark, 10)
        wait_log(wizard, r'\[selfSkill\] You (?:are casting|use) .* on yourself', mark, 10)
        second = wait_log(wizard, r'^(\d+\.\d+) \[info\] \[smarterSafetyWall\] move at \((\d+), (\d+)\)',
                          mark + first.end(), 20)
        arrived = wait_log(wizard, rf'^(\d+\.\d+) \[info\] STEP_PROBE ARRIVED at={second.group(2)},{second.group(3)} protected=1',
                           mark + first.end(), 10)
        attack_mark = mark + first.end()
        if not automatic:
            attack_mark = len(wizard.text())
            wizard.send(f'conf {slots[0]}_disabled 0', 'a 0', wait=.5)
        attack = wait_log(wizard, r'^(\d+\.\d+) \[ai_attack\].*Auto-skill on target Monster Mandragora .*MG_COLDBOLT',
                          attack_mark, 10)
        if float(attack.group(1)) < float(arrived.group(1)):
            raise AssertionError('OpenKore requested the attack before the protected arrival.')
        hit = wait_log(wizard, r'^\d+\.\d+ \[attackMon\].*You use .* on Monster Mandragora .*\(Dmg: (\d+)\)',
                       attack_mark, 10)
        if int(hit.group(1)) <= 0:
            raise AssertionError('The server did not report damage from the resumed attack.')
        delay = float(second.group(1)) - float(first.group(1))
        print(f'{label}: interrupted step to {first.group(2)},{first.group(3)}; retry {delay:.2f}s; '
              f'protected arrival {float(arrived.group(1))-float(first.group(1)):.2f}s; '
              f'attack request {float(attack.group(1))-float(arrived.group(1)):.2f}s after arrival.', flush=True)
        return delay
    finally:
        try:
            if wizard and wizard.proc.poll() is None:
                wizard.send('c @zarena leave', wait=1)
        finally:
            try:
                if gm:
                    gm.stop()
            finally:
                if wizard:
                    wizard.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compare', metavar='REV', help='compare against a committed plugin revision first')
    options = parser.parse_args()
    wizard_state, gm_state = snapshot('ZeroWizard'), snapshot('ZeroGM')
    if not wizard_state[-1] or sum(amount for _, amount in wizard_state[-1]) < 10:
        raise RuntimeError('The Wizard needs at least ten Blue Gemstones for this isolated test.')
    with tempfile.TemporaryDirectory(prefix='sw-step-', dir=config.RUNTIME) as tmp:
        directory = Path(tmp)
        try:
            if options.compare:
                old = directory / 'baseline'
                old.mkdir()
                baseline(old, options.compare, PLUGIN)
                old_delay = run('baseline', old, directory)
                new_delay = run('candidate', PLUGIN, directory)
                if not (old_delay >= 3 and new_delay < 3 and new_delay < old_delay):
                    raise AssertionError(f'Unexpected recovery timing: baseline={old_delay:.2f}s, candidate={new_delay:.2f}s')
                print(f'PASS: recovery improved from {old_delay:.2f}s to {new_delay:.2f}s.', flush=True)
            new_delay = run('automatic', PLUGIN, directory, automatic=True)
            if new_delay >= 3:
                raise AssertionError(f'Automatic recovery took {new_delay:.2f}s')
            print('PASS: automatic attack resumed after protected arrival.', flush=True)
        finally:
            restore(gm_state)
            restore(wizard_state)


if __name__ == '__main__':
    main()
