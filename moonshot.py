# moonshot.py - Enhanced version that triggers agent.py
import os
import re
import json
import ssl
import certifi
import datetime
import pathlib
import logging
import time
import subprocess
import threading
from typing import Dict, Any, List, Tuple

from slack_sdk.web import WebClient
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

import config

# ---------- logging (quiet) ----------
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logging.getLogger("slack_sdk").setLevel(logging.WARNING)
logging.getLogger("slack_bolt").setLevel(logging.WARNING)

# ---------- ssl fix (mac/pyenv certs) ----------
ssl_context = ssl.create_default_context(cafile=certifi.where())

# ---------- slack client & app ----------
client = WebClient(token=config.SLACK_BOT_TOKEN, ssl=ssl_context)
app = App(client=client)

# ---------- config ----------
MEMORY_DIR = getattr(config, "MEMORY_DIR", "memory")
CONTEXT_RECENT_N = int(getattr(config, "CONTEXT_RECENT_N", 12))
ANALYSIS_COOLDOWN_SECONDS = int(getattr(config, "ANALYSIS_COOLDOWN_SECONDS", 6))

# NEW: Threshold for triggering main agent
AGENT_TRIGGER_CONFIDENCE = float(getattr(config, "AGENT_TRIGGER_CONFIDENCE", 0.7))

WRITE_THREAD_FILES = False  # Disabled to avoid creating many thread files

GLOBAL_MEMORY_FILE = os.path.join(MEMORY_DIR, "chat_memory.json")
THREADS_DIR = os.path.join(MEMORY_DIR, "threads")

pathlib.Path(MEMORY_DIR).mkdir(parents=True, exist_ok=True)
if WRITE_THREAD_FILES:
    pathlib.Path(THREADS_DIR).mkdir(parents=True, exist_ok=True)

# ---------- store helpers ----------
def _now_iso() -> str:
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def _empty_store() -> Dict[str, Any]:
    return {
        "events": [],
        "threads": {},
        "last_updated": _now_iso()
    }

def load_store() -> Dict[str, Any]:
    if not os.path.exists(GLOBAL_MEMORY_FILE):
        store = _empty_store()
        save_store(store)
        return store
    with open(GLOBAL_MEMORY_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            store = _empty_store()
            save_store(store)
            return store

def save_store(store: Dict[str, Any]) -> None:
    store["last_updated"] = _now_iso()
    tmp = GLOBAL_MEMORY_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(store, f, indent=2)
    os.replace(tmp, GLOBAL_MEMORY_FILE)

def thread_key(channel: str, thread_ts: str) -> str:
    return f"{channel}:{thread_ts}"

def _thread_path(channel: str, thread_ts: str) -> str:
    safe = f"{channel}_{thread_ts}".replace(".", "_")
    return os.path.join(THREADS_DIR, f"{safe}.json")

def _load_thread_file(channel: str, thread_ts: str) -> List[Dict[str, Any]]:
    p = _thread_path(channel, thread_ts)
    if not os.path.exists(p):
        return []
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def _save_thread_file(channel: str, thread_ts: str, items: List[Dict[str, Any]]) -> None:
    p = _thread_path(channel, thread_ts)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)
    os.replace(tmp, p)

def upsert_thread_meta(store: Dict[str, Any], channel: str, thread_ts: str) -> Dict[str, Any]:
    tk = thread_key(channel, thread_ts)
    meta = store["threads"].get(tk) or {
        "running_summary": "",
        "participants": [],
        "last_ts": None,
        "last_analysis": {},
        "last_analysis_at": 0.0
    }
    store["threads"][tk] = meta
    return meta

def append_event(evt: Dict[str, Any]) -> None:
    store = load_store()
    store["events"].append(evt)

    meta = upsert_thread_meta(store, evt["channel"], evt["thread_ts"])

    parts = set(meta.get("participants", []))
    if evt.get("user"):
        parts.add(evt["user"])
    meta["participants"] = sorted(parts)
    meta["last_ts"] = evt.get("slack_ts") or evt.get("timestamp")

    save_store(store)

    if WRITE_THREAD_FILES:
        items = _load_thread_file(evt["channel"], evt["thread_ts"])
        items.append(evt)
        _save_thread_file(evt["channel"], evt["thread_ts"], items)

def recent_context_lines(channel: str, thread_ts: str, n: int = CONTEXT_RECENT_N) -> List[str]:
    store = load_store()
    lines: List[str] = []
    for e in reversed(store["events"]):
        if e.get("type") != "message":
            continue
        if e.get("channel") == channel and e.get("thread_ts") == thread_ts:
            lines.append(f"({e.get('user','unknown')}) {e.get('text','')}")
            if len(lines) >= n:
                break
    return list(reversed(lines))

