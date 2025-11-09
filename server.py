"""
Backend Server (server.py)
Flask server that connects the HTML UI with the agent system
"""
from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_cors import CORS
import os
import json
import threading
import time
from datetime import datetime

from agent import MainAgent
import config

app = Flask(__name__, static_folder='.', template_folder='.')
CORS(app)

# Initialize main agent
main_agent = MainAgent()

# Memory paths
MEMORY_DIR = getattr(config, "MEMORY_DIR", "memory")
CHAT_MEMORY_FILE = os.path.join(MEMORY_DIR, "chat_memory.json")
DECISION_HISTORY_FILE = os.path.join(MEMORY_DIR, "decision_history.json")


@app.route('/')
def index():
    """Serve the main HTML dashboard"""
    return send_from_directory('.', 'mainui.html')


@app.route('/api/chat_messages', methods=['GET'])
def get_chat_messages():
    """Get recent chat messages for the thinking area"""
    try:
        if not os.path.exists(CHAT_MEMORY_FILE):
            return jsonify({"messages": []})
        
        with open(CHAT_MEMORY_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Get last 20 events
        events = data.get('events', [])[-20:]
        
        # Format for UI
        messages = []
        for event in events:
            messages.append({
                "timestamp": event.get("timestamp"),
                "user": event.get("user"),
                "text": event.get("text"),
                "channel": event.get("channel"),
                "thread_ts": event.get("thread_ts")
            })
        
        return jsonify({"messages": messages})
    
    except Exception as e:
        return jsonify({"error": str(e), "messages": []}), 500


@app.route('/api/decisions', methods=['GET'])
def get_decisions():
    """Get decision history for the right panel"""
    try:
        if not os.path.exists(DECISION_HISTORY_FILE):
            return jsonify({"decisions": []})
        
        with open(DECISION_HISTORY_FILE, 'r', encoding='utf-8') as f:
            decisions = json.load(f)
        
        # Get last 10 decisions
        decisions = decisions[-10:]
        
        # Format for UI
        formatted = []
        for dec in decisions:
            decision_data = dec.get("decision", {})
            result_data = dec.get("result", {})
            
            formatted.append({
                "id": len(formatted) + 1,
                "timestamp": dec.get("timestamp"),
                "agent": decision_data.get("agent"),
                "action": decision_data.get("action"),
                "confidence": decision_data.get("confidence"),
                "success": result_data.get("success"),
                "message": result_data.get("message"),
                "details": result_data.get("details", {})
            })
        
        return jsonify({"decisions": formatted})
    
    except Exception as e:
        return jsonify({"error": str(e), "decisions": []}), 500


@app.route('/api/agent_thoughts', methods=['GET'])
def get_agent_thoughts():
    """Get agent reasoning for the thinking area"""
    try:
        if not os.path.exists(DECISION_HISTORY_FILE):
            return jsonify({"thoughts": []})
        
        with open(DECISION_HISTORY_FILE, 'r', encoding='utf-8') as f:
            decisions = json.load(f)
        
        # Get last decision
        if not decisions:
            return jsonify({"thoughts": []})
        
        last_decision = decisions[-1]
        decision_data = last_decision.get("decision", {})
        
        # Generate thought items from decision
        thoughts = [
            {
                "type": "reading",
                "label": "[A] Reading context",
                "content": f"Analyzing recent Slack messages..."
            },
            {
                "type": "intent",
                "label": "[A] Intent detected",
                "content": f"Agent: {decision_data.get('agent')}"
            },
            {
                "type": "confidence",
                "label": "[A] Confidence score",
                "content": f"Confidence: {decision_data.get('confidence', 0):.2f}",
                "badge": "HIGH" if decision_data.get('confidence', 0) > 0.7 else "MEDIUM"
            },
            {
                "type": "decision",
                "label": "[A] Reasoning",
                "content": decision_data.get("reasoning", "No reasoning provided")
            }
        ]
        
        return jsonify({"thoughts": thoughts})
    
    except Exception as e:
        return jsonify({"error": str(e), "thoughts": []}), 500


@app.route('/api/trigger_analysis', methods=['POST'])
def trigger_analysis():
    """Manually trigger agent analysis on most recent thread"""
    try:
        data = request.json
        channel = data.get('channel')
        thread_ts = data.get('thread_ts')
        
        # If not provided, get most recent thread
        if not channel or not thread_ts:
            context = main_agent.load_context()
            threads = context.get("threads", {})
            
            if not threads:
                return jsonify({
                    "success": False,
                    "message": "No threads found in memory"
                }), 400
            
            # Get most recent thread
            latest_key = max(threads.keys(), key=lambda k: threads[k].get("last_ts", ""))
            channel, thread_ts = latest_key.split(":", 1)
        
        # Run agent analysis in background thread
        def run_analysis():
            result = main_agent.process_thread(channel, thread_ts)
            print(f"[SERVER] Analysis result: {json.dumps(result, indent=2)}")
        
        thread = threading.Thread(target=run_analysis)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            "success": True,
            "message": f"Analysis triggered for {channel}:{thread_ts}",
            "channel": channel,
            "thread_ts": thread_ts
        })
    
    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


