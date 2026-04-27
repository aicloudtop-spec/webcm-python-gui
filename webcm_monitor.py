#!/usr/bin/env python3
"""
WebContentMonitor - Python implementation
VisualPing alternative for monitoring web page changes
"""

import json
import os
import time
import hashlib
import subprocess
import logging
from datetime import datetime
from pathlib import Path
import requests
import difflib

# Configuration
WEB_CM_DIR = Path.home() / ".webcm"
CONFIG_FILE = WEB_CM_DIR / "config.json"
CHANGES_LOG = WEB_CM_DIR / "changes.log"
CONTENT_DIR = WEB_CM_DIR / "content"

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(WEB_CM_DIR / "monitor.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class WebContentMonitor:
    def __init__(self):
        self.config = self.load_config()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def load_config(self):
        """Load configuration from JSON file"""
        if not CONFIG_FILE.exists():
            logger.error(f"Config file not found: {CONFIG_FILE}")
            return None
            
        with open(CONFIG_FILE) as f:
            return json.load(f)
    
    def get_content_hash(self, url):
        """Fetch URL content and return hash"""
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            content = response.text
            return hashlib.md5(content.encode()).hexdigest(), content
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None, None
    
    def save_content(self, url_id, content):
        """Save content to file"""
        content_file = CONTENT_DIR / f"{url_id}.html"
        with open(content_file, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def load_previous_content(self, url_id):
        """Load previous content from file"""
        content_file = CONTENT_DIR / f"{url_id}.html"
        if content_file.exists():
            with open(content_file, 'r', encoding='utf-8') as f:
                return f.read()
        return None
    
    def log_change(self, url, url_id, change_type, details=""):
        """Log a change event"""
        timestamp = datetime.now().strftime("%Y-%m-%d %T")
        log_entry = f"{timestamp};{change_type};{url};{details}\n"
        
        with open(CHANGES_LOG, 'a') as f:
            f.write(log_entry)
        
        logger.info(f"Change detected: {url} - {change_type}")
        
        # Send notifications
        self.send_notifications(url, url_id, change_type, details)
    
    def send_notifications(self, url, url_id, change_type, details):
        """Send notifications via configured channels"""
        # Slack notification
        if self.config.get('slack_enabled') and self.config.get('slack_hook_url'):
            self.send_slack_notification(url, change_type, details)
        
        # Email notification
        if self.config.get('email_enabled'):
            self.send_email_notification(url, change_type, details)
        
        # TMUX notification (local)
        self.send_tmux_notification(url, change_type)
    
    def send_slack_notification(self, url, change_type, details):
        """Send Slack notification"""
        try:
            import urllib.request
            import json
            
            message = f"[{change_type}] WebCM Alert\nURL: {url}\nDetails: {details}"
            payload = json.dumps({"text": message}).encode()
            
            req = urllib.request.Request(
                self.config['slack_hook_url'],
                data=payload,
                headers={'Content-Type': 'application/json'}
            )
            
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    logger.info("Slack notification sent")
        except Exception as e:
            logger.error(f"Failed to send Slack notification: {e}")
    
    def send_email_notification(self, url, change_type, details):
        """Send email notification"""
        try:
            import smtplib
            from email.message import EmailMessage
            
            msg = EmailMessage()
            msg.set_content(f"URL: {url}\nChange Type: {change_type}\nDetails: {details}")
            msg['Subject'] = f"WebCM Alert: {change_type}"
            msg['From'] = self.config.get('email_user', 'webcm@localhost')
            msg['To'] = self.config.get('email_user', 'admin@localhost')
            
            with smtplib.SMTP(self.config.get('email_smtp', 'localhost')) as server:
                if self.config.get('email_pass'):
                    server.starttls()
                    server.login(self.config['email_user'], self.config['email_pass'])
                server.send_message(msg)
                logger.info("Email notification sent")
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
    
    def send_tmux_notification(self, url, change_type):
        """Send TMUX notification"""
        try:
            subprocess.run([
                'tmux', 'new-session', '-d', '-s', 'webcm-notify',
                f'echo "ALERT: {change_type} - {url}"'
            ], check=False)
        except Exception as e:
            logger.debug(f"TMUX notification failed: {e}")
    
    def check_url(self, url_id, url):
        """Check a single URL for changes"""
        logger.info(f"Checking {url_id}: {url}")
        
        # Get current content
        current_hash, current_content = self.get_content_hash(url)
        if current_hash is None:
            self.log_change(url, url_id, "ERROR", "Failed to fetch content")
            return
        
        # Load previous content
        previous_content = self.load_previous_content(url_id)
        
        if previous_content is None:
            # First run
            self.save_content(url_id, current_content)
            self.log_change(url, url_id, "NEW", "Initial snapshot created")
            return
        
        # Compare content
        if current_content != previous_content:
            # Content changed
            self.save_content(url_id, current_content)
            
            # Generate diff
            diff = list(difflib.unified_diff(
                previous_content.splitlines(),
                current_content.splitlines(),
                fromfile='Previous',
                tofile='Current',
                lineterm=''
            ))
            
            diff_summary = f"Changed lines: {len(diff)}"
            self.log_change(url, url_id, "CHANGED", diff_summary)
            
            # Save diff to file
            diff_file = WEB_CM_DIR / f"diffs/{url_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.diff"
            diff_file.parent.mkdir(exist_ok=True)
            with open(diff_file, 'w') as f:
                f.write('\n'.join(diff))
        else:
            logger.info(f"No changes detected for {url_id}")
    
    def run(self):
        """Main monitoring loop"""
        if not self.config:
            logger.error("No valid configuration. Exiting.")
            return
        
        logger.info("Starting WebContentMonitor...")
        
        urls = self.config.get('urls', {})
        if not urls:
            logger.warning("No URLs configured for monitoring")
            return
        
        poll_interval = self.config.get('poll_interval', 3600)
        
        while True:
            for url_id, url_config in urls.items():
                if isinstance(url_config, dict):
                    url = url_config.get('url')
                else:
                    url = url_config
                
                if url:
                    self.check_url(url_id, url)
            
            logger.info(f"Sleeping for {poll_interval} seconds...")
            time.sleep(poll_interval)


def main():
    # Ensure directories exist
    WEB_CM_DIR.mkdir(exist_ok=True)
    CONTENT_DIR.mkdir(exist_ok=True)
    (WEB_CM_DIR / "diffs").mkdir(exist_ok=True)
    (WEB_CM_DIR / "logs").mkdir(exist_ok=True)
    
    # Create default config if not exists
    if not CONFIG_FILE.exists():
        default_config = {
            "poll_interval": 3600,
            "slack_enabled": False,
            "slack_hook_url": "https://hooks.slack.com/services/YOUR/SLACK/HOOK",
            "email_enabled": False,
            "email_user": "user@example.com",
            "email_pass": "password",
            "email_smtp": "smtp.example.com",
            "urls": {
                "example": {
                    "url": "https://example.com"
                }
            }
        }
        
        with open(CONFIG_FILE, 'w') as f:
            json.dump(default_config, f, indent=2)
        
        logger.info(f"Created default config at {CONFIG_FILE}")
        logger.info("Please edit the config file before running again.")
        return
    
    # Run monitor
    monitor = WebContentMonitor()
    try:
        monitor.run()
    except KeyboardInterrupt:
        logger.info("Monitor stopped by user")
    except Exception as e:
        logger.error(f"Monitor crashed: {e}", exc_info=True)


if __name__ == "__main__":
    main()
