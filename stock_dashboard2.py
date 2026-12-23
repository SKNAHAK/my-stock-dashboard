"""
Live Stock Watchlist Dashboard (India NSE + US)
Run:  streamlit run app.py
"""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

try:
    from streamlit_searchbox import st_searchbox
    HAS_SEARCHBOX = True
except ImportError:
    HAS_SEARCHBOX = False

st.set_page_config(page_title="Stock Watchlist", page_icon="📈", layout="wide")

WATCHLIST_FILE = Path(__file__).with_name("watchlist.json")
NAMES_FILE = Path(__file__).with_name("names.json")
STORE_FILE = Path(__file__).with_name("watchlists.json")

DEFAULT_INDIA = [
    "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK", "HINDUNILVR", "ITC", "SBIN",
    "BHARTIARTL", "KOTAKBANK", "LT", "AXISBANK", "ASIANPAINT", "MARUTI", "SUNPHARMA",
    "TITAN", "ULTRACEMCO", "BAJFINANCE", "NESTLEIND", "WIPRO", "HCLTECH", "M&M",
    "POWERGRID", "NTPC", "TATASTEEL", "JSWSTEEL", "ADANIENT", "ADANIPORTS", "ONGC",
    "COALINDIA", "BAJAJFINSV", "TECHM", "INDUSINDBK", "DRREDDY", "CIPLA", "DIVISLAB",
    "EICHERMOT", "HEROMOTOCO", "BRITANNIA", "GRASIM", "APOLLOHOSP", "HINDALCO", "BPCL",
    "TATACONSUM", "SBILIFE", "HDFCLIFE", "BAJAJ-AUTO", "PIDILITIND", "HAVELLS",
    "SIEMENS", "TRENT", "BEL", "HAL", "INDIGO", "TVSMOTOR",
]
DEFAULT_US = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "BRK-B", "JPM", "V", "MA",
    "UNH", "JNJ", "PG", "HD", "XOM", "LLY", "AVGO", "COST", "WMT", "KO", "PEP", "ABBV",
    "MRK", "CVX", "BAC", "ORCL", "CRM", "ADBE", "NFLX", "AMD", "CSCO", "ACN", "TMO",
    "MCD", "ABT", "LIN", "DHR", "TXN", "QCOM", "INTU", "IBM", "GE", "CAT", "HON", "AMGN",
    "NOW", "ISRG", "SPGI", "BKNG", "UBER", "PANW", "LOW", "UNP", "RTX", "GS", "MS",
    "BLK", "SBUX", "DIS", "PM", "NKE", "VZ",
]
DEFAULT_WATCHLIST = [f"{s}.NS" for s in DEFAULT_INDIA] + DEFAULT_US

PRICE_COLS = ["Price", "Day High", "Day Low", "52W High", "52W Low","Lifetime High", "Lifetime Low"]
PCT_COLS = ["1D %", "7D %", "1M %", "3M %", "1Y %", "From 52W High %"]
ALL_COLS = ["Symbol", "Name", "Market", "Currency", "Price", "1D %", "7D %", "1M %",
            "3M %", "1Y %", "Day High", "Day Low", "52W High", "52W Low",
            "Lifetime High", "Lifetime Low", "From 52W High %"]


# ---------------------------------------------------------------- persistence
def default_store() -> dict:
    return {"active": "All Stocks",
            "lists": {"All Stocks": list(DEFAULT_WATCHLIST),
                      "India": [f"{s}.NS" for s in DEFAULT_INDIA],
                      "US": list(DEFAULT_US)}}


def load_store() -> dict:
    if STORE_FILE.exists():
        try:
            d = json.loads(STORE_FILE.read_text())
            if d.get("lists"):
                return d
        except Exception:
            pass
    if WATCHLIST_FILE.exists():  # migrate from the old single-list version
        try:
            old = json.loads(WATCHLIST_FILE.read_text())
            if isinstance(old, list):
                return {"active": "My Watchlist", "lists": {"My Watchlist": old}}
        except Exception:
            pass
    return default_store()