@app.route('/api/send_message', methods=['POST'])
def send_message():
    """Handle messages from the UI input field"""
    try:
        data = request.json
        message = data.get('message', '')
        
        if not message:
            return jsonify({"success": False, "message": "Empty message"}), 400
        
        # Check if it's a command
        if message.lower().startswith('analyze') or message.lower().startswith('run agent'):
            # Trigger analysis
            return trigger_analysis()
        
        # Otherwise, just acknowledge
        return jsonify({
            "success": True,
            "message": "Message received",
            "response": f"Processed: {message}"
        })
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/rollback', methods=['POST'])
def rollback_decision():
    """Handle rollback requests from UI"""
    try:
        data = request.json
        decision_id = data.get('decision_id')
        
        # This is a placeholder - implement actual rollback logic
        # You would need to store state snapshots and restore them
        
        return jsonify({
            "success": True,
            "message": f"Rollback to decision {decision_id} initiated",
            "note": "Rollback functionality requires state snapshots - not yet implemented"
        })
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route('/api/chat', methods=['POST'])
def chat_with_agent():
    """Handle chat messages from UI"""
    try:
        data = request.json
        message = data.get('message', '')
        
        if not message:
            return jsonify({"success": False, "response": "Empty message"}), 400
        
        # Load context
        context = main_agent.load_context()
        recent_events = context.get('events', [])[-10:]
        
        # Build conversation context
        context_lines = []
        for event in recent_events:
            user = event.get('user', 'unknown')
            text = event.get('text', '')
            context_lines.append(f"{user}: {text}")
        
        context_text = "\n".join(context_lines)
        
        # Query NVIDIA model
        import requests
        
        headers = {
            "Authorization": f"Bearer {getattr(config, 'OPENROUTER_API_KEY', '')}",
            "Content-Type": "application/json"
        }
        
        system_msg = f"""You are Moonshot, an AI assistant managing Slack, Calendar, and Sheets.

Recent conversation context:
{context_text}

Answer the user's question based on this context and your knowledge of the system."""
        
        payload = {
            "model": getattr(config, "OPENROUTER_MODEL", "nvidia/llama-3.1-nemotron-70b-instruct"),
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": message}
            ],
            "temperature": 0.7
        }
        
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        data = response.json()
        ai_response = data.get("choices", [{}])[0].get("message", {}).get("content", "I couldn't generate a response.")
        
        return jsonify({
            "success": True,
            "response": ai_response
        })
        
    except Exception as e:
        return jsonify({"success": False, "response": f"Error: {str(e)}"}), 500


@app.route('/api/console_logs', methods=['GET'])
def get_console_logs():
    """Get recent console-style logs"""
    try:
        # Read decision history for log-style output
        if not os.path.exists(DECISION_HISTORY_FILE):
            return jsonify({"logs": []})
        
        with open(DECISION_HISTORY_FILE, 'r', encoding='utf-8') as f:
            decisions = json.load(f)
        
        logs = []
        for dec in decisions[-20:]:  # Last 20 decisions
            timestamp = dec.get("timestamp", "")
            decision_data = dec.get("decision", {})
            result_data = dec.get("result", {})
            
            agent = decision_data.get("agent", "UNKNOWN")
            confidence = decision_data.get("confidence", 0)
            action = decision_data.get("action", "")
            success = result_data.get("success", False)
            message = result_data.get("message", "")
            
            logs.append({
                "timestamp": timestamp,
                "level": "SUCCESS" if success else "ERROR",
                "source": agent,
                "message": f"[{agent}] {action} (confidence: {confidence:.2f}) - {message}"
            })
        
        return jsonify({"logs": logs})
        
    except Exception as e:
        return jsonify({"error": str(e), "logs": []}), 500


