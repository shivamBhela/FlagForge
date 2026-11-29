#!/usr/bin/env python3
"""Create or repair only generated FlagForge secrets in the local .env file."""

from __future__ import annotations

import argparse
import base64
import os
import re
import secrets
import stat
import tempfile
from pathlib import Path


PLACEHOLDER = "GENERATE_WITH_SETUP_PS1"
SECRET_KEYS = (
    "APP_SECRET_KEY",
    "ENCRYPTION_KEY",
    "POSTGRES_PASSWORD",
    "FLAGSMITH_POSTGRES_PASSWORD",
    "FLAGSMITH_DJANGO_SECRET_KEY",
    "FLAGSMITH_WAREHOUSE_CREDENTIALS_SECRET",
    "OTEL_INGEST_TOKEN",
)


def _fernet_key() -> str:
    return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii")


def _generated_secrets() -> dict[str, str]:
    return {
        "APP_SECRET_KEY": secrets.token_hex(32),
        "ENCRYPTION_KEY": _fernet_key(),
        "POSTGRES_PASSWORD": secrets.token_hex(24),
        "FLAGSMITH_POSTGRES_PASSWORD": secrets.token_hex(24),
        "FLAGSMITH_DJANGO_SECRET_KEY": secrets.token_hex(48),
        "FLAGSMITH_WAREHOUSE_CREDENTIALS_SECRET": secrets.token_hex(48),
        "OTEL_INGEST_TOKEN": secrets.token_hex(32),
    }


def _parse_value(line: str) -> tuple[str | None, str | None]:
    match = re.match(r"^\s*([A-Z0-9_]+)\s*=(.*)$", line.rstrip("\r\n"))
    if not match:
        return None, None
    value = match.group(2).strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return match.group(1), value


def _is_valid_fernet(value: str) -> bool:
    try:
        return len(base64.urlsafe_b64decode(value.encode("ascii"))) == 32 and len(value) == 44
    except (ValueError, UnicodeEncodeError):
        return False


def ensure_env(env_path: Path, example_path: Path) -> str:
    if env_path.is_symlink():
        raise ValueError("Refusing to replace a symbolic-link .env file.")
    if env_path.exists() and not env_path.is_file():
        raise ValueError("The .env path exists but is not a regular file.")
    if not example_path.is_file():
        raise ValueError(".env.example is missing; cannot safely prepare local configuration.")

    existed = env_path.exists()
    source = env_path.read_text(encoding="utf-8") if existed else example_path.read_text(encoding="utf-8")
    lines = source.splitlines(keepends=True)
    configured = {}
    for line in lines:
        key, value = _parse_value(line)
        if key is not None:
            configured[key] = value or ""

    generated = _generated_secrets()
    # Preserve valid secrets already present. Replace only missing, empty, or known placeholders.
    changed = not existed
    for key in SECRET_KEYS:
        current = configured.get(key, "")
        invalid = not current or PLACEHOLDER in current
        if key == "ENCRYPTION_KEY" and current and not _is_valid_fernet(current):
            invalid = True
        if invalid:
            changed = True
        else:
            generated[key] = current

    replacements = dict(generated)
    replacements["DATABASE_URL_PASSWORD"] = generated["POSTGRES_PASSWORD"]
    output = []
    seen = set()
    for line in lines:
        key, value = _parse_value(line)
        if key in SECRET_KEYS and (not value or PLACEHOLDER in value or (key == "ENCRYPTION_KEY" and not _is_valid_fernet(value))):
            changed = True
            line_ending = "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""
            line = f"{key}={generated[key]}{line_ending}"
        elif key == "DATABASE_URL" and PLACEHOLDER in (value or ""):
            changed = True
            line_ending = "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""
            line = f"{key}={value.replace(PLACEHOLDER, replacements['DATABASE_URL_PASSWORD'])}{line_ending}"
        if key:
            seen.add(key)
        output.append(line)

    for key in SECRET_KEYS:
        if key not in seen:
            changed = True
            output.append(f"{key}={generated[key]}\n")
    content = "".join(output)
    if PLACEHOLDER in content:
        raise ValueError("A setup placeholder remains in .env; configuration was not written.")

    final_values = {}
    for line in content.splitlines():
        key, value = _parse_value(line)
        if key:
            final_values[key] = value or ""
    missing = [key for key in SECRET_KEYS if not final_values.get(key)]
    if missing or not _is_valid_fernet(final_values.get("ENCRYPTION_KEY", "")):
        raise ValueError("Generated secret configuration failed local validation.")

    env_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{env_path.name}.", dir=env_path.parent)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, stat.S_IRUSR | stat.S_IWUSR)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, env_path)
        try:
            os.chmod(env_path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            # Windows ACLs are managed by the OS; the file remains local and gitignored.
            pass
    except Exception:
        try:
            os.unlink(temporary_name)
        except OSError:
            pass
        raise
    return "created" if not existed else "repaired" if changed else "preserved"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--example", type=Path, default=Path(".env.example"))
    args = parser.parse_args()
    try:
        status = ensure_env(args.env_file, args.example)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Local .env {status}; generated secrets were not displayed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
