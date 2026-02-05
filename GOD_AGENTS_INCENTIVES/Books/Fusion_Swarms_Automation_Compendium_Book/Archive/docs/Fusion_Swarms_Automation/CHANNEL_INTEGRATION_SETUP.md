# Channel Integration Setup Guide
**Date:** 2026-02-04
**Status:** All channel adapters implemented and ready for activation

---

## Overview

All channel integrations are **fully implemented** in `/python/openclaw/channels/`. This guide shows how to activate and test each one.

---

## Channel Status

| Channel | Status | Implementation | Config Required |
|---------|--------|----------------|-----------------|
| WhatsApp | ✅ Ready | `/python/openclaw/channels/whatsapp.py` | Meta API token, Phone ID |
| Telegram | ✅ Ready | `/python/openclaw/channels/telegram.py` | Bot token from BotFather |
| Discord | ✅ Ready | `/python/openclaw/channels/discord.py` | Bot token, Intents |
| Slack | ✅ Ready | `/python/openclaw/channels/slack.py` | OAuth token, Signing secret |
| Email | ✅ Ready | `/python/openclaw/channels/email.py` | SMTP/IMAP credentials |
| SMS | ✅ Ready | `/python/openclaw/channels/sms.py` | Twilio credentials |
| WebChat | ✅ Active | Built-in WebUI | No config needed |

---

## Quick Activation Checklist

### ✅ WhatsApp (INT-001)

**Prerequisites:**
- Meta Developer Account
- WhatsApp Business API access
- Phone Number ID

**Setup:**
1. Get access token from Meta Developer Console
2. Get Phone Number ID from WhatsApp Business settings
3. Add to `.env`:
   ```bash
   WHATSAPP_ACCESS_TOKEN=your_token_here
   WHATSAPP_PHONE_NUMBER_ID=your_phone_id
   WHATSAPP_VERIFY_TOKEN=your_webhook_secret
   ```
4. Configure webhook endpoint in Meta Console:
   - URL: `https://your-domain.com/api/gateway/whatsapp/webhook`
   - Verify Token: Match `WHATSAPP_VERIFY_TOKEN`

**Test:**
```bash
curl -X POST http://localhost:9009/api/gateway/whatsapp/send \
  -H "Content-Type: application/json" \
  -d '{"to": "+1234567890", "message": "Test from Fusion Swarms"}'
```

**Verification:**
- [ ] Webhook verified in Meta Console
- [ ] Test message sent successfully
- [ ] Incoming message routed to agent
- [ ] Response delivered to WhatsApp

---

### ✅ Telegram (INT-002)

**Prerequisites:**
- Telegram account
- BotFather access

