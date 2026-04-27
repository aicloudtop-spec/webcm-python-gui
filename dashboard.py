#!/usr/bin/env python3
"""Flask dashboard for WebContentMonitor (Python version)
Provides a lightweight UI to view change logs, current config, and control the monitor.
"""

import os
import json
from pathlib import Path
from flask import Flask, render_template_string, redirect, url_for, request
import subprocess

app = Flask(__name__)

WEB_CM_DIR = Path.home() / ".webcm"
CONFIG_PATH = WEB_CM_DIR / "config.json"
CHANGE_LOG = WEB_CM_DIR / "changes.log"

def load_config():
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH) as f:
            return json.load(f)
    return {}

def read_changes(limit=20):
    if not CHANGE_LOG.exists():
        return []
    with open(CHANGE_LOG) as f:
        lines = f.read().strip().splitlines()
        # newest last, reverse for display
        entries = []
        for line in reversed(lines[-limit:]):
            try:
                ts, level, url, msg = line.split(';', 3)
                entries.append({"ts": ts, "level": level, "url": url, "msg": msg})
            except ValueError:
                continue
        return entries

@app.route('/')
def index():
    cfg = load_config()
    changes = read_changes()
    return render_template_string('''
<!doctype html>
<title>WebCM Python Dashboard</title>
<h1>WebCM – Python Monitor</h1>
<h2>Configuration</h2>
<pre>{{ cfg | tojson(indent=2) }}</pre>
<h2>Recent Changes ({{ changes|length }})</h2>
<table border="1" cellpadding="4">
<tr><th>Timestamp</th><th>URL</th><th>Level</th><th>Message</th></tr>
{% for e in changes %}
<tr>
<td>{{ e.ts }}</td><td>{{ e.url }}</td><td>{{ e.level }}</td><td>{{ e.msg }}</td>
</tr>
{% endfor %}
</table>
<p><a href="{{ url_for('restart') }}">Restart Monitor</a> | <a href="{{ url_for('stop') }}">Stop Monitor</a></p>
''', cfg=cfg, changes=changes)

@app.route('/restart')
def restart():
    # Restart the systemd service if available, otherwise just launch monitor in background
    try:
        subprocess.run(['systemctl', 'restart', 'webcm-monitor'], check=False)
    except Exception:
        # fallback: run monitor in background (detached)
        subprocess.Popen(['nohup', 'python', str(Path(__file__).parent / 'webcm_monitor.py'), '&'], stdout=open(os.devnull, 'w'), stderr=subprocess.STDOUT)
    return redirect(url_for('index'))

@app.route('/stop')
def stop():
    try:
        subprocess.run(['systemctl', 'stop', 'webcm-monitor'], check=False)
    except Exception:
        pass
    return redirect(url_for('index'))

if __name__ == '__main__':
    # Run on port 8080 for consistency with Bash version
    app.run(host='0.0.0.0', port=8080, debug=False)
