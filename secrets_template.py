"""
secrets.py - Configuration Template
Copy this file and fill in your actual credentials
DO NOT COMMIT THIS FILE TO GIT
"""

# ============================================
# SLACK CREDENTIALS
# ============================================
# Get these from https://api.slack.com/apps
SLACK_BOT_TOKEN = "xoxb-YOUR-BOT-TOKEN-HERE"
SLACK_APP_TOKEN = "xapp-YOUR-APP-TOKEN-HERE"


# ============================================
# OPENROUTER / NVIDIA MODEL
# ============================================
# Get API key from https://openrouter.ai
### Optional customizations
MEMORY_DIR = "memory"
CONTEXT_RECENT_N = 12
OPENROUTER_API_KEY = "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"
OPENROUTER_MODEL   = "nvidia/nemotron-nano-12b-v2-vl"  # strong default; change if you prefer


# ============================================
# GOOGLE CLOUD
# ============================================
# Path to your service account JSON file (download from Google Cloud Console)
GOOGLE_SERVICE_ACCOUNT_FILE = "service_account.json"

# Your Google Sheets ID (from the URL)
# https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID_HERE/edit
GOOGLE_SHEETS_ID = ""  # Fill this in after creating your sheet

# Calendar email to use (your Gmail or service account email)
Google_calendar_email = "96a2208"  # Your email here


# ============================================
# SYSTEM CONFIGURATION
# ============================================
# Directory for storing memory/logs
MEMORY_DIR = "memory"

# Number of recent messages to include in context
CONTEXT_RECENT_N = 12

# Cooldown between LLM analysis calls (seconds)
ANALYSIS_COOLDOWN_SECONDS = 6

# Your timezone (for calendar events)
TIMEZONE = "America/Chicago"

# Site info for OpenRouter
SITE_URL = "http://localhost:5000"
SITE_NAME = "Moonshot"


# ============================================
# DEBUG / OPTIONAL
# ============================================
# Set to True to see raw LLM responses in console
DEBUG_LLM_RAW = False

# Set to True to disable actual API calls (for testing)
DRY_RUN = False
