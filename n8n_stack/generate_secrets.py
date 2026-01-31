#!/usr/bin/env python3
"""Generate a production .env from .env.template with random secrets."""

import secrets
import string
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TEMPLATE = SCRIPT_DIR / ".env.template"
OUTPUT = SCRIPT_DIR / ".env"


def random_token(length: int = 48) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def main() -> None:
    if OUTPUT.exists():
        answer = input(f"{OUTPUT} already exists. Overwrite? [y/N] ").strip().lower()
        if answer != "y":
            print("Aborted.")
            sys.exit(0)

    template_text = TEMPLATE.read_text()

    replacements = {
        "POSTGRES_PASSWORD=CHANGE_ME": f"POSTGRES_PASSWORD={random_token(32)}",
        "N8N_ENCRYPTION_KEY=CHANGE_ME": f"N8N_ENCRYPTION_KEY={random_token(64)}",
        "N8N_RUNNERS_AUTH_TOKEN=CHANGE_ME": f"N8N_RUNNERS_AUTH_TOKEN={random_token(48)}",
    }

    result = template_text
    for old, new in replacements.items():
        result = result.replace(old, new)

    OUTPUT.write_text(result)
    OUTPUT.chmod(0o600)
    print(f"Wrote {OUTPUT} with random secrets (mode 600).")


if __name__ == "__main__":
    main()
