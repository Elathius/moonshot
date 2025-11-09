# Moonshot Multi-Agent Project Manager - Setup Guide

## Overview
This system monitors Slack conversations, detects when actions are needed, and automatically executes them through specialized agents (Calendar, Sheets, Meet).

## Architecture
```
moonshot.py (Monitor) → agent.py (Coordinator) → Specialized Agents
                                                  ├── calendar_agent.py
                                                  ├── sheets_agent.py
                                                  └── meet_agent.py
                      ↓
                   server.py (Backend)
                      ↓
                   mainui.html (Dashboard)
```

## Prerequisites

1. **Python 3.8+**
2. **Google Cloud Project** with APIs enabled
3. **Slack Workspace** with bot permissions
4. **OpenRouter Account** (for NVIDIA model access)

## Step-by-Step Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Google Cloud Setup

#### A. Create a Google Cloud Project
1. Go to https://console.cloud.google.com
2. Create a new project (e.g., "moonshot-agents")
3. Enable the following APIs:
   - Google Calendar API
   - Google Sheets API
   - Google Meet API (included with Calendar)

#### B. Create Service Account
1. Go to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **Service Account**
3. Name it "moonshot-service-account"
4. Grant role: **Editor** or specific roles:
   - "Calendar API" → "Calendar Editor"
   - "Sheets API" → "Sheets Editor"
5. Click **Done**

#### C. Create & Download Service Account Key
1. Click on your new service account
2. Go to **Keys** tab
3. **Add Key** → **Create new key** → **JSON**
4. Save the downloaded JSON file as `service_account.json` in your project directory

#### D. Share Calendar & Sheet with Service Account
1. **Calendar**: 
   - Open Google Calendar
   - Settings → Your calendar → Share with specific people
   - Add the service account email (found in service_account.json: `client_email`)
   - Give "Make changes to events" permission

2. **Sheets**:
   - Create a new Google Sheet for your Kanban board
   - Share it with the service account email
   - Give "Editor" permission
   - Copy the Sheet ID from the URL: `https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit`

### 3. Slack Setup

#### A. Create Slack App
1. Go to https://api.slack.com/apps
2. **Create New App** → **From scratch**
3. Name: "Moonshot Agent"
4. Select your workspace

#### B. Configure Bot Permissions
Go to **OAuth & Permissions** → **Scopes** and add:
- `app_mentions:read`
- `channels:history`
- `channels:read`
- `chat:write`
- `groups:history`
- `groups:read`
- `im:history`
- `im:read`
- `mpim:history`
- `mpim:read`
- `users:read`

#### C. Enable Socket Mode
1. Go to **Socket Mode** → Enable
2. Generate an **App-Level Token** with scope `connections:write`
3. Save this as `SLACK_APP_TOKEN`

#### D. Install App to Workspace
1. Go to **OAuth & Permissions**
2. Click **Install to Workspace**
3. Copy the **Bot User OAuth Token** (starts with `xoxb-`)
4. Save this as `SLACK_BOT_TOKEN`

#### E. Enable Event Subscriptions
1. Go to **Event Subscriptions** → Enable
2. Subscribe to bot events:
   - `message.channels`
   - `message.groups`
   - `message.im`
   - `message.mpim`

### 4. OpenRouter Setup (for NVIDIA Model)

1. Sign up at https://openrouter.ai
2. Add credits (NVIDIA model is nearly free: ~$0.0001 per call)
3. Go to **Keys** and create an API key
4. Save as `OPENROUTER_API_KEY`

### 5. Configure secrets.py

Update your `secrets.py` with all the credentials:

```python
# Slack
SLACK_BOT_TOKEN = "xoxb-your-bot-token-here"
SLACK_APP_TOKEN = "xapp-your-app-token-here"

# OpenRouter (for NVIDIA model)
OPENROUTER_API_KEY = "sk-or-v1-your-key-here"
OPENROUTER_MODEL = "nvidia/nemotron-mini-4b-instruct:free"

# Optional customizations
MEMORY_DIR = "memory"
CONTEXT_RECENT_N = 12
ANALYSIS_COOLDOWN_SECONDS = 6

# Google
GOOGLE_SERVICE_ACCOUNT_FILE = "service_account.json"
GOOGLE_SHEETS_ID = "your-sheet-id-here"  # From Sheet URL
Google_calendar_email = "your-calendar-email@gmail.com"  # Or service account email

# Optional
SITE_URL = "http://localhost:5000"
SITE_NAME = "Moonshot"
TIMEZONE = "America/Chicago"
DEBUG_LLM_RAW = False  # Set True to see raw LLM responses
```

### 6. Initialize Kanban Board

Run this once to set up your Google Sheets Kanban board:

```bash
python sheets_agent.py
```

This will:
- Create headers: "New", "Working", "Finished"
- Format the columns
- Prepare it for task management

### 7. Test Individual Agents

Test each agent independently before running the full system:

```bash
# Test Calendar Agent
python calendar_agent.py

# Test Sheets Agent
python sheets_agent.py

# Test Meet Agent
python meet_agent.py
```

## Running the System

### Terminal 1: Start Slack Monitor
```bash
python moonshot.py
```

This will:
- Connect to Slack
- Monitor all messages
- Log to `memory/chat_memory.json`
- Run lightweight intent detection
- Print console logs when detecting high-intent messages

### Terminal 2: Start Web Dashboard
```bash
python server.py
```

Then open: http://localhost:5000

The dashboard shows:
- **Left panel**: Integration status (Slack, Calendar, Jira, Telegram)
- **Center panel**: Agent thinking process in real-time
- **Right panel**: Decision history tree with rollback points

### Terminal 3 (Optional): Manually Trigger Agent
```bash
python agent.py
```

