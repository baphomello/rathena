"""Integration check for two party instances and a disconnected player."""
import re
import time
import unittest
import uuid

import config
import zerolab
from bots import Bot, STATE
import test_maya_memorial


class MayaIsolationTest(unittest.TestCase):
    def test_party_progress_is_isolated_and_survives_reconnect(self):
        db = config.database()
        row = db.run(database=zerolab.DB_NAME, sql="SELECT char_id,party_id,online,last_map,last_x,last_y FROM `char` WHERE name='ZeroWizard'").strip().split('\t')
        self.assertEqual(len(row), 6)
        char_id, party, online, old_map, old_x, old_y = row
        self.assertEqual(online, '0')
        self.assertNotEqual(party, '0')
        char_id, party, old_x, old_y = map(int, (char_id, party, old_x, old_y))
        self.assertRegex(old_map, r'^[A-Za-z0-9_@-]+$')
        fixture = test_maya_memorial.MayaMemorialTest('runTest')
        fixture.setUpClass()
        wizard = None
        created = False
        try:
            def party_info():
                values = fixture.gm.grab(f'c @mayaparty {party}', r'MAYA party=(\d+) instance=(\d+) phase=(\d+) vents=(\d+)', wait=2)
                self.assertTrue(values, 'party instance information was not returned')
                return tuple(map(int, values[-1]))

            self.assertEqual(party_info()[1], 0, 'the Wizard already has a Maya instance')
            wizard = Bot('wizard', 'maya-isolation-' + uuid.uuid4().hex[:8])
            wizard.wait_in_game()
            fixture.gm.send('c @warp prt_fild06 37 197', 'c @recall ZeroWizard', wait=3)
            mark = len(wizard.text())
            wizard.send('talknpc 37 197 r0', wait=4)
            self.assertIn('memorial is ready', wizard.text()[mark:].lower())
            created = True
            first_instance = party_info()[1]
            self.assertNotEqual(first_instance, 0)
            fixture.enter_hard()
            wizard.send('move 42 197', wait=5)
            wizard.send('talk resp 1', wait=3)
            self.assertIn('hard difficulty active', wizard.text()[mark:].lower())
            fixture.gm.send('c @jump 100 248', wait=2)
            self.assertEqual(fixture.info(), (1, 1, 0))
            self.assertEqual(party_info()[2:], (1, 0))
            mark = len(wizard.text())
            wizard.send('move 100 248', wait=1)
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline and 'Geysers sealed: 1/5.' not in wizard.text()[mark:]:
                time.sleep(1)
            self.assertIn('Geysers sealed: 1/5.', wizard.text()[mark:])
            self.assertEqual(party_info()[2:], (1, 1))
            self.assertEqual(fixture.info(), (1, 1, 0))
            wizard.stop()
            wizard = Bot('wizard', 'maya-reconnect-' + uuid.uuid4().hex[:8])
            wizard.wait_in_game()
            self.assertEqual(party_info()[1:], (first_instance, 1, 1))
            states = wizard.grab(STATE, r'STATE job=[^\r\n]+', wait=2)
            self.assertTrue(states and ('map=1@ant01 ' in states[-1] or 'map=prt_fild06 ' in states[-1]), states)
        finally:
            if wizard:
                wizard.stop()
            if created:
                fixture.gm.send(f'c @mayacleanup {party}', wait=2)
            fixture.tearDownClass()
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if db.run(database=zerolab.DB_NAME, sql=f'SELECT online FROM `char` WHERE char_id={char_id}').strip() == '0':
                    break
                time.sleep(.2)
            else:
                raise RuntimeError('ZeroWizard did not go offline; its position was not restored')
            db.run(database=zerolab.DB_NAME, sql=f"UPDATE `char` SET last_map='{old_map}',last_x={old_x},last_y={old_y} WHERE char_id={char_id} AND online=0")


if __name__ == '__main__':
    unittest.main(verbosity=2)
