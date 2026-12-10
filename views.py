"""Dashboard pages. Phase 3 = placeholders; Phase 2 and 4 will fill these in."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

import auth

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "news.db"


def overview(user: dict) -> None:
    st.header("Overview")
    if not DB_PATH.exists():
        st.info("No data yet. The database appears after the first workflow run.")
        return
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query(
            "SELECT COALESCE(published_utc, first_seen_utc) AS time, categories, districts, "
            "source, title, url FROM news ORDER BY time DESC LIMIT 200",
            conn,
        )
        total = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]
    c1, c2 = st.columns(2)
    c1.metric("Items in database", total)
    c2.metric("Latest item (UTC)", df["time"].iloc[0] if len(df) else "-")
    st.subheader("Latest items")
    st.dataframe(
        df, use_container_width=True, hide_index=True,
        column_config={"url": st.column_config.LinkColumn("link")},
    )
    st.caption("Full filters, charts and run history arrive in Phase 2.")


def settings(user: dict) -> None:
    auth.require_role(user, "admin")  # second lock, in case the menu check is bypassed
    st.header("Settings (admin only)")
    st.info("Editing keywords, feeds and the Run-now button arrive in Phase 4.")
    st.subheader("Accounts")
    rows = [
        {"username": u, "name": v["name"], "role": v["role"]}
        for u, v in auth.load_users().items()
    ]
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.caption("Accounts are managed in Streamlit Secrets (see dashboard/README.md).")


def account(user: dict) -> None:
    st.header("My account")
    st.write(f"**Name:** {user['name']}")
    st.write(f"**Username:** {user['username']}")
    st.write(f"**Role:** {user['role']}")
    if user["role"] == "admin":
        st.success("Admin: you can view everything and (from Phase 4) change settings.")
    else:
        st.info("Viewer: you have read-only access.")


PAGES = {
    "Overview": (overview, "viewer"),
    "Settings": (settings, "admin"),
    "My account": (account, "viewer"),
}


def pages_for(role: str) -> dict:
    rank = auth.ROLE_RANK.get(role, 0)
    return {n: fn for n, (fn, need) in PAGES.items() if rank >= auth.ROLE_RANK[need]}
