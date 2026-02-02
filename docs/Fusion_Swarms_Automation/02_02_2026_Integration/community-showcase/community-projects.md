# Community Projects

Featured projects from the Fusion Swarms community.

---

## iOS App via Telegram

Built a complete iOS app with maps and voice recording, deployed to TestFlight entirely via Telegram chat.

**Stack:**
- SwiftUI
- MapKit
- AVFoundation (voice)
- TestFlight distribution

**Process:**
1. Requested app features in Telegram
2. Fusion generated Swift code
3. Iterated on UI/UX
4. Built and signed locally
5. Uploaded to TestFlight

**Result:** Full-featured iOS app without opening Xcode

---

## Oura Ring Health Assistant

Personal AI health assistant integrating Oura ring data with calendar, appointments, and gym schedule.

**Data Sources:**
- Oura Ring (sleep, readiness, activity)
- Calendar events
- Gym booking system
- Weather

**Insights:**
- Optimal workout timing
- Recovery recommendations
- Sleep improvement suggestions
- Daily readiness briefing

---

## Dream Team (14+ Agents)

14+ agents under one Fusion Gateway with orchestrator delegating to workers. Comprehensive technical write-up covering the Dream Team roster, model selection, sandboxing, webhooks, heartbeats, and delegation flows.

**Architecture:**
- **Orchestrator:** High-level planning and delegation
- **Specialists:** Domain-specific agents (code, research, creative, etc.)
- **Workers:** Task execution agents
- **Reviewers:** Quality assurance agents

**Infrastructure:**
- Fusion Workspace for sandboxing
- Webhook-based communication
- Heartbeat monitoring
- Automatic failover

**Documentation:** Full technical write-up available

---

## StarSwap Marketplace

Full astronomy gear marketplace. Built with/around the Fusion Swarms ecosystem.

**Features:**
- Equipment listings
- Seller/buyer matching
- Automated pricing suggestions
- Shipping integration
- Trust scoring

---

## Contributing Your Project

To add your project to this showcase:

1. **Remove Personal Identifiers:**
   - Names
   - Twitter handles
   - Email addresses
   - Personal domains (unless official project)

2. **Use Consistent Branding:**
   - "Fusion Swarms Of Agents"
   - "FusionHub"
   - "Fusion Gateway"

3. **Adapt for Arch Linux:**
   - Replace `brew install` with `yay -S` or `pacman -S`
   - Use cargo for Rust tools
   - Reference systemd services

4. **Include:**
   - Clear description
   - Setup instructions
   - Key features
   - Integration details

5. **Submit:**
   - Open PR to `docs/community-showcase/`
   - Or share in Discord #showcase channel

---

## Related Documentation

- [Development & DevOps](./development-devops.md)
- [Automation & Workflows](./automation-workflows.md)
- [Infrastructure & Deployment](./infrastructure-deployment.md)
