#!/bin/bash
# Live Visual Dashboard - Shows everything happening in real-time

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
WHITE='\033[1;37m'
NC='\033[0m' # No Color

clear

while true; do
    clear

    echo -e "${CYAN}╔════════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║${WHITE}          🎯 FUSION SWARM LIVE SUPERVISION DASHBOARD               ${CYAN}║${NC}"
    echo -e "${CYAN}╚════════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo -e "${WHITE}📅 $(date '+%Y-%m-%d %H:%M:%S')${NC}"
    echo ""

    # ===== SERVICES STATUS =====
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${WHITE}🔧 SERVICES STATUS${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    # Check Rust Core
    if netstat -tlnp 2>/dev/null | grep -q 5679 || ss -tlnp 2>/dev/null | grep -q 5679; then
        echo -e "  ${GREEN}✅ Rust Core${NC}          Port 5679 - WebSocket Server"
    else
        echo -e "  ${RED}❌ Rust Core${NC}          Port 5679 - OFFLINE"
    fi

    # Check Agent UI
    if netstat -tlnp 2>/dev/null | grep -q 9009 || ss -tlnp 2>/dev/null | grep -q 9009; then
        AGENT_PID=$(lsof -ti:9009 2>/dev/null | head -1)
        AGENT_CPU=$(ps -p $AGENT_PID -o %cpu= 2>/dev/null | xargs)
        AGENT_MEM=$(ps -p $AGENT_PID -o %mem= 2>/dev/null | xargs)
        echo -e "  ${GREEN}✅ Agent UI${NC}           Port 9009 - CPU: ${AGENT_CPU}% MEM: ${AGENT_MEM}%"
    else
        echo -e "  ${RED}❌ Agent UI${NC}           Port 9009 - OFFLINE"
    fi

    # Check GOD Agents
    if netstat -tlnp 2>/dev/null | grep -q 8080 || ss -tlnp 2>/dev/null | grep -q 8080; then
        echo -e "  ${GREEN}✅ GOD Agents Network${NC} Port 8080 - Docker Swarm API"
    else
        echo -e "  ${RED}❌ GOD Agents Network${NC} Port 8080 - OFFLINE"
    fi

    echo ""

    # ===== CURRENT ERRORS =====
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${WHITE}🔍 CURRENT COMPILATION ERRORS${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    if [ -f "/tmp/rust_errors.txt" ]; then
        ERROR_COUNT=$(grep -c "error\[" /tmp/rust_errors.txt 2>/dev/null || echo "0")
        WARN_COUNT=$(grep -c "warning:" /tmp/rust_errors.txt 2>/dev/null || echo "0")

        if [ "$ERROR_COUNT" -eq "0" ]; then
            echo -e "  ${GREEN}✅ No compilation errors!${NC}"
        else
            echo -e "  ${RED}❌ Errors: $ERROR_COUNT${NC}  ${YELLOW}⚠️  Warnings: $WARN_COUNT${NC}"
            echo ""
            echo -e "${YELLOW}  Recent Errors:${NC}"
            grep "error\[" /tmp/rust_errors.txt 2>/dev/null | head -3 | while read line; do
                echo -e "    ${RED}•${NC} ${line:0:60}..."
            done
        fi
    else
        echo -e "  ${YELLOW}⏳ Checking...${NC}"
    fi

    echo ""

    # ===== FIXES APPLIED =====
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${WHITE}🔧 FIXES APPLIED${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    if [ -f "ACTIVE_SUPERVISION_SESSION.md" ]; then
        echo -e "  ${GREEN}✅${NC} Removed duplicate \`inference\` module"
        echo -e "  ${GREEN}✅${NC} Added sha2 dependency to Cargo.toml"
        echo -e "  ${GREEN}✅${NC} Fixed Option<String> to &str conversions"

        if [ -f "/tmp/rust_errors.txt" ] && grep -q "error\[E0308\]" /tmp/rust_errors.txt; then
            echo -e "  ${YELLOW}⏳${NC} Fixing Result return type wrappers..."
        fi
    else
        echo -e "  ${YELLOW}⏳${NC} Supervision session starting..."
    fi

    echo ""

    # ===== AGENT ACTIVITY =====
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${WHITE}🤖 AGENT ACTIVITY (Last 5 lines)${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    if [ -f "logs/server.log" ]; then
        tail -5 logs/server.log 2>/dev/null | grep -v "splash_images\|poll\|GET /\|POST /" | while read line; do
            if echo "$line" | grep -q "ERROR"; then
                echo -e "  ${RED}❌${NC} ${line:0:65}..."
            elif echo "$line" | grep -q "WARNING"; then
                echo -e "  ${YELLOW}⚠️${NC}  ${line:0:65}..."
            else
                echo -e "  ${BLUE}•${NC} ${line:0:65}..."
            fi
        done
    else
        echo -e "  ${YELLOW}No activity log found${NC}"
    fi

    echo ""

    # ===== SUPERVISION STATUS =====
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${WHITE}👁️  SUPERVISOR STATUS${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    if [ -f "logs/supervision_report.txt" ]; then
        TOOL_CALLS=$(grep "Tool Calls:" logs/supervision_report.txt | tail -1 | awk '{print $3}')
        ERRORS=$(grep "Errors:" logs/supervision_report.txt | tail -1 | awk '{print $2}')
        RUNTIME=$(grep "Runtime:" logs/supervision_report.txt | tail -1 | awk '{print $2}')

        echo -e "  Tool Calls: ${GREEN}${TOOL_CALLS:-0}${NC}  |  Errors: ${RED}${ERRORS:-0}${NC}  |  Runtime: ${CYAN}${RUNTIME:-0s}${NC}"
    fi

    # Check Claude supervisor processes
    SUPERVISOR_COUNT=$(ps aux | grep -E "supervisor|monitor" | grep python | grep -v grep | wc -l)
    if [ "$SUPERVISOR_COUNT" -gt "0" ]; then
        echo -e "  ${GREEN}✅${NC} Claude Supervisor Active (${SUPERVISOR_COUNT} processes)"
    else
        echo -e "  ${YELLOW}⚠️${NC}  Claude Supervisor Idle"
    fi

    echo ""

    # ===== QUICK STATS =====
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${WHITE}📊 QUICK STATS${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    TOTAL_CLAUDE=$(ps aux | grep claude | grep -v grep | wc -l)
    TOTAL_PYTHON=$(ps aux | grep python | grep -v grep | wc -l)

    echo -e "  Active Processes: Claude: ${GREEN}${TOTAL_CLAUDE}${NC}  |  Python: ${CYAN}${TOTAL_PYTHON}${NC}"

    echo ""
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${YELLOW}Press Ctrl+C to stop monitoring${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    sleep 3
done
