"""State restoration and local-only helpers for the wall-step probe."""
import io
import re
import subprocess
import tarfile
import time

import config
import zerolab

DB = config.database()


def query(sql):
    return DB.run(database=zerolab.DB_NAME, sql=sql).strip()


def snapshot(name):
    row = query(f"SELECT char_id,hp,sp,online,last_map,last_x,last_y FROM `char` WHERE name='{name}'").split()
    if len(row) != 7 or row[3] != '0' or not re.fullmatch(r'[A-Za-z0-9_@-]+', row[4]):
        raise RuntimeError(f'{name} is not an offline lab character: {row}')
    char_id, hp, sp, _, map_name, x, y = row
    gems = query(f'SELECT id,amount FROM inventory WHERE char_id={int(char_id)} AND nameid=717').splitlines()
    return int(char_id), int(hp), int(sp), map_name, int(x), int(y), [tuple(map(int, row.split())) for row in gems]


def restore(record):
    char_id, hp, sp, map_name, x, y, gems = record
    deadline = time.monotonic() + 20
    while query(f'SELECT online FROM `char` WHERE char_id={char_id}') != '0':
        if time.monotonic() >= deadline:
            raise RuntimeError(f'Character {char_id} did not disconnect; its state was not restored.')
        time.sleep(.2)
    sql = f"UPDATE `char` SET hp={hp},sp={sp},last_map='{map_name}',last_x={x},last_y={y} WHERE char_id={char_id} AND online=0;"
    sql += ''.join(f'UPDATE inventory SET amount={amount} WHERE id={item_id} AND char_id={char_id} AND nameid=717;' for item_id, amount in gems)
    query(sql)


def check_peer(pid):
    output = subprocess.check_output(['netstat', '-ano', '-p', 'TCP'], text=True,
                                     creationflags=subprocess.CREATE_NO_WINDOW)
    peers = [cells[2] for line in output.splitlines() if len(cells := line.split()) == 5
             and cells[-1] == str(pid) and cells[3] == 'ESTABLISHED']
    expected = f"127.0.0.1:{zerolab.PORTS['map']}"
    if expected not in peers or any(not peer.startswith('127.0.0.1:') for peer in peers):
        raise RuntimeError('The test bot is not connected exclusively to the local map server.')


def baseline(destination, revision, plugin_repo):
    archive = subprocess.run(['git', 'archive', revision, '--', 'SafetyWall', 'smarterSafetyWall.pl',
                              'smarterSafetyWall.example.txt'], cwd=plugin_repo, check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:') as source:
        source.extractall(destination, filter='data')
