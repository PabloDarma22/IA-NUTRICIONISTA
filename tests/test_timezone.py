import sys
import unittest
from pathlib import Path
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'nutritionist'))
from dates import on_day

class TimezoneTests(unittest.TestCase):
    def test_local_midnight_boundaries(self):
        day = datetime(2026,12,8)
        for instant, expected in [
            ('2026-12-08T02:59:59.999999Z', False),
            ('2026-12-08T03:00:00Z', True),
            ('2026-12-09T02:59:59.999999Z', True),
            ('2026-12-09T03:00:00Z', False),
            ('2026-12-08T23:00:00-03:00', True),
            ('2026-12-08T12:00:00', False),
        ]:
            with self.subTest(instant=instant):
                self.assertEqual(expected,on_day(instant,day))
