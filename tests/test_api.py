import main_vision as mv
import pytest
from fastapi.testclient import TestClient

client = TestClient(mv.app)


class FakeDevice:
    device = object()

    def get_screen_size(self):
        return (1080, 2400)


class FakeAgent:
    device = FakeDevice()

    def get_current_screen(self):
        return "current_screen.png"

    def query_screen(self, question):
        return None if "nothing" in question else f"answer to: {question}"

    def run_test_case(self, case):
        return {"status": "success", "completed_steps": len(case["steps"]), "total_steps": len(case["steps"])}


@pytest.fixture
def ready(monkeypatch):
    monkeypatch.setattr(mv, "agent", FakeAgent())


@pytest.fixture
def down(monkeypatch):
    monkeypatch.setattr(mv, "agent", None)
    monkeypatch.setattr(mv, "agent_error", "MOONDREAM_API_KEY is not set")


def test_without_an_agent_endpoints_say_why(down):
    for method, path in (("get", "/health"), ("get", "/screen"), ("post", "/query_screen?question=x")):
        r = getattr(client, method)(path)
        assert r.status_code == 503 and "MOONDREAM_API_KEY is not set" in r.json()["detail"]
    assert "not initialized" in client.get("/").json()["agent_status"]


def test_health_and_screen_use_the_agents_real_interface(ready):
    assert client.get("/health").json() == {"status": "healthy", "device_connected": True, "screen_size": "1080x2400"}
    body = client.get("/screen").json()
    assert body["screenshot_path"] == "current_screen.png" and body["screen_size"] == {"width": 1080, "height": 2400}


def test_query_screen_returns_the_answer_or_a_clear_failure(ready):
    assert client.post("/query_screen", params={"question": "What app?"}).json() == {
        "success": True,
        "question": "What app?",
        "answer": "answer to: What app?",
    }
    assert client.post("/query_screen", params={"question": "nothing"}).json()["success"] is False


def test_run_test_executes_and_validates_input(ready):
    r = client.post("/run_test", json={"steps": ["click a", "press back"]})
    assert r.status_code == 200 and r.json()["completed_steps"] == 2
    assert client.post("/run_test", json={"steps": []}).status_code == 400
    assert client.post("/run_test", json={"steps": "click a"}).status_code == 422


def test_dry_run_needs_no_phone_and_shows_the_interpretation(down):
    r = client.post("/run_test", json={"steps": ["click back arrow", "type hi and press enter", "wait 2"], "execute": False})
    assert r.status_code == 200 and r.json()["status"] == "dry_run"
    assert [p["action"] for p in r.json()["plan"]] == ["click", "type", "wait"]
    assert [p["needs_location"] for p in r.json()["plan"]] == [True, False, False]


def test_server_binds_locally_by_default():
    assert mv.HOST == "127.0.0.1"
