"""FastAPI server for AstroVision-Andromator: vision-based Android test automation."""

import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from step_intent import classify
from vision_agent import VisionAgent

# ==================== Configuration ====================

MOONDREAM_API_KEY = os.environ.get("MOONDREAM_API_KEY", "")
INTELLIGENT_MODE = os.environ.get("INTELLIGENT_MODE", "1") != "0"  # auto-navigation and reasoning
HOST = os.environ.get("HOST", "127.0.0.1")  # the API controls a phone and has no auth: bind locally by default
PORT = int(os.environ.get("PORT", "8001"))

# ==================== FastAPI App ====================

app = FastAPI(
    title="AstroVision-Andromator",
    description="Vision-based Android test automation: Moondream reads the screen, UIAutomator2 acts",
    version="5.0.0",
)


def _init_agent():
    """Returns (agent, reason). The agent is None when it cannot start, with the reason."""
    if not MOONDREAM_API_KEY:
        return None, "MOONDREAM_API_KEY is not set"
    try:
        return VisionAgent(moondream_api_key=MOONDREAM_API_KEY, intelligent_mode=INTELLIGENT_MODE), ""
    except Exception as e:  # device not connected, adb problems, ...
        return None, f"could not start the agent: {e}"


agent, agent_error = _init_agent()


def _require_agent() -> VisionAgent:
    if agent is None:
        raise HTTPException(status_code=503, detail=f"Vision agent not initialized: {agent_error}")
    return agent


# ==================== API Schemas ====================


class TestRequest(BaseModel):
    app_name: Optional[str] = "Unknown App"
    steps: List[str]
    execute: bool = True  # false: dry run, report how each step would be interpreted


# ==================== Endpoints ====================


@app.get("/")
def root():
    return {
        "name": "AstroVision-Andromator",
        "version": "5.0.0",
        "agent_status": "ready" if agent else f"not initialized: {agent_error}",
        "flow": "screenshot -> Moondream reads the screen -> locate element -> UIAutomator2 acts",
        "endpoints": {
            "POST /run_test": "Run a test case written as natural-language steps (execute=false for a dry run)",
            "GET /health": "Agent and device status",
            "GET /screen": "Capture the current screen",
            "POST /query_screen": "Ask Moondream a question about the current screen",
        },
    }


@app.get("/health")
def health_check():
    a = _require_agent()
    width, height = a.device.get_screen_size()
    return {
        "status": "healthy",
        "device_connected": a.device.device is not None,
        "screen_size": f"{width}x{height}",
    }


@app.get("/screen")
def get_current_screen():
    a = _require_agent()
    try:
        width, height = a.device.get_screen_size()
        return {
            "success": True,
            "screenshot_path": a.get_current_screen(),
            "screen_size": {"width": width, "height": height},
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to capture screen: {e}") from e


@app.post("/run_test")
def run_test(request: TestRequest):
    """Run a test case, e.g. {"app_name": "Notes", "steps": ["click new note", "type Meeting notes", "press back"]}."""
    if not request.steps:
        raise HTTPException(status_code=400, detail="At least one step is required")

    if not request.execute:  # dry run: needs neither a phone nor an API key
        plan = []
        for step in request.steps:
            intent = classify(step)
            plan.append({"step": step, "action": intent.kind, "needs_location": intent.needs_location})
        return {"status": "dry_run", "app_name": request.app_name, "plan": plan}

    a = _require_agent()
    try:
        return a.run_test_case({"app_name": request.app_name, "steps": request.steps})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Test execution failed: {e}") from e


@app.post("/query_screen")
def query_screen(question: str):
    """Ask Moondream a question about the current screen, e.g. "What app is open?"."""
    a = _require_agent()
    try:
        answer = a.query_screen(question)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {e}") from e
    if answer is None:
        return {"success": False, "question": question, "error": "Moondream returned no answer"}
    return {"success": True, "question": question, "answer": answer}


# ==================== Main ====================

if __name__ == "__main__":
    import uvicorn

    print(f"AstroVision-Andromator API on http://{HOST}:{PORT} (docs at /docs)")
    uvicorn.run(app, host=HOST, port=PORT)
