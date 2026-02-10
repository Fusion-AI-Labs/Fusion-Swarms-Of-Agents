# Infrastructure & Deployment

Deployment configurations, infrastructure management, and system administration.

---

## Home Assistant Add-on

Fusion Gateway running on Home Assistant OS with SSH tunnel support and persistent state.

**Features:**
- Native Home Assistant integration
- Persistent storage
- SSH tunnel for remote access
- Supervisor managed

**Install:** Via Home Assistant Add-on Store

---

## FusionHub

Community project: Control and automate Home Assistant devices via natural language.

**Capabilities:**
- Light control
- Climate management
- Security system integration
- Scene activation
- Automation triggers

---

## Nix Packaging

Batteries-included nixified Fusion Swarms configuration for reproducible deployments.

**Features:**
- Declarative configuration
- Reproducible builds
- Rollback capability
- Flake support

**Repository:** `github:fusion-swarms/nix-config`

---

## CalDAV Calendar FusionHub

Community project: Calendar skill using khal/vdirsyncer. Self-hosted calendar integration.

**Stack:**
- vdirsyncer for CalDAV sync
- khal for CLI calendar
- Fusion skill for natural language

**Commands:**
```bash
fusion calendar today
fusion calendar add "Meeting tomorrow 3pm"
fusion calendar freebusy
```

---

## GoHome Automation

Nix-native home automation with Fusion as the interface, plus beautiful Grafana dashboards.

**Components:**
- NixOS modules
- Home Assistant Core
- Fusion Gateway
- Grafana + Prometheus
- InfluxDB for metrics

---

## Roborock Vacuum

Control your Roborock robot vacuum through natural conversation.

**Commands:**
```
"Start vacuuming the living room"
"Return to dock"
"Check battery status"
"Clean under the sofa"
```

**Integration:** Roborock cloud API + local network discovery

---

## Related Documentation

- [Home & Hardware](./home-hardware.md)
- [Community Projects](./community-projects.md)
- [Development & DevOps](./development-devops.md)
