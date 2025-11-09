# Calendar Setup Instructions

## ✅ System Status

### Fixed Issues
1. ✅ Individual thread .json files disabled (WRITE_THREAD_FILES = False)
2. ✅ HTML UI now fetches live data from API (updates every 2 seconds)
3. ✅ Calendar agent configured to use "Moonshot" shared calendar

## 📅 Share "Moonshot" Calendar with Service Account

**Your service account email:** `moonshot-agent@swift-catfish-477714-b9.iam.gserviceaccount.com`

### Steps to Share Calendar

1. **Open Google Calendar** (https://calendar.google.com)

2. **Find your "Moonshot" calendar** in the left sidebar

3. **Click the three dots** (⋮) next to "Moonshot"

4. **Select "Settings and sharing"**

5. **Scroll to "Share with specific people or groups"**

6. **Click "Add people and groups"**

7. **Enter the service account email:**
   ```
   moonshot-agent@swift-catfish-477714-b9.iam.gserviceaccount.com
   ```

8. **Set permissions to:** "Make changes to events"

9. **Click "Send"**

### Verify Setup

Run this command to verify the calendar is now accessible:

```bash
python -c "
from calendar_agent import CalendarAgent
agent = CalendarAgent()
if agent.service:
    cal_list = agent.service.calendarList().list().execute()
    print('Available calendars:')
    for cal in cal_list.get('items', []):
        print(f'  - {cal.get(\"summary\")}: {cal.get(\"id\")}')
"
```

You should see "Moonshot" in the list!

## 🚀 Running the System

### Start the System

**Terminal 1 - Slack Monitor:**
```bash
python moonshot.py
```

**Terminal 2 - Dashboard Server:**
```bash
python server.py
# Access at: http://localhost:5001
```

**Terminal 3 - Test Agent:**
```bash
python agent.py
```

### Test Calendar Creation

```bash
python calendar_agent.py
```

This creates a test event tomorrow at 3pm. Check your "Moonshot" calendar!

## 📊 HTML Dashboard

**URL:** http://localhost:5001

**Features:**
- **Left Panel:** Integration status (Slack, Calendar, Jira, etc.)
- **Center Panel:** Agent thinking area (shows real-time analysis)
- **Right Panel:** Decision history tree (shows all actions taken)

**Auto-refresh:** Dashboard updates every 2 seconds with latest data

## 🔄 How It Works

1. **moonshot.py** monitors Slack messages
2. When confidence ≥ 0.5, it triggers **agent.py**
3. **agent.py** analyzes with NVIDIA model (90% confidence)
4. Appropriate agent executes (calendar_agent, sheets_agent, or meet_agent)
5. Events appear in "Moonshot" calendar ✅
6. Dashboard shows decision history ✅

## ✅ Verification Checklist

- [ ] "Moonshot" calendar shared with service account
- [ ] `python calendar_agent.py` creates event successfully
- [ ] Event appears in Google Calendar "Moonshot"
- [ ] Dashboard at http://localhost:5001 shows data
- [ ] moonshot.py running and monitoring Slack
- [ ] No .json files being created in memory/threads/

## 📝 Important Notes

- **No secrets.py:** System uses `config.py` only
- **Thread files disabled:** No individual .json files created
- **Live dashboard:** Updates every 2 seconds automatically
- **Calendar events:** All go to "Moonshot" shared calendar
- **Event links:** Calendar events include Google Calendar link

## 🐛 Troubleshooting

**Calendar not found:**
- Verify you shared "Moonshot" with the service account email
- Check the email is exactly: `moonshot-agent@swift-catfish-477714-b9.iam.gserviceaccount.com`
- Restart `python calendar_agent.py` after sharing

**Dashboard not updating:**
- Check server is running on port 5001
- Open browser console for errors
- Verify API endpoints: http://localhost:5001/api/status

**No events in calendar:**
- Check calendar_id in calendar_agent.py initialization logs
- Verify calendar permissions are "Make changes to events"
- Test with: `python calendar_agent.py`
