import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_chat_round_trip_between_two_local_agents():
    env = dict(os.environ, AGENT_SEED="service distance smoke test seed")
    out = subprocess.run([sys.executable, "ask.py", "prestige cooker 413709"], cwd=ROOT, env=env,
                         capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr[-2000:]
    assert "Prestige pressure cooker near PIN 413709:" in out.stdout
    assert "Easy" in out.stdout
