# FusionHub

**The Community Skill Repository for Fusion Swarms Of Agents**

---

## Overview

FusionHub is the central repository for community-contributed skills, extensions, and integrations for Fusion Swarms Of Agents. All skills listed in this showcase are available through FusionHub.

---

## Installation

### Using Fusion CLI

```bash
# List available skills
fusion hub search

# Install a skill
fusion skill install <skill-name>

# Update all skills
fusion skill update --all
```

### Manual Installation

```bash
# Clone skill repository
git clone https://github.com/fusion-swarms/skills.git ~/.fusion/skills/community

# Enable skill
fusion skill enable <skill-name>
```

---

## Featured Skills

### Development & DevOps
| Skill | Description | Install |
|-------|-------------|---------|
| `codexmonitor` | Monitor OpenAI Codex sessions | `yay -S codexmonitor` |
| `linear-cli` | Linear project management | `fusion skill install linear` |
| `beeper-cli` | Universal chat client | `fusion skill install beeper` |

### Automation & Workflows
| Skill | Description | Install |
|-------|-------------|---------|
| `snag` | Screenshot to Markdown | `fusion skill install snag` |
| `tesco-shop` | Automated grocery ordering | `fusion skill install tesco` |
| `tradingview` | Chart analysis automation | `fusion skill install tradingview` |

### Home & Hardware
| Skill | Description | Install |
|-------|-------------|---------|
| `bambu-control` | 3D printer management | `fusion skill install bambu` |
| `wiener-linien` | Vienna transport info | `fusion skill install wiener-linien` |
| `roborock` | Robot vacuum control | `fusion skill install roborock` |

### Voice & Phone
| Skill | Description | Install |
|-------|-------------|---------|
| `papla-voice` | Telegram voice notes | `fusion skill install papla-voice` |
| `fusion-bridge` | Phone call integration | `fusion skill install vapi-bridge` |
| `openrouter-transcribe` | Multi-lingual transcription | `fusion skill install transcribe` |

---

## Publishing Your Skill

### Requirements

1. **Skill Manifest** (`skill.yaml`):
```yaml
name: my-skill
version: 1.0.0
description: What your skill does
author: Your Name
license: MIT
dependencies:
  - python-requests
  - python-pillow
```

2. **Entry Point** (`main.py`):
```python
from fusion import Skill

class MySkill(Skill):
    def run(self, command, args):
        # Skill logic here
        pass
```

3. **Documentation** (`README.md`):
- Installation steps
- Configuration options
- Usage examples
- Troubleshooting

### Submission Process

1. Fork the skills repository
2. Add your skill to appropriate category
3. Test locally with `fusion skill test`
4. Submit PR with:
   - Skill code
   - Documentation
   - Screenshots/demo (optional)
   - Test results

### Review Criteria

- ✅ No personal identifiers
- ✅ Works on Arch Linux
- ✅ Clear documentation
- ✅ Error handling
- ✅ Security best practices
- ✅ No malicious code

---

## Skill Development Guide

### Quick Start

```bash
# Create new skill
cd ~/.fusion/workspace
mkdir my-skill
cd my-skill

# Initialize
cat > skill.yaml << EOF
name: my-skill
version: 0.1.0
description: My first skill
EOF

# Create main.py
cat > main.py << 'EOF'
from fusion import Skill

class MySkill(Skill):
    def run(self, command, args):
        if command == "hello":
            return {"message": "Hello from my skill!"}
        return {"error": "Unknown command"}
EOF

# Test
fusion skill test my-skill
```

### Best Practices

1. **Error Handling:** Always return structured error responses
2. **Configuration:** Use `~/.fusion/config/` for settings
3. **Logging:** Use Fusion's logging API
4. **Async:** Support async operations where possible
5. **Security:** No hardcoded credentials

---

## Community

- **Discord:** #skills channel for help
- **Forum:** forum.fusion-swarms.dev
- **GitHub:** github.com/fusion-swarms/skills

---

**Maintained by:** Fusion Swarms Community  
**License:** Varies by skill (check individual repositories)
