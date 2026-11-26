# lobstr.io examples

Agents that read the web with [lobstr.io](https://www.lobstr.io?utm_source=examples&utm_medium=readme): one call per page of a site, JSON back in seconds,
the same fields every time. Each example is one folder, a file or two of code, and a README that says what it does,
what it costs and how to run it.

| Example | Framework | What it does |
| --- | --- | --- |
| [Leads from Google Maps](python/langchain-leads) | LangChain (Python) | Businesses of a kind in a US city from Google Maps, then the contacts their websites show, in a CSV. |
| [Homes for sale on realtor.com, watched](python/openai-agents-real-estate) | OpenAI Agents SDK (Python) | The new homes of a realtor.com search under a price, each read whole. |
| [What X says about a brand today](node/ai-sdk-x-monitoring) | Vercel AI SDK (TypeScript) | Today's tweets about a brand, summed up with their links. |

They use the tools of the SDKs: `LobstrToolkit` for LangChain and `lobstr_tools` for CrewAI in
[lobstrio-python](https://github.com/lobstrio/lobstrio-python), `lobstrTools` for the Vercel AI SDK in
[lobstrio-node](https://github.com/lobstrio/lobstrio-node): the same three tools as lobstr.io's
[MCP server](https://github.com/lobstrio/lobstr-mcp) (find an operation, read it, run it), and one tool per
operation if you ask.

## Before you run one

- A lobstr.io API key, from the [app](https://app.lobstr.io/dashboard/api), with 100 free credits a month:
  `export LOBSTR_API_KEY=...`
- The model's key the example names (`ANTHROPIC_API_KEY` or `OPENAI_API_KEY`).
- Each call costs its operation's credits; every operation's price is in the
  [catalog](https://api.lobstr.io/v2/catalog.md).

## Links

- Docs: https://docs.lobstr.io?utm_source=examples&utm_medium=readme
- Every operation: https://api.lobstr.io/v2/catalog.md
- Agents: https://docs.lobstr.io/agents?utm_source=examples&utm_medium=readme