def save_watchlist(_=None):
    STORE_FILE.write_text(json.dumps(st.session_state.store, indent=2))


def set_active_list(new_list: list):
    store = st.session_state.store
    store["lists"][store["active"]] = new_list
    st.session_state.watchlist = new_list
    save_watchlist()


if "store" not in st.session_state:
    st.session_state.store = load_store()

# keep the active list valid and expose it as st.session_state.watchlist
_store = st.session_state.store
if _store.get("active") not in _store["lists"]:
    _store["active"] = next(iter(_store["lists"]))
st.session_state.watchlist = _store["lists"][_store["active"]]
st.session_state.active_sel = _store["active"]  # sync the selector before it is drawn


# ---- list-management callbacks (run before the page re-renders)
def _flash(kind, msg):
    st.session_state.flash = (kind, msg)


def cb_switch():
    st.session_state.store["active"] = st.session_state.active_sel
    save_watchlist()


def cb_create():
    store = st.session_state.store
    name = st.session_state.new_list_name.strip()
    if not name:
        return _flash("error", "Enter a name for the new watchlist.")
    if name in store["lists"]:
        return _flash("error", f"A watchlist named '{name}' already exists.")
    store["lists"][name] = list(st.session_state.watchlist) if st.session_state.copy_current else []
    store["active"] = name
    st.session_state.new_list_name = ""
    save_watchlist()
    _flash("success", f"Created '{name}'.")


def cb_rename():
    store = st.session_state.store
    new = st.session_state.rename_to.strip()
    old = store["active"]
    if not new:
        return _flash("error", "Enter the new name.")
    if new in store["lists"] and new != old:
        return _flash("error", f"'{new}' already exists.")
    store["lists"] = {(new if k == old else k): v for k, v in store["lists"].items()}
    store["active"] = new
    st.session_state.rename_to = ""
    save_watchlist()
    _flash("success", f"Renamed '{old}' to '{new}'.")


def cb_delete():
    store = st.session_state.store
    if len(store["lists"]) <= 1:
        return _flash("error", "You need at least one watchlist.")
    if not st.session_state.confirm_delete:
        return _flash("error", "Tick the confirmation box to delete.")
    gone = store["active"]
    del store["lists"][gone]
    store["active"] = next(iter(store["lists"]))
    st.session_state.confirm_delete = False
    save_watchlist()
    _flash("success", f"Deleted '{gone}'.")


def load_names() -> dict:
    if NAMES_FILE.exists():
        try:
            return json.loads(NAMES_FILE.read_text())
        except Exception:
            pass
    return {}


if "names" not in st.session_state:
    st.session_state.names = load_names()


def ensure_names(tickers):
    """Fetch company names once for tickers we don't know yet, then cache to disk."""
    names = st.session_state.names
    todo = [t for t in tickers if not names.get(t)]
    if not todo:
        return

    def fetch(t):
        try:
            info = yf.Ticker(t).info
            return t, info.get("shortName") or info.get("longName") or t
        except Exception:
            return t, t

    with st.spinner(f"Fetching company names for {len(todo)} stocks (one-time)..."):
        with ThreadPoolExecutor(max_workers=8) as ex:
            for t, n in ex.map(fetch, todo):
                names[t] = n
    NAMES_FILE.write_text(json.dumps(names, indent=1))


def search_tickers(query: str):
    """Called by the search box on every keystroke; active from 3 characters."""
    if not query or len(query.strip()) < 3:
        return []
    try:
        quotes = yf.Search(query.strip(), max_results=15, news_count=0).quotes
    except Exception:
        return []
    out = []
    for q in quotes:
        sym = q.get("symbol", "")
        if q.get("quoteType") not in ("EQUITY", "ETF"):
            continue
        if not (sym.endswith((".NS", ".BO")) or "." not in sym):  # India + US only
            continue
        name = q.get("shortname") or q.get("longname") or sym
        exch = q.get("exchDisp") or q.get("exchange") or ""
        st.session_state.names[sym] = name
        mark = "✅ " if sym in st.session_state.watchlist else ""
        out.append((f"{mark}{sym} — {name} ({exch})", sym))
    return out


