<picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/logo-on-dark.svg">
  <img src="brand/logo.svg" alt="Dipperwatch" height="64">
</picture>

**Know when the price dips.** Dipperwatch watches stocks, crypto and product pages from your own PC and tells you when a price hits your target or a product is back in stock.

[Website](https://xxpacificxx.github.io/dipperwatch/) · [Architecture](ARCHITECTURE.md) · [Brand guide](brand/README.md)

![The Dipperwatch dashboard, listing two products, two coins and two stocks with their price charts](docs/img/dashboard.png)

*The products shown are sample data.*

## Get started

You need [Python 3.11 or newer](https://www.python.org/downloads/). There is nothing else to install.

```sh
git clone https://github.com/XxPacificxX/dipperwatch.git
cd dipperwatch
python -m dipperwatch
```

On Windows you can also download the ZIP from the **Code** button, unpack it and double-click `start.bat`.

The dashboard opens at <http://localhost:8765>. Checks run for as long as the program is open.

## What it watches

| | Add it with | Price source | Checked | Chart starts with |
|---|---|---|---|---|
| Stocks | Ticker, such as `AAPL` or `VOD.L` | Yahoo Finance | Every 5 minutes | 3 months of history |
| Crypto | Symbol, such as `BTC` | Coinbase, then Yahoo Finance | Every 5 minutes | 3 months of history |
| Products | Link to the product page | The page itself | Every 30 minutes | The day you add it |

## Alerts

- **Drops to** or **Rises to** a price you choose.
- **Back in stock**, for shops that publish their stock status.

An alert fires once. It can fire again after the price has moved 0.5% back past your target, or after the product has sold out again. Alerts appear in the dashboard, and as notifications on Windows.

## Limits

- **Some shops do not work.** Dipperwatch reads the price data a shop publishes in its page. Shops that hide it or refuse automated checks, including Amazon when this was written, cannot be added. The app tells you when you try.
- **Quotes can be late or wrong.** The Yahoo Finance feed is unofficial and can be delayed or change without notice. Do not rely on it for time-sensitive trades. Nothing here is financial advice.
- **It only checks while it is running.** Sleep or shutdown pauses it.
- **Notifications are Windows only.** On macOS and Linux, alerts go to the dashboard and the console.

## Privacy

There is no account and no tracking. Your list and price history stay in one file on your PC. Dipperwatch contacts only Yahoo Finance, Coinbase and the product pages you add.

## Settings

Set these as environment variables before starting.

| Variable | Default | What it does |
|---|---|---|
| `DIPPERWATCH_DB` | `~/.dipperwatch/dipperwatch.db` | Where your list and history are stored |
| `DIPPERWATCH_PORT` | `8765` | Port for the dashboard |
| `DIPPERWATCH_NO_TOAST` | not set | Set to `1` to turn off Windows notifications |

Start with `--no-browser` to keep the dashboard from opening by itself.

## Contributing

Bug reports and pull requests are welcome. If a shop does not work, open an issue with the product link. Read [ARCHITECTURE.md](ARCHITECTURE.md) first, and run the tests before you send a change:

```sh
python -m unittest
```

## License

[MIT](LICENSE). Dipperwatch is not affiliated with Yahoo, Coinbase or any shop.
