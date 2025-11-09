# Consensus Detection for Automatic Task Management

## 🎯 Overview

The agent now automatically detects when team members **agree** on task actions in Slack conversations and updates the Kanban board accordingly - no manual commands needed!

## ✨ How It Works

### Detection Logic

The NVIDIA AI model analyzes conversations for:
1. **Multiple participants** discussing a task
2. **Clear agreement** between them
3. **Action indicators** (working on, finished, etc.)
4. **Task identifiers** (even partial/casual references)

### Automatic Actions

**When consensus is detected:**
- ✅ Fuzzy matches the task name
- ✅ Auto-detects which column it's currently in
- ✅ Moves it to the appropriate column
- ✅ Adds timestamp to track the change

---

## 📝 Example Scenarios

### Example 1: Starting Work
```
Alex: "Can you work on the login API task?"
Jamie: "Sure, I'll start on it now"
```
**Agent Action:** Moves "login API" from NEW → WORKING

**Detection:**
- 2 people: ✅ Alex and Jamie
- Agreement: ✅ "Sure, I'll start"
- Task: ✅ "login API"
- Action: ✅ "start" → WORKING

---

### Example 2: Completing Task
```
Alex: "Is the dashboard design finished?"
Jamie: "Yeah, completed it this morning"
```
**Agent Action:** Moves "dashboard" from WORKING → FINISHED

**Detection:**
- 2 people: ✅ Alex and Jamie
- Agreement: ✅ "Yeah, completed"
- Task: ✅ "dashboard"
- Action: ✅ "completed" → FINISHED

---

### Example 3: Casual Reference
```
Alex: "Hey, can someone handle that API thing?"
Jamie: "I got it, working on it"
```
**Agent Action:** Moves "API" task to WORKING (fuzzy match)

**Detection:**
- Fuzzy match: ✅ "API thing" matches "Implement API endpoint"
- Agreement: ✅ "I got it"
- Action: ✅ "working on" → WORKING

---

### Example 4: Multiple Keywords
```
Alex: "We need to finish the auth module"
Jamie: "Done, just pushed the code"
```
**Agent Action:** Moves "auth" from WORKING → FINISHED

**Keywords detected:**
- "finish" + "done" = ✅ FINISHED
- "auth module" = ✅ Fuzzy matches task

---

## 🔍 Consensus Patterns Detected

### Agreement Indicators
- ✅ "yes", "yeah", "sure", "okay"
- ✅ "I'll do it", "I got it", "on it"
- ✅ "done", "finished", "completed"
- ✅ "starting", "working on", "began"

### Task State Mapping
| Keywords | Target Column |
|----------|---------------|
| "working on", "I'll start", "starting", "began" | WORKING |
| "done", "finished", "completed", "ready" | FINISHED |
| "new task", "let's add", "create task" | NEW |
| "not started", "put back", "reset" | NEW |

---

## ⚙️ Technical Details

### Fuzzy Task Matching

The agent can find tasks even with partial names:
- "the dashboard" → "Dashboard Design Finalization"
- "login" → "Implement login API endpoint"
- "auth module" → "Authentication Module Task"

**Search strategy:**
1. Check if identifier is IN task name
2. Check if task name is IN identifier
3. Case-insensitive matching
4. Searches across ALL columns

### Auto-Detection

**No need to specify source column:**
```python
# Old way
{"action": "move", "from_column": "new", "to_column": "working"}

# New way - auto-detects source
{"action": "move", "to_column": "working"}
```

### Confidence Threshold

- Minimum confidence: 0.5 (configurable in config.py)
- Only acts when consensus is clearly detected
- Logs all decisions for transparency

---

## 🚫 What WON'T Trigger Actions

### Single Person Statements
```
Alex: "I'm working on the login"
```
❌ No action - need agreement from 2+ people

### Ambiguous Conversations
```
Alex: "What about the dashboard?"
Jamie: "Not sure yet"
```
❌ No action - no clear agreement

### Low Confidence
```
Alex: "maybe we should work on something"
Jamie: "hmm, possibly"
```
❌ No action - too vague

---

## 📊 Viewing Actions

All consensus-based actions are logged:
- **Decision History:** `memory/decision_history.json`
- **Dashboard UI:** Shows all actions in right panel
- **Console Logs:** Real-time output when running

---

## 🔧 Configuration

**In config.py:**
```python
# Minimum confidence to take action
AGENT_ACTION_CONFIDENCE = 0.5

# Enable debug output
DEBUG_LLM_RAW = True
```

---

## 💡 Tips

1. **Be specific:** "work on login API" better than "work on something"
2. **Confirm explicitly:** "yes, I'll do it" better than "maybe"
3. **Use task names:** Reference tasks by their actual names when possible
4. **Check the board:** Verify tasks moved to expected columns

---

## 🎯 Advanced Examples

### Reassigning Tasks
```
Alex: "Can you take over the billing module?"
Jamie: "Sure, I'll handle it"
```
✅ Moves "billing module" to WORKING (even if already in WORKING, timestamps update)

### Moving Back
```
Alex: "Actually, let's not work on the reports yet"
Jamie: "Okay, putting it back"
```
✅ Moves "reports" back to NEW

### Bulk Agreement
```
Alex: "Are the API tasks done?"
Jamie: "Yes, all three are complete"
```
✅ AI identifies which "API tasks" and moves them to FINISHED

---

## 🐛 Troubleshooting

**Task not found?**
- Check spelling matches something in the sheet
- Use more specific identifiers
- View available tasks: Look at the Google Sheet

**Wrong column?**
- Check the keywords used ("working" vs "done")
- Be more explicit: "finished" is clearer than "ok"

**No action taken?**
- Ensure 2+ people are in conversation
- Check confidence in decision_history.json
- Verify moonshot.py is running

---

## 🚀 Future Enhancements

Potential improvements:
- Priority detection (high/low)
- Assignment to specific people
- Due date extraction
- Task creation from conversations
- Rollback functionality