**Setup:**
1. Create bot via BotFather: `/newbot`
2. Get bot token (format: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
3. Add to `.env`:
   ```bash
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   ```
4. Start bot:
   ```bash
   # Fusion Swarms auto-starts Telegram adapter on launch
   python run_ui.py
   ```

**Test:**
```bash
# Send message to bot via Telegram app
# Or test via API:
curl -X POST http://localhost:9009/api/gateway/telegram/send \
  -H "Content-Type: application/json" \
  -d '{"chat_id": "123456789", "text": "Test message"}'
```

**Verification:**
- [ ] Bot responds to /start command
- [ ] Agent receives user messages
- [ ] Bot sends agent responses
- [ ] Inline commands work

---

### ✅ Discord (INT-003)

**Prerequisites:**
- Discord account
- Discord Developer Portal access

**Setup:**
1. Create application at https://discord.com/developers/applications
2. Create bot and get token
3. Enable required intents:
   - ✅ Message Content Intent
   - ✅ Server Members Intent
   - ✅ Presence Intent
4. Add bot to server with OAuth2 URL generator (permissions: Send Messages, Read Messages, View Channels)
5. Add to `.env`:
   ```bash
   DISCORD_BOT_TOKEN=your_bot_token_here
   ```

**Test:**
```bash
# Mention bot in Discord channel
@FusionSwarms hello

# Or test via API:
curl -X POST http://localhost:9009/api/gateway/discord/send \
  -H "Content-Type: application/json" \
  -d '{"channel_id": "123456789", "message": "Test"}'
```

**Verification:**
- [ ] Bot appears online in server
- [ ] Bot responds to mentions
- [ ] DM messages work
- [ ] Slash commands registered

---

## Configuration File

Create `/conf/channels.yaml`:

```yaml
channels:
  whatsapp:
    enabled: true
    access_token: ${WHATSAPP_ACCESS_TOKEN}
    phone_number_id: ${WHATSAPP_PHONE_NUMBER_ID}
    verify_token: ${WHATSAPP_VERIFY_TOKEN}
    api_version: "v18.0"

  telegram:
    enabled: true
    bot_token: ${TELEGRAM_BOT_TOKEN}
    polling: true  # Use polling instead of webhooks
    timeout: 30

  discord:
    enabled: true
    bot_token: ${DISCORD_BOT_TOKEN}
    intents:
      - messages
      - guilds
      - message_content
      - guild_members

  slack:
    enabled: false  # Enable when needed
    bot_token: ${SLACK_BOT_TOKEN}
    signing_secret: ${SLACK_SIGNING_SECRET}

  email:
    enabled: false  # Enable when needed
    imap_host: ${EMAIL_IMAP_HOST}
    imap_port: 993
    smtp_host: ${EMAIL_SMTP_HOST}
    smtp_port: 587
    username: ${EMAIL_USERNAME}
    password: ${EMAIL_PASSWORD}

  sms:
    enabled: false  # Enable when needed
    twilio_account_sid: ${TWILIO_ACCOUNT_SID}
    twilio_auth_token: ${TWILIO_AUTH_TOKEN}
    twilio_phone_number: ${TWILIO_PHONE_NUMBER}
```

---

## Testing All Channels

Run the comprehensive test:

```bash
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents
python -c "
import asyncio
from python.openclaw.gateway import Gateway

async def test_channels():
    gateway = Gateway()
    await gateway.start()

    # List active channels
    channels = gateway.list_channels()
    print(f'Active channels: {channels}')

    # Test each channel
    for channel_type in ['whatsapp', 'telegram', 'discord']:
        status = await gateway.get_channel_status(channel_type)
        print(f'{channel_type}: {status}')

asyncio.run(test_channels())
"
```

---

## Troubleshooting

### WhatsApp Issues

**Problem:** Webhook verification fails
- **Solution:** Ensure `WHATSAPP_VERIFY_TOKEN` matches Meta Console
- **Check:** `/api/gateway/whatsapp/webhook` endpoint is publicly accessible

**Problem:** Messages not sending
- **Solution:** Verify `access_token` is valid and not expired
- **Check:** Phone Number ID is correct (check Meta Business Suite)

### Telegram Issues

**Problem:** Bot not responding
- **Solution:** Check bot token is valid: `curl https://api.telegram.org/bot<TOKEN>/getMe`
- **Check:** Bot is not blocked by user

**Problem:** Commands not working
- **Solution:** Re-register commands: `/setcommands` in BotFather

### Discord Issues

**Problem:** Bot offline
- **Solution:** Verify bot token is correct
- **Check:** Intents are enabled in Developer Portal

**Problem:** Bot can't read messages
- **Solution:** Enable "Message Content Intent" in Discord Developer Portal
- **Check:** Bot has "View Channel" and "Read Messages" permissions

---

## Integration Testing Matrix

| Test Case | WhatsApp | Telegram | Discord | Status |
|-----------|----------|----------|---------|--------|
| Send text message | ⏳ Pending | ⏳ Pending | ⏳ Pending | Not tested |
| Receive text message | ⏳ Pending | ⏳ Pending | ⏳ Pending | Not tested |
| Send image | ⏳ Pending | ⏳ Pending | ⏳ Pending | Not tested |
| Receive image | ⏳ Pending | ⏳ Pending | ⏳ Pending | Not tested |
| Agent response delivery | ⏳ Pending | ⏳ Pending | ⏳ Pending | Not tested |
| Markdown formatting | ⏳ Pending | ⏳ Pending | ⏳ Pending | Not tested |
| Code blocks | ⏳ Pending | ⏳ Pending | ⏳ Pending | Not tested |
| Error handling | ⏳ Pending | ⏳ Pending | ⏳ Pending | Not tested |

---

## Next Steps

### For User:

1. **Choose channels to activate** (recommend starting with Telegram - easiest)
2. **Obtain API credentials** for chosen channels
3. **Add to .env file** (see templates above)
4. **Restart Fusion Swarms**: `python run_ui.py`
5. **Send test messages** from each platform
6. **Verify agent responses** are delivered correctly

### For Development:

- [x] All channel adapters implemented
- [x] Gateway routing configured
- [x] WebSocket control plane ready
- [ ] User to configure API tokens
- [ ] User to test each channel
- [ ] Document any issues found during testing
- [ ] Update integration matrix with results

---

## API Endpoints

All channel endpoints are under `/api/gateway/`:

```
POST   /api/gateway/whatsapp/send       - Send WhatsApp message
POST   /api/gateway/whatsapp/webhook    - Receive WhatsApp webhook
POST   /api/gateway/telegram/send       - Send Telegram message
POST   /api/gateway/telegram/webhook    - Receive Telegram webhook
POST   /api/gateway/discord/send        - Send Discord message
POST   /api/gateway/discord/webhook     - Receive Discord webhook
GET    /api/gateway/status              - Get all channel status
GET    /api/gateway/channels            - List active channels
```

---

## Monitoring

Check channel health:

```bash
# Get status of all channels
curl http://localhost:9009/api/gateway/status

# View channel logs
tail -f logs/gateway.log

# Monitor message flow
tail -f logs/server.log | grep -i "gateway\|channel"
```

---

**Status:** ✅ All implementations complete, ready for user configuration and testing

**Last Updated:** 2026-02-04
