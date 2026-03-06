# notification.py
import requests

def send_emergency_notification(message: str, topic: str = "cms_demo"):
    """Send a push notification via ntfy.sh."""
    try:
        requests.post(f"https://ntfy.sh/{topic}",
                      data=message.encode('utf-8'),
                      headers={"Title": "🚨 CMS Emergency Alert",
                               "Priority": "urgent",
                               "Tags": "rotating_light"})
        return True
    except Exception as e:
        print(f"Notification failed: {e}")
        return False