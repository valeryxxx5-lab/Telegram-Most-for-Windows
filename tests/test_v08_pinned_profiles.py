import os
import json
import sqlite3
import tempfile
import pytest
import asyncio
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore

@pytest.fixture
def temp_env():
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir

@pytest.fixture
def mock_db(temp_env):
    db_dir = Path(temp_env) / ".gemini" / "antigravity"
    db_dir.mkdir(parents=True, exist_ok=True)
    db_path = db_dir / "conversation_summaries.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE conversation_summaries (conversation_id TEXT, title TEXT, last_modified_time INTEGER)")
    cursor.execute("INSERT INTO conversation_summaries VALUES ('db_id_1', 'Database Title 1', 100)")
    cursor.execute("INSERT INTO conversation_summaries VALUES ('db_id_2', 'Database Title 2', 200)")
    conn.commit()
    conn.close()
    return db_path

@pytest.fixture
def config_manager(temp_env, mock_db):
    with patch.dict(os.environ, {"USERPROFILE": temp_env}):
        cm = ConfigManager(custom_base_dir=temp_env)
        # Setup dummy bridge
        cm._config["bridges"] = [{
            "id": "bridge1",
            "name": "Test Bridge",
            "bot_token": "token1",
            "conversation_id": "init_id",
            "outbox_dir": temp_env
        }]
        cm._config["chat_profiles"] = [] # Start empty
        cm.save()
        yield cm

@pytest.fixture
def bridge_core(config_manager):
    return TelegramBridgeCore(config_manager)

def test_get_chat_title_priority(config_manager, mock_db):
    # 1. Check priority of DB over profiles over fallback
    config_manager.add_chat_profile("Profile Title 1", "db_id_1")
    config_manager.add_chat_profile("Profile Title X", "profile_id_X")
    
    # Priority 1: DB
    assert config_manager.get_chat_title("db_id_1") == "Database Title 1"
    
    # Priority 2: Profiles
    assert config_manager.get_chat_title("profile_id_X") == "Profile Title X"
    
    # Priority 3: Fallback (first 8 chars)
    assert config_manager.get_chat_title("unknown_id_123456") == "unknown_"

def test_no_default_revival(config_manager):
    # 2. Check no default revival when chat_profiles is empty
    config_manager._config["chat_profiles"] = []
    config_manager.save()
    
    cm_reloaded = ConfigManager(custom_base_dir=config_manager.base_dir)
    assert cm_reloaded.get_chat_profiles() == []
    
def test_unpin_no_active_reset(config_manager):
    # 3. Check unpin behavior doesn't reset active_conversation_id
    config_manager.set_active_chat("active_id")
    config_manager.add_chat_profile("Title", "active_id")
    
    assert config_manager.active_conversation_id == "active_id"
    
    config_manager.remove_chat_profile("active_id")
    
    assert config_manager.get_chat_profiles() == []
    assert config_manager.active_conversation_id == "active_id"
    assert config_manager.conversation_id == "active_id"

def test_inline_menus(bridge_core, config_manager, mock_db):
    # 4. Correctness of inline menus and callback_data lengths
    config_manager.set_active_chat("active_id")
    bridge_core.active_conversation_id = "active_id"
    config_manager.add_chat_profile("Active Chat", "active_id")
    
    # Test profiles view
    menu = bridge_core.get_inline_chat_menu(view_mode="profiles")
    kb = menu.get("inline_keyboard", [])
    
    # Verify max length <= 64 bytes for all callbacks
    for row in kb:
        for btn in row:
            assert len(btn.get("callback_data", "").encode("utf-8")) <= 64
            
    # Verify active chat button
    assert kb[0][0]["text"] == "✅ 📁 Active Chat"
    
    # Test unpin view
    menu = bridge_core.get_inline_chat_menu(view_mode="unpin")
    kb = menu.get("inline_keyboard", [])
    assert "❌ Открепить: Active Chat" in kb[0][0]["text"]
    assert kb[0][0]["callback_data"] == "c_unpin:active_id"
    
    # Test pin_list view
    menu = bridge_core.get_inline_chat_menu(view_mode="pin_list")
    kb = menu.get("inline_keyboard", [])
    
    # db_id_1, db_id_2 should be available to pin
    texts = [btn["text"] for row in kb for btn in row]
    assert "📌 Database Title 1" in texts
    assert "📌 Database Title 2" in texts

def test_emoji_deduplication(bridge_core, config_manager):
    # 5. Emoji deduplication
    bridge_core.active_conversation_id = "id1"
    config_manager.add_chat_profile("🤖 Agent Workspace", "id1", icon="🤖")
    config_manager.add_chat_profile("⚖️ Юрист", "id2", icon="⚖️")
    config_manager.add_chat_profile("Normal", "id3", icon="📁")
    
    menu = bridge_core.get_inline_chat_menu(view_mode="profiles")
    kb = menu.get("inline_keyboard", [])
    
    texts = [btn["text"] for row in kb for btn in row if "c_sw:" in btn.get("callback_data", "")]
    
    assert "🤖 Agent Workspace" in [t.replace("✅ ", "") for t in texts]
    assert "⚖️ Юрист" in [t.replace("✅ ", "") for t in texts]
    assert "📁 Normal" in [t.replace("✅ ", "") for t in texts]
    
    # Ensure no duplicates like 🤖 🤖
    for t in texts:
        assert not any(t.count(emoji) > 1 for emoji in ["🤖", "⚖️", "📁"])

def test_independent_saving_bridge_config(bridge_core, config_manager):
    # 6. Independent saving of bridge config
    cb = {
        "id": "cb_id",
        "data": "c_sw:new_uuid_12345",
        "message": {
            "chat": {"id": 123},
            "message_id": 456
        }
    }
    
    with patch.object(bridge_core, 'answer_callback_query', return_value=True), \
         patch.object(bridge_core, 'edit_message_reply_markup', return_value=True), \
         patch.object(bridge_core, 'send_telegram_message', return_value=True), \
         patch.object(bridge_core, '_update_agent_env'):
         
        asyncio.run(bridge_core.handle_callback_query(cb))
        
        # Verify active_conversation_id changed globally
        assert config_manager.active_conversation_id == "new_uuid_12345"
        
        # Verify bridge config specifically updated its conversation_id
        b_conf = config_manager.get_bridge_config("bridge1")
        assert b_conf["conversation_id"] == "new_uuid_12345"