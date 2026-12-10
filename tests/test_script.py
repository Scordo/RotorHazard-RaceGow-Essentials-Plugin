"""Checks on the Run page script that can be made without a browser."""
import re
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / 'custom_plugins' / 'racegow_essentials'
          / 'static' / 'racegow_essentials.js')
# Chrome only gives a media session (headset buttons) to clips longer than this
CHROME_MIN_MEDIA_SECONDS = 5


class SilentClipTest(unittest.TestCase):

    def test_silent_clip_is_long_enough_for_chrome_on_android(self):
        source = SCRIPT.read_text(encoding='utf-8')
        match = re.search(r'var SAMPLE_RATE = (\d+), CLIP_SECONDS = (\d+);', source)
        self.assertIsNotNone(match, 'silent clip length not found in the script')
        self.assertGreater(int(match.group(2)), CHROME_MIN_MEDIA_SECONDS)


if __name__ == '__main__':
    unittest.main()
