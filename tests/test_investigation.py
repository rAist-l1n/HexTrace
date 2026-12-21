"""Exercise the published case through the same endpoint as the dashboard."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app import app
from modules.sentinel import detect, scenario


class InvestigationTests(TestCase):
    def test_case_survives_repeated_refresh(self):
        with TemporaryDirectory() as folder, patch.dict(
            app.config, DB=Path(folder) / 'case.sqlite'
        ):
            client = app.test_client()
            for _ in range(2):
                data = client.post('/api/demo', headers={'X-HexTrace': 'local'}).get_json()
                events = data['events']
                self.assertEqual(len(events), 30)
                self.assertEqual(len({e['host'] for e in events}), 4)
                self.assertEqual(sum(e['action'] == 'Login failed' for e in events), 7)
                self.assertEqual(len(data['alerts']), 1)
                evidence = data['alerts'][0]
                self.assertEqual(evidence, [e for e in events if e['host'] == 'vault-01'])
                self.assertEqual({(e['user'], e['source']) for e in evidence},
                                 {('alex', '192.0.2.45')})
                self.assertEqual([e['action'] for e in evidence],
                                 ['Login failed'] * 5 + ['Login succeeded'])
                self.assertEqual(evidence[0]['time'], '2026-12-20T08:03:30')
                self.assertEqual(evidence[-1]['time'], '2026-12-20T08:04:20')

    def test_failures_alone_do_not_trigger(self):
        self.assertEqual(detect(scenario()[21:26]), [])

    def test_success_clears_even_a_short_streak(self):
        rows = scenario()[21:27]
        rows.insert(2, dict(rows[2], action='Login succeeded', time=rows[1]['time']))
        self.assertEqual(detect(rows), [])

    def test_second_success_cannot_reuse_evidence(self):
        rows = scenario()[21:27]
        self.assertEqual(detect(rows + [rows[-1].copy()]), [rows])
