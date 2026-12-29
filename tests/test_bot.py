import sqlite3
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest import TestCase
from unittest.mock import Mock, patch

from poopec_3.cli import OrderSettings, execute
from poopec_3.client import BybitLiveClient
from poopec_3.journal import Journal
from poopec_3.orderflow import Observation


class OscillatorTest(TestCase):
    def test_protected_sell_and_duplicate(self):
        self.enterContext(patch("poopec_3.orderflow.in_session", return_value=True))
        now = datetime.now(UTC)
        signals = Observation(now, "fixture", "Sell")
        client = Mock()
        client.position.return_value = None
        client.has_open_orders.return_value = False
        client.order_by_link.return_value = None
        client.last_price.return_value = Decimal(100000)
        client.linear_perpetual.return_value = {
            "symbol": "BTCUSDT",
            "priceFilter": {"tickSize": "0.1"},
            "lotSizeFilter": {
                "minOrderQty": "0.001",
                "maxMktOrderQty": "10",
                "qtyStep": "0.001",
                "minNotionalValue": "5",
            },
        }
        settings = OrderSettings(Decimal(1), Decimal(2), capital_cap=Decimal(1000), execution_pair="BTCUSDT")
        client.wallet_balance.return_value = Decimal(999)

        def fresh_journal():
            db = sqlite3.connect(":memory:")
            self.addCleanup(db.close)
            return Journal(db, "test")

        journal = fresh_journal()
        info = client.linear_perpetual.return_value
        neutral = Observation(now, "fixture")
        self.assertIsNone(execute(client, neutral, settings, journal, info))
        client.tunnel_market_order.assert_not_called()
        execute(client, signals, settings, journal, info)
        self.assertIsNone(execute(client, signals, settings, journal, info))
        client.tunnel_market_order.assert_called_once()
        entry = client.tunnel_market_order.call_args.args[0]
        self.assertEqual(
            (entry.side, entry.stop, entry.target), ("Sell", 101000, 98000)
        )
        for method in (
            client.position,
            client.has_open_orders,
            client.last_price,
        ):
            method.assert_called_once_with("BTCUSDT")
        self.assertEqual(client.order_by_link.call_args.args[0], "BTCUSDT")
        self.assertEqual(
            client.tunnel_market_order.call_args.kwargs["symbol"], "BTCUSDT"
        )
        self.assertEqual(entry.quantity, Decimal("0.008"))
        client.wallet_balance.assert_called_once_with("USDT")
        client.wallet_balance.return_value = Decimal(20000)
        execute(
            client,
            signals,
            settings,
            fresh_journal(),
            info,
        )
        self.assertEqual(
            client.tunnel_market_order.call_args.args[0].quantity, Decimal("0.180")
        )
        client.tunnel_market_order.reset_mock()
        client.wallet_balance.return_value = Decimal(10)
        with self.assertRaisesRegex(ValueError, "Deposit-based"):
            execute(
                client,
                signals,
                settings,
                fresh_journal(),
                info,
            )
        client.order_by_link.return_value = {"orderId": "accepted"}
        self.assertIsNone(
            execute(
                client,
                signals,
                settings,
                fresh_journal(),
                info,
            )
        )
        client.tunnel_market_order.assert_not_called()

