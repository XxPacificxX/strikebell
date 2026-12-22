<picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/logo-on-dark.svg">
  <img src="brand/logo.svg" alt="Strikebell" height="64">
</picture>

**It rings when your price is hit.** Strikebell watches stocks, crypto and product pages from your own PC and tells you when a price hits your target or a product is back in stock. It is free, open source and never tracks you.

[Website](https://xxpacificxx.github.io/strikebell/) · [Privacy](PRIVACY.md) · [Architecture](ARCHITECTURE.md) · [Brand guide](brand/README.md)

![The Strikebell dashboard, listing two products, two coins and two stocks with their price charts](docs/img/dashboard.png)

*The products shown are sample data.*

## Get started

You need [Python 3.11 or newer](https://www.python.org/downloads/). There is nothing else to install.

```sh
git clone https://github.com/XxPacificxX/strikebell.git
cd strikebell
python -m strikebell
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

- **Some shops do not work.** Strikebell reads the price data a shop publishes in its page. Shops that hide it or refuse automated checks, including Amazon when this was written, cannot be added. The app tells you when you try.
- **Quotes can be late or wrong.** The Yahoo Finance feed is unofficial and can be delayed or change without notice. Do not rely on it for time-sensitive trades. Nothing here is financial advice.
- **It only checks while it is running.** Sleep or shutdown pauses it.
- **Notifications are Windows only.** On macOS and Linux, alerts go to the dashboard and the console.

## Privacy

**Strikebell does not collect your data, so there is nothing to sell or pass to other companies.** There is no account, no analytics and no Strikebell server. Your list and price history stay in one file on your PC.

To look up prices, the app contacts only Yahoo Finance, Coinbase and the product pages you add. [PRIVACY.md](PRIVACY.md) lists what each of them can see, and automated tests guard the promise.

## Settings

Set these as environment variables before starting.

| Variable | Default | What it does |
|---|---|---|
| `STRIKEBELL_DB` | `~/.strikebell/strikebell.db` | Where your list and history are stored |
| `STRIKEBELL_PORT` | `8765` | Port for the dashboard |
| `STRIKEBELL_NO_TOAST` | not set | Set to `1` to turn off Windows notifications |

Start with `--no-browser` to keep the dashboard from opening by itself.

## Contributing

Bug reports and pull requests are welcome. If a shop does not work, open an issue with the product link. Read [ARCHITECTURE.md](ARCHITECTURE.md) first, and run the tests before you send a change:

```sh
python -m unittest
```

## License

Open source under the [MIT license](LICENSE): free to use, change and share. Strikebell is not affiliated with Yahoo, Coinbase or any shop.
