"""Finish the visible Maya run after the boss dies."""
import time

from maya_route import LOG, command, state, wait_text, walk


def main():
    offset = LOG.stat().st_size
    print('Waiting for Maya to be defeated.', flush=True)
    wait_text(offset, 'Maya has been defeated.', 3600)
    walk('move 255 36', lambda s, _: s[0] == '1@ant01' and max(abs(s[1] - 255), abs(s[2] - 36)) <= 3, timeout=120)
    offset = LOG.stat().st_size
    command('talknpc 255 36')
    wait_text(offset, "received the memorial's provisional lab reward", 30)
    wait_text(offset, 'Sending talk cancel', 15)
    walk('move 257 38', lambda s, _: s[0] == '1@ant01' and max(abs(s[1] - 257), abs(s[2] - 38)) <= 3, timeout=60)
    command('talknpc 257 38 r1')
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if state()[0] == 'prt_fild06':
            command('conf attackAuto 0', 'move stop')
            print('Reward claimed; returned to the entrance field.', flush=True)
            return
        time.sleep(1)
    raise RuntimeError('The return guide did not move the Wizard to the entrance field.')


if __name__ == '__main__':
    main()
