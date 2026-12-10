#!/usr/bin/env python3
"""
Run this on YOUR computer to create the login accounts.
It asks for a username, display name, role and password, and prints a block
to paste into the Streamlit app's Secrets. Passwords are never stored or sent anywhere.

    python dashboard/make_password_hash.py
"""
import getpass
import json
import re
import sys

from passwords import hash_password

ROLES = ("admin", "viewer")


def ask(prompt: str) -> str:
    return input(prompt).strip()


def main() -> None:
    print("Create login accounts (roles: admin = can edit settings, viewer = read-only)\n")
    blocks = []
    while True:
        username = ask("Username (letters, digits, - or _): ").lower()
        if not re.fullmatch(r"[a-z0-9_-]{3,32}", username):
            print("  Invalid username. Use 3-32 characters: a-z, 0-9, - or _\n")
            continue
        name = ask("Display name: ") or username
        role = ask(f"Role {ROLES}: ").lower()
        if role not in ROLES:
            print("  Role must be 'admin' or 'viewer'\n")
            continue
        pw1 = getpass.getpass("Password (min 10 characters, hidden): ")
        pw2 = getpass.getpass("Repeat password: ")
        if pw1 != pw2:
            print("  Passwords do not match\n")
            continue
        if len(pw1) < 10:
            print("  Password too short (minimum 10 characters)\n")
            continue

        blocks.append(
            f"[auth.users.{username}]\n"
            f"name = {json.dumps(name, ensure_ascii=False)}\n"
            f'role = "{role}"\n'
            f'password_hash = "{hash_password(pw1)}"\n'
        )
        print(f"  Added {username} ({role})\n")
        if ask("Add another account? (y/N): ").lower() != "y":
            break

    print("\n" + "=" * 60)
    print("Paste everything below into your Streamlit app's Secrets:")
    print("=" * 60 + "\n")
    print("\n".join(blocks))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nCancelled.")
