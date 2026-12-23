"""A tiny tool-calling agent.

The agent reads a user message, decides which tool to call
(generate_ads or ask_analytics), calls it, and returns the result with a
short trace of what it did. The trace is deliberate: in production agent
systems you always want to see *why* a tool was chosen.
"""
from __future__ import annotations

import re

from . import ads, analytics

TOOLS = {
    "generate_ads": "Create ad variants for a product",
    "ask_analytics": "Answer questions about ad performance data",
}


def run(message: str) -> dict:
    trace = []
    intent = _classify(message)
    trace.append(f"classified intent as {intent}")

    if intent == "generate_ads":
        brief = _parse_brief(message)
        trace.append(f"calling generate_ads with brief={brief}")
        result = ads.generate_ads(**brief)
        reply = (
            f"Generated {len(result['variants'])} ad variants for "
            f"{brief['product']} (angles: "
            + ", ".join(v["angle"] for v in result["variants"])
            + ")."
        )
    else:
        trace.append("calling ask_analytics")
        result = analytics.ask(message)
        top = result["rows"][0] if result["rows"] else {}
        reply = f"{result['explanation']} Top result: {top}"

    return {"reply": reply, "tool": intent, "trace": trace, "result": result}


def _classify(message: str) -> str:
    m = message.lower()
    analytics_words = ["roas", "ctr", "click", "spend", "revenue", "best", "which", "how much"]
    create_words = ["create", "generate", "write", "make", "ad for", "ads for"]
    if any(w in m for w in create_words):
        return "generate_ads"
    if any(w in m for w in analytics_words):
        return "ask_analytics"
    return "ask_analytics"


def _parse_brief(message: str) -> dict:
    """Extract a simple brief: 'ads for <product> for <audience> ...'"""
    product = "our product"
    audience = "online shoppers"
    # "ads for <product> for <audience>"
    match = re.search(r"ads? for (.+?) for ([a-z ]+?)(?: who| that|$)", message, re.I)
    if match:
        product = match.group(1).strip(" .")
        audience = match.group(2).strip(" .")
    else:
        match = re.search(r"ads? for (.+?)$", message, re.I)
        if match:
            product = match.group(1).strip(" .")
    return {
        "product": product,
        "audience": audience,
        "benefit": "better results with less effort",
    }
