import subprocess
import json
import time
import re

def run_safari_js(js_code):
    # Escape single quotes for AppleScript
    escaped_js = js_code.replace("'", "\\'")
    cmd = f"osascript -e 'tell application \"Safari\" to do JavaScript \"{escaped_js}\" in document 1'"
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()

def extract_via_voyager(profile_id: str):
    print(f"🚀 Enterprise Extraction (Voyager) for: {profile_id}")
    
    # 1. Get CSRF Token from document.cookie
    cookies = run_safari_js("document.cookie")
    csrf_match = re.search(r'JSESSIONID=\"?([^;\"]+)', cookies)
    if not csrf_match:
        print("❌ Could not find CSRF token. Is LinkedIn open in Safari?")
        return None
    csrf_token = csrf_match.group(1)
    
    # 2. Inject Fetch to Voyager API
    # We use the authenticated context of the existing page
    js_payload = f"""
    (async () => {{
        try {{
            const response = await fetch('https://www.linkedin.com/voyager/api/identity/profiles/{profile_id}/profileView', {{
                headers: {{ 'csrf-token': '{csrf_token}', 'x-restli-protocol-version': '2.0.0' }}
            }});
            return await response.text();
        }} catch (e) {{
            return 'ERROR: ' + e.message;
        }}
    }})();
    """
    
    print("   - Executing decoupled API call inside Safari...")
    # Since it's async, we might need to wait or use a global variable
    # Simplified: Just hit a synchronous-like endpoint or use a small delay if needed
    # But Safari 'do JavaScript' is blocking for the return value
    raw_json = run_safari_js(js_payload)
    
    if "ERROR" in raw_json or not raw_json.startswith("{"):
        print("❌ Voyager API block or error.")
        # Fallback to visual scrape if needed
        return None
    
    return json.loads(raw_json)

if __name__ == "__main__":
    import sys
    # For sit, let's use the provided profile
    p_id = "satvik-jain-iitd"
    result = extract_via_voyager(p_id)
    if result:
        print("✅ SUCCESS! Voyager data retrieved.")
        # Extract name and headline for verification
        name = result.get('profile', {}).get('firstName', '') + " " + result.get('profile', {}).get('lastName', '')
        headline = result.get('profile', {}).get('headline', '')
        print(f"   - Name: {name}")
        print(f"   - Headline: {headline}")
        with open("voyager_capture.json", "w") as f: json.dump(result, f)