def build_context_text(channel: str, thread_ts: str, n: int = CONTEXT_RECENT_N) -> str:
    store = load_store()
    tk = thread_key(channel, thread_ts)
    summary = (store.get("threads", {}).get(tk, {}) or {}).get("running_summary", "")
    recent = recent_context_lines(channel, thread_ts, n)
    parts = []
    if summary:
        parts.append(f"Summary: {summary}")
    if recent:
        parts.append("\n".join(recent))
    return "\n".join(parts).strip()

# ---------- Nemotron intent analysis ----------
def analyze_intent_with_nemotron(last10_lines: List[str]) -> Dict[str, Any]:
    """
    Analyze last 10 messages and return intent + confidence score
    """
    context_text = "\n".join(last10_lines)

    if not getattr(config, "OPENROUTER_API_KEY", ""):
        return _heuristic_from_text(context_text)

    import requests

    headers = {
        "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": getattr(config, "SITE_URL", ""),
        "X-Title": getattr(config, "SITE_NAME", "Moonshot"),
    }

    system_msg = (
        "You are a STRICT JSON classifier. "
        "Return ONLY one minified JSON object, no prose, no code fences. "
        'Schema: {"intent":"high|low","action":"calendar|sheets|meet|none","confidence":0.0-1.0,"reason":"<short>"}\n'
        "Intent detection:\n"
        "- intent=high + action=calendar: scheduling, meetings, reminders, time-related requests\n"
        "- intent=high + action=sheets: task updates, kanban moves, project status changes\n"
        "- intent=high + action=meet: need video call link, google meet request\n"
        "- intent=low + action=none: general chat, questions, no actionable request\n"
        "confidence: 0.0-1.0 (how sure you are)\n"
    )
    user_msg = f"Conversation:\n{context_text}\n\nReturn JSON with intent, action, confidence, and reason."

    payload = {
        "model": "nvidia/nemotron-mini-4b-instruct:free",
        "messages": [
            {"role": "system", "content": [{"type": "text", "text": system_msg}]},
            {"role": "user",   "content": [{"type": "text", "text": user_msg}]},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.0,
    }

    try:
        r = requests.post("https://openrouter.ai/api/v1/chat/completions",
                          headers=headers, json=payload, timeout=20)
        data = r.json()
        content = ((data.get("choices") or [{}])[0].get("message") or {}).get("content", "") or ""
        
        parsed = _extract_json_object(content)
        if not parsed:
            return _heuristic_from_text(context_text)

        intent = (parsed.get("intent") or "").lower()
        action = (parsed.get("action") or "").lower()
        confidence = float(parsed.get("confidence", 0.5))
        reason = parsed.get("reason") or ""
        
        if intent not in {"high", "low"}:
            intent = "low"
        if action not in {"calendar", "sheets", "meet", "none"}:
            action = "none"

        return {
            "intent": intent,
            "action": action,
            "confidence": confidence,
            "reason": reason
        }
    except Exception as e:
        print(f"[MOONSHOT] Nemotron failed: {e}")
        return _heuristic_from_text(context_text)

def _extract_json_object(text: str) -> Dict[str, Any]:
    import json, re
    t = text.strip()
    if t.startswith("```"):
        parts = t.split("```")
        candidates = [p for p in parts if "{" in p and "}" in p]
        t = candidates[0] if candidates else t
    
    start = t.find("{")
    end = t.rfind("}")
    if start != -1 and end != -1 and end > start:
        t = t[start:end+1]
    
    t = re.sub(r",\s*}", "}", t)
    
    try:
        return json.loads(t)
    except Exception:
        return {}

def _heuristic_from_text(context_text: str) -> Dict[str, Any]:
    """Fallback heuristic with confidence scores"""
    t = (context_text or "").lower()
    
    # Calendar keywords with high confidence
    calendar_keywords = ["schedule", "meeting", "book", "calendar", "tomorrow", "friday", "3pm", 
                        "time", "reschedule", "invite", "call", "meet up", "appointment"]
    if any(k in t for k in calendar_keywords):
        return {
            "intent": "high",
            "action": "calendar",
            "confidence": 0.75,
            "reason": "Scheduling language detected"
        }
    
    # Sheets/task keywords
    task_keywords = ["task", "ticket", "kanban", "move to", "working", "finished", "done", 
                    "complete", "status", "board", "project update"]
    if any(k in t for k in task_keywords):
        return {
            "intent": "high",
            "action": "sheets",
            "confidence": 0.72,
            "reason": "Task management language"
        }
    
    # Meet keywords
    meet_keywords = ["meet link", "google meet", "video call", "zoom", "video chat"]
    if any(k in t for k in meet_keywords):
        return {
            "intent": "high",
            "action": "meet",
            "confidence": 0.8,
            "reason": "Meeting link request"
        }
    
    return {
        "intent": "low",
        "action": "none",
        "confidence": 0.3,
        "reason": "No clear action detected"
    }

# ---------- NEW: Trigger main agent ----------
def trigger_main_agent(channel: str, thread_ts: str) -> None:
    """
    Trigger the main agent.py in a background thread to analyze and act
    """
    def run_agent():
        try:
            print(f"[MOONSHOT] 🚀 Triggering main agent for {channel}:{thread_ts}")
            
            # Call agent.py as subprocess
            result = subprocess.run(
                ["python", "agent.py", channel, thread_ts],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                print(f"[MOONSHOT] ✅ Agent execution completed")
                if result.stdout:
                    print(f"[MOONSHOT] Agent output:\n{result.stdout}")
            else:
                print(f"[MOONSHOT] ⚠️  Agent execution failed: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            print(f"[MOONSHOT] ⏱️  Agent execution timed out")
        except Exception as e:
            print(f"[MOONSHOT] ❌ Agent execution error: {e}")
    
    # Run in background thread so we don't block Slack monitoring
    thread = threading.Thread(target=run_agent, daemon=True)
    thread.start()

def maybe_analyze_and_log(channel: str, thread_ts: str) -> None:
    """
    Analyze thread and trigger main agent if confidence is high enough
    """
    store = load_store()
    tk = thread_key(channel, thread_ts)
    meta = store["threads"].get(tk) or {"last_analysis_at": 0.0}
    last_at = float(meta.get("last_analysis_at") or 0.0)
    now = time.time()
    
    if now - last_at < ANALYSIS_COOLDOWN_SECONDS:
        return

    last10 = recent_context_lines(channel, thread_ts, n=10)
    result = analyze_intent_with_nemotron(last10)

    confidence = result.get("confidence", 0.0)
    intent = result.get("intent", "low")
    action = result.get("action", "none")
    reason = result.get("reason", "")

    # Console output
    if intent == "high":
        print(f"[INTENT] 🔥 HIGH  action={action}  confidence={confidence:.2f}  :: {reason}")
        
        # NEW: Trigger main agent if confidence is high enough
        if confidence >= AGENT_TRIGGER_CONFIDENCE:
            print(f"[MOONSHOT] 🎯 Confidence {confidence:.2f} >= {AGENT_TRIGGER_CONFIDENCE} → Triggering main agent!")
            trigger_main_agent(channel, thread_ts)
        else:
            print(f"[MOONSHOT] ⚠️  Confidence {confidence:.2f} < {AGENT_TRIGGER_CONFIDENCE} → No action taken")
    else:
        print(f"[INTENT] 💤 low   action={action}  confidence={confidence:.2f}  :: {reason}")

    # Persist meta
    meta = store["threads"].get(tk) or {}
    meta.update({
        "last_analysis": {
            "at": _now_iso(),
            "result": result,
            "used_last_n": 10
        },
        "last_analysis_at": now,
    })
    store["threads"][tk] = meta
    save_store(store)

# ---------- Verification ----------
VERIFY_PATTERNS = [
    re.compile(r"^\s*verify\s+explicitly\s*$", re.IGNORECASE),
    re.compile(r"^\s*moonshot\s+verify\s*$", re.IGNORECASE),
]

def is_verify_explicitly(text: str) -> bool:
    return any(p.match((text or "").strip()) for p in VERIFY_PATTERNS)

def generate_verify_question(context_text: str) -> str:
    latest = context_text.splitlines()[-1] if context_text else ""
    return f"Please confirm: should I proceed with the detected action?\nLatest: \"{latest}\"\nReply 'Yes' or 'No'."

# ---------- events ----------
@app.event("message")
def on_message(body, say):
    event = body.get("event", {}) or {}
    if not event:
        return
    if event.get("bot_id"):
        return

    subtype = event.get("subtype")
    if subtype == "message_changed":
        msg = event.get("message", {}) or {}
        channel   = event.get("channel")
        user      = msg.get("user", "unknown")
        text      = msg.get("text", "")
        slack_ts  = msg.get("ts") or event.get("ts")
        thread_ts = msg.get("thread_ts") or slack_ts
    else:
        channel   = event.get("channel")
        user      = event.get("user", "unknown")
        text      = event.get("text", "")
        slack_ts  = event.get("ts")
        thread_ts = event.get("thread_ts") or slack_ts

    # Append to log
    append_event({
        "timestamp": _now_iso(),
        "slack_ts": slack_ts,
        "channel": channel,
        "thread_ts": thread_ts,
        "user": user,
        "type": "message",
        "text": text,
    })

    # Analyze and potentially trigger agent
    maybe_analyze_and_log(channel, thread_ts)

    # Manual verification
    if is_verify_explicitly(text):
        ctx = build_context_text(channel, thread_ts, CONTEXT_RECENT_N)
        question = generate_verify_question(ctx)
        say(thread_ts=thread_ts, text=f":question: *Verification needed*\n{question}")

# ---------- main ----------
if __name__ == "__main__":
    print("🚀 Moonshot Slack agent running (with agent triggering enabled)...")
    print(f"📊 Agent trigger confidence threshold: {AGENT_TRIGGER_CONFIDENCE}")
    print(f"💡 High-confidence intents will automatically trigger agent.py")
    SocketModeHandler(app, config.SLACK_APP_TOKEN).start()
