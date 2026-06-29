import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime, date
import uuid

# Page config
st.set_page_config(
    page_title="Trading App",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Data file path
DATA_FILE = "trades_data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"trades": [], "watchlist": []}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2, default=str)

def calculate_pnl(entry, exit_price, qty, trade_type):
    if trade_type == "Buy":
        return (exit_price - entry) * qty
    else:
        return (entry - exit_price) * qty

def get_summary_stats(trades_df):
    if trades_df.empty:
        return {}
    closed = trades_df[trades_df["status"] == "Closed"].copy()
    if closed.empty:
        return {"total_trades": 0, "win_rate": 0, "total_pnl": 0, "avg_pnl": 0}
    closed["pnl"] = closed.apply(
        lambda r: calculate_pnl(r["entry_price"], r["exit_price"], r["quantity"], r["trade_type"]), axis=1
    )
    wins = (closed["pnl"] > 0).sum()
    total = len(closed)
    return {
        "total_trades": total,
        "open_trades": len(trades_df[trades_df["status"] == "Open"]),
        "win_rate": round(wins / total * 100, 1) if total > 0 else 0,
        "total_pnl": round(closed["pnl"].sum(), 2),
        "avg_pnl": round(closed["pnl"].mean(), 2),
        "best_trade": round(closed["pnl"].max(), 2),
        "worst_trade": round(closed["pnl"].min(), 2),
    }

# Custom CSS
st.markdown("""
<style>
    .main { background-color: #ffffff; }
    .metric-card {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 16px;
        border-left: 4px solid #1f77b4;
        margin-bottom: 10px;
    }
    .profit { color: #28a745; font-weight: bold; }
    .loss { color: #dc3545; font-weight: bold; }
    .stTabs [data-baseweb="tab"] { font-size: 15px; font-weight: 600; }
    div[data-testid="metric-container"] {
        background-color: #f8f9fa;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        padding: 12px;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("## 📈 Trading App")
st.markdown("*Your personal trading journal and portfolio tracker*")
st.divider()

# Load data
data = load_data()

# Sidebar
with st.sidebar:
    st.markdown("### Navigation")
    page = st.radio("", ["Dashboard", "Add Trade", "Trade Journal", "Watchlist", "Analytics"], label_visibility="collapsed")
    st.divider()
    st.markdown("**Quick Stats**")
    trades_list = data.get("trades", [])
    st.metric("Total Trades", len(trades_list))
    open_count = sum(1 for t in trades_list if t.get("status") == "Open")
    st.metric("Open Positions", open_count)

# ─── DASHBOARD ───
if page == "Dashboard":
    trades_df = pd.DataFrame(data["trades"]) if data["trades"] else pd.DataFrame()
    stats = get_summary_stats(trades_df) if not trades_df.empty else {}

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Closed Trades", stats.get("total_trades", 0))
    with col2:
        st.metric("Open Positions", stats.get("open_trades", 0))
    with col3:
        wr = stats.get("win_rate", 0)
        st.metric("Win Rate", f"{wr}%")
    with col4:
        pnl = stats.get("total_pnl", 0)
        st.metric("Total P&L", f"₹{pnl:,.2f}", delta=f"₹{pnl:,.2f}")

    st.divider()

    if not trades_df.empty:
        col_left, col_right = st.columns(2)

        with col_left:
            st.markdown("### Recent Trades")
            display_cols = ["symbol", "trade_type", "entry_price", "quantity", "status", "date"]
            avail = [c for c in display_cols if c in trades_df.columns]
            recent = trades_df[avail].tail(8).sort_index(ascending=False)
            st.dataframe(recent, use_container_width=True, hide_index=True)

        with col_right:
            st.markdown("### P&L Summary")
            closed_df = trades_df[trades_df["status"] == "Closed"].copy() if "status" in trades_df.columns else pd.DataFrame()
            if not closed_df.empty:
                closed_df["pnl"] = closed_df.apply(
                    lambda r: calculate_pnl(r["entry_price"], r["exit_price"], r["quantity"], r["trade_type"]), axis=1
                )
                # Group by symbol
                pnl_by_symbol = closed_df.groupby("symbol")["pnl"].sum().reset_index()
                pnl_by_symbol.columns = ["Symbol", "Total P&L"]
                pnl_by_symbol["Total P&L"] = pnl_by_symbol["Total P&L"].round(2)
                st.dataframe(pnl_by_symbol, use_container_width=True, hide_index=True)
                st.metric("Best Trade", f"₹{stats.get('best_trade', 0):,.2f}")
                st.metric("Worst Trade", f"₹{stats.get('worst_trade', 0):,.2f}")
            else:
                st.info("No closed trades yet.")
    else:
        st.info("No trades recorded yet. Go to **Add Trade** to log your first trade!")

# ─── ADD TRADE ───
elif page == "Add Trade":
    st.markdown("### Log a New Trade")

    with st.form("add_trade_form"):
        col1, col2, col3 = st.columns(3)
        with col1:
            symbol = st.text_input("Symbol / Stock", placeholder="e.g. RELIANCE, NIFTY50").upper()
            trade_type = st.selectbox("Trade Type", ["Buy", "Sell"])
            segment = st.selectbox("Segment", ["Equity", "F&O", "Commodity", "Crypto", "Forex"])
        with col2:
            entry_price = st.number_input("Entry Price (₹)", min_value=0.0, step=0.05, format="%.2f")
            quantity = st.number_input("Quantity / Lots", min_value=1, step=1)
            trade_date = st.date_input("Trade Date", value=date.today())
        with col3:
            status = st.selectbox("Status", ["Open", "Closed"])
            exit_price = st.number_input("Exit Price (₹)", min_value=0.0, step=0.05, format="%.2f", help="Required if status is Closed")
            strategy = st.text_input("Strategy / Setup", placeholder="e.g. Breakout, Swing")

        notes = st.text_area("Notes / Remarks", placeholder="Add any trade notes or observations...")
        submitted = st.form_submit_button("Add Trade", type="primary", use_container_width=True)

        if submitted:
            if not symbol:
                st.error("Symbol is required.")
            elif entry_price <= 0:
                st.error("Entry price must be greater than 0.")
            elif status == "Closed" and exit_price <= 0:
                st.error("Exit price is required for closed trades.")
            else:
                pnl = None
                if status == "Closed" and exit_price > 0:
                    pnl = round(calculate_pnl(entry_price, exit_price, quantity, trade_type), 2)
                trade = {
                    "id": str(uuid.uuid4())[:8],
                    "symbol": symbol,
                    "trade_type": trade_type,
                    "segment": segment,
                    "entry_price": entry_price,
                    "exit_price": exit_price if status == "Closed" else None,
                    "quantity": quantity,
                    "status": status,
                    "pnl": pnl,
                    "strategy": strategy,
                    "notes": notes,
                    "date": str(trade_date),
                }
                data["trades"].append(trade)
                save_data(data)
                pnl_msg = f" | P&L: ₹{pnl:,.2f}" if pnl is not None else ""
                color = "profit" if (pnl or 0) >= 0 else "loss"
                st.success(f"Trade added: {symbol} {trade_type} @ ₹{entry_price}{pnl_msg}")
                st.rerun()

# ─── TRADE JOURNAL ───
elif page == "Trade Journal":
    st.markdown("### Trade Journal")

    if not data["trades"]:
        st.info("No trades yet. Add your first trade!")
    else:
        trades_df = pd.DataFrame(data["trades"])

        # Filters
        col1, col2, col3 = st.columns(3)
        with col1:
            filter_symbol = st.text_input("Filter by Symbol", "").upper()
        with col2:
            filter_status = st.selectbox("Filter by Status", ["All", "Open", "Closed"])
        with col3:
            filter_type = st.selectbox("Filter by Type", ["All", "Buy", "Sell"])

        filtered = trades_df.copy()
        if filter_symbol:
            filtered = filtered[filtered["symbol"].str.contains(filter_symbol, na=False)]
        if filter_status != "All":
            filtered = filtered[filtered["status"] == filter_status]
        if filter_type != "All":
            filtered = filtered[filtered["trade_type"] == filter_type]

        st.markdown(f"**{len(filtered)} trades found**")

        # Display
        display_cols = [c for c in ["id", "date", "symbol", "segment", "trade_type", "entry_price", "exit_price", "quantity", "pnl", "status", "strategy", "notes"] if c in filtered.columns]
        st.dataframe(filtered[display_cols].sort_values("date", ascending=False) if "date" in filtered.columns else filtered[display_cols], use_container_width=True, hide_index=True)

        # Delete trade
        st.divider()
        st.markdown("#### Delete Trade")
        trade_ids = [t["id"] for t in data["trades"]]
        if trade_ids:
            del_id = st.selectbox("Select Trade ID to Delete", trade_ids)
            if st.button("Delete Trade", type="secondary"):
                data["trades"] = [t for t in data["trades"] if t["id"] != del_id]
                save_data(data)
                st.success(f"Trade {del_id} deleted.")
                st.rerun()

# ─── WATCHLIST ───
elif page == "Watchlist":
    st.markdown("### Watchlist")

    col1, col2 = st.columns([2, 1])
    with col1:
        with st.form("add_watchlist"):
            wcol1, wcol2, wcol3 = st.columns(3)
            with wcol1:
                w_symbol = st.text_input("Symbol", placeholder="e.g. INFY").upper()
            with wcol2:
                w_target = st.number_input("Target Price (₹)", min_value=0.0, step=0.5, format="%.2f")
            with wcol3:
                w_sl = st.number_input("Stop Loss (₹)", min_value=0.0, step=0.5, format="%.2f")
            w_notes = st.text_input("Notes", placeholder="Reason to watch")
            add_watch = st.form_submit_button("Add to Watchlist", type="primary")
            if add_watch and w_symbol:
                item = {
                    "id": str(uuid.uuid4())[:8],
                    "symbol": w_symbol,
                    "target": w_target,
                    "stop_loss": w_sl,
                    "notes": w_notes,
                    "added_on": str(date.today())
                }
                data["watchlist"].append(item)
                save_data(data)
                st.success(f"{w_symbol} added to watchlist!")
                st.rerun()

    if data["watchlist"]:
        st.markdown("#### Current Watchlist")
        wl_df = pd.DataFrame(data["watchlist"])
        st.dataframe(wl_df, use_container_width=True, hide_index=True)

        st.divider()
        del_w_id = st.selectbox("Remove Symbol (by ID)", [w["id"] for w in data["watchlist"]])
        if st.button("Remove from Watchlist"):
            data["watchlist"] = [w for w in data["watchlist"] if w["id"] != del_w_id]
            save_data(data)
            st.success("Removed from watchlist.")
            st.rerun()
    else:
        st.info("Your watchlist is empty. Add symbols to track.")

# ─── ANALYTICS ───
elif page == "Analytics":
    st.markdown("### Trading Analytics")

    if not data["trades"]:
        st.info("No trade data available for analytics.")
    else:
        trades_df = pd.DataFrame(data["trades"])
        closed_df = trades_df[trades_df["status"] == "Closed"].copy() if "status" in trades_df.columns else pd.DataFrame()

        if closed_df.empty:
            st.info("No closed trades for analytics. Close some trades first.")
        else:
            closed_df["pnl"] = closed_df.apply(
                lambda r: calculate_pnl(r["entry_price"], r["exit_price"], r["quantity"], r["trade_type"]), axis=1
            )

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total P&L", f"₹{closed_df['pnl'].sum():,.2f}")
            with col2:
                wins = (closed_df["pnl"] > 0).sum()
                st.metric("Winning Trades", int(wins))
            with col3:
                losses = (closed_df["pnl"] < 0).sum()
                st.metric("Losing Trades", int(losses))
            with col4:
                wr = round(wins / len(closed_df) * 100, 1)
                st.metric("Win Rate", f"{wr}%")

            st.divider()
            col_left, col_right = st.columns(2)

            with col_left:
                st.markdown("#### P&L by Symbol")
                pnl_sym = closed_df.groupby("symbol")["pnl"].sum().reset_index()
                pnl_sym.columns = ["Symbol", "P&L"]
                pnl_sym = pnl_sym.sort_values("P&L", ascending=False)
                st.dataframe(pnl_sym, use_container_width=True, hide_index=True)

            with col_right:
                st.markdown("#### Trade Type Breakdown")
                type_breakdown = trades_df.groupby(["trade_type", "status"]).size().reset_index(name="count")
                st.dataframe(type_breakdown, use_container_width=True, hide_index=True)

                if "segment" in trades_df.columns:
                    st.markdown("#### By Segment")
                    seg_breakdown = trades_df.groupby("segment").size().reset_index(name="count")
                    st.dataframe(seg_breakdown, use_container_width=True, hide_index=True)

            st.divider()
            st.markdown("#### Detailed Closed Trades with P&L")
            show_cols = [c for c in ["date", "symbol", "trade_type", "entry_price", "exit_price", "quantity", "pnl", "strategy"] if c in closed_df.columns]
            styled = closed_df[show_cols].sort_values("date", ascending=False) if "date" in closed_df.columns else closed_df[show_cols]
            st.dataframe(styled, use_container_width=True, hide_index=True)
