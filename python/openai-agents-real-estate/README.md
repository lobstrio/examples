# Homes for sale on realtor.com, watched

An [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) agent, on the SDK's default OpenAI model, that
watches a realtor.com search: it keeps the homes at or under a price, marks those that are new since its last run,
reads the best value whole, and says what stands out.

```bash
python watch.py "https://www.realtor.com/realestateandhomes-search/Miami_FL/type-condo/sby-6" --max-price 500000
```

There is no lobstr.io package for the OpenAI Agents SDK, and none is needed: `watch.py` wraps two calls of the
[`lobstrio`](https://github.com/lobstrio/lobstrio-python) client as `function_tool`s.

- `search_homes(url, max_price)`: `realtor/listings/search`, one page of the search (42 homes) with only the fields
  the agent reads; it keeps those at or under the price and marks each `new` when the watch has not kept it before
  (`seen.json`).
- `get_home(listing)`: `realtor/listings/get`, one home whole: its description, price, taxes, HOA, year built, risks
  (flood, wildfire, heat, wind, air) and monthly payment.

## Listings an MLS keeps from AI

A listing's MLS may ask that it not be given to AI: each listing comes with that wish in `ai_distribution_suppressed`,
and honouring it is the caller's responsibility. The tools drop those listings before the model sees them, and say how
many they dropped. In some markets that is most of them: on November 26, 2026, the ten newest homes for sale in
Austin, TX all carried it. Pick a search whose homes come through.

## What it costs

- lobstr.io: 21 credits for the search (one page of 42 homes, whatever it holds) and 1 credit for the home read
  whole: 22 credits a run. An empty page and a failed call are free.
- OpenAI: the tokens of three steps of the default model.

## Run it

Python 3.10 or later.

```bash
pip install -r requirements.txt
export LOBSTR_API_KEY="..."   # https://app.lobstr.io/dashboard/api
export OPENAI_API_KEY="..."   # https://platform.openai.com/api-keys
python watch.py "https://www.realtor.com/realestateandhomes-search/Miami_FL/type-condo/sby-6" --max-price 500000
```

Set the search up on realtor.com (place, filters, sort), then pass its URL as the browser shows it: a filter
realtor.com does not read is refused. `--limit N` keeps the first N homes of the page (the call costs the same). Run
it every morning: a home the watch has not kept before comes as new.

| Variable | |
| --- | --- |
| `LOBSTR_API_KEY` | Your lobstr.io API key: the tools' calls. |
| `OPENAI_API_KEY` | Your OpenAI key: the model. |
| `OPENAI_DEFAULT_MODEL` | Optional: another model than the SDK's default. |

## Without an LLM key

```bash
python watch.py "https://www.realtor.com/realestateandhomes-search/Miami_FL/type-condo/sby-6" --max-price 500000 --limit 10 --fake
```

A scripted model (`fake.py`, an Agents SDK `Model`) in OpenAI's place, through the same `Runner` loop: it calls
`search_homes` with the URL and the price, `get_home` on the home of lowest price per square foot among those kept
(new ones first), then writes its answer from what they said. The calls hit the API with your `LOBSTR_API_KEY`: 22
credits, 21 when no home is kept. Tracing is off in this mode.

## The files

- `watch.py`: the agent and its two tools.
- `fake.py`: the scripted model of `--fake`.
