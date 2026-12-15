import os
import sys
import pytest

from pathlib import Path

def test_telegram_bridge_no_hardcoded_token():
    """Verify that hardcoded bot token is removed and legacy script is archived."""
    repo_root = Path(__file__).resolve().parent.parent.parent
    bridge_path = repo_root / "telegram_bridge_unified.py"
    if not bridge_path.exists():
        # File is successfully archived and removed from root
        return
    
    import re
    with open(bridge_path, "r", encoding="utf-8") as f:
        content = f.read()
    token_pattern = re.compile(r'\b[0-9]{8,10}:[a-zA-Z0-9_-]{35}\b')
    assert not token_pattern.search(content), "Hardcoded bot token pattern found in telegram_bridge_unified.py!"
    assert 'TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")' in content, "Dynamic token reading logic is missing!"

def test_telegram_bridge_blocks_on_empty_token():
    """Verify that empty token logs warning and blocks network loops."""
    repo_root = Path(__file__).resolve().parent.parent.parent
    bridge_path = repo_root / "telegram_bridge_unified.py"
    if not bridge_path.exists():
        pytest.skip("telegram_bridge_unified.py has been securely archived.")
    with open(bridge_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    assert 'if not TOKEN:' in content
    assert 'print("[Warning] TELEGRAM_BOT_TOKEN is not set. Network requests are blocked."' in content
    assert 'API_URL = f"https://api.telegram.org/bot{TOKEN}" if TOKEN else ""' in content
    assert 'print("[Warning] Token is empty, blocking network loops."' in content

def test_agents_md_rules():
    """Verify that AGENTS.md strictly codifies In-Channel Only and terminal bans."""
    userprofile = os.environ.get("USERPROFILE", os.path.expanduser("~"))
    agents_path = Path(userprofile) / ".gemini" / "config" / "AGENTS.md"
    if not agents_path.exists():
        local_agents = Path(__file__).resolve().parent.parent / "AGENTS.md"
        if local_agents.exists():
            agents_path = local_agents
        else:
            pytest.skip("AGENTS.md not found in user environment or repo root")
    
    with open(agents_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    assert "In-Channel Enforcement:" in content, "Rule for In-Channel Enforcement is missing from AGENTS.md"
    assert "Полный запрет вызова Telegram Bot API из терминала" in content, "Rule for blocking direct API calls from terminal is missing"
    assert "Единый шлюз Outbox:" in content, "Rule for Outbox pattern is missing"
