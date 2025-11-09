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
OPENROUTER_API_KEY = "sk-or-v1-YOUR-API-KEY-HERE"
OPENROUTER_MODEL   = "nvidia/llama-3.1-nemotron-70b-instruct"  # Free NVIDIA model for chat


# ============================================
# GOOGLE CLOUD
# ============================================
# Path to your service account JSON file (download from Google Cloud Console)
GOOGLE_SERVICE_ACCOUNT_FILE = "service_account.json"

# Your Google Sheets ID (from the URL)
# https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID_HERE/edit
GOOGLE_SHEETS_ID = "YOUR-GOOGLE-SHEETS-ID-HERE"  # Fill this in after creating your sheet

# Calendar email to use (your Gmail or service account email)
Google_calendar_email = "your-service-account@project-id.iam.gserviceaccount.com"

# Specific calendar to use (shared calendar ID)
GOOGLE_CALENDAR_ID = "YOUR-CALENDAR-ID@group.calendar.google.com"  # Shared calendar ID
AGENT_TRIGGER_CONFIDENCE = 0.5  # For moonshot.py
AGENT_ACTION_CONFIDENCE = 0.5   # For agent.py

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
DEBUG_LLM_RAW = True

# Set to True to disable actual API calls (for testing)
DRY_RUN = False
