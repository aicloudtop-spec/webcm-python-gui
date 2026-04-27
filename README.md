# WebCM – Python Implementation with Flask GUI

A lightweight, self‑hosted VisualPing alternative written in Python. It monitors web pages for changes, logs diffs, and sends notifications via Slack, email, or TMUX. This fork adds a **Flask web dashboard** for an easy graphical interface.

---

## ✨ Features
- Monitor multiple URLs (configurable in `~/.webcm/config.json`).
- Detect changes using content hashing and generate unified diffs.
- Notification channels:
  - Slack webhook
  - Email (SMTP)
  - TMUX (local terminal pop‑up)
- **Flask GUI** (`dashboard.py`) to view:
  - Recent change log
  - Current configuration (pretty‑printed JSON)
  - Service controls (restart/stop)
- Systemd service integration (same as the Bash version) for background execution.

---

## 📦 Installation

```bash
# 1. Clone the repo
git clone https://github.com/aicloudtop-spec/webcm-python-gui.git
cd webcm-python-gui

# 2. Install Python dependencies
pip install requests flask

# 3. Make the monitor executable (optional but handy)
chmod +x webcm_monitor.py dashboard.py

# 4. Run the installer (creates ~/.webcm, default config, and systemd unit)
#    Re‑use the installer from the Bash repo or copy it manually:
#    cp ../webcm/webcm-install.sh . && ./webcm-install.sh

# 5. Start the monitor (systemd will start automatically after install)
#    Or run manually for testing:
python webcm_monitor.py &

# 6. Launch the GUI dashboard
python dashboard.py
```

The dashboard will be available at **http://localhost:8080**.

---

## ⚙️ Configuration

Edit `~/.webcm/config.json` to set URLs, intervals, and notification details. Example:

```json
{
  "poll_interval": 3600,
  "slack_enabled": true,
  "slack_hook_url": "https://hooks.slack.com/services/…",
  "email_enabled": false,
  "urls": {
    "blog": { "url": "https://example.com/blog" },
    "status": "https://status.example.com"
  }
}
```

After editing, restart the service:
```bash
sudo systemctl restart webcm-monitor
```

---

## 🖥️ Using the GUI

- **Home page** (`/`): Shows the current config and the latest 20 change entries.
- **Restart** (`/restart`): Restarts the background monitor (uses systemd if available).
- **Stop** (`/stop`): Stops the monitor.

The UI refreshes each time you navigate back to the home page.

---

## 🛠️ Troubleshooting
| Issue | Fix |
|-------|-----|
| Dashboard not loading | Ensure Flask is installed and the script is running on port 8080.
| No notifications | Verify Slack webhook URL or SMTP credentials in `config.json`.
| Service fails to start | Check `journalctl -u webcm-monitor` for errors; ensure `~/.webcm` exists and is writable.
| Missing `config.json` | Run the installer again; it will create a default config.

---

## 📚 License
MIT – feel free to fork, improve, and share!
