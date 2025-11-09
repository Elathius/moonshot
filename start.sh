#!/bin/bash
# start.sh - Launch all components of the Moonshot system

echo "🚀 Starting Moonshot Multi-Agent System..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    echo "📥 Installing dependencies..."
    pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
else
    source venv/bin/activate
fi

# Check if secrets.py exists
if [ ! -f "secrets.py" ]; then
    echo "⚠️  secrets.py not found!"
    echo "Please copy secrets_template.py to secrets.py and fill in your credentials."
    exit 1
fi

# Check if service account exists
if [ ! -f "service_account.json" ]; then
    echo "⚠️  service_account.json not found!"
    echo "Please download your Google Cloud service account key."
    exit 1
fi

# Create memory directory
mkdir -p memory/threads

echo ""
echo "✅ Prerequisites checked"
echo ""
echo "Starting components..."
echo ""

# Start moonshot.py in background
echo "🌙 Starting Slack monitor (moonshot.py)..."
python moonshot.py > logs/moonshot.log 2>&1 &
MOONSHOT_PID=$!
echo "   PID: $MOONSHOT_PID"

# Wait a moment
sleep 2

# Start server.py in background
echo "🖥️  Starting web server (server.py)..."
python server.py > logs/server.log 2>&1 &
SERVER_PID=$!
echo "   PID: $SERVER_PID"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ Moonshot is running!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📊 Dashboard: http://localhost:5000"
echo "🌙 Moonshot PID: $MOONSHOT_PID"
echo "🖥️  Server PID: $SERVER_PID"
echo ""
echo "📝 Logs:"
echo "   - moonshot: tail -f logs/moonshot.log"
echo "   - server:   tail -f logs/server.log"
echo ""
echo "To stop: kill $MOONSHOT_PID $SERVER_PID"
echo "Or run: ./stop.sh"
echo ""

# Save PIDs for stop script
echo $MOONSHOT_PID > logs/moonshot.pid
echo $SERVER_PID > logs/server.pid

# Keep script running and tail logs
echo "Press Ctrl+C to stop all services"
echo ""

# Trap Ctrl+C
trap "echo ''; echo 'Stopping services...'; kill $MOONSHOT_PID $SERVER_PID 2>/dev/null; echo 'Stopped.'; exit 0" INT

# Wait for both processes
wait
