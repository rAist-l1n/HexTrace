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