This will analyze the most recent thread and execute actions if confidence is high enough.

## Usage Workflow

1. **Normal Operation**:
   - Chat in Slack as usual
   - `moonshot.py` monitors and logs everything
   - When high-intent message detected, `agent.py` is automatically triggered
   - Agent analyzes context with NVIDIA model
   - If confidence > 0.7, executes via specialized agent
   - Results appear in dashboard

2. **Manual Triggering**:
   - In dashboard, click "Enter" with "analyze" command
   - Or run `python agent.py` directly

3. **Explicit Verification** (if you want manual approval):
   - In Slack, type: `verify explicitly` or `moonshot verify`
   - Agent will ask for confirmation before acting

## Example Scenarios

### Scenario 1: Schedule Meeting
**Slack conversation:**
```
User1: Can we meet tomorrow at 3pm to discuss the dashboard?
User2: Works for me
```

**System behavior:**
1. `moonshot.py` detects scheduling intent
2. `agent.py` analyzes with NVIDIA model
3. Extracts: title="Dashboard Discussion", time="tomorrow 3pm", attendees
4. `calendar_agent.py` creates calendar event
5. Decision logged to dashboard

### Scenario 2: Move Task on Kanban
**Slack conversation:**
```
User: I finished the login API implementation
```

**System behavior:**
1. Detects task completion
2. Analyzes: action="move task", from="Working", to="Finished"
3. `sheets_agent.py` moves task on Google Sheet
4. Updates visible on Kanban board

### Scenario 3: Create Quick Meet Link
**Slack conversation:**
```
User: Can someone create a Google Meet for right now?
```

**System behavior:**
1. Detects meet request
2. `meet_agent.py` creates instant Meet link
3. Posts link back to Slack thread

## Troubleshooting

### Issue: "Service account not found"
- Make sure `service_account.json` is in the project directory
- Verify the path in `secrets.py`

### Issue: "Calendar API quota exceeded"
- Google Cloud has free quotas (usually plenty for this use case)
- Check quotas in Google Cloud Console → APIs & Services → Dashboard

### Issue: "Permission denied" on Google Calendar
- Ensure you shared the calendar with the service account email
- Email is in `service_account.json` → `client_email`

### Issue: "Slack socket mode not connecting"
- Verify `SLACK_APP_TOKEN` starts with `xapp-`
- Check Socket Mode is enabled in Slack App settings

### Issue: "Low confidence, no action taken"
- This is normal for ambiguous messages
- Agent requires confidence > 0.7 (70%) to act
- Try more explicit language: "Schedule meeting tomorrow 3pm" instead of "let's meet soon"

### Issue: "OpenRouter API key invalid"
- Check the key starts with `sk-or-v1-`
- Verify you have credits in OpenRouter account
- Model being used: `nvidia/nemotron-mini-4b-instruct:free`

## File Structure

```
project/
├── moonshot.py              # Slack monitor (always running)
├── agent.py                 # Main coordinator agent
├── calendar_agent.py        # Google Calendar operations
├── sheets_agent.py          # Google Sheets Kanban
├── meet_agent.py            # Google Meet links
├── server.py                # Flask backend for UI
├── mainui.html              # Dashboard UI
├── secrets.py               # Your credentials (DO NOT COMMIT)
├── service_account.json     # Google credentials (DO NOT COMMIT)
├── requirements.txt         # Python dependencies
├── memory/                  # Auto-created
│   ├── chat_memory.json    # Slack message log
│   ├── decision_history.json # Agent decisions
│   └── threads/            # Per-thread conversation files
└── README.md               # This file
```

## Security Notes

⚠️ **NEVER commit these files to Git:**
- `secrets.py`
- `service_account.json`
- `memory/` directory (contains conversation logs)

Add to `.gitignore`:
```
secrets.py
service_account.json
memory/
*.json
__pycache__/
*.pyc
.env
```

## Extending the System

### Add a New Agent

1. Create `new_agent.py`:
```python
class NewAgent:
    def execute(self, params):
        # Your logic here
        return {
            "success": True,
            "agent": "NEW_AGENT",
            "message": "Action completed",
            "details": {}
        }
```

2. Import in `agent.py`:
```python
from new_agent import NewAgent

class MainAgent:
    def __init__(self):
        self.new_agent = NewAgent()
```

3. Add to decision logic:
```python
elif agent_type == "NEW_AGENT":
    result = self.new_agent.execute(params)
```

### Customize Intent Detection

Edit `moonshot.py` → `analyze_intent_with_nemotron()`:
- Adjust system prompt to detect your specific actions
- Modify confidence thresholds
- Add new action types

## Performance & Costs

### OpenRouter (NVIDIA Model)
- Model: `nvidia/nemotron-mini-4b-instruct:free`
- Cost: ~$0.0001 per request (nearly free)
- Average: 100 requests = $0.01
- Monthly estimate (active Slack): < $1

### Google Cloud
- Calendar API: 1 million requests/day free
- Sheets API: 500 requests/100 seconds free
- Meet: Included with Calendar API
- Cost: $0/month for typical usage

### Slack
- Free tier: 10,000 messages/month
- Standard: Unlimited messages
- Socket Mode: Free

## Support & Development

For issues or questions:
1. Check the troubleshooting section
2. Review console logs from `moonshot.py` and `server.py`
3. Enable debug mode: `DEBUG_LLM_RAW = True` in `secrets.py`

## Next Steps

1. Run the system for a day and observe behavior
2. Adjust confidence thresholds in `agent.py`
3. Fine-tune prompts for your team's language
4. Add custom agents for your specific workflows
5. Implement rollback functionality for the UI
6. Add more sophisticated decision logging

Good luck! 🚀
