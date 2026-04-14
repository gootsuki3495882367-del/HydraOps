import requests
import json
import logging

class NotificationManager:
    """Handles outward notifications to mobile devices or webhooks."""
    
    def __init__(self, config: dict):
        self.config = config.get("notifications", {})
        self.bark_key = self.config.get("bark_key")
        self.webhook_url = self.config.get("webhook_url")
        
    def notify_success(self, title: str, message: str):
        """Sends a success notification."""
        self._dispatch(f"✅ Hydra Success: {title}", message)
        
    def notify_failure(self, title: str, message: str):
        """Sends a failure notification."""
        self._dispatch(f"❌ Hydra Failure: {title}", message)
        
    def _dispatch(self, title: str, message: str):
        # 1. Bark (iOS Native)
        if self.bark_key:
            try:
                url = f"https://api.day.app/{self.bark_key}/{title}/{message}"
                requests.get(url, timeout=5)
            except Exception as e:
                logging.error(f"Bark notification failed: {e}")
        
        # 2. Generic Webhook
        if self.webhook_url:
            try:
                requests.post(self.webhook_url, json={
                    "title": title,
                    "message": message,
                    "timestamp": str(logging.root.manager.logDict.get("time", ""))
                }, timeout=5)
            except Exception as e:
                logging.error(f"Webhook notification failed: {e}")
