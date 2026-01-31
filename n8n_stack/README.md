# n8n Production Stack

Docker Compose stack running n8n with Postgres 16 and external task runners.

## Quick start

```bash
cd n8n_stack

# 1. Create data directories
mkdir -p data/n8n data/postgres

# 2. Generate .env with random secrets
python generate_secrets.py

# 3. Start the stack
docker compose up -d

# 4. Open n8n at http://127.0.0.1:5678
```

## Systemd (optional)

```bash
# Edit WorkingDirectory in the unit file if your path differs
sudo cp systemd/n8n-compose.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now n8n-compose
```

## Upgrade

Edit `N8N_VERSION` in `.env`, then:

```bash
docker compose pull
docker compose up -d
```

## Security notes

- n8n listens on 127.0.0.1 only; place a reverse proxy (Caddy, nginx) in front for TLS.
- Dangerous filesystem and shell nodes are excluded by default.
- Environment variable access from Code nodes is blocked.
- The `.env` file is created with mode 600.
