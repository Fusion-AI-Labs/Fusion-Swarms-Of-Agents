#!/bin/bash
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents

echo "🔄 RESTARTING AGENT with supervisor systems..."
sleep 1

# Kill old agent
ps aux | grep "run_ui.py" | grep -v grep | awk '{print $2}' | xargs kill -9 2>/dev/null
sleep 2

# Start new agent with supervisors
nohup python run_ui.py --port=9009 > logs/run_ui_supervised.log 2>&1 &
sleep 3

echo "✅ Agent restarted with GOD Agents Supervisor and Self-Supervisor ACTIVE"
echo ""
ps aux | grep "run_ui.py" | grep -v grep
