"""Regression cases for virtual-panel monitoring, without booting an image."""
import tempfile
import unittest
from pathlib import Path

from vdev_stress import check_loop, symbols


class StressMonitor(unittest.TestCase):
    def test_short_gestures(self):
        for chunk in (1, 100, 120, 250):
            still = 0
            for _ in range(999 // chunk):
                still = check_loop(still, chunk, False)
            self.assertEqual(check_loop(still, chunk, True), 0)
            with self.assertRaisesRegex(RuntimeError, 'main loop stopped'):
                check_loop(still, chunk, False)

    def test_universal_maps(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / 'Play.ppf'
            for suffix, address in [('k66', 16), ('rt1062', 32)]:
                (image.parent / f'link_{suffix}.map').write_text(
                    f'{address:#x} cfw_app_update\n0x40 cfw_fault\n0x50 cfw_boot_display\n')
            for profile, address in [('play-1.6.0-k66', 16), ('play-1.6.0-rt', 32)]:
                self.assertEqual(symbols(image, profile)['cfw_app_update'], address)
            with self.assertRaisesRegex(ValueError, 'missing'):
                symbols(image, 'playplus-1.3.0')


if __name__ == '__main__':
    unittest.main()
