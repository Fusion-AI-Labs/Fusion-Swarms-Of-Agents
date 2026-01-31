"""
Credentials & Secrets Manager — Centralized encrypted storage for API keys, tokens, and credentials.
Supports per-agent credential isolation and secret rotation.
"""

import base64
import hashlib
import json
import logging
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("FusionSecretsManager")

# ---------------------------------------------------------------------------
# Encryption helpers (AES-256-CBC via the 'cryptography' library)
# ---------------------------------------------------------------------------
try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives import padding as sym_padding
    from cryptography.hazmat.backends import default_backend

    _HAS_CRYPTO = True
except ImportError:
    _HAS_CRYPTO = False
    logger.warning(
        "cryptography package not installed — falling back to base64 obfuscation. "
        "Install with: pip install cryptography"
    )

# Default paths
_DEFAULT_STORE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "secrets_store.enc.json",
)

# Leaked-secret patterns (compiled once)
_LEAK_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("AWS Access Key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("AWS Secret Key", re.compile(r"(?i)aws_secret_access_key\s*[=:]\s*\S{20,}")),
    ("GitHub Token", re.compile(r"gh[ps]_[A-Za-z0-9_]{36,}")),
    ("GitHub OAuth", re.compile(r"gho_[A-Za-z0-9_]{36,}")),
    ("Slack Token", re.compile(r"xox[bprs]-[0-9A-Za-z\-]+")),
    ("Generic API Key", re.compile(r"(?i)(api[_-]?key|apikey)\s*[=:]\s*['\"]?\S{16,}['\"]?")),
    ("Generic Secret", re.compile(r"(?i)(secret|password|passwd|token)\s*[=:]\s*['\"]?\S{8,}['\"]?")),
    ("Private Key Block", re.compile(r"-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("n8n Encryption Key", re.compile(r"N8N_ENCRYPTION_KEY\s*=\s*\S+")),
    ("Bearer Token", re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*")),
]


# ---------------------------------------------------------------------------
# Low-level crypto
# ---------------------------------------------------------------------------

def _derive_key(passphrase: str) -> bytes:
    """Derive a 256-bit key from a passphrase using SHA-256."""
    return hashlib.sha256(passphrase.encode("utf-8")).digest()


def _encrypt(plaintext: str, key: bytes) -> str:
    """Encrypt *plaintext* and return a base64 string containing IV + ciphertext."""
    if _HAS_CRYPTO:
        iv = os.urandom(16)
        padder = sym_padding.PKCS7(128).padder()
        padded = padder.update(plaintext.encode("utf-8")) + padder.finalize()
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        enc = cipher.encryptor()
        ct = enc.update(padded) + enc.finalize()
        return base64.b64encode(iv + ct).decode("ascii")
    else:
        # Fallback: base64 obfuscation (NOT secure — development only)
        return base64.b64encode(plaintext.encode("utf-8")).decode("ascii")


def _decrypt(blob: str, key: bytes) -> str:
    """Decrypt a base64 blob produced by *_encrypt*."""
    raw = base64.b64decode(blob)
    if _HAS_CRYPTO:
        iv, ct = raw[:16], raw[16:]
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        dec = cipher.decryptor()
        padded = dec.update(ct) + dec.finalize()
        unpadder = sym_padding.PKCS7(128).unpadder()
        return (unpadder.update(padded) + unpadder.finalize()).decode("utf-8")
    else:
        return raw.decode("utf-8")


# ---------------------------------------------------------------------------
# SecretsManager
# ---------------------------------------------------------------------------

class SecretsManager:
    """Centralized encrypted credential store with per-agent isolation."""

    def __init__(
        self,
        store_path: Optional[str] = None,
        passphrase: Optional[str] = None,
    ):
        # Resolve encryption passphrase — env override first, then n8n key, then arg, then default
        self._passphrase = (
            os.environ.get("FUSION_SECRETS_PASSPHRASE")
            or os.environ.get("N8N_ENCRYPTION_KEY")
            or passphrase
            or "fusion-swarms-default-key"
        )
        self._key = _derive_key(self._passphrase)
        self._store_path = store_path or os.environ.get(
            "FUSION_SECRETS_STORE", _DEFAULT_STORE_PATH
        )
        self._store: Dict[str, Any] = {
            "version": 1,
            "agents": {},       # agent_id -> { name -> EncryptedEntry }
            "global": {},       # name -> EncryptedEntry
            "rotation": {},     # name -> RotationRecord
            "revoked": [],      # list of revoked key names
        }
        self._load()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load(self) -> None:
        path = Path(self._store_path)
        if path.exists():
            try:
                with open(path, "r") as fh:
                    self._store = json.load(fh)
                logger.info("Secrets store loaded from %s", self._store_path)
            except Exception as exc:
                logger.error("Failed to load secrets store: %s", exc)

    def _save(self) -> None:
        path = Path(self._store_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = str(path) + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(self._store, fh, indent=2)
        os.replace(tmp, str(path))
        logger.debug("Secrets store saved to %s", self._store_path)

    # ------------------------------------------------------------------
    # Credential CRUD
    # ------------------------------------------------------------------

    def store_credential(
        self,
        name: str,
        value: str,
        *,
        agent_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Encrypt and store a credential. Returns a summary (no plaintext)."""
        # Check env override — if the env var is set, note it but still store
        env_override = os.environ.get(name)
        entry = {
            "encrypted_value": _encrypt(value, self._key),
            "created_at": time.time(),
            "updated_at": time.time(),
            "metadata": metadata or {},
            "env_override": env_override is not None,
            "id": str(uuid.uuid4())[:8],
        }
        bucket = self._agent_bucket(agent_id)
        bucket[name] = entry
        self._save()
        logger.info("Stored credential '%s' (agent=%s)", name, agent_id or "global")
        return self._summarize_entry(name, entry)

    def get_credential(self, name: str, *, agent_id: Optional[str] = None) -> Optional[str]:
        """Retrieve the plaintext value for *name*. Env-var override wins if set."""
        env_val = os.environ.get(name)
        if env_val is not None:
            return env_val
        bucket = self._agent_bucket(agent_id)
        entry = bucket.get(name)
        if entry is None:
            # Fall back to global
            entry = self._store["global"].get(name)
        if entry is None:
            return None
        if name in self._store.get("revoked", []):
            logger.warning("Attempted access to revoked credential '%s'", name)
            return None
        return _decrypt(entry["encrypted_value"], self._key)

    def list_credentials(self, *, agent_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List credential names and metadata (never plaintext values)."""
        results: List[Dict[str, Any]] = []
        if agent_id:
            bucket = self._store["agents"].get(agent_id, {})
            for name, entry in bucket.items():
                results.append(self._summarize_entry(name, entry, agent_id=agent_id))
        else:
            # Return global + all agents
            for name, entry in self._store["global"].items():
                results.append(self._summarize_entry(name, entry))
            for aid, bucket in self._store["agents"].items():
                for name, entry in bucket.items():
                    results.append(self._summarize_entry(name, entry, agent_id=aid))
        return results

    def revoke_credential(self, name: str, *, agent_id: Optional[str] = None) -> bool:
        """Mark a credential as revoked and remove its encrypted value."""
        bucket = self._agent_bucket(agent_id)
        if name not in bucket:
            return False
        del bucket[name]
        revoked = self._store.setdefault("revoked", [])
        if name not in revoked:
            revoked.append(name)
        self._save()
        logger.info("Revoked credential '%s' (agent=%s)", name, agent_id or "global")
        return True

    # ------------------------------------------------------------------
    # Rotation tracking
    # ------------------------------------------------------------------

    def mark_for_rotation(self, name: str, *, reason: str = "") -> Dict[str, Any]:
        """Mark a credential as needing rotation."""
        record = {
            "name": name,
            "marked_at": time.time(),
            "reason": reason,
            "rotated": False,
            "rotated_at": None,
        }
        self._store.setdefault("rotation", {})[name] = record
        self._save()
        logger.info("Credential '%s' marked for rotation", name)
        return record

    def complete_rotation(self, name: str, new_value: str, *, agent_id: Optional[str] = None) -> bool:
        """Store a new value and mark rotation as complete."""
        rotation = self._store.get("rotation", {}).get(name)
        if rotation is None:
            return False
        self.store_credential(name, new_value, agent_id=agent_id)
        rotation["rotated"] = True
        rotation["rotated_at"] = time.time()
        self._save()
        logger.info("Rotation completed for '%s'", name)
        return True

    def pending_rotations(self) -> List[Dict[str, Any]]:
        """Return credentials that are marked for rotation but not yet rotated."""
        return [
            r for r in self._store.get("rotation", {}).values()
            if not r.get("rotated")
        ]

    # ------------------------------------------------------------------
    # Secret scanning
    # ------------------------------------------------------------------

    def scan_for_leaks(self, root_dir: Optional[str] = None) -> List[Dict[str, Any]]:
        """Walk *root_dir* looking for leaked secret patterns in files."""
        root = Path(root_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        findings: List[Dict[str, Any]] = []
        skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "target", "dist", ".next"}
        skip_extensions = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2", ".ttf", ".eot", ".pyc", ".so", ".dll", ".exe", ".bin", ".enc.json"}

        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in skip_dirs]
            for fname in filenames:
                fpath = os.path.join(dirpath, fname)
                if any(fname.endswith(ext) for ext in skip_extensions):
                    continue
                try:
                    with open(fpath, "r", errors="ignore") as fh:
                        for line_no, line in enumerate(fh, 1):
                            for pattern_name, pattern in _LEAK_PATTERNS:
                                if pattern.search(line):
                                    findings.append({
                                        "file": os.path.relpath(fpath, root),
                                        "line": line_no,
                                        "pattern": pattern_name,
                                        "snippet": line.strip()[:120],
                                    })
                except (OSError, UnicodeDecodeError):
                    continue

        logger.info("Secret scan complete — %d findings in %s", len(findings), root)
        return findings

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def status(self) -> Dict[str, Any]:
        """Return a summary of the secrets manager state."""
        global_count = len(self._store.get("global", {}))
        agent_counts = {
            aid: len(bucket) for aid, bucket in self._store.get("agents", {}).items()
        }
        total = global_count + sum(agent_counts.values())
        return {
            "store_path": self._store_path,
            "encryption": "AES-256-CBC" if _HAS_CRYPTO else "base64-obfuscation",
            "total_credentials": total,
            "global_credentials": global_count,
            "agent_credentials": agent_counts,
            "revoked_count": len(self._store.get("revoked", [])),
            "pending_rotations": len(self.pending_rotations()),
            "env_override_active": self._passphrase == os.environ.get("FUSION_SECRETS_PASSPHRASE", ""),
            "n8n_key_active": self._passphrase == os.environ.get("N8N_ENCRYPTION_KEY", ""),
            "version": self._store.get("version", 1),
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _agent_bucket(self, agent_id: Optional[str]) -> Dict[str, Any]:
        if agent_id is None:
            return self._store["global"]
        agents = self._store.setdefault("agents", {})
        return agents.setdefault(agent_id, {})

    @staticmethod
    def _summarize_entry(
        name: str, entry: Dict[str, Any], *, agent_id: Optional[str] = None
    ) -> Dict[str, Any]:
        return {
            "name": name,
            "id": entry.get("id", ""),
            "agent_id": agent_id or "global",
            "created_at": entry.get("created_at"),
            "updated_at": entry.get("updated_at"),
            "metadata": entry.get("metadata", {}),
            "env_override": entry.get("env_override", False),
        }


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
_instance: Optional[SecretsManager] = None


def get_secrets_manager(**kwargs) -> SecretsManager:
    """Return (and lazily create) the module-level SecretsManager singleton."""
    global _instance
    if _instance is None:
        _instance = SecretsManager(**kwargs)
    return _instance
