# Calendar Integration Options

## Problem
Service account events are created in the service account's calendar, which you **cannot see** in your Google Calendar.

## ✅ Solution Options (Choose ONE)

### **Option 1: Use Your Personal Calendar ID (EASIEST)** ⭐

**What it does:** Creates events directly in YOUR personal Google Calendar

**Steps:**

1. **Get your calendar ID:**
   - Go to https://calendar.google.com
   - Click on "My calendars" → Click ⚙️ next to your calendar
   - Scroll to "Integrate calendar"
   - Copy the **Calendar ID** (looks like: `youremail@gmail.com` or `random-id@group.calendar.google.com`)

2. **Update config.py:**
   ```python
   # Replace this line:
   GOOGLE_CALENDAR_NAME = "Moonshot"
   
   # With your actual calendar ID:
   GOOGLE_CALENDAR_ID = "your.email@gmail.com"  # Your personal calendar
   ```

3. **Update calendar_agent.py:**
   ```python
   # In __init__, change from:
   self.calendar_id = self._find_moonshot_calendar()
   
   # To:
   self.calendar_id = getattr(config, "GOOGLE_CALENDAR_ID", "primary")
   ```

4. **Give service account access:**
   - Go to Calendar Settings → "Share with specific people"
   - Add: `moonshot-agent@swift-catfish-477714-b9.iam.gserviceaccount.com`
   - Permission: **"Make changes to events"**
   - Click **Send**

**Result:** ✅ Events appear in YOUR calendar immediately!

---

### **Option 2: Create a True Shared Calendar**

**What it does:** Creates a dedicated calendar that both you and the service account can access

**Steps:**

1. **Create new calendar:**
   - Google Calendar → Click **+** next to "Other calendars"
   - Select "Create new calendar"
   - Name: `Moonshot` (or whatever you want)
   - Click **Create calendar**

2. **Get the Calendar ID:**
   - Settings → Find "Moonshot" calendar
   - Copy the Calendar ID (looks like: `xyz123@group.calendar.google.com`)

3. **Share with service account:**
   - In calendar settings → "Share with specific people"
   - Add: `moonshot-agent@swift-catfish-477714-b9.iam.gserviceaccount.com`
   - Permission: **"Make changes to events"**

4. **Update config.py:**
   ```python
   GOOGLE_CALENDAR_ID = "xyz123@group.calendar.google.com"  # Your shared calendar ID
   ```

5. **Update calendar_agent.py:**
   ```python
   # In __init__, change from:
   self.calendar_id = self._find_moonshot_calendar()
   
   # To:
   self.calendar_id = getattr(config, "GOOGLE_CALENDAR_ID", "primary")
   ```

**Result:** ✅ Dedicated calendar visible to you and the bot!

---

### **Option 3: Use "primary" (Service Account Default)**

**What it does:** Creates events in service account calendar, then shares them

**NOT RECOMMENDED** - You can't easily view service account calendars

---

## 🚀 Quick Fix (Option 1 - Recommended)

Here's what to do RIGHT NOW:

```bash
# 1. Edit config.py
nano config.py

# 2. Add this line (replace with YOUR email):
GOOGLE_CALENDAR_ID = "your.email@gmail.com"

# 3. Save and exit (Ctrl+X, Y, Enter)
```

Then I'll update calendar_agent.py to use it!

---

## 🧪 Test It

After setup, test with:

```bash
python calendar_agent.py
```

Then check YOUR Google Calendar - you should see "Test Meeting - Dashboard Review" tomorrow at 3pm!

---

## Common Calendar IDs

- **Your personal calendar:** `youremail@gmail.com`
- **Shared calendar:** `xyz123@group.calendar.google.com` 
- **Service account (can't see):** `moonshot-agent@swift-catfish-477714-b9.iam.gserviceaccount.com`

---

## Why Links Don't Work

The error `Could not find the requested event` happens because:
1. Event is in service account calendar
2. You're not logged into that account
3. You don't have access to view it

**Fix:** Use Option 1 or 2 above to create events in YOUR calendar!
