#!/usr/bin/env bash
# Start IntelliMac.ai server detached from the terminal so it keeps running.
cd "$(dirname "$0")"
LOG="server.log"

# Kill any previous instance (patterns avoid matching this script itself)
pkill -9 -f "uvicor[n]" 2>/dev/null
pkill -9 -f "backend.app.main[:]" 2>/dev/null
sleep 1

setsid nohup ./venv/bin/python run.py > "$LOG" 2>&1 < /dev/null &
echo "IntelliMac.ai started on http://localhost:8000  (log: $LOG, pid: $!)"
sleep 3
curl -s -m 3 http://localhost:8000/api/status || echo "(still starting...)"
echo
