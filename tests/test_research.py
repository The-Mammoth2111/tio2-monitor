"""Тестове без мрежа и без API ключ: python -m pytest tests"""
import json
import os
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from render import render_report
from research import ResearchError, build_prompt, parse_report, report_to_articles, run_research

CONFIG = json.load(open(os.path.join(os.path.dirname(__file__), "..", "config", "companies.json"), encoding="utf-8"))
PERIOD = {"start": "2026-12-21", "end": "2026-12-28", "label": "21 дек – 28 дек 2026"}

GOOD = {
    "headline": "Китай вдига цените",
    "summary": "Резюме.",
    "key_numbers": [{"name": "Рутил", "value": "11 850 CNY/т", "change": "+2%", "url": "https://x.example/r"}],
    "sections": [
        {"key": "china", "items": [
            {"title": "LB +1000", "detail": "д", "company": "LB Group", "date": "2026-12-22",
             "source": "SMM", "url": "https://a.example/1", "importance": 5},
            {"title": "без линк", "detail": "д", "url": "", "importance": 4},
            {"title": "дубликат", "detail": "д", "url": "https://a.example/1", "importance": 2},
        ]},
        {"key": "acid", "items": [
            {"title": "Сяра надолу", "detail": "д", "url": "https://b.example/2", "importance": "9"}]},
        {"key": "непозната", "items": [{"title": "x", "url": "https://c.example/3"}]},
    ],
    "takeaway": "Договаряйте Q1.",
}


def wrap(d):
    return "Търсих… <report>" + json.dumps(d, ensure_ascii=False) + "</report>"


def test_parse_keeps_only_valid_items_in_section_order():
    r = parse_report(wrap(GOOD))
    assert [s["key"] for s in r["sections"]] == ["acid", "china"]  # редът от SECTIONS
    china = r["sections"][1]["items"]
    assert [i["title"] for i in china] == ["LB +1000"]  # без линк и дубликатът отпадат
    assert r["sections"][0]["items"][0]["importance"] == 5  # „9“ → таван 5


def test_parse_rejects_missing_block_and_empty_report():
    with pytest.raises(ResearchError):
        parse_report("няма блок")
    with pytest.raises(ResearchError):
        parse_report(wrap({"sections": [{"key": "acid", "items": [{"title": "x", "url": "ftp://x"}]}]}))


def test_articles_and_render_for_phone():
    r = parse_report(wrap(GOOD))
    arts = report_to_articles(r)
    assert {a["type"] for a in arts} == {"Суровини", "Пазар"}
    html = render_report(r, PERIOD["label"], problems=["Drive: грешка"])
    assert "<table" not in html and "https://a.example/1" in html and "Какво не стана" in html
    assert "<script" not in render_report({**r, "headline": "<script>x</script>"}, "p")


def test_prompt_covers_config():
    p = build_prompt(CONFIG, PERIOD)
    for c in CONFIG["companies"]:
        assert c["name"] in p
    assert "2026-12-21" in p and "<report>" in p


class FakeClient:
    """Първо pause_turn, после финален отговор — както прави сървърът при дълго търсене."""
    def __init__(self):
        self.calls = []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        usage = NS(input_tokens=1000, output_tokens=200, server_tool_use=NS(web_search_requests=3))
        if len(self.calls) == 1:
            return NS(stop_reason="pause_turn", usage=usage, content=[NS(type="text", text="търся…")])
        return NS(stop_reason="end_turn", usage=usage, content=[NS(type="text", text=wrap(GOOD))])


def test_run_research_continues_after_pause_turn():
    fc = FakeClient()
    r = run_research(CONFIG, PERIOD, client=fc)
    assert len(fc.calls) == 2
    assert fc.calls[1]["messages"][-1]["role"] == "assistant"
    assert fc.calls[0]["tools"][0]["type"].startswith("web_search")
    assert fc.calls[0]["output_config"] == {"effort": "high"}
    assert r["usage"] == {"input_tokens": 2000, "output_tokens": 400, "searches": 6}
