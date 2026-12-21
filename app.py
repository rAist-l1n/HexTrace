from modules.processes import snapshot
import json
from modules.pulse import sample
from contextlib import closing
from pathlib import Path
import sqlite3
from datetime import datetime
import psutil
from flask import Flask, render_template, request, abort
from modules.sentinel import scenario, detect
from modules.windows import collect

app = Flask(__name__)
app.config.update(DB=Path(app.instance_path) / 'events.sqlite', TRUSTED_HOSTS=['localhost','127.0.0.1'])


@app.after_request
def harden(response):
    response.headers.update({
        'Cache-Control': 'no-store',
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'Referrer-Policy': 'no-referrer',
        'Content-Security-Policy': "default-src 'self'; object-src 'none'; "
                                   "frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    })
    return response


def eligible(row):
    if row['user'] == '-' or row['host'] == '-':
        return False
    return row['source'] != '-' or row.get('logon_type') in ('2', '7', '11')


def history(mode, events):
    path = Path(app.config['DB'])
    path.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS events(
            mode TEXT, time TEXT, record INTEGER, host TEXT, source TEXT,
            user TEXT, action TEXT, PRIMARY KEY(mode,time,record,host))""")
        # Side table keeps the seven-column v0.2.0 database usable on rollback.
        db.execute("""CREATE TABLE IF NOT EXISTS event_details(
                   mode TEXT, time TEXT, record INTEGER, host TEXT, details TEXT NOT NULL,
                   PRIMARY KEY(mode,time,record,host))""")
        db.execute("""CREATE TRIGGER IF NOT EXISTS clean_details AFTER DELETE ON events
                   BEGIN DELETE FROM event_details WHERE mode=OLD.mode AND time=OLD.time
                   AND record=OLD.record AND host=OLD.host; END""")
        keys = ('domain', 'logon_type', 'event_id', 'status', 'substatus')
        for i, event in enumerate(events):
            key = mode, event['time'].isoformat(), event.get('record', i), event['host']
            db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?,?)",
                       (*key, event['source'], event['user'], event['action']))
            if 'event_id' in event:
                detail = json.dumps({k: event.get(k, '-') for k in keys})
                db.execute("""INSERT OR IGNORE INTO event_details
                           VALUES(?,?,?,?,?)""", (*key, detail))
        db.execute("""DELETE FROM events WHERE rowid IN (SELECT rowid FROM events
                   WHERE mode=? ORDER BY time DESC, record DESC LIMIT -1 OFFSET 10000)""",(mode,))
        rows = db.execute("""SELECT e.*, d.details FROM events e
            LEFT JOIN event_details d USING(mode,time,record,host) WHERE e.mode=?
            ORDER BY time DESC, record DESC LIMIT 1000""", (mode,))
        result = []
        for row in rows:
            item = dict(row)
            item.update(json.loads(item.pop('details') or '{}'))
            result.append(item)
        return result[::-1]


@app.get('/')
def home():
    return render_template('index.html')


@app.post('/api/processes')
def processes():
    if request.headers.get('X-HexTrace') != 'local':
        abort(400)
    return dict(rows=snapshot())


@app.post('/api/<mode>')
def data(mode):
    if mode not in ('demo','live') or request.headers.get('X-HexTrace') != 'local':
        abort(400)
    message = ''
    try:
        batch = scenario() if mode == 'demo' else collect()
    except RuntimeError as error:
        batch, message = [], str(error) + ' Showing cached records only.'
    rows = history(mode,batch)
    candidates = [dict(e,time=datetime.fromisoformat(e['time'])) for e in rows
                if eligible(e)]
    alerts = [[dict(e,time=e['time'].isoformat()) for e in group] for group in detect(candidates)]
    pulse = sample()
    return dict(pulse=pulse, excluded=len(rows)-len(candidates), events=rows, alerts=alerts, warning=message,
                metrics=dict(CPU=round(sum(pulse['cores']) / max(1, len(pulse['cores'])), 1), RAM=psutil.virtual_memory().percent,
                             Disk=psutil.disk_usage(str(Path(app.config['DB']).parent)).percent))


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
