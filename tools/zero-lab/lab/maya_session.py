"""Prepare a visible Maya recording session; do not start the memorial."""
import json
import os
import re
import subprocess
import sys

import config
import console_dependency
import maya_portals
import maya_profile
import session
import zerolab
from bots import Bot, HELPERS


def prepare_supplies():
    db = config.database()
    row = db.run(database=zerolab.DB_NAME, sql="SELECT char_id,online FROM `char` WHERE name='ZeroWizard'").split()
    if len(row) != 2 or row[1] != '0':
        raise RuntimeError('ZeroWizard must be offline before preparing the recording.')
    char_id = int(row[0])
    rows = db.run(database=zerolab.DB_NAME, sql=f'SELECT id,amount FROM inventory WHERE char_id={char_id} AND nameid=506').strip()
    if not rows:
        db.run(database=zerolab.DB_NAME, sql=f'INSERT INTO inventory (char_id,nameid,amount,identify) VALUES ({char_id},506,20,1)')
    else:
        item_id, amount = map(int, rows.splitlines()[0].split('\t'))
        if amount < 20:
            db.run(database=zerolab.DB_NAME, sql=f'UPDATE inventory SET amount=20 WHERE id={item_id} AND char_id={char_id}')


def prepare_client_window():
    path = config.CLIENT / 'savedata' / 'OptionInfo.lua'
    text = path.read_bytes()
    for key, value in ((b'WIDTH', b'1024'), (b'HEIGHT', b'768'),
                       (b'OLD_WIDTH', b'1024'), (b'OLD_HEIGHT', b'768'), (b'ISFULLSCREENMODE', b'0')):
        pattern = rb'(OptionInfoList\["' + key + rb'"\]\s*=\s*)\d+'
        text, count = re.subn(pattern, lambda match: match.group(1) + value, text)
        if count != 1:
            raise RuntimeError(f'Could not configure client option {key.decode()}.')
    path.write_bytes(text)


def main():
    if session.clients_running() or session.listening(2350):
        sys.exit('A Ragnarok client or an XKore 1 server is already running.')
    if not all(session.listening(zerolab.PORTS[name]) for name in ('login', 'char', 'map')):
        sys.exit('The Zero lab servers are down.')
    console_dependency.ensure()
    prepare_supplies()
    prepare_client_window()
    portal_source = config.OPENKORE / 'tables' / 'portals.txt'
    if not portal_source.is_file():
        portal_source = config.path('openkore_tree') / 'tables' / 'portals.txt'
    portal_overlay = maya_portals.prepare(portal_source, config.OPENKORE / 'maya-tables' / 'portals.txt')
    files = {target: HELPERS / name for target, name in maya_profile.FILES.items()}
    files['tables/portals.txt'] = portal_overlay
    bot = Bot('wizard', 'xk1-maya', extra_cfg=';'.join(session.XKORE + maya_profile.FIGHT + ['attackAuto 0']),
              files=files, visible=True)
    client = None
    try:
        session.wait_for(lambda: session.listening(2350), 60, 'the X-Kore 1 server')
        config.AUTOLOGIN_LOG.unlink(missing_ok=True)
        client = subprocess.Popen([str(config.CLIENT / 'Ragnarok.exe')], cwd=config.CLIENT,
                                  env=dict(os.environ, __COMPAT_LAYER='RunAsInvoker'))
        bot.wait_in_game(180)
        session.wait_for(lambda: config.AUTOLOGIN_LOG.exists() and 'map mode reached' in config.AUTOLOGIN_LOG.read_text('utf8', 'replace'),
                         60, 'the client map entry')
        layout = subprocess.run([sys.executable, str(HELPERS.parent / 'window_layout.py'), str(bot.proc.pid), str(client.pid)],
                                capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=40)
        if layout.returncode:
            raise RuntimeError(layout.stderr.strip() or 'Unable to arrange the two windows.')
        (bot.root / 'session.json').write_text(json.dumps({'bot_pid': bot.proc.pid, 'client_pid': client.pid}), encoding='utf8')
        print(layout.stdout.strip())
        print('Recording session ready; combat and route are paused.')
        print('Run directory:', bot.root)
    except Exception:
        bot.stop()
        if client and client.poll() is None:
            client.terminate()
        raise


if __name__ == '__main__':
    main()
