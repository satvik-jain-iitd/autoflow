import asyncio
import os
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
import time

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
U = os.getenv("LINKEDIN_USER")
P = os.getenv("LINKEDIN_PASSWORD")

def run_diagnostic():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # Use a real-looking user agent
        user_agent = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        context = browser.new_context(user_agent=user_agent)
        page = context.new_page()
        
        print("Opening LinkedIn Login...")
        page.goto("https://www.linkedin.com/login")
        time.sleep(5)
        
        print("Current Page Title:", page.title())
        page.screenshot(path="diag_1_load.png")
        
        try:
            page.fill("input#username", U)
            page.fill("input#password", P)
            print("Credentials filled. Clicking Sign In...")
            page.click("button[type='submit']")
            time.sleep(10)
            
            print("After login Page Title:", page.title())
            page.screenshot(path="diag_2_after_login.png")
            
            # Check for common bot-detection keywords
            content = page.content()
            if "security verification" in content.lower() or "checkpoint" in content.lower():
                print("❌ RESULT: LinkedIn DETECTED bot and requested Security Verification (CAPTCHA).")
            elif "feed" in content.lower() or "messaging" in content.lower():
                print("✅ RESULT: Login Successful!")
            else:
                print("❓ RESULT: Unknown state. Check diag_2_after_login.png")
                
        except Exception as e:
            print(f"❌ ERROR during diagnostic: {e}")
            page.screenshot(path="diag_error.png")
        
        browser.close()

if __name__ == "__main__":
    run_diagnostic()
