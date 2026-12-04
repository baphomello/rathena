"""Walk a prepared Maya recording session through the memorial."""
import re
import time

import config
from maya_profile import ROUTE

ROOT = config.RUNS / 'xk1-maya-wizard'
LOG = ROOT / 'lab.log'
STATE_FILE = ROOT / 'maya-route-state.txt'
STATE = r'''eval do { open(my $f, '>', "$ENV{LABCMD_DIR}/maya-route-state.txt"); printf $f "MAYA_ROUTE TOKEN map=%s x=%d y=%d hp=%d action=%s\n", $field->baseName, $char->{pos_to}{x}, $char->{pos_to}{y}, $char->{hp}, AI::action() // 'idle'; close($f) }'''


def command(*lines):
    target = ROOT / 'cmd.txt'
    deadline = time.monotonic() + 15
    while target.exists():
        if time.monotonic() > deadline:
            raise RuntimeError('The OpenKore command channel is not responding.')
        time.sleep(.1)
    pending = ROOT / 'route-command.tmp'
    pending.write_text('\n'.join(lines) + '\n', encoding='utf8')
    pending.replace(target)


def since(offset):
    with LOG.open('rb') as log:
        log.seek(offset)
        return log.read().decode('utf8', 'replace')


def state():
    token = str(time.time_ns())
    command(STATE.replace('TOKEN', token))
    pattern = re.compile(r'MAYA_ROUTE ' + token + r' map=(\S+) x=(\d+) y=(\d+) hp=(\d+) action=(\S+)')
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        text = STATE_FILE.read_text(encoding='utf8') if STATE_FILE.exists() else ''
        matches = pattern.findall(text)
        if matches:
            map_name, x, y, hp, action = matches[-1]
            return map_name, int(x), int(y), int(hp), action
        time.sleep(.2)
    raise RuntimeError('OpenKore did not report the character position.')


def walk(target, finished, timeout=240):
    offset = LOG.stat().st_size
    command(target)
    deadline = time.monotonic() + timeout
    last_position, last_progress = None, time.monotonic()
    while time.monotonic() < deadline:
        current = state()
        if current[3] <= 0:
            raise RuntimeError('The Wizard was defeated while following the route.')
        if finished(current, since(offset)):
            return
        position = current[:3]
        if position != last_position:
            last_position, last_progress = position, time.monotonic()
        elif current[4] not in ('attack', 'skill_use') and time.monotonic() - last_progress > 12:
            command(target)
            last_progress = time.monotonic()
        time.sleep(1)
    raise RuntimeError(f'The route timed out while following {target!r}.')


def wait_text(offset, text, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if text.lower() in since(offset).lower():
            return
        time.sleep(.5)
    raise RuntimeError(f'OpenKore did not receive the expected message: {text}')


def main():
    if not (ROOT / 'session.json').exists() or not LOG.exists():
        raise RuntimeError('Prepare the visible Maya session first.')
    command('conf attackAuto 2')
    if state()[0] != '1@ant01':
        walk('move prt_fild06 37 197', lambda s, _: s[0] == 'prt_fild06' and max(abs(s[1] - 37), abs(s[2] - 197)) <= 3)
        offset = LOG.stat().st_size
        command('talknpc 37 197 r0')
        wait_text(offset, 'memorial is ready', 30)
        wait_text(offset, 'Sending talk cancel', 15)
        walk('move 42 197', lambda s, _: s[0] == '1@ant01', timeout=60)
    log = LOG.read_bytes().lower()
    last_entry = max(0, log.rfind(b'map change: 1@ant01'))
    if b'hard difficulty active' not in log[last_entry:]:
        wait_text(last_entry, 'Responses (#MayaMode)', 30)
        offset = LOG.stat().st_size
        command('talk resp 1')
        wait_text(offset, 'hard difficulty active', 30)
        wait_text(offset, 'Sending talk cancel', 15)
    for count, (x, y) in enumerate(ROUTE, 1):
        print(f'Walking to geyser {count}/5.', flush=True)
        walk(f'move {x} {y}', lambda s, text: f'Geysers sealed: {count}/5.' in text, timeout=300)
    print('All geysers activated. Maya will appear after the memorial delay.', flush=True)


if __name__ == '__main__':
    main()
