import io
import runpy
import unittest
from contextlib import chdir, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from icalendar import Calendar


class UpdateTest(unittest.TestCase):
    def test_optional_coordinates(self):
        venues = [
            {'lat': 'nan', 'long': 'nan'},
            {'lat': '48.6239983', 'long': float('nan')},
            {'lat': 'inf', 'long': 5},
            {'lat': 91, 'long': 0},
            {'lat': 0, 'long': -181},
            {'lat': '', 'long': 8},
            {},
            {'lat': 0, 'long': '-1.25'},
            {'lat': '48.5', 'long': 0},
        ]
        events = [
            dict(id=str(i), title='Jam', desc='', all_day=1, start='2026-05-02',
                 end='2026-05-03', organizer=dict(email='', name='', phone='', website=''),
                 venue=dict(address='Park', **venue), categories=[])
            for i, venue in enumerate(venues)
        ]
        with TemporaryDirectory() as out, patch('requests.get') as get:
            get.return_value.json.return_value = dict(events=events, categories=[])
            with chdir(Path(__file__).resolve().parent), redirect_stdout(io.StringIO()), \
                    patch('sys.argv', ['update.py', out, 'test', 'https://example.invalid']):
                runpy.run_path('update.py')
            result = Calendar.from_ical((Path(out) / 'all.ics').read_bytes()).walk('VEVENT')

        self.assertEqual([str(event['UID']) for event in result], [e['id'] for e in events])
        self.assertTrue(all('GEO' not in event for event in result[:-2]))
        points = [event['GEO'] for event in result[-2:]]
        self.assertEqual([(p.latitude, p.longitude) for p in points], [(0, -1.25), (48.5, 0)])
