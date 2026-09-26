import subprocess
import json
import time
import re

def run_js(js):
    escaped = js.replace('"', '\\"')
    cmd = f'osascript -e "tell application \\"Safari\\" to do JavaScript \\"{escaped}\\" in document 1"'
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()

def extract():
    print("🚀 Triggering Voyager API call inside Safari...")
    # 1. Start the fetch
    init_js = """
    window.voyagerData = 'loading';
    fetch('https://www.linkedin.com/voyager/api/identity/profiles/satvik-jain-iitd/profileView', {
        headers: { 'csrf-token': document.cookie.match(/JSESSIONID=\\"?([^;\\"]+)/)[1], 'x-restli-protocol-version': '2.0.0' }
    }).then(r => r.json()).then(d => { window.voyagerData = JSON.stringify(d); }).catch(e => { window.voyagerData = 'ERROR: ' + e.message; });
    """
    run_js(init_js)
    
    # 2. Poll for results
    for _ in range(10):
        time.sleep(2)
        res = run_js("window.voyagerData")
        if res == "loading":
            print("   - Still loading...")
            continue
        if res.startswith("ERROR"):
            print(f"❌ {res}")
            return None
        if res.startswith("{"):
            print("✅ Data captured from Voyager!")
            return json.loads(res)
    
    print("❌ Timeout waiting for Voyager data.")
    return None

if __name__ == "__main__":
    data = extract()
    if data:
        name = data.get('profile', {}).get('firstName', '') + " " + data.get('profile', {}).get('lastName', '')
        print(f"🎯 Name: {name}")
        print(f"🎯 Headline: {data.get('profile', {}).get('headline', '')}")