# ------------------------------------------------------------------ data layer
def pct_change(close: pd.Series, days: int):
    target = close.index[-1] - pd.Timedelta(days=days)
    past = close[close.index <= target]
    if past.empty or past.iloc[-1] == 0:
        return np.nan
    return (close.iloc[-1] / past.iloc[-1] - 1) * 100


@st.cache_data(ttl=60, show_spinner=False)
def load_data(tickers: tuple):
    start = (datetime.now() - timedelta(days=400)).strftime("%Y-%m-%d")
    raw = yf.download(list(tickers), start=start, group_by="ticker",
                      auto_adjust=False, progress=False, threads=True)
    rows, missing = [], []
    top = set(raw.columns.get_level_values(0)) if not raw.empty else set()
    for t in tickers:
        if t not in top:
            missing.append(t)
            continue
        df = raw[t].dropna(subset=["Close"])
        if df.empty:
            missing.append(t)
            continue
        close = df["Close"]
        last = float(close.iloc[-1])
        yr = df[df.index >= df.index[-1] - pd.Timedelta(days=365)]
        hi52, lo52 = float(yr["High"].max()), float(yr["Low"].min())
        is_india = t.endswith((".NS", ".BO"))
        rows.append({
            "Symbol": t,
            "Market": "India" if is_india else "US",
            "Currency": "INR" if is_india else "USD",
            "Price": last,
            "1D %": (last / close.iloc[-2] - 1) * 100 if len(close) > 1 else np.nan,
            "7D %": pct_change(close, 7),
            "1M %": pct_change(close, 30),
            "3M %": pct_change(close, 91),
            "1Y %": pct_change(close, 365),
            "Day High": float(df["High"].iloc[-1]),
            "Day Low": float(df["Low"].iloc[-1]),
            "52W High": hi52,
            "52W Low": lo52,
            "From 52W High %": (last / hi52 - 1) * 100,
        })
    return pd.DataFrame(rows, columns=ALL_COLS), missing, datetime.now()

@st.cache_data(ttl=86400, show_spinner=False)
def load_lifetime(tickers: tuple) -> dict:
    """Returns {ticker: (lifetime_high, lifetime_low)} using all available history."""
    out = {}
    if not tickers:
        return out
    raw = yf.download(list(tickers), period="max", group_by="ticker",
                      auto_adjust=False, progress=False, threads=True)
    if raw.empty:
        return out
    top = set(raw.columns.get_level_values(0))
    for t in tickers:
        if t not in top:
            continue
        df = raw[t].dropna(subset=["High", "Low"])
        if df.empty:
            continue
        out[t] = (float(df["High"].max()), float(df["Low"].min()))
    return out

def validate_ticker(t: str) -> bool:
    try:
        h = yf.Ticker(t).history(period="5d")
        return not h.empty
    except Exception:
        return False


def style_table(df: pd.DataFrame):
    def color(v):
        if pd.isna(v):
            return ""
        return "color: #16a34a; font-weight:600" if v > 0 else "color: #dc2626; font-weight:600" if v < 0 else ""

    sty = df.style.format({**{c: "{:,.2f}" for c in PRICE_COLS},
                           **{c: "{:+.2f}%" for c in PCT_COLS}}, na_rep="–")
    cols = [c for c in PCT_COLS if c in df.columns]
    apply = sty.map if hasattr(sty, "map") else sty.applymap
    return apply(color, subset=cols) if cols else sty


