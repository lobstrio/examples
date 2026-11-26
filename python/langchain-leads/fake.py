"""--fake: a scripted chat model in Claude's place, to run the example without an LLM key.

It makes the calls a model would make, from what the tools answered: the Google Maps search, the
contacts of the first place with a website (one only: the run costs 21 credits), then save_leads.
The tools, the agent loop and the lobstr.io calls are the real ones.
"""

import json
from typing import Any, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

FIELDS = ["name", "phone", "website_url", "address.full", "rating.value"]


def call(name: str, args: dict, n: int) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"call_{n}", "type": "tool_call"}])


class ScriptedLeadsModel(BaseChatModel):
    request: str
    max_leads: int = 3

    @property
    def _llm_type(self) -> str:
        return "scripted-leads"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "ScriptedLeadsModel":
        return self  # the script knows its tools

    def _generate(
        self, messages: list[BaseMessage], stop: Optional[list[str]] = None, run_manager: Any = None, **kwargs: Any
    ) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=self.next_message(messages))])

    def next_message(self, messages: list[BaseMessage]) -> AIMessage:
        answers = {m.name: m.content for m in messages if isinstance(m, ToolMessage)}
        step = len(answers) + 1
        if "google_maps_places_search" not in answers:
            args = {"query": self.request, "limit": self.max_leads, "fields": FIELDS}
            return call("google_maps_places_search", args, step)

        places = json.loads(answers["google_maps_places_search"]).get("results") or []
        first = next((p for p in places if p.get("website_url")), None)
        if first and "websites_contacts_get" not in answers:
            return call("websites_contacts_get", {"website": first["website_url"], "fields": ["emails"]}, step)

        if "save_leads" not in answers:
            emails = []
            if first:
                contacts = json.loads(answers["websites_contacts_get"]).get("results") or [{}]
                emails = [
                    e["address"]
                    for e in contacts[0].get("emails") or []
                    if e.get("own_domain") or e.get("free_provider")
                ]
            leads = [
                {
                    "name": p["name"],
                    "phone": p.get("phone"),
                    "website": p.get("website_url"),
                    "address": (p.get("address") or {}).get("full"),
                    "rating": (p.get("rating") or {}).get("value"),
                    "emails": emails if p is first else [],
                }
                for p in places
            ]
            return call("save_leads", {"leads": leads}, step)

        return AIMessage(content=f"(scripted) {answers['save_leads']}")
