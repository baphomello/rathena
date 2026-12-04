"""Integration checks for the local Ant Hell memorial.

Run against the isolated, running Zero lab. The GM is used as a test player;
the recording Wizard is not changed by these checks.
"""
import re
import time
import unittest
import uuid

import config
import zerolab
from bots import Bot, STATE


NPCS = r'''eval Log::message("LAB_NPCS " . join(';', map { ($_->{name} // '') . ':' . $_->{pos}{x} . ',' . $_->{pos}{y} } @{$npcsList->getItems}) . "\n")'''
REWARDS = r'''eval Log::message("LAB_REWARDS " . join(',', map { my $item = $char->inventory->getByNameID($_); $item ? $item->{amount} : 0 } (756, 991, 985)) . "\n")'''


class MayaMemorialTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = config.database()
        row = cls.db.run(database=zerolab.DB_NAME, sql="SELECT char_id,online,party_id FROM `char` WHERE name='ZeroGM'").strip().split('\t')
        if len(row) != 3 or row[1:] != ['0', '0']:
            raise RuntimeError('ZeroGM must be offline and not in a party')
        cls.char_id = int(row[0])
        cls.old_rewards = cls.db.run(database=zerolab.DB_NAME, sql=f'SELECT id,amount FROM inventory WHERE char_id={cls.char_id} AND nameid IN (756,991,985)').strip()
        cls.old_basic = cls.db.run(database=zerolab.DB_NAME, sql=f'SELECT lv,flag FROM skill WHERE char_id={cls.char_id} AND id=1').strip()
        cls.db.run(database=zerolab.DB_NAME, sql=f'INSERT INTO skill (char_id,id,lv,flag) VALUES ({cls.char_id},1,9,0) ON DUPLICATE KEY UPDATE lv=9,flag=0')
        cls.gm = Bot('gm', 'maya-test-' + uuid.uuid4().hex[:8])
        cls.created_party = False
        try:
            cls.gm.wait_in_game()
            cls.gm.send('c @monsterignore', 'c @heal', wait=1)
        except Exception:
            cls.gm.stop()
            cls.restore_basic()
            raise

    @classmethod
    def tearDownClass(cls):
        if cls.created_party:
            cls.gm.send('c @mayareset', wait=1)
            cls.gm.send('party leave', wait=1)
        cls.gm.stop()
        cls.restore_rewards()
        cls.restore_basic()

    @classmethod
    def restore_rewards(cls):
        old = [tuple(map(int, line.split('\t'))) for line in cls.old_rewards.splitlines()]
        ids = ','.join(str(row[0]) for row in old)
        predicate = f' AND id NOT IN ({ids})' if ids else ''
        sql = f'DELETE FROM inventory WHERE char_id={cls.char_id} AND nameid IN (756,991,985){predicate};'
        sql += ''.join(f'UPDATE inventory SET amount={amount} WHERE id={row_id} AND char_id={cls.char_id};' for row_id, amount in old)
        cls.db.run(database=zerolab.DB_NAME, sql=sql)

    @classmethod
    def restore_basic(cls):
        if cls.old_basic:
            level, flag = (int(v) for v in cls.old_basic.split('\t'))
            sql = f'UPDATE skill SET lv={level},flag={flag} WHERE char_id={cls.char_id} AND id=1'
        else:
            sql = f'DELETE FROM skill WHERE char_id={cls.char_id} AND id=1'
        cls.db.run(database=zerolab.DB_NAME, sql=sql)

    def test_memorial_guide_is_available_at_east_prontera(self):
        self.gm.send('c @warp prt_fild06 37 197', wait=4)
        states = self.gm.grab(STATE, r'STATE ([^\r\n]+)')
        self.assertTrue(states and 'map=prt_fild06 ' in states[-1], states)
        npcs = self.gm.grab(NPCS, r'LAB_NPCS ([^\r\n]*)', wait=2)
        self.assertTrue(npcs and re.search(r'Memorial Association[^;]*:37,197', npcs[-1]), npcs)

    def enter_hard(self):
        if self.created_party:
            self.gm.send('c @mayareset', wait=1)
        self.gm.send('c @warp prt_fild06 37 197', wait=3)
        if not self.created_party:
            self.gm.send('party create MayaTest' + uuid.uuid4().hex[:4], wait=2)
            type(self).created_party = True
        mark = len(self.gm.text())
        self.gm.send('talknpc 37 197 r0', wait=4)
        self.assertIn('memorial is ready', self.gm.text()[mark:].lower())
        self.gm.send('move 42 197', wait=5)
        states = self.gm.grab(STATE, r'STATE ([^\r\n]+)', wait=2)
        self.assertTrue(states and 'map=1@ant01 pos=35,263 ' in states[-1], states)
        self.assertIn('Hard Difficulty', self.gm.text()[mark:])
        self.gm.send('talk resp 1', wait=2)
        self.assertIn('hard difficulty active', self.gm.text()[mark:].lower())

    def info(self):
        matches = self.gm.grab('c @mayainfo', r'MAYA phase=(\d+) vents=(\d+) boss=(\d+)', wait=1)
        self.assertTrue(matches, 'the memorial status command did not respond')
        return tuple(int(v) for v in matches[-1])

    def engage_maya(self):
        self.gm.send('c @monsterignore', 'c @jump 255 36', wait=2)
        mark = len(self.gm.text())
        self.gm.send('conf attackUseWeapon 1', 'a 0', wait=1)
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if re.search(r'\[(?:attackMon|attacked|attackedMiss)\][^\r\n]*Maya', self.gm.text()[mark:]):
                break
            time.sleep(.5)
        self.gm.send('as', wait=1)
        self.assertRegex(self.gm.text()[mark:], r'\[(?:attackMon|attacked|attackedMiss)\][^\r\n]*Maya')
        return mark

    def test_party_can_reserve_enter_and_choose_hard(self):
        self.enter_hard()
        npcs = self.gm.grab(NPCS, r'LAB_NPCS ([^\r\n]*)', wait=2)
        self.assertTrue(npcs and 'Ant Hell Sign' in npcs[-1], npcs)
        flags = self.gm.grab('c @mayamap', r'MAYA noexp=(\d+),(\d+)', wait=1)
        self.assertTrue(flags and flags[-1] == ('1', '1'), flags)

    def test_hard_populates_the_memorial_insects_with_auras(self):
        self.enter_hard()
        result = self.gm.grab('c @mayacensus', r'MAYA mobs=(\d+),(\d+),(\d+),(\d+) auras=(\d+),(\d+)', wait=2)
        self.assertTrue(result, 'the memorial census did not respond')
        self.assertEqual(tuple(map(int, result[-1])), (6, 6, 6, 6, 12, 12))

    def test_vent_counts_once_and_does_not_wake_the_boss(self):
        self.enter_hard()
        self.assertEqual(self.info(), (1, 0, 0))
        self.gm.send('c @jump 100 248', wait=2)
        self.assertEqual(self.info(), (1, 1, 0))
        self.gm.send('c @jump 70 220', wait=1)
        self.gm.send('c @jump 100 248', wait=2)
        self.assertEqual(self.info(), (1, 1, 0))

    def test_five_distinct_vents_wake_one_maya_after_delay(self):
        self.enter_hard()
        for count, (x, y) in enumerate(((100, 248), (85, 102), (177, 32), (256, 230)), 1):
            self.gm.send(f'c @jump {x} {y}', wait=1)
            self.assertEqual(self.info(), (1, count, 0))
        self.gm.send('c @jump 250 40', wait=1)
        self.assertEqual(self.info(), (2, 5, 0))
        time.sleep(11)
        self.assertEqual(self.info(), (3, 5, 1))
        stats = self.gm.grab('c @mayastats', r'MAYA hp=(\d+)/(\d+) hit=(\d+) view=(\d+)')
        self.assertTrue(stats, 'the boss stats command did not respond')
        self.assertEqual((int(stats[-1][1]), int(stats[-1][3])), (2200000, 1147))

    def test_walk_between_vents_without_teleporting(self):
        self.enter_hard()
        self.gm.send('c @speed 150', wait=1)
        for count, (x, y) in enumerate(((100, 248), (85, 102), (177, 32), (256, 230), (250, 40)), 1):
            self.gm.send(f'move {x} {y}', wait=1)
            deadline = time.monotonic() + 180
            last_position, last_progress = None, time.monotonic()
            while time.monotonic() < deadline:
                if self.info()[1] >= count:
                    break
                states = self.gm.grab(STATE, r'STATE job=[^\r\n]+', wait=1)
                position = re.search(r'map=1@ant01 pos=(\d+),(\d+)', states[-1]) if states else None
                current = position.groups() if position else None
                if current != last_position:
                    last_position, last_progress = current, time.monotonic()
                elif time.monotonic() - last_progress > 8:
                    self.gm.send(f'move {x} {y}', wait=1)
                    last_progress = time.monotonic()
            else:
                self.fail(f'could not walk to vent {count} at {x},{y}: {states[-1:]!r}')
            self.assertEqual(self.info()[1], count)

    def test_victory_opens_one_reward_and_an_exit(self):
        self.enter_hard()
        for x, y in ((100, 248), (85, 102), (177, 32), (256, 230), (250, 40)):
            self.gm.send(f'c @jump {x} {y}', wait=1)
        time.sleep(11)
        self.assertEqual(self.info(), (3, 5, 1))
        self.gm.send('c @killmonster', wait=3)
        self.assertEqual(self.info(), (4, 5, 0))
        self.gm.send('c @jump 256 37', wait=2)
        npcs = self.gm.grab(NPCS, r'LAB_NPCS ([^\r\n]*)', wait=2)
        self.assertTrue(npcs and 'Treasure' in npcs[-1] and 'Return' in npcs[-1], npcs)
        before = self.gm.grab(REWARDS, r'LAB_REWARDS (\d+),(\d+),(\d+)')[-1]
        self.gm.send('talknpc 255 36', wait=3)
        after = self.gm.grab(REWARDS, r'LAB_REWARDS (\d+),(\d+),(\d+)')[-1]
        self.assertEqual(tuple(map(int, after)), tuple(int(n) + 1 for n in before))
        self.gm.send('talknpc 255 36', wait=2)
        again = self.gm.grab(REWARDS, r'LAB_REWARDS (\d+),(\d+),(\d+)')[-1]
        self.assertEqual(again, after)
        self.gm.send('talknpc 257 38 r1', wait=4)
        states = self.gm.grab(STATE, r'STATE ([^\r\n]+)', wait=2)
        self.assertTrue(states and 'map=prt_fild06 ' in states[-1], states)

    def test_maya_uses_silence_and_announces_weakening(self):
        self.enter_hard()
        for x, y in ((100, 248), (85, 102), (177, 32), (256, 230), (250, 40)):
            self.gm.send(f'c @jump {x} {y}', wait=1)
        time.sleep(11)
        self.assertEqual(self.info(), (3, 5, 1))
        mark = len(self.gm.text())
        self.gm.send('c @mayaprobe', wait=2)
        self.assertIn('MAYA probe ready', self.gm.text()[mark:])
        try:
            mark = self.engage_maya()
            deadline = time.monotonic() + 55
            while time.monotonic() < deadline:
                recent = self.gm.text()[mark:].lower()
                if re.search(r'wide\s*silence', recent) and 'weakened for about 10 seconds' in recent:
                    break
                time.sleep(1)
            self.assertRegex(self.gm.text()[mark:].lower(), r'wide\s*silence')
            self.assertIn('weakened for about 10 seconds', self.gm.text()[mark:].lower())
        finally:
            self.gm.send('c @monsterignore', 'c @mayaprobeend', wait=1)

    def test_maya_casts_grand_cross_of_darkness(self):
        self.enter_hard()
        for x, y in ((100, 248), (85, 102), (177, 32), (256, 230), (250, 40)):
            self.gm.send(f'c @jump {x} {y}', wait=1)
        time.sleep(11)
        self.assertEqual(self.info(), (3, 5, 1))
        self.gm.send('c @mayaprobe', wait=2)
        try:
            mark = self.engage_maya()
            deadline = time.monotonic() + 45
            pattern = r'monster maya[^\r\n]*uses[^\r\n]*(?:grand.*dark|dark.*grand)'
            while time.monotonic() < deadline and not re.search(pattern, self.gm.text()[mark:], re.I):
                time.sleep(1)
            self.assertRegex(self.gm.text()[mark:].lower(), pattern)
            damage_pattern = r'Monster Maya[^\r\n]*uses Granddarkness[^\r\n]*on you \(Dmg: (\d+)\)'
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline and not re.search(damage_pattern, self.gm.text()[mark:], re.I):
                time.sleep(.5)
            damage = re.search(damage_pattern, self.gm.text()[mark:], re.I)
            self.assertIsNotNone(damage, 'Grand Cross did not damage the test character')
            self.assertTrue(300 <= int(damage.group(1)) <= 1200, damage.group(1))
        finally:
            self.gm.send('c @monsterignore', 'c @mayaprobeend', wait=1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
