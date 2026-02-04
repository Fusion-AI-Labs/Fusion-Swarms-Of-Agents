# Credentials and Access

## GitHub Account

| Field | Value |
|-------|-------|
| Username | `SquareandCompass` |
| Display Name | SquareandCompass1 |
| Auth Method | SSH + GitHub CLI (`gh`) |
| Auth Date | 2026-02-03 |

## SSH Keys on This Machine

| Key Path | Purpose | Uploaded to GitHub |
|----------|---------|-------------------|
| `/home/blackarch/.ssh/fusion_ai_labs_ed25519.pub` | Fusion AI Labs (primary, with passphrase) | Yes (2026-02-03) |
| `/home/blackarch/.ssh/fusion_ai_labs_ed25519_nopass.pub` | Fusion AI Labs (no passphrase) | No |
| `/home/blackarch/.ssh/fusion_ai_labs_nopw_ed25519.pub` | Fusion AI Labs (no password variant) | No |
| `/home/blackarch/.ssh/id_ed25519.pub` | Default system key | Unknown |

The key uploaded to GitHub has the title **"Fusion-AI-Labs-Workstation"**.

## GitHub CLI (`gh`) Authentication

| Field | Value |
|-------|-------|
| Status | Logged in |
| Config File | `/home/blackarch/.config/gh/hosts.yml` |
| Token Scopes | `admin:public_key`, `gist`, `read:org`, `repo` |
| Protocol | SSH |

**Warning:** GitHub CLI credentials are stored in plain text at the config location above. Ensure file permissions are restrictive:

```bash
chmod 600 /home/blackarch/.config/gh/hosts.yml
```

### Re-authentication

If the `gh` token expires or is revoked:

```bash
gh auth login
# Select: GitHub.com > SSH > fusion_ai_labs_ed25519.pub > Login with web browser
```

## Git Global URL Rewrite

The following global git config is active:

```
url.git@github.com:.insteadOf = https://github.com/
```

This forces all GitHub HTTPS URLs to use SSH instead. This was set to ensure consistent SSH authentication.

## Organization Access

The `SquareandCompass` account has **owner** access to all organizations listed in `REPOSITORY_MANAGEMENT.md`. The `gh` CLI token has `read:org` scope, which allows listing repos and org details but not administrative org changes.

For org admin tasks (adding members, changing settings), use the GitHub web UI at:
- https://github.com/orgs/Fusion-AI-Labs-Innov/settings

## Security Notes

1. **SSH key with passphrase** (`fusion_ai_labs_ed25519`) is the recommended key for daily use.
2. **Do not commit** the `gh` config file or any SSH private keys.
3. The `.gitignore` should exclude sensitive paths (it does not currently need to since these files are outside the repo).
4. **Rotate the `gh` token** periodically by running `gh auth logout` then `gh auth login`.

## Machine Details

| Field | Value |
|-------|-------|
| Hostname | blackarch-server |
| OS | BlackArch Linux (Arch-based) |
| Kernel | 6.18.7-arch1-1 |
| User | blackarch |
| Project Path | `/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/` |
