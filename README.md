# poopec_3

BTCUSDT Bybit perpetual bot adapted from the Chris Creamer interview in `yt_subs.txt`. It evaluates completed five-minute candles on weekdays during the first 90 minutes from 09:30 America/New_York. The earliest two-bar confirmation is 09:40.

## Entry model

- Rising highs and lows across two successive 24-hour ranges of closed hourly Binance BTCUSDT perpetual candles define the long environment. Falling highs and lows define the short environment.
- The pre-open profile uses the midnight–09:30 New York range. Minute volume is assigned to its typical price across approximately 100 price bins. The value area expands from the largest bin to 70% of volume. This approximates the chart's volume-at-price profile.
- The directional overnight extreme and preceding opposite extreme anchor a 70.5–88.6% retracement pocket. The entire pocket must be outside value. A break past 88.6% invalidates the setup. BTC Deribit options provide naive net GEX as volatility context, sampled when the session setup is first evaluated. When gamma is unavailable, the report shows `net_gex: null` and entry evaluation continues.
- Both five-minute footprints are reconstructed from paginated Binance futures aggregate trades. In a long, the first low must enter the pocket. Each bar must finish bullish, with its highest-volume price bin in the lower wick and bottom third, and net aggressive selling there. The second low must be higher. Shorts mirror these rules. Entry is evaluated after the second close. These numeric definitions approximate the trader's discretionary chart reading.

## Run

From this directory use `uv run --locked poopec_3 observe` for one read-only evaluation. Add `--loop` for continuous observation.

For Linux systemd deployment run `sh install.sh`. Set Bybit credentials, environment and positive stop and target percentages in `/etc/poopec_3/live.env` before starting the service. The default environment is demo. Use `sudo systemctl enable --now poopec_3.service` when ready to trade.

Sizing, exits, trailing stops, entry cooldown, order ownership, crash recovery and service hardening come from poopec_2. With one symbol, sizing targets 90% of the USDT wallet balance. Entry uses Binance perpetual order flow and executes on Bybit. State and configuration are specific to poopec_3.

## Pull request deployment

Open a pull request against `main`. The required `test` check runs the suite and installs the systemd unit on a disposable Ubuntu runner. After merge, Actions tests the merged revision and deploys its Git archive over SSH using the same installer.

Configure repository secrets `VPS_SSH_KEY` and `VPS_KNOWN_HOSTS` (the verified SSH host key). Prepare the VPS with uv, passwordless sudo for deployment, and the bot's populated `/etc/poopec_3/live.env`. Set the Actions variable `VPS_TARGET` to `user@hostname` to enable deployment on subsequent merges. Each deployment restarts the service and checks its status.
