# 🚀 Moonshot Quick Reference Card

## Installation (First Time)
```bash
pip install -r requirements.txt
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
cp secrets_template.py secrets.py
# Edit secrets.py with your credentials
python test_setup.py  # Verify everything is configured
```

## Running the System
```bash
./start.sh              # Start everything
# Open http://localhost:5000
./stop.sh               # Stop everything
```

## Manual Start (for debugging)
```bash
# Terminal 1 - Slack Monitor
python moonshot.py

# Terminal 2 - Web Server
python server.py

# Terminal 3 (optional) - Manual Agent Trigger
python agent.py
```

## File Structure
```
moonshot/
├── moonshot.py          # Slack monitor (always running)
├── agent.py             # Main coordinator
├── calendar_agent.py    # Google Calendar operations
├── sheets_agent.py      # Kanban board (Google Sheets)
├── meet_agent.py        # Google Meet links
├── server.py            # Web backend API
├── mainui.html          # Dashboard UI
├── secrets.py           # Your credentials (fill this in!)
├── service_account.json # Google Cloud credentials (download)
└── requirements.txt     # Python dependencies
```

## Configuration Checklist

### secrets.py
- [ ] `SLACK_BOT_TOKEN` - From Slack App OAuth page
- [ ] `SLACK_APP_TOKEN` - From Slack App Token page (Socket Mode)
- [ ] `OPENROUTER_API_KEY` - From openrouter.ai
- [ ] `GOOGLE_SHEETS_ID` - From your Sheet URL
- [ ] `Google_calendar_email` - Your calendar email

### service_account.json
- [ ] Downloaded from Google Cloud Console
- [ ] APIs enabled: Calendar, Sheets
- [ ] Calendar shared with service account email
- [ ] Sheet shared with service account email

## Common Commands

### Check System Status
```bash
python test_setup.py                           # Full setup check
curl http://localhost:5000/api/status          # Runtime status
```

### View Logs
```bash
tail -f logs/moonshot.log   # Slack monitor
tail -f logs/server.log     # Web server
```

### Test Individual Agents
```bash
python calendar_agent.py    # Test calendar
python sheets_agent.py      # Test sheets
python meet_agent.py        # Test meet
python agent.py             # Test main agent (uses recent thread)
```

### View Memory Files
```bash
cat memory/chat_memory.json        # All Slack messages
cat memory/decision_history.json   # Agent decisions
ls memory/threads/                 # Per-thread conversations
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Dashboard UI |
| `/api/status` | GET | System status |
| `/api/chat_messages` | GET | Recent Slack messages |
| `/api/decisions` | GET | Decision history |
| `/api/agent_thoughts` | GET | Agent reasoning |
| `/api/trigger_analysis` | POST | Manually trigger agent |
| `/api/send_message` | POST | Send message from UI |
| `/api/stream` | GET | Server-sent events (live updates) |

## Slack Commands

In any Slack channel/thread:
- `verify explicitly` - Request manual confirmation before action
- `moonshot verify` - Same as above
- Just chat normally - Moonshot monitors all messages

## Dashboard Features

### Left Panel - Integrations
- Shows active integrations
- Color-coded status
- Hover for details

### Center Panel - Agent Thinking
- Real-time reasoning
- Context analysis
- Confidence scores
- Input field for questions

### Right Panel - Decision History
- Timeline of all actions
- Click circles to see details
- Hover for rollback option (not yet implemented)

## Troubleshooting Quick Fixes

| Problem | Quick Fix |
|---------|-----------|
| Import errors | `pip install -r requirements.txt` |
| Secrets not found | `cp secrets_template.py secrets.py` and fill it in |
| Service account error | Check `service_account.json` exists |
| Calendar permission denied | Share calendar with service account email |
| Low confidence | Use explicit language: "schedule meeting tomorrow 3pm" |
| Slack not connecting | Check Socket Mode is enabled in Slack app |
| Port already in use | `./stop.sh` then `./start.sh` |

## Key Files to NEVER Commit
```
secrets.py               # Your API keys
service_account.json     # Google credentials
memory/                  # Conversation logs
*.log                    # Log files
```

Already in `.gitignore` - just don't remove it!

## Cost Summary
- OpenRouter (NVIDIA): ~$0-1/month
- Google Cloud: $0 (free tier sufficient)
- Slack: $0 (free tier or existing plan)
- **Total: ~$0-1/month**

## URLs

| Service | URL |
|---------|-----|
| Dashboard | http://localhost:5000 |
| OpenRouter | https://openrouter.ai |
| Google Cloud Console | https://console.cloud.google.com |
| Slack Apps | https://api.slack.com/apps |
| Documentation | See SETUP.md |

## Getting Help
1. Run `python test_setup.py` to diagnose issues
2. Check logs: `tail -f logs/*.log`
3. See detailed guide: `SETUP.md`
4. Enable debug: Set `DEBUG_LLM_RAW = True` in `secrets.py`

## Next Steps After Setup
1. Chat in Slack with natural language
2. Watch dashboard for agent reasoning
3. Check decision history in right panel
4. Adjust confidence threshold if needed (in `secrets.py`)
5. Add custom agents for your workflows

---
Made with ❤️ | v1.0 | License: MIT
