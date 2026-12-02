import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from profiles import MEASURES, number
from survey_strips import plot, survey_strips


class SurveyStripTests(unittest.TestCase):
    def test_zero_blank_and_missing_year_have_distinct_marks(self):
        markup = plot([0, None, 'absent', 500], 1000, 'adult')
        self.assertIn('class="strip-zeros" d="M1 45h8"', markup)
        self.assertIn('fill="url(#blank-adult)" d="M10 0h10v48H10z"', markup)
        self.assertIn('fill="url(#absent-adult)" d="M20 0h10v48H20z"', markup)
        self.assertIn('class="strip-bars" d="M31 41v-20.0000h8V41z"', markup)

    def test_source_years_and_method_text_including_a_missing_year(self):
        rows = [[2019, None, 12, None, None, 1, 1], [2021, 0, 0, 0, 0, 0, 0]]
        source = {'presence': ['', 'PRESENT'], 'methods': ['', '</script>']}
        html = survey_strips(rows, MEASURES, source, 'A & B', number)
        self.assertIn('A &amp; B', html)
        self.assertIn('0–12 fish', html)
        data = re.search(r'id="survey-data">(.*?)</script>', html).group(1)
        self.assertEqual(json.loads(data), [[2019, None, 12, None, None, 'Present', '</script>'],
                                           [2021, 0, 0, 0, 0, 'Unreported', 'Unreported']])
        self.assertNotIn('</script>', data)
        self.assertIn('min="2019" max="2021" value="2021"', html)
        self.assertEqual(html.count('class="strip-value">0'), 4)
