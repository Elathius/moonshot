#!/bin/bash
# stop.sh - Stop all Moonshot services

echo "🛑 Stopping Moonshot services..."

if [ -f "logs/moonshot.pid" ]; then
    MOONSHOT_PID=$(cat logs/moonshot.pid)
    kill $MOONSHOT_PID 2>/dev/null
    echo "   Stopped moonshot.py (PID: $MOONSHOT_PID)"
    rm logs/moonshot.pid
fi

if [ -f "logs/server.pid" ]; then
    SERVER_PID=$(cat logs/server.pid)
    kill $SERVER_PID 2>/dev/null
    echo "   Stopped server.py (PID: $SERVER_PID)"
    rm logs/server.pid
fi

echo "✅ All services stopped"
