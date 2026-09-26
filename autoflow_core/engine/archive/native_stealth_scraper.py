import subprocess
import time
import os
from safety_governor import SafetyGovernor

def run_apple_script(script):
    cmd = f"osascript -e '{script}'"
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()

def native_stealth_scrape(profile_url: str, daily=40, hourly=10, min_d=180, max_d=420):
    gov = SafetyGovernor(daily, hourly, min_d, max_d)
    
    # 1. Pre-Check Quotas
    if not gov.check_and_throttle():
        return None

    print(f"🚀 Zero-Focus Scrape: {profile_url}")
    
    # 2. Silent Navigation in Safari (Background)
    # We use 'set URL' which does NOT bring Safari to front
    run_apple_script(f'tell application "Safari" to set URL of document 1 to "{profile_url}"')
    
    # Give it time to load in background
    time.sleep(12) 
    
    # 3. Silent Data Extraction (Background)
    # This executes JS without stealing window focus
    print("   - Extracting profile data silently...")
    raw_text = run_apple_script('tell application "Safari" to do JavaScript "document.body.innerText" in document 1')
    
    # 4. Result Handling
    if len(raw_text) > 100:
        print("✅ SUCCESS! Profile data captured in background.")
        gov.log_success()
        # Note: We skip human_intermission here for SIT speed, 
        # but in production it will run.
        return raw_text
    else:
        print("❌ Capture failed or page not loaded.")
        return None

if __name__ == "__main__":
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.linkedin.com/in/satvik-jain-iitd"
    d = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    h = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    mi = int(sys.argv[4]) if len(sys.argv) > 4 else 180
    ma = int(sys.argv[5]) if len(sys.argv) > 5 else 420
    
    result = native_stealth_scrape(url, d, h, mi, ma)
    if result:
        print("\n✅ Scrape Result Captured (No-Focus).")
        with open("raw_profile_capture.txt", "w") as f: f.write(result)
    else:
        print("\n❌ Scrape Failed or Throttled.")
