import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import ads, agent, analytics


def test_generate_ads_returns_four_angles():
    result = ads.generate_ads("Protein Bar", "gym beginners", "more protein")
    angles = [v["angle"] for v in result["variants"]]
    assert angles == ["problem", "social_proof", "curiosity", "comparison"]
    assert all(v["hook"] and v["image_prompt"] for v in result["variants"])


def test_ask_best_roas():
    result = analytics.ask("Which ads have the best ROAS?")
    assert result["intent"] == "best_roas"
    roas = [r["roas"] for r in result["rows"]]
    assert roas == sorted(roas, reverse=True)


def test_ask_by_platform():
    result = analytics.ask("Compare Meta vs Google platform performance")
    assert result["intent"] == "by_platform"
    assert {r["platform"] for r in result["rows"]} == {"Meta", "Google"}


def test_sql_guard_rejects_writes():
    for bad in ["DELETE FROM ads", "SELECT * FROM ads; DROP TABLE ads",
                "UPDATE ads SET spend_inr = 0"]:
        try:
            analytics.validate_sql(bad)
            raise AssertionError(f"should have rejected: {bad}")
        except ValueError:
            pass


def test_agent_routes_to_tools():
    assert agent.run("Create ads for a protein bar")["tool"] == "generate_ads"
    assert agent.run("Which ads have the best ROAS?")["tool"] == "ask_analytics"
