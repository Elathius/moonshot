"""
Main Agent (agent.py)
Reads context from moonshot.py's memory and decides which specialized agent to invoke.
Uses NVIDIA's nano v2 vl model for decision-making.
"""
import os
import json
import time
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime

import config

# Import specialized agents
from calendar_agent import CalendarAgent
from sheets_agent import SheetsAgent
from meet_agent import MeetAgent

class MainAgent:
    def __init__(self):
        self.memory_file = os.path.join(
            getattr(config, "MEMORY_DIR", "memory"), 
            "chat_memory.json"
        )
        self.calendar_agent = CalendarAgent()
        self.sheets_agent = SheetsAgent()
        self.meet_agent = MeetAgent()
        
        # NVIDIA API via OpenRouter
        self.api_key = getattr(config, "OPENROUTER_API_KEY", "")
        self.model = getattr(config, "OPENROUTER_MODEL", "nvidia/nemotron-mini-4b-instruct:free")
        
    def load_context(self) -> Dict[str, Any]:
        """Load complete context from moonshot's memory"""
        if not os.path.exists(self.memory_file):
            return {"events": [], "threads": {}}
        
        with open(self.memory_file, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def get_recent_conversation(self, channel: str, thread_ts: str, n: int = 20) -> List[Dict]:
        """Get recent messages from specific thread"""
        context = self.load_context()
        messages = []
        
        for event in reversed(context.get("events", [])):
            if event.get("channel") == channel and event.get("thread_ts") == thread_ts:
                messages.append(event)
                if len(messages) >= n:
                    break
        
        return list(reversed(messages))
    
    def analyze_with_nvidia(self, conversation: List[Dict], calendar_data: List[Dict] = None) -> Dict[str, Any]:
        """
        Use NVIDIA model to analyze conversation and decide action.
        Returns structured decision with agent to invoke and parameters.
        """
        # Build context string
        context_lines = []
        for msg in conversation[-15:]:  # Last 15 messages
            user = msg.get("user", "unknown")
            text = msg.get("text", "")
            timestamp = msg.get("timestamp", "")
            context_lines.append(f"[{timestamp}] {user}: {text}")
        
        context_text = "\n".join(context_lines)
        
        # Debug: Show what context is being analyzed
        if getattr(config, "DEBUG_LLM_RAW", False):
            print(f"\n[AGENT DEBUG] Conversation context being analyzed:")
            print(f"Number of messages: {len(conversation)}")
            print(f"Context text:\n{context_text}\n")
        
        # Add calendar context if available
        calendar_context = ""
        if calendar_data:
            calendar_context = "\n\nCurrent Calendar Events:\n"
            for event in calendar_data[:5]:
                calendar_context += f"- {event.get('summary', 'Untitled')}: {event.get('start', 'N/A')} to {event.get('end', 'N/A')}\n"
        
        system_prompt = """You are an intelligent agent coordinator. Analyze conversations and decide which specialized agent should handle the task.

Available agents:
1. CALENDAR - Schedule meetings, check availability, reschedule events, set reminders
2. MEET - Create Google Meet links, add to calendar events
3. SHEETS - Update Kanban board (New/Working/Finished columns), track tasks based on CONSENSUS
4. NONE - No action needed

CONSENSUS DETECTION FOR SHEETS:
- Detect when 2+ people AGREE on a task action
- Look for patterns:
  * Person A: asks/suggests task action
  * Person B: confirms/agrees (e.g., "yes", "sure", "I'll do it", "done", "finished")
- State changes from conversation:
  * "I'm working on it" / "I'll start" / "started" → Move to WORKING
  * "It's done" / "finished" / "completed" → Move to FINISHED  
  * "Let's add this" / "new task" → Add to NEW
  * "Put it back" / "not started" → Move to NEW
- Extract task identifier from natural language (fuzzy match accepted)
- ONLY act if you detect clear CONSENSUS from multiple people

Return ONLY valid JSON (no markdown, no extra text):
{
  "agent": "CALENDAR|MEET|SHEETS|NONE",
  "confidence": 0.0-1.0,
  "action": "brief description",
  "parameters": {
    "title": "meeting title or task name",
    "datetime": "YYYY-MM-DD HH:MM or 'today 3pm' or 'tomorrow 2:30pm'",
    "duration_minutes": 45,
    "attendees": [],
    "action": "add|move",
    "task_identifier": "partial task name for fuzzy match",
    "task_description": "full task details for new tasks",
    "column": "new|working|finished",
    "from_column": "new|working|finished",
    "to_column": "new|working|finished",
    "consensus_detected": true|false
  },
  "reasoning": "why this agent and action, include WHO agreed and WHAT they agreed on"
}

IMPORTANT: 
- For attendees, ONLY include valid email addresses (e.g., user@example.com)
- Do NOT include Slack user IDs or usernames
- For SHEETS actions, set consensus_detected=true only if 2+ people clearly agree
- Extract task name even if mentioned casually (e.g., "the dashboard thing" → "dashboard")"""

        user_prompt = f"""Conversation context:
{context_text}
{calendar_context}

Analyze this conversation and determine:
1. Is there a clear action request?
2. Which agent should handle it?
3. Extract specific parameters (dates, times, people, task details)

Return the JSON decision."""

        if not self.api_key:
            # Fallback heuristic
            return self._heuristic_decision(context_text)
        
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": getattr(config, "SITE_URL", "http://localhost"),
                    "X-Title": getattr(config, "SITE_NAME", "Moonshot"),
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.2,
                    "response_format": {"type": "json_object"}
                },
                timeout=30
            )
            
            response.raise_for_status()  # Raise exception for bad status codes
            
            data = response.json()
            
            # Debug output
            if getattr(config, "DEBUG_LLM_RAW", False):
                print(f"\n[AGENT DEBUG] Raw API Response:")
                print(f"Status: {response.status_code}")
                print(f"Data: {json.dumps(data, indent=2)}\n")
            
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
            
            if getattr(config, "DEBUG_LLM_RAW", False):
                print(f"[AGENT DEBUG] Content to parse: {content}\n")
            
            # Parse JSON response
            decision = self._safe_parse_json(content)
            
            if getattr(config, "DEBUG_LLM_RAW", False):
                print(f"[AGENT DEBUG] Parsed decision: {json.dumps(decision, indent=2)}\n")
            
            # Validate and fix structure
            if not decision.get("agent") or decision.get("agent") == "null":
                decision["agent"] = "NONE"
            if not isinstance(decision.get("confidence"), (int, float)):
                decision["confidence"] = 0.5
            if not decision.get("reasoning"):
                decision["reasoning"] = "No reasoning provided"
            if not decision.get("action"):
                decision["action"] = "no_action"
            
            return decision
            
        except Exception as e:
            print(f"[AGENT ERROR] NVIDIA analysis failed: {e}")
            return self._heuristic_decision(context_text)
    
    def _safe_parse_json(self, text: str) -> Dict[str, Any]:
        """Safely parse JSON from LLM response"""
        import re
        
        # Remove markdown code fences
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        text = text.strip()
        
        # Find JSON object
        start = text.find('{')
        end = text.rfind('}')
        
        if start != -1 and end != -1:
            text = text[start:end+1]
        
        try:
            return json.loads(text)
        except:
            return {
                "agent": "NONE",
                "confidence": 0.3,
                "action": "parsing_failed",
                "parameters": {},
                "reasoning": "Could not parse LLM response"
            }
    
    def _heuristic_decision(self, context_text: str) -> Dict[str, Any]:
        """Fallback heuristic when LLM unavailable"""
        lower = context_text.lower()
        
        # Calendar keywords
        if any(w in lower for w in ["schedule", "meeting", "book", "calendar", "tomorrow", "friday", "3pm", "time"]):
            return {
                "agent": "CALENDAR",
                "confidence": 0.6,
                "action": "schedule_meeting",
                "parameters": {"title": "Detected Meeting", "datetime": "tomorrow 3pm", "duration_minutes": 45},
                "reasoning": "Detected scheduling keywords"
            }
        
        # Sheets/Jira keywords
        if any(w in lower for w in ["task", "ticket", "kanban", "move to", "working", "finished", "done"]):
            return {
                "agent": "SHEETS",
                "confidence": 0.6,
                "action": "update_task",
                "parameters": {"task_description": "Detected task update", "column": "Working"},
                "reasoning": "Detected task management keywords"
            }
        
        # Meet keywords
        if any(w in lower for w in ["meet link", "google meet", "video call", "zoom"]):
            return {
                "agent": "MEET",
                "confidence": 0.6,
                "action": "create_meet_link",
                "parameters": {"title": "Detected Meeting"},
                "reasoning": "Detected meeting link request"
            }
        
        return {
            "agent": "NONE",
            "confidence": 0.3,
            "action": "no_action",
            "parameters": {},
            "reasoning": "No clear action detected"
        }
    
    def execute_decision(self, decision: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the decision by invoking appropriate agent"""
        agent_type = decision.get("agent", "NONE").upper()
        params = decision.get("parameters", {})
        
        result = {
            "success": False,
            "agent": agent_type,
            "action": decision.get("action"),
            "message": "",
            "details": {}
        }
        
        try:
            if agent_type == "CALENDAR":
                result = self.calendar_agent.execute(params)
            elif agent_type == "MEET":
                result = self.meet_agent.execute(params)
            elif agent_type == "SHEETS":
                result = self.sheets_agent.execute(params)
            elif agent_type == "NONE":
                result["message"] = "No action required"
                result["success"] = True
            else:
                result["message"] = f"Unknown agent: {agent_type}"
        
        except Exception as e:
            result["message"] = f"Execution failed: {str(e)}"
            result["error"] = str(e)
        
        return result
    
    def process_thread(self, channel: str, thread_ts: str) -> Dict[str, Any]:
        """Main entry point: analyze thread and execute action"""
        print(f"\n[MAIN AGENT] Processing thread {channel}:{thread_ts}")
        
        # Load conversation
        conversation = self.get_recent_conversation(channel, thread_ts)
        
        if not conversation:
            return {"success": False, "message": "No conversation found"}
        
        # Get calendar data for context
        calendar_data = self.calendar_agent.get_upcoming_events(days=7)
        
        # Analyze and decide
        print("[MAIN AGENT] Analyzing with NVIDIA model...")
        decision = self.analyze_with_nvidia(conversation, calendar_data)
        
        print(f"[MAIN AGENT] Decision: agent={decision.get('agent')}, confidence={decision.get('confidence'):.2f}")
        print(f"[MAIN AGENT] Reasoning: {decision.get('reasoning')}")
        
        # Execute if confidence is high enough
        confidence_threshold = getattr(config, "AGENT_ACTION_CONFIDENCE", 0.5)
        if decision.get("confidence", 0) < confidence_threshold:
            return {
                "success": False,
                "message": f"Confidence too low ({decision.get('confidence'):.2f} < {confidence_threshold})",
                "decision": decision
            }
        
        # Execute the action
        print(f"[MAIN AGENT] Executing action via {decision.get('agent')} agent...")
        result = self.execute_decision(decision)
        
        # Log the decision
        self._log_decision(decision, result)
        
        return {
            "success": result.get("success", False),
            "decision": decision,
            "result": result
        }
    
    def _log_decision(self, decision: Dict, result: Dict):
        """Log decision to a separate file for UI to read"""
        log_dir = getattr(config, "MEMORY_DIR", "memory")
        log_file = os.path.join(log_dir, "decision_history.json")
        
        # Load existing
        history = []
        if os.path.exists(log_file):
            with open(log_file, "r", encoding="utf-8") as f:
                try:
                    history = json.load(f)
                except:
                    history = []
        
        # Append new
        history.append({
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "decision": decision,
            "result": result
        })
        
        # Keep last 100
        history = history[-100:]
        
        # Save
        with open(log_file, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)


# CLI for testing
if __name__ == "__main__":
    import sys
    
    agent = MainAgent()
    
    if len(sys.argv) > 2:
        channel = sys.argv[1]
        thread_ts = sys.argv[2]
    else:
        # Use most recent thread from memory
        context = agent.load_context()
        threads = context.get("threads", {})
        if not threads:
            print("No threads found in memory. Run moonshot.py first.")
            sys.exit(1)
        
        # Get most recent thread
        latest_key = max(threads.keys(), key=lambda k: threads[k].get("last_ts", ""))
        channel, thread_ts = latest_key.split(":", 1)
        print(f"Using most recent thread: {channel}:{thread_ts}")
    
    result = agent.process_thread(channel, thread_ts)
    print(f"\n[RESULT] {json.dumps(result, indent=2)}")
