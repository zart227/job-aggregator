from jobagg.config import load_config
from jobagg.tech import match_technologies


def test_fastapi_and_nestjs_match():
    stacks, cat, _ = match_technologies("FastAPI backend with PostgreSQL")
    assert "fastapi" in [s.lower() for s in stacks] or cat == "python"

    stacks2, cat2, _ = match_technologies("NestJS TypeScript API developer")
    assert cat2 == "js_backend"


def test_dotnet_not_network_and_go_not_good():
    _, cat_net, _ = match_technologies("Senior .NET Core developer")
    assert cat_net == "other_backend"

    _, cat_go, _ = match_technologies("We need a good team player")
    assert cat_go is None

    _, cat_golang, _ = match_technologies("Golang microservices")
    assert cat_golang == "other_backend"


def test_langgraph_category():
    _, cat, _ = match_technologies("LangGraph agent workflow with OpenAI API")
    assert cat == "ai_llm_automation"


def test_disabled_category_respected(tmp_path):
    cfg_path = tmp_path / "search.yaml"
    cfg_path.write_text(
        """
technology_categories:
  python:
    enabled: false
    weight: 1.0
technology_keywords:
  python:
    - fastapi
"""
    )
    from jobagg.config import load_config as lc

    cfg = lc(cfg_path)
    stacks, cat, _ = match_technologies("FastAPI engineer", cfg)
    assert stacks == []
    assert cat is None