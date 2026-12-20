import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from app import app
from modules.windows import parse

XML = """<Event xmlns="urn:test"><System><EventID>4625</EventID>
<EventRecordID>12</EventRecordID><Computer>lab</Computer>
<TimeCreated SystemTime="2026-12-20T09:01:00.1234567Z"/></System>
<EventData><Data Name="TargetUserName">alex</Data>
<Data Name="IpAddress">192.0.2.1</Data></EventData></Event>"""


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        config = patch.dict(app.config, DB=Path(temp.name)/'test.sqlite')
        config.start()
        self.addCleanup(config.stop)
        self.client = app.test_client()

    def fetch(self, mode):
        return self.client.post('/api/'+mode, headers={'X-HexTrace':'local'}).get_json()

    def test_demo(self):
        self.fetch('demo')
        result = self.fetch('demo')
        self.assertEqual(len(result['events']),30)
        self.assertEqual(len(result['alerts'][0]),6)

    def test_windows(self):
        rows = parse(XML+XML.replace('4625','4624').replace('12</EventRecord','13</EventRecord'))
        self.assertEqual(rows[1]['action'],'Login succeeded')
        self.assertEqual(rows[0]['source'],'192.0.2.1')
        self.fetch('demo')
        with patch('app.collect',return_value=rows):
            self.fetch('live')
            self.assertEqual(len(self.fetch('live')['events']),2)
        with patch('app.collect',side_effect=RuntimeError('offline')):
            result = self.fetch('live')
            self.assertIn('offline',result['warning'])
            self.assertEqual(len(result['events']),2)

    def test_header(self):
        self.assertEqual(self.client.post('/api/live').status_code,400)

    def test_local_logon(self):
        from modules.sentinel import scenario
        rows = scenario()[21:27]
        for i, row in enumerate(rows):
            row.update(source='-', record=i, domain='LAB', logon_type='2',
                       event_id='4624' if i == 5 else '4625')
        with patch('app.collect', return_value=rows):
            r = self.fetch('live')
            self.assertEqual(len(r['alerts']), 1)
            self.assertEqual(r['excluded'], 0)
            self.assertEqual(self.fetch('live')['events'][0]['domain'], 'LAB')

    def test_unknown_source(self):
        from app import eligible
        row = dict(user='alex', host='lab', source='-')
        self.assertFalse(eligible(row))
        self.assertFalse(eligible(dict(row, logon_type='3')))
        self.assertTrue(eligible(dict(row, logon_type='7')))

    def test_headers(self):
        h = self.client.get('/').headers
        self.assertEqual(h['Cache-Control'], 'no-store')
        self.assertIn("frame-ancestors 'none'", h['Content-Security-Policy'])

    def test_windows_metadata(self):
        xml = XML.replace('</EventData>', '<Data Name="LogonType">11</Data></EventData>')
        row = parse(xml)[0]
        self.assertEqual(row['event_id'], '4625')
        self.assertEqual(row['logon_type'], '11')

    def test_pulse(self):
        p = self.fetch('demo')['pulse']
        self.assertTrue(p['cores'])
        self.assertGreater(p['processes'], 0)
        self.assertGreater(p['uptime'], 0)
