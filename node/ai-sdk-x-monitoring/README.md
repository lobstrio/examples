# What X says about a brand today

A [Vercel AI SDK](https://ai-sdk.dev) agent, Claude (`claude-sonnet-5-5`) with lobstr.io's tools, that reads today's
tweets about a brand on X and sums them up: what people talk about, the tone, and the tweets that matter most, with
their links.

```bash
node monitor.js "Tesla"
```

The agent gets `await lobstrTools({ operations: ['x/tweets/search'] })` from
[`lobstrio/ai-sdk`](https://github.com/lobstrio/lobstrio-node#agent-frameworks): lobstr.io's three tools (find an
operation, read it, run it) and an `x_tweets_search` tool whose input is the operation's options. It searches
`"Tesla" since:<today> lang:en`, newest first, asks only for the fields it reads, follows `next` for 3 pages at most,
and answers. `generateText` stops after 8 steps (`stopWhen: isStepCount(8)`).

## An X account

`x/tweets/search` reads X with one of your own X accounts, connected to lobstr.io once: log in to x.com in your
browser, copy its `auth_token` and `ct0` cookies, and send them with `POST /v2/accounts`
(see [Accounts](https://docs.lobstr.io/accounts)):

```js
import { Lobstr } from 'lobstrio';

await new Lobstr().accounts.connect({ site: 'x', cookies: { auth_token: '...', ct0: '...' }, country: 'US' });
```

Without one, the search answers `account_required` (free), and the agent says so. X counts each account's searches
(about 50 for 15 minutes).

## What it costs

- lobstr.io: 20 credits for each page of tweets (20 tweets), so 20 to 60 credits a run with 3 pages at most; an
  empty page, a failed call and reading the catalog are free.
- Anthropic: the tokens of a few steps of `claude-sonnet-5-5`.

## Run it

Node 22 or later.

```bash
npm install
export LOBSTR_API_KEY="..."      # https://app.lobstr.io/dashboard/api
export ANTHROPIC_API_KEY="..."   # https://console.anthropic.com
node monitor.js "Tesla"
```

| Variable | |
| --- | --- |
| `LOBSTR_API_KEY` | Your lobstr.io API key: the tools' calls. |
| `ANTHROPIC_API_KEY` | Your Anthropic key: the model. |

## Without an LLM key

```bash
node fake.js "Tesla"
```

The same agent with the AI SDK's mock model (`MockLanguageModelV4` from `ai/test`) in Claude's place: it calls the
tools for real, against the API with your `LOBSTR_API_KEY`, then writes its summary from what they answered. It
finds the operations for "tweets about a brand", reads `x/tweets/search`'s contract (free), and, as an X search needs
an account and costs 20 credits, searches Google News for the brand's last day instead (`google_news/articles/search`,
5 articles, 1 credit). It prints each tool call, its answer, the summary and the credits spent.

## The files

- `monitor.js`: the agent.
- `fake.js`: the agent's wiring with a mock model.
