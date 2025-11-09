# 🚀 Moonshot - Multi-Agent Project Manager

An intelligent multi-agent system that monitors Slack conversations, detects actionable intents, and automatically executes tasks through specialized agents for Calendar, Sheets, and Google Meet.

![Architecture](architecture-diagram.png)

## 🎯 What It Does

Moonshot continuously monitors your Slack workspace and:
1. **Detects intent** using NVIDIA's nano v2 vl model via OpenRouter
2. **Analyzes context** from conversations, calendar, and project boards
3. **Executes actions** through specialized agents:
   - 📅 **Calendar Agent**: Schedule meetings, check availability, manage events
   - 📊 **Sheets Agent**: Update Kanban board (New/Working/Finished columns)
   - 🔗 **Meet Agent**: Generate Google Meet links automatically

All with a beautiful real-time dashboard showing agent reasoning and decision history.

## ✨ Features

- **Autonomous Intent Detection**: Lightweight LLM monitors all messages
- **Smart Decision Making**: Main agent uses NVIDIA model for high-quality reasoning
- **Confidence-Based Execution**: Only acts when confidence > 70%
- **Real-Time Dashboard**: See agent thinking process live
- **Decision History Tree**: Visual timeline with rollback points
- **Multiple Integration Support**: Slack, Google Calendar, Sheets, Meet
- **Extensible Architecture**: Easy to add new agents and capabilities

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Slack Workspace                       │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
           ┌──────────────────────┐
           │   moonshot.py        │  ← Always running, monitors Slack
           │   (Slack Monitor)    │  ← Lightweight intent detection
           └──────────┬───────────┘
                      │ High intent detected?
                      ▼
           ┌──────────────────────┐
           │   agent.py           │  ← Analyzes full context
           │   (Main Coordinator) │  ← NVIDIA model decides action
           └──────────┬───────────┘
                      │
         ┌────────────┼────────────┐
         ▼            ▼            ▼
    ┌─────────┐  ┌─────────┐  ┌─────────┐
    │Calendar │  │ Sheets  │  │  Meet   │  ← Specialized agents
    │ Agent   │  │ Agent   │  │ Agent   │  ← Execute specific tasks
    └─────────┘  └─────────┘  └─────────┘
         │            │            │
         └────────────┼────────────┘
                      ▼
              Google Cloud APIs
         (Calendar, Sheets, Meet)
```

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.8+
- Google Cloud account
- Slack workspace admin access
- OpenRouter account (for NVIDIA model)

### 2. Install
```bash
# Clone/download the project
git clone <your-repo>
cd moonshot

# Install dependencies
pip install -r requirements.txt

# Run setup verification
python test_setup.py
```

### 3. Configure

Follow the detailed setup in **[SETUP.md](SETUP.md)**. Key steps:

1. **Google Cloud**: Create service account, enable APIs
2. **Slack**: Create bot, enable Socket Mode
3. **OpenRouter**: Get API key for NVIDIA model
4. **Configure secrets.py**: Fill in all credentials

### 4. Run

```bash
# Start all services
./start.sh

# Open dashboard
open http://localhost:5000
```

That's it! The system is now monitoring your Slack and ready to help.

## 📖 Documentation

- **[SETUP.md](SETUP.md)** - Complete setup guide with screenshots
- **[API.md](API.md)** - Backend API documentation (if created)
- **[AGENTS.md](AGENTS.md)** - How to create custom agents (if created)

## 🎮 Usage Examples

### Example 1: Schedule Meeting
**In Slack:**
```
User1: Can we meet tomorrow at 3pm to discuss the dashboard redesign?
User2: Works for me
```

**Moonshot:**
1. ✅ Detects scheduling intent
2. ✅ Analyzes context with NVIDIA model
3. ✅ Extracts: "Dashboard Redesign", "tomorrow 3pm", [User1, User2]
4. ✅ Creates calendar event with Google Meet link
5. ✅ Posts confirmation in Slack thread
6. ✅ Shows in dashboard decision tree

### Example 2: Move Kanban Task
**In Slack:**
```
User: Just finished implementing the login API
```

**Moonshot:**
1. ✅ Detects task completion
2. ✅ Finds "login API" task in Sheets
3. ✅ Moves from "Working" to "Finished" column
4. ✅ Updates timestamp
5. ✅ Logs decision

### Example 3: Quick Meet Link
**In Slack:**
```
User: Need a Google Meet link for right now
```

**Moonshot:**
1. ✅ Detects immediate meeting request
2. ✅ Creates instant Meet link
3. ✅ Posts link in thread
4. ✅ Creates calendar event (optional)

## 🎨 Dashboard

The web dashboard (`http://localhost:5000`) shows:

