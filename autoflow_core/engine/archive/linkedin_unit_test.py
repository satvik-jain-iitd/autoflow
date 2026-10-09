import subprocess
import time
import os
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
U = os.getenv("LINKEDIN_USER")
P = os.getenv("LINKEDIN_PASSWORD")

def run_agent(cmd):
    return subprocess.run(f"agent-browser {cmd}", shell=True, capture_output=True, text=True).stdout

def test_scrape():
    print("🚀 Starting LinkedIn Unit Test (Stealth Mode)...")
    
    # 1. Open Landing Page
    run_agent("open 'https://www.linkedin.com'")
    time.sleep(6)
    
    # 2. Click 'Sign in with email'
    print("   - Navigating to Login...")
    run_agent("click @e24") 
    time.sleep(5)
    
    # 3. Login
    print("   - Filling Credentials...")
    snap = run_agent("snapshot -i")
    # Finding refs for Email/Password fields on the specific login page
    email_ref = None
    pass_ref = None
    submit_ref = None
    
    lines = snap.split("\n")
    for line in lines:
        if "Email or phone" in line: email_ref = line.split("ref=")[1].split("]")[0]
        if "Password" in line: pass_ref = line.split("ref=")[1].split("]")[0]
        if "Sign in" in line and "button" in line: submit_ref = line.split("ref=")[1].split("]")[0]

    if email_ref and pass_ref:
        run_agent(f"fill @{email_ref} '{U}'")
        run_agent(f"fill @{pass_ref} '{P}'")
        if submit_ref: run_agent(f"click @{submit_ref}")
        else: run_agent("press Enter")
        
        print("   - Logged in. Waiting for dashboard...")
        time.sleep(10)
        
        # 4. Scrape Bill Gates (Health Check)
        target = "https://www.linkedin.com/in/williamhgates"
        print(f"   - Scraping Profile: {target}...")
        run_agent(f"open '{target}'")
        time.sleep(10)
        
        final_snap = run_agent("snapshot -i")
        if "Bill Gates" in final_snap:
            print("✅ UNIT TEST SUCCESS: Profile data found.")
            with open("linkedin_unit_test_result.txt", "w") as f: f.write(final_snap)
        else:
            print("❌ UNIT TEST FAILED: Profile data not found.")
            run_agent("screenshot linkedin_unit_fail.png")
    else:
        print("❌ FAILED: Could not find login fields.")
        run_agent("screenshot linkedin_fields_fail.png")

if __name__ == "__main__":
    test_scrape()
