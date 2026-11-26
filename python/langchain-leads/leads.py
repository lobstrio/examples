"""Leads from Google Maps: businesses of a kind in a US city, their emails from their websites, in a CSV.

python leads.py "dentists in Austin, TX"
python leads.py "plumbers in Denver, CO" --max 10 --out plumbers.csv
python leads.py "dentists in Austin, TX" --max 3 --fake   # no LLM key: see fake.py
"""

import argparse
import csv
import json
from typing import Optional

from langchain.agents import create_agent
from langchain_core.tools import tool
from lobstrio.langchain import LobstrToolkit
from pydantic import BaseModel, Field

SYSTEM = """You build lists of leads with lobstr.io's tools.
1. Find the businesses with google_maps_places_search: one call, the user's request as `query`,
   `limit` {max}, and only these `fields`: name, phone, website_url, address.full, rating.value.
2. For each business with a website, get its emails with websites_contacts_get (`fields`: ["emails"]).
   Keep the addresses on the business's own domain (`own_domain`) and at a free mailbox; leave out
   those of its web designer.
3. Call save_leads once, with every business, with or without an email.
Then say in one sentence how many leads you saved and how many have an email."""


class Lead(BaseModel):
    name: str
    phone: Optional[str] = None
    emails: list[str] = Field(default_factory=list, description="The business's email addresses.")
    website: Optional[str] = None
    address: Optional[str] = None
    rating: Optional[float] = None


def save_leads_to(path: str):
    @tool
    def save_leads(leads: list[Lead]) -> str:
        """Write the leads to the CSV file. Call it once, with every lead."""
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(Lead.model_fields))
            writer.writeheader()
            for lead in leads:
                writer.writerow({**lead.model_dump(), "emails": " ".join(lead.emails)})
        return f"{len(leads)} leads written to {path}."

    return save_leads


def credits_spent(messages) -> float:
    """The credits the lobstr.io calls cost: each answer says its own."""
    spent = 0.0
    for message in messages:
        if message.type == "tool":
            try:
                spent += json.loads(message.content).get("cost", {}).get("credits", 0)
            except (ValueError, AttributeError):
                pass
    return spent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("request", help='what to look for, as typed in Google Maps: "dentists in Austin, TX"')
    parser.add_argument("--max", type=int, default=5, help="leads at most, 1 to 20 (one page)")
    parser.add_argument("--out", default="leads.csv", help="the CSV file to write")
    parser.add_argument("--fake", action="store_true", help="a scripted model instead of Claude (fake.py)")
    args = parser.parse_args()

    if args.fake:
        from fake import ScriptedLeadsModel

        model = ScriptedLeadsModel(request=args.request, max_leads=args.max)
    else:
        from langchain_anthropic import ChatAnthropic

        model = ChatAnthropic(model="claude-sonnet-5-5")

    # The three lobstr.io tools, plus one per operation the agent needs (the key from LOBSTR_API_KEY).
    tools = LobstrToolkit(operations=["google_maps/places/search", "websites/contacts/get"]).get_tools()
    agent = create_agent(model, [*tools, save_leads_to(args.out)], system_prompt=SYSTEM.format(max=args.max))
    result = agent.invoke({"messages": [{"role": "user", "content": args.request}]}, {"recursion_limit": 100})
    print(result["messages"][-1].content)
    print(f"lobstr.io: {credits_spent(result['messages']):g} credits.")


if __name__ == "__main__":
    main()
