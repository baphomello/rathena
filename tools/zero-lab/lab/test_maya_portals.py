"""Checks for the Maya-only OpenKore portal table overlay."""
import unittest

from maya_portals import render


BASE = (
    '# Other OpenKore routes are preserved.\n'
    'prontera 289 203 prt_fild06 23 193\n'
    'prt_fild05 373 205 prontera 22 203\n'
    'prt_fild06 23 193 prontera 289 203\n'
)


class MayaPortalsTest(unittest.TestCase):
    def test_overlays_the_lab_arrivals_and_memorial_entrance(self):
        rendered = render(BASE)
        self.assertIn('prontera 289 203 prt_fild06 27 193\n', rendered)
        self.assertIn('prt_fild05 373 205 prontera 26 203\n', rendered)
        self.assertIn('prt_fild06 42 197 prt_fild06 42 197\n', rendered)
        self.assertIn('prt_fild06 23 193 prontera 289 203\n', rendered)
        self.assertIn('# Other OpenKore routes are preserved.\n', rendered)

    def test_existing_lab_adjustments_are_not_duplicated(self):
        rendered = render(BASE)
        self.assertEqual(render(rendered), rendered)
        self.assertEqual(rendered.count('prt_fild06 42 197 prt_fild06 42 197'), 1)

    def test_missing_or_ambiguous_base_route_is_reported(self):
        with self.assertRaisesRegex(ValueError, 'prontera 289 203'):
            render(BASE.replace('prontera 289 203 prt_fild06 23 193\n', ''))
        with self.assertRaisesRegex(ValueError, 'prontera 289 203'):
            render(BASE + 'prontera 289 203 prt_fild06 24 193\n')


if __name__ == '__main__':
    unittest.main()
