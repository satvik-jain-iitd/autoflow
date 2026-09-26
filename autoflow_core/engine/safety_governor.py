import json
import os
from datetime import datetime
import random
import time
import sys

STATE_FILE = "autoflow_core/engine/safety_state.json"

class SafetyGovernor:
    def __init__(self, daily_limit=40, hourly_limit=10, min_delay=180, max_delay=420):
        self.daily_limit = daily_limit
        self.hourly_limit = hourly_limit
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.load_state()

    def load_state(self):
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, 'r') as f:
                self.state = json.load(f)
        else:
            self.state = {"daily_count": 0, "hourly_count": 0, "last_reset": str(datetime.now()), "history": []}

    def save_state(self):
        with open(STATE_FILE, 'w') as f:
            json.dump(self.state, f)

    def check_and_throttle(self):
        now = datetime.now()
        last_reset = datetime.fromisoformat(self.state["last_reset"])

        if now.date() > last_reset.date():
            self.state["daily_count"] = 0
            self.state["hourly_count"] = 0
            self.state["last_reset"] = str(now)

        if self.state["daily_count"] >= self.daily_limit:
            print(f"⚠️ SAFETY ALERT: Daily limit ({self.daily_limit}) reached.")
            return False

        if self.state["hourly_count"] >= self.hourly_limit:
            print(f"⏳ SAFETY THROTTLE: Hourly limit ({self.hourly_limit}) reached.")
            return False

        return True

    def log_success(self):
        self.state["daily_count"] += 1
        self.state["hourly_count"] += 1
        self.state["history"].append(str(datetime.now()))
        self.save_state()

    def human_intermission(self):
        delay = random.randint(self.min_delay, self.max_delay)
        print(f"🛌 Human Intermission: Sleeping for {delay}s...")
        time.sleep(delay)

if __name__ == "__main__":
    # Allow n8n to pass configs: python3 safety_governor.py daily hourly min max
    d = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    h = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    mi = int(sys.argv[3]) if len(sys.argv) > 3 else 180
    ma = int(sys.argv[4]) if len(sys.argv) > 4 else 420
    
    gov = SafetyGovernor(d, h, mi, ma)
    if gov.check_and_throttle():
        print("OK")
        sys.exit(0)
    else:
        print("FAIL")
        sys.exit(1)
