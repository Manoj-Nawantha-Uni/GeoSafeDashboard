"""
Login + roles for the dashboard.

Accounts live in Streamlit Secrets (never in the repo):

    [auth.users.<username>]
    name = "Display Name"
    role = "admin"            # or "viewer"
    password_hash = "pbkdf2_sha256$..."   # made by make_password_hash.py

Roles:  admin  -> everything (later: edit settings, run workflow)
        viewer -> read-only pages
"""
from __future__ import annotations

import time
from functools import lru_cache

import streamlit as st

from passwords import hash_password, verify_password

ROLES = ("admin", "viewer")
ROLE_RANK = {"viewer": 1, "admin": 2}

MAX_FAILS = 5              # failed attempts before a temporary lock
LOCK_SECONDS = 5 * 60      # lock length
SESSION_SECONDS = 12 * 3600  # automatic logout after 12 hours


# ------------------------------------------------------------------ accounts
def load_users() -> dict[str, dict]:
    """Read accounts from Streamlit Secrets. Usernames are case-insensitive."""
    try:
        raw = st.secrets["auth"]["users"]
    except Exception:
        return {}
    users = {}
    for uname, cfg in raw.items():
        users[str(uname).lower()] = {
            "name": str(cfg.get("name", uname)),
            "role": str(cfg.get("role", "")).lower(),
            "password_hash": str(cfg.get("password_hash", "")),
        }
    return users


def config_problems(users: dict[str, dict]) -> list[str]:
    if not users:
        return ["No accounts found in Secrets (expected [auth.users.<name>] sections)."]
    problems = []
    for uname, u in users.items():
        if u["role"] not in ROLES:
            problems.append(f"'{uname}': role must be one of {ROLES}.")
        if not u["password_hash"].startswith("pbkdf2_sha256$"):
            problems.append(f"'{uname}': password_hash is missing or not in the expected format.")
    if not any(u["role"] == "admin" for u in users.values()):
        problems.append("At least one account must have the role 'admin'.")
    return problems


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    # Used for unknown usernames so that response time doesn't reveal valid usernames.
    return hash_password("not-a-real-password")


# ------------------------------------------------------------------ throttling
@st.cache_resource
def _attempts() -> dict:
    """Failed-login counters shared by all sessions (reset when the app restarts)."""
    return {}


def _cleanup(attempts: dict, now: float) -> None:
    if len(attempts) > 500:
        for k in [k for k, v in attempts.items() if v["locked_until"] < now and v["fails"] == 0]:
            attempts.pop(k, None)
        if len(attempts) > 500:
            attempts.clear()


def _try_login(username: str, password: str) -> tuple[bool, str]:
    uname = username.strip().lower()
    now = time.time()
    attempts = _attempts()
    _cleanup(attempts, now)
    rec = attempts.get(uname, {"fails": 0, "locked_until": 0.0})

    if rec["locked_until"] > now:
        minutes = int((rec["locked_until"] - now) // 60) + 1
        return False, f"Too many failed attempts. Try again in about {minutes} minute(s)."

    users = load_users()
    user = users.get(uname)
    stored = user["password_hash"] if user else _dummy_hash()
    ok = verify_password(password, stored) and user is not None and user["role"] in ROLES

    if ok:
        attempts.pop(uname, None)
        st.session_state["auth"] = {
            "username": uname,
            "name": user["name"],
            "role": user["role"],
            "login_time": now,
        }
        return True, ""

    rec["fails"] += 1
    if rec["fails"] >= MAX_FAILS:
        rec = {"fails": 0, "locked_until": now + LOCK_SECONDS}
    attempts[uname] = rec
    return False, "Invalid username or password."


# ------------------------------------------------------------------ public API
def current_user() -> dict | None:
    auth = st.session_state.get("auth")
    if not auth:
        return None
    if time.time() - auth["login_time"] > SESSION_SECONDS:
        st.session_state.pop("auth", None)
        return None
    return auth


def logout() -> None:
    st.session_state.pop("auth", None)


def require_login() -> dict:
    """Show the login form until the visitor signs in. Returns the user dict."""
    user = current_user()
    if user:
        return user

    problems = config_problems(load_users())
    st.title("📰 Sri Lanka Incident & Disaster News")
    st.caption("Please sign in to continue.")
    if problems:
        st.error("Login is not configured correctly. Contact the administrator.")
        with st.expander("Details for the administrator"):
            for p in problems:
                st.write("•", p)
        st.stop()

    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Username", key="login_user")
        password = st.text_input("Password", type="password", key="login_pass")
        submitted = st.form_submit_button("Sign in", type="primary")

    if submitted:
        ok, message = _try_login(username, password)
        if ok:
            st.rerun()
        st.error(message)
    st.stop()


def require_role(user: dict, minimum: str) -> None:
    """Stop the page unless the user's role is at least `minimum`."""
    if ROLE_RANK.get(user["role"], 0) < ROLE_RANK[minimum]:
        st.error("You don't have permission to view this page.")
        st.stop()
