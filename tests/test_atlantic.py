import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import atlantic
from profiles import write_page
from import_atlantic import value


class AtlanticTests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(value('1,211'), 1211)
        self.assertEqual(value('0'), 0)
        self.assertIsNone(value('N/A'))
        with self.assertRaises(ValueError):
            value('*')

    def test_stations_and_export(self):
        with tempfile.TemporaryDirectory() as root:
            stage = Path(root)
            atlantic.publish(stage, '/salmonlines/', write_page)
            html = (stage/'atlantic/index.html').read_text()
            self.assertEqual(html.count('<details class="station"'), 36)
            self.assertEqual(html.count('No published October counts'), 2)
            self.assertIn('moved upstream', html)
            with (stage/'atlantic/counts.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 16*16*2 + 20*5)
            sackville = [r['fish'] for r in rows if 'Sackville' in r['station'] and r['year_or_average']=='2026']
            self.assertEqual(sackville, ['4','16'])
            self.assertTrue(any(r['fish']=='0' for r in rows))
            self.assertTrue(any(r['fish']=='' for r in rows))
            sandhill = [r for r in rows if 'Sandhill' in r['station']]
            self.assertEqual(sandhill[0]['through'], 'August 28')
            self.assertEqual(sandhill[0]['fish'], '6811')
            self.assertIn('2019–25 mean', [r['year_or_average'] for r in sandhill])
