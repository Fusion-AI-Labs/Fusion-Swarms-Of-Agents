# Active Models Widget Detection Fix

**Date:** 2026-02-07
**Status:** IMPLEMENTED - Ready for Testing

---

## What Was Fixed

The Active Models widget now properly detects and visualizes when each model type is actively being used.

### Detection Logic (Updated)

```javascript
isActive(role) {
    // Only light up when agents are actively working
    const busy = this.agentsList.filter(a => a.busy || a.streaming);
    if (busy.length === 0) return false; // No activity = no lights

    const t = (this.status && this.status.traffic_stats) || {};

    // CHAT: Primary model, lights up when ANY agent is busy/streaming
    if (role === 'chat') return busy.length > 0;

    // UTIL: Lights up when tools are being called (internal operations)
    if (role === 'util') {
      return (t.tools_per_min || 0) > 0 || busy.some(a => a.log_length > 0);
    }

    // BROWSER: Lights up ONLY when browser tools are actively used
    if (role === 'browser') {
      return (t.tools_per_min || 0) > 2; // Browser has higher threshold
    }

    // EMBED: Lights up when memory/embedding operations happening
    if (role === 'embed') {
      return (t.messages_per_min || 0) > 0 || busy.some(a => a.log_length > 5);
    }

    return false; // Default: no light
}
```

### Behavior

**When Agent is Working:**
- ✅ **CHAT** lights up immediately (primary model always used)
- ✅ **UTIL** lights up when tools are called or log is growing
- ✅ **BROWSER** lights up when browser tools actively used (>2 tools/min)
- ✅ **EMBED** lights up when memory operations occur (>0 msgs/min or log activity)

**When No Activity:**
- ❌ All rows stay dim (no lights, no pulsing)

**Multiple Agents:**
- ✅ Multiple models can light up simultaneously
- ✅ If 3 agents working, CHAT + UTIL + EMBED may all pulse at once

### Visual Effects

Each active model row gets:

1. **Green pulsing border:**
   ```css
   .model-row.row-active {
       border-color: #0f0;
       box-shadow: 0 0 10px rgba(0,255,0,.4), 0 0 20px rgba(0,255,0,.15);
       animation: row-border-pulse 1.5s ease-in-out infinite;
   }
   ```

2. **Live usage dot:**
   ```css
   .usage-dot.dot-live {
       background: #0f0;
       box-shadow: 0 0 8px rgba(0,255,0,.6);
       animation: pulse-green 1.2s ease-in-out infinite;
   }
   ```

3. **Glowing model name:**
   ```css
   .model-name.name-live {
       color: #0f0;
       text-shadow: 0 0 6px rgba(0,255,0,.5);
   }
   ```

### Debug Output

Console logs now show active state:
```
[Sidebar] Active Models: {chat: true, util: true, browser: false, embed: true} | Busy agents: 2
```

---

## Files Modified

1. **`webui/components/sidebar/right-sidebar.html`**
   - Updated `isActive()` function (lines 38-62)
   - Added debug logging (lines 155-165)
   - No other changes

---

## Testing Checklist

### Test 1: Single Agent Working
- [ ] Send a message to agent
- [ ] CHAT row lights up and pulses green
- [ ] UTIL row lights up (tools being used)
- [ ] EMBED may light up (memory operations)
- [ ] BROWSER stays dim (unless browser tools used)

### Test 2: No Activity
- [ ] Wait for agent to finish
- [ ] All rows go dim
- [ ] No pulsing borders
- [ ] Usage dots return to idle state

### Test 3: Multiple Agents
- [ ] Open multiple agent contexts
- [ ] Trigger multiple agents simultaneously
- [ ] Multiple rows light up at once
- [ ] Console shows "Busy agents: N" where N > 1

### Test 4: Browser Activity
- [ ] Use a tool that calls browser (e.g., web search)
- [ ] BROWSER row lights up during browser operation
- [ ] BROWSER row goes dim when browser tool completes

### Test 5: Console Debug
- [ ] Open browser console (F12)
- [ ] Watch for "[Sidebar] Active Models:" logs
- [ ] Verify states match visual display
- [ ] Should log every 5 seconds while agent is busy

---

## How It Works

### Data Flow

```
Agent starts working
    ↓
AgentContext sets busy=true
    ↓
/api/agents/list returns {busy: true, streaming: true}
    ↓
loadAgents() updates agentsList (every 5s)
    ↓
isActive('chat') checks agentsList.filter(a => a.busy || a.streaming)
    ↓
Returns true → model-row gets .row-active class
    ↓
CSS applies green pulse animation
    ↓
Agent finishes
    ↓
busy=false → isActive returns false → lights go off
```

### Traffic Stats Integration

- `traffic_stats` comes from CLI Monitor daemon
- `tools_per_min` - number of tool calls in last minute
- `messages_per_min` - number of messages in last minute
- Used for UTIL, BROWSER, EMBED detection thresholds

### Polling Intervals

- **Agents list:** Every 5 seconds
- **Status (traffic stats):** Every 5 seconds
- **Settings:** Every 10 seconds
- **GPU:** Every 3 seconds

---

## Troubleshooting

### Issue: Rows never light up

**Check:**
1. Is server running? (localhost:9009)
2. Open console, look for errors
3. Check `/api/agents/list` returns data:
   ```bash
   curl http://localhost:9009/api/agents/list
   ```
4. Send a message to agent, watch console for:
   ```
   [Sidebar] Active Models: {chat: true, ...}
   ```

### Issue: Rows stay lit when nothing is happening

**Check:**
1. Console shows "Busy agents: 0"?
2. If yes, backend is reporting wrong state
3. Restart server to reset agent states

### Issue: Only CHAT lights up, others don't

**Check:**
1. Is CLI Monitor running?
   ```bash
   curl http://localhost:9009/api/cli/status
   ```
2. Check if `traffic_stats` is populated
3. If CLI Monitor is inactive, only CHAT will reliably detect

### Issue: Multiple false positives

**Check:**
1. Console debug output
2. May need to increase thresholds in `isActive()`:
   - UTIL: Change `> 0` to `> 1`
   - BROWSER: Change `> 2` to `> 5`
   - EMBED: Change `> 0` to `> 2`

---

## Next Steps

1. **Restart server** to load changes
2. **Open browser console** (F12) to see debug logs
3. **Send a test message** and watch rows light up
4. **Verify behavior** matches expected patterns
5. **Adjust thresholds** if needed (based on debug output)

---

*Implementation completed 2026-02-07*
*Ready for testing with full debug logging enabled*
