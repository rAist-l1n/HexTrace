import ctypes
from pathlib import Path
import platform
import subprocess
from datetime import datetime, timezone
from xml.etree import ElementTree

QUERY = """
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'Stop'
try {
    Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4624,4625} -MaxEvents 500 |
        ForEach-Object { $_.ToXml() }
} catch {
    if ($_.Exception -is [UnauthorizedAccessException]) { exit 5 }
    if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { exit 1 }
}
"""


def parse(xml):
    rows = []
    for node in ElementTree.fromstring('<log>' + xml + '</log>'):
        system = node.find('{*}System')
        code = system.findtext('{*}EventID')
        if code not in ('4624', '4625'):
            continue
        fields = {d.get('Name'): d.text for d in node.findall('{*}EventData/{*}Data')}
        stamp = system.find('{*}TimeCreated').get('SystemTime')
        when = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
        rows.append(dict(time=when.astimezone(timezone.utc).replace(tzinfo=None),
                         record=int(system.findtext('{*}EventRecordID')),
                         host=system.findtext('{*}Computer') or '-',
                         user=fields.get('TargetUserName') or '-',
                         source=fields.get('IpAddress') or '-',
                         domain=fields.get('TargetDomainName') or '-',
                         logon_type=fields.get('LogonType') or '-',
                         event_id=code, status=fields.get('Status') or '-',
                         substatus=fields.get('SubStatus') or '-',
                         action='Login failed' if code == '4625' else 'Login succeeded'))
    return rows


def powershell_path():
    folder = ctypes.create_unicode_buffer(32768)
    size = ctypes.windll.kernel32.GetSystemDirectoryW(folder, len(folder))
    if not 0 < size < len(folder):
        raise OSError('System directory unavailable')
    return str(Path(folder.value) / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe')


def collect():
    if platform.system() != 'Windows':
        raise RuntimeError('Live collection requires Windows.')
    try:
        result = subprocess.run([powershell_path(), '-NoProfile', '-NonInteractive',
                                 '-Command', QUERY], capture_output=True,
                                encoding='utf-8-sig', timeout=8, check=True)
        return parse(result.stdout)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError('Windows log query timed out after 8 seconds.') from exc
    except subprocess.CalledProcessError as exc:
        if exc.returncode == 5:
            raise RuntimeError('Security log read access denied.') from exc
        raise RuntimeError('Windows Security log query failed.') from exc
    except OSError as exc:
        raise RuntimeError('Unable to start Windows PowerShell.') from exc
    except (ValueError, ElementTree.ParseError, AttributeError, TypeError) as exc:
        raise RuntimeError('Could not parse Windows event data.') from exc
