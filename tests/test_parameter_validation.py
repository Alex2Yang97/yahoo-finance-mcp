"""Offline tests for tool parameter validation.

Invalid period/interval/months_back values used to reach yfinance,
which answers with an empty frame -- the tools then returned "[]",
indistinguishable from a valid ticker with no data. These tests mock
yf.Ticker so no network is involved.
"""

import json
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

import server
from server import get_historical_stock_prices, get_holder_info, get_recommendations


@pytest.mark.asyncio
@pytest.mark.parametrize("period", ["3w", "1M", "", "month"])
async def test_invalid_period_is_rejected_without_calling_yfinance(period):
    with patch.object(server.yf, "Ticker") as ticker:
        result = await get_historical_stock_prices("AAPL", period=period)
    ticker.assert_not_called()
    assert result.startswith("Error: invalid period")
    assert "1mo" in result


@pytest.mark.asyncio
@pytest.mark.parametrize("interval", ["7m", "1min", "", "daily"])
async def test_invalid_interval_is_rejected_without_calling_yfinance(interval):
    with patch.object(server.yf, "Ticker") as ticker:
        result = await get_historical_stock_prices("AAPL", interval=interval)
    ticker.assert_not_called()
    assert result.startswith("Error: invalid interval")
    assert "1wk" in result


@pytest.mark.asyncio
@pytest.mark.parametrize("months_back", [0, -3])
async def test_non_positive_months_back_is_rejected(months_back):
    with patch.object(server.yf, "Ticker") as ticker:
        result = await get_recommendations(
            "AAPL", "upgrades_downgrades", months_back=months_back
        )
    ticker.assert_not_called()
    assert result.startswith("Error: months_back must be a positive")


@pytest.mark.asyncio
async def test_institutional_holders_dates_are_iso_like_other_holder_types():
    frame = pd.DataFrame(
        {
            "Holder": ["Vanguard"],
            "Date Reported": pd.to_datetime(["2026-09-30"]),
            "Shares": [100],
        }
    )
    fake = MagicMock()
    fake.institutional_holders = frame
    fake.mutualfund_holders = frame
    with patch.object(server.yf, "Ticker", return_value=fake):
        institutional = json.loads(await get_holder_info("AAPL", "institutional_holders"))
        mutualfund = json.loads(await get_holder_info("AAPL", "mutualfund_holders"))
    assert institutional[0]["Date Reported"] == mutualfund[0]["Date Reported"]
    assert institutional[0]["Date Reported"].startswith("2026-09-30")
