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


def history(mode, events):
    path = Path(app.config['DB'])
    path.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS events(
            mode TEXT, time TEXT, record INTEGER, host TEXT, source TEXT,
            user TEXT, action TEXT, PRIMARY KEY(mode,time,record,host))""")
        db.executemany("INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?,?)",
                       [(mode, e['time'].isoformat(), e.get('record', i), e['host'],
                         e['source'], e['user'], e['action']) for i,e in enumerate(events)])
        db.execute("""DELETE FROM events WHERE rowid IN (SELECT rowid FROM events
                   WHERE mode=? ORDER BY time DESC, record DESC LIMIT -1 OFFSET 10000)""",(mode,))
        return [dict(r) for r in db.execute("""SELECT * FROM events WHERE mode=?
            ORDER BY time DESC, record DESC LIMIT 1000""",(mode,))][::-1]


@app.get('/')
def home():
    return render_template('index.html')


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
    eligible = [dict(e,time=datetime.fromisoformat(e['time'])) for e in rows
                if e['source'] != '-' and e['user'] != '-']
    alerts = [[dict(e,time=e['time'].isoformat()) for e in group] for group in detect(eligible)]
    return dict(events=rows, alerts=alerts, warning=message,
                metrics=dict(CPU=psutil.cpu_percent(interval=.1), RAM=psutil.virtual_memory().percent,
                             Disk=psutil.disk_usage(str(Path(app.config['DB']).parent)).percent))


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
