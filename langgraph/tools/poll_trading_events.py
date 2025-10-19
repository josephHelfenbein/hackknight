"""Temporary script that prints TradingView events as they are emitted."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

try:
    from .get_user_actions import set_agent_invoker, start_tradingview_listener
except ImportError:  # pragma: no cover - direct script execution fallback
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from get_user_actions import set_agent_invoker, start_tradingview_listener


def _print_event(event: Dict[str, Any]) -> None:
    timestamp = datetime.utcnow().isoformat() + "Z"
    payload = json.dumps(event, ensure_ascii=False, indent=2)
    print(f"[{timestamp}] TradingView context:\n{payload}\n")


async def _run() -> None:
    try:
        await start_tradingview_listener()
    except RuntimeError as exc:
        print(f"Error starting TradingView listener: {exc}")
        print("Install the 'websockets' package and ensure the TradingView overlay is running.")
        return

    print("Listening for TradingView events... (Ctrl+C to stop)")
    while True:
        await asyncio.sleep(60)


if __name__ == "__main__":
    set_agent_invoker(_print_event)
    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        print("Stopping TradingView listener.")