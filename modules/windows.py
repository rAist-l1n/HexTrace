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
                         action='Login failed' if code == '4625' else 'Login succeeded'))
    return rows


def collect():
    if platform.system() != 'Windows':
        raise RuntimeError('Live collection requires Windows.')
    try:
        result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive',
                                 '-Command', QUERY], capture_output=True,
                                encoding='utf-8-sig', timeout=8, check=True)
        return parse(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError, ElementTree.ParseError,
            AttributeError, TypeError) as exc:
        raise RuntimeError('Collection failed. Check PowerShell and Security log read access.') from exc
