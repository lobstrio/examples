"""Watch homes for sale on realtor.com: a search's homes at or under a price, the new ones marked, one read whole.

    python watch.py "https://www.realtor.com/realestateandhomes-search/Miami_FL/type-condo/sby-6" --max-price 500000
    python watch.py "https://www.realtor.com/realestateandhomes-search/Miami_FL/type-condo/sby-6" --max-price 500000 --fake

Run it every morning: a home it has not kept before (seen.json) comes as new. --fake: no LLM key, see fake.py.
"""

import argparse
import asyncio
import json
from pathlib import Path
from typing import Optional

from agents import Agent, Runner, function_tool
from lobstrio import Lobstr, LobstrError

INSTRUCTIONS = """You watch homes for sale on realtor.com for a buyer.
1. Call search_homes once, with the buyer's search URL and highest price.
2. Among the homes it kept, new ones first, pick the best value (price per square foot, beds, baths) and read
   it whole with get_home.
3. Answer in plain text: how many homes are at or under the price and how many are new; a short list of them
   (address, price, beds, baths, link); then a few lines on the home you read: what stands out, its risks
   (flood, heat, wind...), its monthly payment."""

# Only the fields the agent needs (a whole listing is large), by path. ai_distribution_suppressed: the
# listing's MLS asks that it not be given to AI; the tools below keep those listings from the model.
SEARCH_FIELDS = [
    "url", "status", "price.amount", "beds", "baths", "living_area_sqft", "address.line", "address.city",
    "address.state_code", "listed_at", "flags.price_reduced", "ai_distribution_suppressed",
]  # fmt: skip
HOME_FIELDS = [
    "url", "status", "description", "price", "beds", "baths", "living_area_sqft", "lot_sqft", "year_built",
    "address.line", "address.city", "address.state_code", "hoa_fee", "tax_amount", "days_on_mls",
    "environmental_risk", "mortgage.monthly_payment", "ai_distribution_suppressed",
]  # fmt: skip


def error(e: LobstrError) -> str:
    """The API's error, for the agent to read: its message and doc_url."""
    return json.dumps({"error": {"code": e.code, "message": e.message, "doc_url": e.doc_url}})


def home_tools(lobstr: Lobstr, seen_file: Path, limit: Optional[int] = None):
    """lobstr.io's two realtor.com operations as the agent's tools, and the credits they spent."""
    seen = set(json.loads(seen_file.read_text())) if seen_file.exists() else set()
    spent = {"credits": 0.0}

    @function_tool
    def search_homes(url: str, max_price: int) -> str:
        """The homes for sale of a realtor.com search, those at or under a price; each says whether it is new
        since the last watch. One page of the search (42 homes), 21 credits.

        Args:
            url: The realtor.com search, as the browser shows it once set up, such as
                https://www.realtor.com/realestateandhomes-search/Miami_FL/type-condo/sby-6 (sby-6: newest first).
            max_price: The highest price to keep, in US dollars.
        """
        try:
            run = lobstr.run("realtor/listings/search", {"url": url}, fields=SEARCH_FIELDS, limit=limit)
        except LobstrError as e:
            return error(e)
        spent["credits"] += run.cost["credits"]
        shareable = [h for h in run.results if not h.get("ai_distribution_suppressed")]
        kept = [h for h in shareable if (h.get("price") or {}).get("amount") and h["price"]["amount"] <= max_price]
        for home in kept:
            home["new"] = home["id"] not in seen
        seen.update(home["id"] for home in kept)
        seen_file.write_text(json.dumps(sorted(seen)))
        return json.dumps({"homes": kept, "on_the_page": run.count, "withheld_from_ai": run.count - len(shareable)})

    @function_tool
    def get_home(listing: str) -> str:
        """Everything realtor.com shows about one home: its description, price and last change, taxes, HOA,
        year built, risks (flood, wildfire, heat, wind, air) and the monthly payment. 1 credit.

        Args:
            listing: The home's id, from search_homes.
        """
        try:
            run = lobstr.run("realtor/listings/get", {"listing": listing}, fields=HOME_FIELDS)
        except LobstrError as e:
            return error(e)
        spent["credits"] += run.cost["credits"]
        if not run.results:
            return json.dumps({"error": {"message": "realtor.com has no such listing."}})
        home = run.results[0]
        if home.get("ai_distribution_suppressed"):
            return json.dumps(
                {"withheld": "The listing's MLS asks that it not be given to AI.", "url": home.get("url")}
            )
        return json.dumps(home)

    return [search_homes, get_home], spent


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("url", help="a realtor.com search URL, as the browser shows it")
    parser.add_argument("--max-price", type=int, required=True, help="the highest price, in US dollars")
    parser.add_argument("--seen", default="seen.json", help="where the homes already kept are remembered")
    parser.add_argument("--limit", type=int, help="only the first N homes of the page (the call costs the same)")
    parser.add_argument("--fake", action="store_true", help="a scripted model instead of OpenAI's (fake.py)")
    args = parser.parse_args()

    tools, spent = home_tools(Lobstr(), Path(args.seen), args.limit)  # the key from LOBSTR_API_KEY
    if args.fake:
        from agents import set_tracing_disabled
        from fake import ScriptedHomeModel

        set_tracing_disabled(True)
        agent = Agent(name="Home watcher", instructions=INSTRUCTIONS, tools=tools, model=ScriptedHomeModel())
    else:
        agent = Agent(name="Home watcher", instructions=INSTRUCTIONS, tools=tools)  # the SDK's default model

    result = await Runner.run(agent, f"Search: {args.url}\nHighest price: ${args.max_price:,}")
    print(result.final_output)
    print(f"lobstr.io: {spent['credits']:g} credits.")


if __name__ == "__main__":
    asyncio.run(main())
