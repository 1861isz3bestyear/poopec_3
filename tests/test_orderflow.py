from datetime import UTC, datetime, timedelta
from unittest import TestCase
from unittest.mock import patch

from poopec_3.orderflow import STEP, snapshot


class OrderflowTest(TestCase):
    def test_second_failure_in_zone(self):
        now = datetime(2026, 12, 29, 14, 40, tzinfo=UTC)
        end = int(now.timestamp()*1000)
        for sign, side in ((1, "Buy"), (-1, "Sell")):
            def price(offset):
                return 1000 + sign*offset

            bars, trades = [], []
            for i in range(2):
                start = end-(2-i)*STEP
                prices = [price(x+i) for x in (4, 0, 6)]
                bars.append([start, prices[0], max(prices), min(prices), prices[-1], 12])
                trades.extend(dict(T=start+j, p=p, q=q, m=(sign == 1) if j == 1 else (sign < 0))
                              for j, (p, q) in enumerate(zip(prices, (1, 10, 1))))
            with patch("poopec_3.orderflow.context", return_value=(sign, price(2), price(-1))), patch(
                "poopec_3.orderflow.candles", return_value=bars
            ), patch("poopec_3.orderflow.tape", return_value=trades), patch(
                "poopec_3.orderflow.levels", side_effect=TimeoutError("Deribit unavailable")
            ):
                result = snapshot(None, now=now)
                self.assertEqual(result.side(now), side)
                self.assertIsNone(result.net_gex)
                self.assertIsNone(result.side(now+timedelta(minutes=5)))
                trades[4]["m"] = sign < 0
                self.assertIsNone(snapshot(None, now=now).side(now))