### Left Panel: Integrations
- Active integrations (Slack, Calendar, Jira, Telegram)
- Status indicators
- Add new integrations

### Center Panel: Agent Thinking
- Real-time reasoning process
- Context analysis
- Intent detection
- Confidence scores
- Final decisions
- Interactive chat input

### Right Panel: Decision History
- Visual timeline of all decisions
- Rollback points (click to restore)
- Action types with color coding
- Timestamps and details

## 🛠️ Configuration

Edit `secrets.py`:

```python
# Slack
SLACK_BOT_TOKEN = "xoxb-..."
SLACK_APP_TOKEN = "xapp-..."

# AI Model
OPENROUTER_API_KEY = "sk-or-v1-..."
OPENROUTER_MODEL = "nvidia/nemotron-mini-4b-instruct:free"

# Google Cloud
GOOGLE_SERVICE_ACCOUNT_FILE = "service_account.json"
GOOGLE_SHEETS_ID = "your-sheet-id"
Google_calendar_email = "your-email@gmail.com"

# Behavior
CONTEXT_RECENT_N = 12  # Messages to include in context
ANALYSIS_COOLDOWN_SECONDS = 6  # Throttle LLM calls
CONFIDENCE_THRESHOLD = 0.7  # Only act if > 70% confident
```

## 🧪 Testing

```bash
# Test individual agents
python calendar_agent.py
python sheets_agent.py
python meet_agent.py

# Test main agent (uses most recent Slack thread)
python agent.py

# Test full system
python test_setup.py
```

## 📊 Monitoring

```bash
# View real-time logs
tail -f logs/moonshot.log  # Slack monitor
tail -f logs/server.log    # Web server

# Check memory files
cat memory/chat_memory.json       # All Slack messages
cat memory/decision_history.json  # Agent decisions

# System status
curl http://localhost:5000/api/status
```

## 🔧 Extending

### Add a New Agent

1. Create `your_agent.py`:
```python
class YourAgent:
    def execute(self, params):
        # Your logic here
        return {
            "success": True,
            "agent": "YOUR_AGENT",
            "message": "Task completed",
            "details": {}
        }
```

2. Import in `agent.py`:
```python
from your_agent import YourAgent

class MainAgent:
    def __init__(self):
        self.your_agent = YourAgent()
    
    def execute_decision(self, decision):
        if decision["agent"] == "YOUR_AGENT":
            return self.your_agent.execute(decision["parameters"])
```

3. Update NVIDIA prompt in `agent.py` to detect your new action type.

## 💰 Cost Estimate

### OpenRouter (NVIDIA Model)
- Model: Free tier (`nvidia/nemotron-mini-4b-instruct:free`)
- Cost per request: ~$0.0001
- **Monthly estimate**: < $1 for active Slack workspace

### Google Cloud
- Calendar API: 1M requests/day free
- Sheets API: 500 requests/100s free
- Meet: Included with Calendar
- **Monthly cost**: $0 for typical usage

### Slack
- Free tier: 10K messages/month
- Socket Mode: Free
- **Cost**: $0 (or existing Slack plan)

**Total: ~$0-1/month** 🎉

## 🔐 Security

⚠️ **NEVER commit these files:**
- `secrets.py`
- `service_account.json`
- `memory/` directory

Always included in `.gitignore`:
```
secrets.py
service_account.json
memory/
*.json
```

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| "Service not initialized" | Check `service_account.json` exists and paths in `secrets.py` |
| "Permission denied" on Calendar | Share calendar with service account email |
| "Low confidence, no action" | Use more explicit language in Slack messages |
| "Slack not connecting" | Verify Socket Mode enabled and `SLACK_APP_TOKEN` |
| "OpenRouter quota exceeded" | Check account credits at openrouter.ai |

See **[SETUP.md](SETUP.md)** for detailed troubleshooting.

## 📈 Roadmap

- [ ] Rollback functionality (UI already exists)
- [ ] Jira/Asana direct integration
- [ ] Telegram bot support
- [ ] Multi-workspace support
- [ ] Historical analytics dashboard
- [ ] Custom workflow builder
- [ ] Voice command support
- [ ] Mobile app

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repo
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📝 License

MIT License - see LICENSE file

## 🙏 Acknowledgments

- **NVIDIA** for the excellent nano v2 vl model
- **OpenRouter** for easy API access
- **Slack** for the amazing SDK
- **Google Cloud** for robust APIs

## 💬 Support

- 📧 Email: your-email@example.com
- 💬 Slack: [Your Slack Community]
- 🐛 Issues: [GitHub Issues]

---

Made with ❤️ for autonomous productivity
