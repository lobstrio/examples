# Leads from Google Maps

A [LangChain](https://docs.langchain.com) agent, Claude (`claude-sonnet-5-5`) with lobstr.io's tools, that builds a
list of leads: the businesses of a kind in a US city from Google Maps, then the emails their websites show, written
to a CSV.

```bash
python leads.py "dentists in Austin, TX"
```

The agent gets `LobstrToolkit(operations=["google_maps/places/search", "websites/contacts/get"]).get_tools()` from
[`lobstrio.langchain`](https://github.com/lobstrio/lobstrio-python#agent-frameworks): lobstr.io's three tools (find
an operation, read it, run it) and one tool per operation, `google_maps_places_search` and `websites_contacts_get`,
whose arguments are the operations' options; plus `save_leads`, which writes the CSV. It searches Google Maps once
(`--max` places, 5 by default, with only the fields it reads), reads the contacts of each place with a website, keeps
the emails on the business's own domain or at a free mailbox, and saves every lead: name, phone, emails, website,
address, rating.

## What it costs

- lobstr.io: 20 credits for the Google Maps search (one page of up to 20 places, whatever `--max`), then 1 credit a
  website: about 25 credits for 5 leads, 40 for 20. A failed call and reading the catalog are free.
- Anthropic: the tokens of a few steps of `claude-sonnet-5-5`, about one a website.

## Run it

Python 3.11 or later.

```bash
pip install -r requirements.txt
export LOBSTR_API_KEY="..."      # https://app.lobstr.io/dashboard/api
export ANTHROPIC_API_KEY="..."   # https://console.anthropic.com
python leads.py "dentists in Austin, TX" --max 5 --out leads.csv
```

| Variable | |
| --- | --- |
| `LOBSTR_API_KEY` | Your lobstr.io API key: the tools' calls. |
| `ANTHROPIC_API_KEY` | Your Anthropic key: the model. |

## Without an LLM key

```bash
python leads.py "dentists in Austin, TX" --max 3 --fake
```

A scripted chat model (`fake.py`) in Claude's place: it makes the calls a model would make, from what the tools
answered, through the same agent loop and against the API with your `LOBSTR_API_KEY`. It searches Google Maps
(`limit` 3), reads the contacts of the first place with a website (one only), then calls `save_leads`: 21 credits.

## The files

- `leads.py`: the agent.
- `fake.py`: the scripted model of `--fake`.
