import ast
import sys
from datetime import date
from pathlib import Path

from pydantic import SecretStr


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from core.usage_limits import DailyMessageBudget  # noqa: E402


def test_daily_budget_refuses_after_limit_and_resets_next_day():
    today = [date(2026, 12, 19)]
    budget = DailyMessageBudget(2, today=lambda: today[0])

    assert budget.try_consume()
    assert budget.try_consume()
    assert not budget.try_consume()

    today[0] = date(2026, 12, 20)
    assert budget.try_consume()


def test_daily_budget_of_zero_is_unlimited():
    budget = DailyMessageBudget(0)
    assert all(budget.try_consume() for _ in range(1000))


def test_openrouter_model_uses_openai_compatible_gateway():
    from core.graph import make_chat_model

    model = make_chat_model("openrouter", SecretStr("sk-test"), "google/gemini-3.1-flash-lite")

    assert type(model).__name__ == "ChatOpenAI"
    assert model.model_name == "google/gemini-3.1-flash-lite"
    assert model.temperature == 0
    assert "openrouter.ai" in str(model.openai_api_base)


def test_unknown_provider_is_rejected():
    from core.graph import make_chat_model

    try:
        make_chat_model("other", SecretStr("x"), "m")
    except ValueError as exc:
        assert "LLM_PROVIDER" in str(exc)
    else:
        raise AssertionError("unknown provider was accepted")


def test_public_mode_skips_shared_history_and_ui_key_form():
    app_source = (SRC_DIR / "app.py").read_text(encoding="utf-8")
    tree = ast.parse(app_source)

    guard = next(
        node
        for node in tree.body
        if isinstance(node, ast.If) and ast.unparse(node.test) == "not PUBLIC_MODE"
    )
    registered = {ast.unparse(statement.value.func) for statement in guard.body}
    assert registered == {"cl.data_layer", "cl.header_auth_callback"}

    ensure_key = next(
        node
        for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "_ensure_google_key"
    )
    public_branch = next(
        node
        for node in ast.walk(ensure_key)
        if isinstance(node, ast.If) and ast.unparse(node.test) == "PUBLIC_MODE"
    )
    assert "_request_google_key" not in ast.unparse(public_branch)


def test_container_runs_public_mode_with_state_outside_the_image():
    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert "ISLAMAI_PUBLIC=1" in dockerfile
    assert "ISLAMAI_HOME=/data" in dockerfile
    assert "uv sync --locked --no-dev" in dockerfile
    assert "USER islamai" in dockerfile
