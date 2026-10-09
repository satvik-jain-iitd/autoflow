import subprocess
import time
import os
import requests
import json
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE_URL = "https://n8n.linkright.in"

def run_peek(cmd):
    return subprocess.run(f"peekaboo {cmd}", shell=True, capture_output=True, text=True).stdout

def sit_e2e_run():
    print("🎬 Starting Full End-to-End SIT...")
    
    # 1. Fetch leads from Sheet via n8n API (using a search for empty Lead Name)
    # For speed, we just hardcode the SIT URL for now
    target_url = "https://www.linkedin.com/in/satvik-jain-iitd"
    print(f"🔍 SIT Target: {target_url}")
    
    # 2. Execute Safari Native Stealth Scrape
    print("🚀 Launching Safari Native Scraper...")
    run_peek(f"app launch 'Safari' --open '{target_url}' --no-focus")
    time.sleep(15) 
    
    print("   - Copying profile text (Native Bypass)...")
    run_peek("app switch --to 'Safari'")
    time.sleep(2)
    run_peek("hotkey 'command+a'")
    time.sleep(1)
    run_peek("hotkey 'command+c'")
    time.sleep(2)
    
    raw_text = subprocess.run("pbpaste", shell=True, capture_output=True, text=True).stdout
    if len(raw_text) < 200:
        print("❌ Scrape failed. Clipboard too short.")
        return

    # 3. Send to n8n Decoupled Webhook
    print("📤 Sending data to n8n Webhook...")
    webhook_url = f"{N8N_BASE_URL}/webhook/linkedin-sit-decoupled"
    payload = {
        "linkedin_url": target_url,
        "raw_text": raw_text[:5000] # Limit size for HTTP
    }
    res = requests.post(webhook_url, json=payload)
    
    if res.status_code == 200:
        print("✅ SUCCESS! Data accepted by n8n. Processing in background...")
        print("⏳ Wait 30s for AI to draft and update Google Sheet.")
        time.sleep(30)
        print("✨ SIT Finished. Please check Google Sheet for 'Lead Name' and 'AI Draft'.")
    else:
        print(f"❌ Webhook failed: {res.text}")

if __name__ == "__main__":
    sit_e2e_run()
