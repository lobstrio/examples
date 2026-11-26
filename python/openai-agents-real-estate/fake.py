"""--fake: a scripted model in place of OpenAI's, to run the example without an LLM key.

It makes the calls a model would make, from what the tools answered: search_homes with the search and the
price, get_home on the home of lowest price per square foot among those kept (new ones first), then an
answer written from what they said. The tools, the Runner's loop and the lobstr.io calls are the real ones.
"""

import json
import re
from typing import Any

from agents import ModelResponse, Usage
from agents.models.interface import Model
from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseOutputMessage,
    ResponseOutputText,
)


def _field(item: Any, name: str) -> Any:
    return item.get(name) if isinstance(item, dict) else getattr(item, name, None)


def _address(home: dict) -> str:
    a = home.get("address") or {}
    return ", ".join(part for part in (a.get("line"), a.get("city"), a.get("state_code")) if part)


class ScriptedHomeModel(Model):
    async def get_response(
        self, system_instructions, input, model_settings, tools, output_schema, handoffs, tracing, **kwargs
    ) -> ModelResponse:
        items = [{"role": "user", "content": input}] if isinstance(input, str) else list(input)
        asked = next(str(_field(i, "content")) for i in items if _field(i, "role") == "user")
        names = {_field(i, "call_id"): _field(i, "name") for i in items if _field(i, "type") == "function_call"}
        answers = {
            names.get(_field(i, "call_id")): json.loads(str(_field(i, "output")))
            for i in items
            if _field(i, "type") == "function_call_output"
        }
        step = len(answers) + 1

        if "search_homes" not in answers:
            url = re.search(r"Search: (\S+)", asked).group(1)
            max_price = int(re.sub(r"\D", "", re.search(r"Highest price: (\S+)", asked).group(1)))
            return self._call("search_homes", {"url": url, "max_price": max_price}, step)

        homes = answers["search_homes"].get("homes") or []
        if homes and "get_home" not in answers:

            def value(h: dict) -> tuple:
                return (not h.get("new"), h["price"]["amount"] / (h.get("living_area_sqft") or 1e9))

            return self._call("get_home", {"listing": min(homes, key=value)["id"]}, step)

        return self._say(self._report(answers.get("search_homes") or {}, answers.get("get_home")))

    def stream_response(self, *args: Any, **kwargs: Any):
        raise NotImplementedError("the scripted model does not stream")

    @staticmethod
    def _report(search: dict, home: Any) -> str:
        if "error" in search:
            return f"(scripted) The search failed: {search['error'].get('message')}"
        homes = search.get("homes") or []
        lines = [
            f"(scripted) {len(homes)} homes at or under the price, {sum(1 for h in homes if h.get('new'))} new "
            f"({search.get('withheld_from_ai', 0)} withheld from AI by their MLS)."
        ]
        for h in homes:
            lines.append(
                f"- {_address(h)}: ${h['price']['amount']:,.0f}, {h.get('beds')} beds, {h.get('baths')} baths, {h.get('url')}"
            )
        if isinstance(home, dict) and "price" in home:
            risks = ", ".join(
                f"{k} {v.get('severity')}" for k, v in (home.get("environmental_risk") or {}).items() if v
            )
            payment = (home.get("mortgage") or {}).get("monthly_payment")
            lines.append(
                f"Read whole: {_address(home)}, built {home.get('year_built')}, {home.get('days_on_mls')} days on the MLS. "
                f"Risks: {risks or 'none given'}. Monthly payment: {f'${payment:,.0f}' if payment else 'not given'}."
            )
            lines.append((home.get("description") or "")[:300])
        elif home:
            lines.append(f"Read whole: {json.dumps(home)[:300]}")
        return "\n".join(lines)

    @staticmethod
    def _call(name: str, arguments: dict, step: int) -> ModelResponse:
        call = ResponseFunctionToolCall(
            type="function_call",
            id=f"fc_{step}",
            call_id=f"call_{step}",
            name=name,
            arguments=json.dumps(arguments),
            status="completed",
        )
        return ModelResponse(output=[call], usage=Usage(), response_id=None)

    @staticmethod
    def _say(text: str) -> ModelResponse:
        message = ResponseOutputMessage(
            type="message",
            id="msg_final",
            role="assistant",
            status="completed",
            content=[ResponseOutputText(type="output_text", text=text, annotations=[])],
        )
        return ModelResponse(output=[message], usage=Usage(), response_id=None)