@app.route('/api/status', methods=['GET'])
def get_status():
    """Get overall system status"""
    try:
        # Check if moonshot is running by checking memory file timestamp
        moonshot_running = False
        if os.path.exists(CHAT_MEMORY_FILE):
            mod_time = os.path.getmtime(CHAT_MEMORY_FILE)
            age_seconds = time.time() - mod_time
            moonshot_running = age_seconds < 60  # Active if updated in last minute
        
        # Count events and decisions
        num_events = 0
        if os.path.exists(CHAT_MEMORY_FILE):
            with open(CHAT_MEMORY_FILE, 'r') as f:
                data = json.load(f)
                num_events = len(data.get('events', []))
        
        num_decisions = 0
        if os.path.exists(DECISION_HISTORY_FILE):
            with open(DECISION_HISTORY_FILE, 'r') as f:
                decisions = json.load(f)
                num_decisions = len(decisions)
        
        return jsonify({
            "moonshot_running": moonshot_running,
            "num_events": num_events,
            "num_decisions": num_decisions,
            "timestamp": datetime.now().isoformat()
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# Auto-refresh endpoint for live updates
@app.route('/api/stream')
def stream():
    """Server-sent events for live updates"""
    def event_stream():
        last_event_count = 0
        last_decision_count = 0
        
        while True:
            try:
                # Check for new events
                if os.path.exists(CHAT_MEMORY_FILE):
                    with open(CHAT_MEMORY_FILE, 'r') as f:
                        data = json.load(f)
                        current_events = len(data.get('events', []))
                        
                        if current_events > last_event_count:
                            yield f"data: {json.dumps({'type': 'new_message', 'count': current_events})}\n\n"
                            last_event_count = current_events
                
                # Check for new decisions
                if os.path.exists(DECISION_HISTORY_FILE):
                    with open(DECISION_HISTORY_FILE, 'r') as f:
                        decisions = json.load(f)
                        current_decisions = len(decisions)
                        
                        if current_decisions > last_decision_count:
                            yield f"data: {json.dumps({'type': 'new_decision', 'count': current_decisions})}\n\n"
                            last_decision_count = current_decisions
                
                time.sleep(2)  # Check every 2 seconds
                
            except Exception as e:
                print(f"[STREAM ERROR] {e}")
                time.sleep(5)
    
    return app.response_class(
        event_stream(),
        mimetype='text/event-stream'
    )


if __name__ == '__main__':
    import sys
    
    # Handle --help flag
    if len(sys.argv) > 1 and sys.argv[1] in ['--help', '-h', 'help']:
        print("🚀 Moonshot Dashboard Server")
        print("\nUsage:")
        print("  python server.py [PORT]")
        print("\nExamples:")
        print("  python server.py        # Run on default port 5002")
        print("  python server.py 8080   # Run on port 8080")
        print("  python server.py 3000   # Run on port 3000")
        print("\nOptions:")
        print("  PORT        Port number to run the server on (default: 5002)")
        print("  --help, -h  Show this help message")
        sys.exit(0)
    
    # Get port from command line or use default
    port = 5002
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
            if port < 1 or port > 65535:
                print(f"❌ Error: Port must be between 1 and 65535")
                sys.exit(1)
        except ValueError:
            print(f"❌ Error: Invalid port number '{sys.argv[1]}'")
            print("Run 'python server.py --help' for usage information")
            sys.exit(1)
    
    print("🚀 Starting Moonshot Dashboard Server...")
    print(f"📊 Dashboard: http://localhost:{port}")
    print(f"🔧 API: http://localhost:{port}/api/status")
    print("\nMake sure moonshot.py is running to see live data!\n")
    
    app.run(debug=True, host='0.0.0.0', port=port, threaded=True)
