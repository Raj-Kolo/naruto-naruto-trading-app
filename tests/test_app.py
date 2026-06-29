import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_calculate_pnl_buy():
    from app import calculate_pnl
    assert calculate_pnl(100, 110, 10, "Buy") == 100.0


def test_calculate_pnl_sell():
    from app import calculate_pnl
    assert calculate_pnl(110, 100, 10, "Sell") == 100.0


def test_calculate_pnl_loss():
    from app import calculate_pnl
    assert calculate_pnl(100, 90, 5, "Buy") == -50.0


def test_get_summary_stats_empty():
    import pandas as pd
    from app import get_summary_stats
    result = get_summary_stats(pd.DataFrame())
    assert result == {}


def test_get_summary_stats_with_data():
    import pandas as pd
    from app import get_summary_stats
    trades = pd.DataFrame([
        {"symbol": "RELIANCE", "trade_type": "Buy", "entry_price": 100, "exit_price": 120, "quantity": 10, "status": "Closed"},
        {"symbol": "TCS", "trade_type": "Buy", "entry_price": 200, "exit_price": 180, "quantity": 5, "status": "Closed"},
    ])
    stats = get_summary_stats(trades)
    assert stats["total_trades"] == 2
    assert stats["win_rate"] == 50.0
    assert stats["total_pnl"] == 100.0
