#!/usr/bin/env python3
"""
test_setup.py - Verify your Moonshot setup
Run this before starting the full system
"""
import os
import sys

def check_file(filename, required=True):
    """Check if a file exists"""
    exists = os.path.exists(filename)
    status = "✅" if exists else ("❌" if required else "⚠️")
    print(f"{status} {filename}")
    return exists

def check_import(module_name, package_name=None):
    """Check if a Python package can be imported"""
    try:
        __import__(module_name)
        print(f"✅ {package_name or module_name}")
        return True
    except ImportError:
        print(f"❌ {package_name or module_name} - Run: pip install {package_name or module_name}")
        return False

def main():
    print("🔍 Checking Moonshot Setup...\n")
    
    all_good = True
    
    # Check files
    print("📄 Required Files:")
    all_good &= check_file("secrets.py")
    all_good &= check_file("service_account.json")
    all_good &= check_file("moonshot.py")
    all_good &= check_file("agent.py")
    all_good &= check_file("calendar_agent.py")
    all_good &= check_file("sheets_agent.py")
    all_good &= check_file("meet_agent.py")
    all_good &= check_file("server.py")
    all_good &= check_file("mainui.html")
    print()
    
    # Check Python packages
    print("📦 Python Packages:")
    all_good &= check_import("flask")
    all_good &= check_import("flask_cors", "flask-cors")
    all_good &= check_import("requests")
    all_good &= check_import("slack_sdk", "slack-sdk")
    all_good &= check_import("slack_bolt", "slack-bolt")
    all_good &= check_import("google.oauth2", "google-auth")
    all_good &= check_import("googleapiclient", "google-api-python-client")
    all_good &= check_import("dateparser")
    all_good &= check_import("certifi")
    print()
    
    # Check secrets.py configuration
    print("🔐 Checking secrets.py configuration:")
    try:
        import secrets as sec
        
        has_slack_bot = hasattr(sec, 'SLACK_BOT_TOKEN') and sec.SLACK_BOT_TOKEN and len(sec.SLACK_BOT_TOKEN) > 10
        has_slack_app = hasattr(sec, 'SLACK_APP_TOKEN') and sec.SLACK_APP_TOKEN and len(sec.SLACK_APP_TOKEN) > 10
        has_openrouter = hasattr(sec, 'OPENROUTER_API_KEY') and sec.OPENROUTER_API_KEY and len(sec.OPENROUTER_API_KEY) > 10
        has_sheets_id = hasattr(sec, 'GOOGLE_SHEETS_ID') and sec.GOOGLE_SHEETS_ID and len(sec.GOOGLE_SHEETS_ID) > 10
        has_calendar = hasattr(sec, 'Google_calendar_email') and sec.Google_calendar_email and '@' in sec.Google_calendar_email
        
        print(f"{'✅' if has_slack_bot else '❌'} SLACK_BOT_TOKEN")
        print(f"{'✅' if has_slack_app else '❌'} SLACK_APP_TOKEN")
        print(f"{'✅' if has_openrouter else '❌'} OPENROUTER_API_KEY")
        print(f"{'✅' if has_sheets_id else '⚠️'} GOOGLE_SHEETS_ID")
        print(f"{'✅' if has_calendar else '⚠️'} Google_calendar_email")
        
        all_good &= has_slack_bot and has_slack_app and has_openrouter
        
    except Exception as e:
        print(f"❌ Error reading secrets.py: {e}")
        all_good = False
    
    print()
    
    # Check service account
    print("🔑 Checking service_account.json:")
    try:
        import json
        with open('service_account.json', 'r') as f:
            sa_data = json.load(f)
            has_client_email = 'client_email' in sa_data
            has_private_key = 'private_key' in sa_data
            print(f"{'✅' if has_client_email else '❌'} client_email: {sa_data.get('client_email', 'MISSING')}")
            print(f"{'✅' if has_private_key else '❌'} private_key present")
            all_good &= has_client_email and has_private_key
    except Exception as e:
        print(f"❌ Error reading service_account.json: {e}")
        all_good = False
    
    print()
    
    # Create directories
    print("📁 Creating directories:")
    os.makedirs("memory/threads", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    print("✅ memory/threads")
    print("✅ logs")
    print()
    
    # Summary
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    if all_good:
        print("✅ Setup looks good! Ready to run.")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("\nNext steps:")
        print("1. Run: ./start.sh")
        print("2. Open: http://localhost:5000")
        print("3. Start chatting in Slack!")
        return 0
    else:
        print("❌ Setup incomplete. Fix the issues above.")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("\nCommon fixes:")
        print("1. Copy secrets_template.py to secrets.py and fill it in")
        print("2. Download service_account.json from Google Cloud")
        print("3. Run: pip install -r requirements.txt")
        print("4. Follow SETUP.md for detailed instructions")
        return 1

if __name__ == "__main__":
    sys.exit(main())