# --------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("📂 Watchlists")
    _lists = st.session_state.store["lists"]
    st.selectbox("Active watchlist", list(_lists), key="active_sel", on_change=cb_switch,
                 format_func=lambda n: f"{n}  ({len(_lists[n])})")
    if "flash" in st.session_state:
        _kind, _msg = st.session_state.pop("flash")
        getattr(st, _kind)(_msg)

    with st.expander("Create / rename / delete list"):
        st.text_input("New watchlist name", key="new_list_name", placeholder="e.g. Banking, Long-term")
        st.checkbox("Copy stocks from current list", key="copy_current")
        st.button("➕ Create watchlist", on_click=cb_create, use_container_width=True)
        st.divider()
        st.text_input("Rename current list to", key="rename_to")
        st.button("✏️ Rename", on_click=cb_rename, use_container_width=True)
        st.divider()
        st.checkbox("Confirm: delete the current list", key="confirm_delete")
        st.button("🗑️ Delete current list", on_click=cb_delete, use_container_width=True)

    st.divider()
    st.header("⚙️ Edit this list")

    st.subheader("Add stocks")

    def add_ticker(t: str):
        if t in st.session_state.watchlist:
            st.info(f"{t} is already in your list.")
            return False
        st.session_state.watchlist.append(t)
        save_watchlist(st.session_state.watchlist)
        NAMES_FILE.write_text(json.dumps(st.session_state.names, indent=1))
        st.cache_data.clear()
        return True

    if HAS_SEARCHBOX:
        picked = st_searchbox(
            search_tickers, key="ticker_search", clear_on_submit=True,
            placeholder="Type 3+ letters: rel, tata, app, nvd...")
        if picked and add_ticker(picked):
            st.toast(f"Added {picked}")
            st.rerun()
    else:
        st.warning("Run `python -m pip install streamlit-searchbox` and restart "
                   "to enable search-as-you-type.")

    with st.expander("Add by exact ticker"):
        st.caption("NSE: `RELIANCE.NS` · BSE: `500325.BO` · US: `AAPL`. Comma-separate for many.")
        new = st.text_input("Ticker(s)", key="manual_ticker")
        if st.button("➕ Add", use_container_width=True) and new.strip():
            added, bad = [], []
            for t in [x.strip().upper() for x in new.split(",") if x.strip()]:
                if t in st.session_state.watchlist:
                    continue
                if validate_ticker(t):
                    st.session_state.watchlist.append(t)
                    added.append(t)
                else:
                    bad.append(t)
            save_watchlist(st.session_state.watchlist)
            if bad:
                st.error(f"Not found: {', '.join(bad)}")
            if added:
                st.cache_data.clear()
                st.rerun()

    st.subheader("Remove stocks")
    to_remove = st.multiselect("Select to remove", st.session_state.watchlist,
                               format_func=lambda t: f"{t} — {st.session_state.names.get(t, '')}")
    if st.button("🗑️ Remove selected", use_container_width=True) and to_remove:
        set_active_list([t for t in st.session_state.watchlist if t not in to_remove])
        st.rerun()

    with st.expander("Backup / restore"):
        st.download_button("Download ALL watchlists (JSON)",
                           json.dumps(st.session_state.store, indent=2),
                           "watchlists_backup.json", "application/json", use_container_width=True)
        up = st.file_uploader("Restore from JSON", type="json")
        if up is not None and st.button("Load uploaded file"):
            data = json.load(up)
            if isinstance(data, dict) and data.get("lists"):
                st.session_state.store = data
            elif isinstance(data, list):
                set_active_list(data)
            save_watchlist()
            st.rerun()
        if st.button("Reset ALL lists to defaults"):
            st.session_state.store = default_store()
            save_watchlist()
            st.rerun()

    st.divider()
    st.subheader("Refresh")
    refresh = st.selectbox("Auto-refresh", ["Off", "1 min", "5 min", "15 min"], index=1)
    interval = {"Off": None, "1 min": "60s", "5 min": "300s", "15 min": "900s"}[refresh]
    if st.button("🔄 Refresh now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# ------------------------------------------------------------------- main view
st.title(f"📈 {st.session_state.store['active']}")

def dashboard():
    if not st.session_state.watchlist:
        st.warning("Your watchlist is empty. Add stocks from the sidebar.")
        return

    with st.spinner("Fetching market data..."):
        df, missing, ts = load_data(tuple(st.session_state.watchlist))

    st.caption(f"Last updated: {ts:%d %b %Y, %H:%M:%S} · {len(df)} stocks · "
               "Data via Yahoo Finance (may be delayed ~15 min)")
    if missing:
        st.warning(f"No data for: {', '.join(missing)} (ticker may be wrong or delisted). "
                   "Remove them from the sidebar.")
    if df.empty:
        return

    ensure_names(list(df["Symbol"]))
    df["Name"] = df["Symbol"].map(st.session_state.names).fillna("")
    lt = load_lifetime(tuple(df["Symbol"]))
    df["Lifetime High"] = df["Symbol"].map(lambda s: lt.get(s, (np.nan, np.nan))[0])
    df["Lifetime Low"] = df["Symbol"].map(lambda s: lt.get(s, (np.nan, np.nan))[1])

    # ---- summary
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Stocks", len(df))
    c2.metric("Gainers today", int((df["1D %"] > 0).sum()))
    c3.metric("Losers today", int((df["1D %"] < 0).sum()))
    c4.metric("Avg 1D change", f"{df['1D %'].mean():+.2f}%")

    # ---- filters / sorting / columns
    f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.2, 1.2])
    markets = f1.multiselect("Market", ["India", "US"], default=["India", "US"])
    search = f2.text_input("Search symbol / name")
    quick = f3.selectbox("Quick filter", [
        "All",
        "Gainers today",
        "Losers today",
        "Within 5% of 52W high",
        "Within 10% of 52W low",
        "Within 5% of lifetime high",
        "Within 10% of lifetime low",
        "1M gain > 10%",
        "1Y gain > 50%",
        "1Y loss",
    ])
    sort_col = f4.selectbox("Sort by", ALL_COLS[4:], index=1)
    o1, o2, o3 = st.columns([1, 2.5, 1.5])
    ascending = o1.toggle("Ascending", value=False)
    visible = o2.multiselect("Visible columns", ALL_COLS, default=ALL_COLS)
    best_fit = o3.toggle("Best fit (show all rows)", value=True,
                         help="Off = fixed-height scrollable table. "
                              "Use the ⛶ icon on the table for full screen.")

    out = df[df["Market"].isin(markets)]
    if search:
        q = search.strip()
        out = out[out["Symbol"].str.contains(q, case=False, regex=False)
                  | out["Name"].str.contains(q, case=False, regex=False)]
    out = {
        "All": out,
        "Gainers today": out[out["1D %"] > 0],
        "Losers today": out[out["1D %"] < 0],
        "Within 5% of 52W high": out[out["From 52W High %"] >= -5],
        "Within 10% of 52W low": out[out["Price"] <= out["52W Low"] * 1.10],
        "Within 5% of lifetime high": out[out["Price"] >= out["Lifetime High"] * 0.95],
        "Within 10% of lifetime low": out[out["Price"] <= out["Lifetime Low"] * 1.10],
        "1M gain > 10%": out[out["1M %"] > 10],
        "1Y gain > 50%": out[out["1Y %"] > 50],
        "1Y loss": out[out["1Y %"] < 0],
    }[quick]
    out = out.sort_values(sort_col, ascending=ascending, na_position="last").reset_index(drop=True)

    shown = [c for c in ALL_COLS if c in visible] or ["Symbol"]
    view = out[shown]

    height = min(35 * (len(view) + 1) + 3, 4500) if best_fit else 600
    st.dataframe(style_table(view), use_container_width=True, hide_index=True,
                 height=height, column_config={"Symbol": st.column_config.TextColumn(pinned=True),
                                    "Name": st.column_config.TextColumn(width="medium")})

    st.download_button("⬇️ Download list (CSV)", view.to_csv(index=False).encode("utf-8"),
                       f"{''.join(c if c.isalnum() else '_' for c in st.session_state.store['active'])}_{datetime.now():%Y%m%d_%H%M}.csv", "text/csv")


if interval:
    st.fragment(run_every=interval)(dashboard)()
else:
    dashboard()
