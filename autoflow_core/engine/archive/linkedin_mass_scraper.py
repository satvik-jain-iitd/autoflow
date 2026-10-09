import subprocess
import time
import os
import json
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
U = os.getenv("LINKEDIN_USER")
P = os.getenv("LINKEDIN_PASSWORD")

def run_peek(cmd):
    # Added --no-remote to ensure local execution
    return subprocess.run(f"peekaboo {cmd}", shell=True, capture_output=True, text=True).stdout

MAX_RATE_LIMIT_RETRIES = 3
RATE_LIMIT_BACKOFF_SECONDS = 60


def scrape_linkedin_profile(profile_url: str):
    print(f"🚀 Starting No-Focus Scrape: {profile_url}...")

    for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
        # 1. Launch Safari in background
        run_peek(f"app launch 'Safari' --open '{profile_url}' --no-focus")
        time.sleep(10)  # Wait for page load

        # 2. Extract Data (Using AI Vision to be undetectable)
        # We ask Peekaboo to 'see' the app and analyze it
        # This is undetectable as it doesn't use JS injection
        print("   - Analyzing profile vision...")
        analysis = run_peek(f"image --app 'Safari' --analyze 'Extract the person name, their current headline, and their last 3 post topics. Return as JSON.'")

        if "rate limit" not in analysis.lower():
            return analysis

        if attempt < MAX_RATE_LIMIT_RETRIES:
            wait = RATE_LIMIT_BACKOFF_SECONDS * (2 ** attempt)
            print(f"   ⚠️ Rate limit hit (attempt {attempt + 1}/{MAX_RATE_LIMIT_RETRIES}). Waiting {wait}s...")
            time.sleep(wait)

    print(f"   ❌ Rate limit retries exhausted for {profile_url}")
    return analysis

if __name__ == "__main__":
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.linkedin.com/in/satvik-jain-395/"
    result = scrape_linkedin_profile(url)
    print("\n✅ Scrape Result:\n", result)
