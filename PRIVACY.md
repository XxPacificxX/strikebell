# Privacy

**Strikebell does not collect your data. It is never sold or passed to third-party companies, because we never receive it.**

There is no account, no analytics, no advertising and no Strikebell server. The app runs on your PC and is free and open source, so anyone can check this.

## What stays on your PC

Your watch list, price history, targets and alert log are stored in one file: `.strikebell/strikebell.db` in your user folder. Delete that file to erase everything.

## What leaves your PC

To look up a price, the app has to ask for it. These are the only requests it makes:

| Who is asked | What they can see | When |
|---|---|---|
| Yahoo Finance | The stock symbols you watch, and coins that Coinbase does not list | Every 5 minutes |
| Coinbase | The coin symbols you watch | Every 5 minutes |
| Shops you add | That their product page was opened | Every 30 minutes |

As with any website visit, they also see your IP address. Their own privacy policies cover what they do with it. They are never told your targets, your alerts or what else is on your list.

The app reads only the page's text. It does not run a shop's scripts, load its trackers or keep its cookies. It identifies itself as an ordinary web browser. If you click **Open page**, the shop opens in your own browser and its usual tracking applies.

## The Strikebell website

The website has no cookies, analytics, scripts or outside fonts. It is hosted by GitHub, which [logs visitors' IP addresses for security](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection).

If you open an issue on GitHub, it is public. Leave out anything you want to keep private.

## How the promise is kept

- All outside requests go through one function, `fetch` in [`strikebell/sources/base.py`](strikebell/sources/base.py).
- [Automated tests](tests/test_privacy.py) fail if the app gains a new outside address or another way to reach the network, or if the website loads anything from elsewhere.
- Any change to this policy is visible in the project's public history.

This policy covers the version published in this repository. The license lets others change and share the code, so a copy from somewhere else may behave differently.
