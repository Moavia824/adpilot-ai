"""Ad creative generation: product brief -> ad variants.

Each variant has a hook, primary text, headline, CTA and an image prompt
(ready to feed an image model). With a live LLM key the copy is model
generated; offline it falls back to proven direct-response templates so
the output shape is identical either way.
"""
from __future__ import annotations

import json

from . import llm

ANGLES = [
    ("problem", "Call out the pain point, then the fix"),
    ("social_proof", "Lead with results and numbers"),
    ("curiosity", "Open a loop the reader wants closed"),
    ("comparison", "Old way vs new way"),
]


def generate_ads(product: str, audience: str, benefit: str, price: str = "") -> dict:
    if llm.provider_name() != "mock":
        variants = _llm_variants(product, audience, benefit, price)
    else:
        variants = _template_variants(product, audience, benefit, price)
    return {
        "product": product,
        "audience": audience,
        "provider": llm.provider_name(),
        "variants": variants,
    }


def _template_variants(product, audience, benefit, price):
    price_line = f" Only {price}." if price else ""
    templates = {
        "problem": (
            f"Still struggling without {benefit}?",
            f"{audience}, meet {product}. It gives you {benefit} without the "
            f"usual hassle.{price_line}",
            f"{product}: {benefit}, sorted",
        ),
        "social_proof": (
            f"Thousands of {audience} already switched.",
            f"Why? {product} delivers {benefit} from day one.{price_line} "
            "Join them before this batch sells out.",
            f"Rated by real {audience}",
        ),
        "curiosity": (
            f"What if {benefit} took 10 minutes a day?",
            f"That's the idea behind {product}, built for {audience} who "
            f"want results, not routines.{price_line}",
            f"The 10-minute {benefit} trick",
        ),
        "comparison": (
            "Old way: expensive, slow, complicated.",
            f"New way: {product}. {benefit.capitalize()}, made simple for "
            f"{audience}.{price_line}",
            f"Upgrade to {product}",
        ),
    }
    variants = []
    for angle, _ in ANGLES:
        hook, primary, headline = templates[angle]
        variants.append(
            {
                "angle": angle,
                "hook": hook,
                "primary_text": primary,
                "headline": headline,
                "cta": "Shop Now",
                "image_prompt": (
                    f"Bright UGC-style product photo of {product}, happy "
                    f"{audience} using it, natural light, vertical 4:5, "
                    "no text overlay"
                ),
            }
        )
    return variants


def _llm_variants(product, audience, benefit, price):
    prompt = f"""Create 4 short direct-response ad variants for:
Product: {product}
Audience: {audience}
Main benefit: {benefit}
Price: {price or "not specified"}

Angles, in order: problem, social_proof, curiosity, comparison.
Reply with ONLY a JSON array. Each item:
{{"angle": "...", "hook": "...", "primary_text": "...",
  "headline": "...", "cta": "Shop Now", "image_prompt": "..."}}"""
    raw = llm.complete(prompt, system="You are a performance-marketing copywriter.")
    start, end = raw.find("["), raw.rfind("]") + 1
    return json.loads(raw[start:end])
