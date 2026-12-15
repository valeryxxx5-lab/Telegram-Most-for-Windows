"""
Watchdog Service for Telegram Most.
Monitors bridge health, detects HTTP 409 Conflict loops, probes Antigravity Core port,
and automatically recovers/restarts the bridge worker upon failures.
"""

import os
import sys
import time
import socket
import logging
import threading
from pathlib import Path
from typing import Optional, Callable, List, Any

from src.config_manager import ConfigManager

logger = logging.getLogger("TelegramMost.Watchdog")

class WatchdogService:
    """Supervises the health of multiple Telegram Most bridges and local AI core."""

    def __init__(
        self,
        config_manager: ConfigManager,
        restart_callback: Optional[Callable[..., None]] = None,
        bridges_ref: Optional[Callable[[], List[Any]]] = None,
        bridge_core_ref: Optional[Callable[[], Optional[object]]] = None
    ):
        self.config = config_manager
        self.restart_callback = restart_callback
        self.bridge_core_ref = bridge_core_ref
        if bridges_ref is not None:
            self.bridges_ref = bridges_ref
        elif bridge_core_ref is not None:
            self.bridges_ref = lambda: [b] if (b := bridge_core_ref()) else []
        else:
            self.bridges_ref = lambda: []
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        
        # Track restarts per bridge id
        self._bridge_states = {}
        self.MAX_RESTART_BURST = 3
        self.BURST_COOLDOWN = 180.0

    def start(self) -> None:
        """Starts watchdog monitor thread."""
        with self._lock:
            if self._running:
                return
            self._running = True
            self._thread = threading.Thread(target=self._run_loop, name="TelegramMostWatchdogThread", daemon=True)
            self._thread.start()
            logger.info("Watchdog service started.")

    def stop(self) -> None:
        """Stops watchdog monitor thread."""
        with self._lock:
            self._running = False
            logger.info("Watchdog service stopped.")

    def _run_loop(self) -> None:
        """Internal polling loop."""
        while self._running:
            interval = max(5, self.config.watchdog_check_interval)
            try:
                self.check_stuck_409()
                self.check_core_connection()
            except Exception as e:
                logger.warning(f"Error in watchdog cycle: {e}")

            # Sleep in small increments for responsive shutdown
            for _ in range(interval * 2):
                if not self._running:
                    break
                time.sleep(0.5)

    def check_stuck_409(self) -> bool:
        """Detects whether recent loops contain repeated 409 Conflict errors by querying bridges directly."""
        if not self.bridges_ref:
            return False

        bridges = self.bridges_ref()
        now = time.time()
        triggered_any = False

        for bridge in bridges:
            bridge_id = getattr(bridge, 'bridge_id', 'unknown')

            if bridge_id not in self._bridge_states:
                self._bridge_states[bridge_id] = {
                    "last_restart_time": 0.0,
                    "restart_burst_count": 0
                }

            state = self._bridge_states[bridge_id]

            try:
                conflict_count = getattr(bridge, 'consecutive_409_count', 0)
            except AttributeError:
                conflict_count = 0

            if conflict_count >= 3:
                if state["restart_burst_count"] >= self.MAX_RESTART_BURST:
                    if now - state["last_restart_time"] < self.BURST_COOLDOWN:
                        logger.warning(
                            f"[Watchdog] Restart limit ({self.MAX_RESTART_BURST}) reached for bridge {bridge_id} (409 errors). "
                            f"Cooling down for {int(self.BURST_COOLDOWN - (now - state['last_restart_time']))}s..."
                        )
                        continue
                    else:
                        state["restart_burst_count"] = 0

                if now - state["last_restart_time"] > 30:
                    state["restart_burst_count"] += 1
                    logger.error(
                        f"[Watchdog] Detected {conflict_count} HTTP 409 Conflict errors for bridge {bridge_id} "
                        f"(restart {state['restart_burst_count']}/{self.MAX_RESTART_BURST}). Triggering bridge restart..."
                    )
                    state["last_restart_time"] = now
                    try:
                        self.trigger_restart(bridge_id)
                    except TypeError:
                        self.trigger_restart()
                    triggered_any = True
            elif conflict_count == 0:
                state["restart_burst_count"] = 0

        return triggered_any

    def check_core_connection(self) -> bool:
        """
        Validates whether the local Antigravity core port is responding.
        If unreachable, attempts to trigger auto-discovery.
        """
        if not self.bridges_ref:
            return True
            
        bridges = self.bridges_ref()
        if not bridges:
            return True

        all_ok = True
        for bridge in bridges:
            bridge_id = getattr(bridge, 'bridge_id', 'unknown')
            
            env_file = getattr(self.config, "get_agent_env_path", lambda bid: self.config.base_dir / f"agent_env_{bid}.json")(bridge_id)
            if not env_file.exists():
                self._trigger_auto_discover(bridge)
                all_ok = False
                continue

            addr = ""
            try:
                with open(env_file, "r", encoding="utf-8") as f:
                    import json
                    data = json.load(f)
                    addr = data.get("ANTIGRAVITY_LS_ADDRESS", "")
            except Exception:
                self._trigger_auto_discover(bridge)
                all_ok = False
                continue

            if ":" not in addr:
                self._trigger_auto_discover(bridge)
                all_ok = False
                continue

            host, port_str = addr.split(":")
            try:
                port = int(port_str)
                s = socket.create_connection((host, port), timeout=1.5)
                s.close()
            except (socket.timeout, ConnectionRefusedError, OSError):
                logger.info(f"[Watchdog] Core port {addr} for bridge {bridge_id} is not responding. Will attempt auto-discovery on next cycle.")
                self._trigger_auto_discover(bridge)
                all_ok = False
        return all_ok

    def _trigger_auto_discover(self, bridge: Optional[Any] = None) -> None:
        """Triggers auto-discovery in the specified bridge core, or the first available one."""
        if bridge is None:
            if not self.bridges_ref:
                return
                
            bridges = self.bridges_ref()
            if not bridges:
                return
                
            bridge = bridges[0]

        if hasattr(bridge, 'auto_discover_agent_env'):
            try:
                bridge.auto_discover_agent_env()
            except Exception as e:
                logger.warning(f"[Watchdog] Auto-discovery error: {e}")

    def trigger_restart(self, bridge_id: Optional[str] = None) -> None:
        """Executes the restart callback for a specific bridge if provided."""
        if self.restart_callback:
            try:
                import inspect
                sig = inspect.signature(self.restart_callback)
                if len(sig.parameters) >= 1 and bridge_id is not None:
                    logger.info(f"[Watchdog] Executing bridge restart callback for {bridge_id}...")
                    self.restart_callback(bridge_id)
                else:
                    logger.info("[Watchdog] Executing global bridge restart callback...")
                    self.restart_callback()
            except Exception as e:
                logger.error(f"[Watchdog] Failed to execute restart callback: {e}")