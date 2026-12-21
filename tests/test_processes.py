import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app import app
from modules import processes as monitor


class ProcessTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(monitor._previous, clear=True))
        self.ps = self.enterContext(patch.object(monitor, 'psutil'))
        import psutil
        self.ps.NoSuchProcess = psutil.NoSuchProcess
        self.ps.AccessDenied = psutil.AccessDenied
        self.ps.pids.return_value = [0, 42]
        self.ps.cpu_count.return_value = 2
        self.info = dict(create_time=100, cpu_times=SimpleNamespace(user=1, system=0))
        self.ps.Process.return_value.as_dict.return_value = self.info

    def test_cpu_and_reuse(self):
        with patch('modules.processes.time.monotonic', side_effect=[1, 3, 5, 7]):
            self.assertTrue(monitor.snapshot()[0]['pending'])
            self.info['cpu_times'].user += 1
            self.assertEqual(monitor.snapshot()[0]['cpu'], 25)
            self.assertEqual(monitor.snapshot()[0]['cpu'], 0)
            self.info['create_time'] += 10
            self.assertIsNone(monitor.snapshot()[0]['cpu'])

    def test_exit_and_denied(self):
        self.ps.pids.return_value = [42, 43]
        self.ps.Process.side_effect = [self.ps.NoSuchProcess(42), self.ps.AccessDenied(43)]
        rows = monitor.snapshot()
        self.assertEqual([p['pid'] for p in rows], [43])
        self.assertIsNone(rows[0]['owner'])
        self.assertFalse(rows[0]['pending'])

    def test_route(self):
        client = app.test_client()
        self.assertEqual(client.post('/api/processes').status_code, 400)
        self.ps.pids.assert_not_called()
        response = client.post('/api/processes', headers={'X-HexTrace': 'local'})
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertEqual(set(response.json['rows'][0]),
                         {'name','owner','cpu','memory','age','pending','pid','ppid'})
        self.assertEqual(set(self.ps.Process.return_value.as_dict.call_args.kwargs['attrs']),
                         {'name','username','create_time','cpu_times','memory_info','ppid'})
