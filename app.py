from flask import Flask, render_template
from modules.sentinel import scenario, detect

app = Flask(__name__)


@app.get("/")
def dashboard():
    events = scenario()
    alerts = detect(events)
    return render_template("index.html", events=events, alerts=alerts,
                           failures=sum(e["action"] == "Login failed" for e in events),
                           hosts=len({e["host"] for e in events}))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
