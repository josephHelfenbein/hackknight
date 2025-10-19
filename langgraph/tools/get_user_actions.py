"""TradingView user action ingestion tool.

The listener normalises websocket payloads from the TradingView overlay and
invokes a callback with context that is ready for downstream agent execution.
Filtered events are emitted only when meaningful state changes occur (ticker
updates, modal text changes, prolonged hovers, or button clicks).
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Callable, Dict, List, Optional, TypedDict, Literal

try:
    import websockets  # type: ignore[import-not-found]

    WEBSOCKETS_AVAILABLE = True
except ImportError:  # pragma: no cover - optional dependency for runtime only
    websockets = None  # type: ignore
    WEBSOCKETS_AVAILABLE = False

TRADINGVIEW_WS_URL = "ws://localhost:9312/tradingview"
RECONNECT_DELAY_SECONDS = 2.0
MAX_BACKOFF_SECONDS = 30.0
TRADING_STATE_EVENT_TYPE = "trading_state"
HOVER_INTENT_THRESHOLD_MS = 1200  # Minimum hover duration to trigger notification
HOVER_COOLDOWN_MS = 5000  # Cooldown between hover notifications per target

logger = logging.getLogger("langgraph.tools.get_user_actions")

_listener_task: Optional[asyncio.Task[None]] = None
_connection_lock: Optional[asyncio.Lock] = None

# Debouncing state to prevent spam
_last_event_hash: Optional[str] = None
_last_hover_notification: Dict[str, int] = {}  # target -> timestamp


class TradingStateTickerDict(TypedDict, total=False):
    symbol: Optional[str]
    company: Optional[str]
    last_update: Optional[int]


class TradingStatePriceDict(TypedDict, total=False):
    value: Optional[str]
    last_update: Optional[int]


class TradeToastDict(TypedDict, total=False):
    appeared: bool
    timestamp: Optional[int]
    text: Optional[str]


class RawInteractionState(TypedDict, total=False):
    buy_button_hover_ms: Optional[int]
    sell_button_hover_ms: Optional[int]
    buy_button_clicked: Optional[bool]
    sell_button_clicked: Optional[bool]
    currently_hovering_buy: Optional[bool]
    currently_hovering_sell: Optional[bool]
    confirm_buy_button_hover_ms: Optional[int]
    confirm_sell_button_hover_ms: Optional[int]
    confirm_buy_button_clicked: Optional[bool]
    confirm_sell_button_clicked: Optional[bool]
    currently_hovering_confirm_buy: Optional[bool]
    currently_hovering_confirm_sell: Optional[bool]
    chart_canvas_hover_ms: Optional[int]
    chart_canvas_clicked: Optional[bool]
    currently_hovering_chart: Optional[bool]
    trade_toast: TradeToastDict


class TradingStateEvent(TypedDict):
    type: str
    timestamp: int
    ticker: TradingStateTickerDict
    price: TradingStatePriceDict
    interaction: RawInteractionState


class TradingTickerOutput(TypedDict):
    symbol: Optional[str]
    company: Optional[str]
    last_update: Optional[int]


class TradingDataOutput(TypedDict):
    ticker: TradingTickerOutput
    price: float
    price_last_update: Optional[int]
    volume: float
    platform: Literal["tradingview"]


class InteractionOutput(TypedDict):
    target: Literal["buy_button", "sell_button", "panel"]
    hover_ms: int
    clicked: bool
    hovering: bool


class ModalTextOutput(TypedDict):
    text: str
    timestamp: int


class TradingVisionEvent(TypedDict, total=False):
    event_type: Literal["dom_state_change"]
    timestamp: int
    interactions: List[InteractionOutput]
    trading_data: TradingDataOutput
    modal_text: ModalTextOutput


def _noop_agent_invoker(event: TradingVisionEvent) -> None:  # pragma: no cover - placeholder
    """Default agent invoker placeholder; integrate with agent pipeline here."""
    print("Received TradingView event (no-op invoker):")


_agent_invoker: Callable[[TradingVisionEvent], None] = _noop_agent_invoker


async def start_tradingview_listener() -> None:
    """Ensure the background TradingView listener is running."""

    await _ensure_listener()


def start_tradingview_listener_sync() -> None:
    """Blocking helper to start the listener in synchronous scripts."""

    asyncio.run(start_tradingview_listener())


def set_agent_invoker(invoker: Callable[[TradingVisionEvent], None]) -> None:
    """Register a callable that receives filtered TradingView events."""

    global _agent_invoker
    _agent_invoker = invoker


async def _ensure_listener() -> None:
    """Ensure the background websocket listener task is active."""

    global _listener_task, _connection_lock

    if not WEBSOCKETS_AVAILABLE:
        raise RuntimeError("websockets package not installed; cannot stream TradingView events")

    if _connection_lock is None:
        _connection_lock = asyncio.Lock()

    async with _connection_lock:
        if _listener_task and not _listener_task.done():
            return

        loop = asyncio.get_running_loop()
        _listener_task = loop.create_task(_listen_for_events())


async def _listen_for_events() -> None:
    """Connect to the websocket and process trading state events."""

    backoff = RECONNECT_DELAY_SECONDS

    while True:
        try:
            assert websockets is not None  # for type checking
            async with websockets.connect(TRADINGVIEW_WS_URL, ping_interval=30) as websocket:
                logger.info("Connected to TradingView websocket %s", TRADINGVIEW_WS_URL)
                backoff = RECONNECT_DELAY_SECONDS
                async for message in websocket:
                    await _handle_message(message)
        except asyncio.CancelledError:
            logger.info("TradingView websocket listener cancelled")
            break
        except Exception as exc:  # pragma: no cover - resilience path
            logger.warning("TradingView websocket error: %s", exc)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)


async def _handle_message(message: str) -> None:
    state_event = _decode_trading_state_event(message)
    if state_event is None:
        return

    context = _transform_trading_state_event(state_event)
    if context is None:
        return

    _invoke_agent(context)


def _invoke_agent(event: TradingVisionEvent) -> None:
    """Invoke the registered agent callback."""

    try:
        _agent_invoker(event)
    except Exception as exc:  # pragma: no cover - safeguard for user callbacks
        logger.exception("Error while invoking agent callback: %s", exc)


def _decode_trading_state_event(message: str) -> Optional[TradingStateEvent]:
    try:
        payload = json.loads(message)
    except json.JSONDecodeError:
        logger.debug("Skipping non-JSON websocket message")
        return None

    if not isinstance(payload, dict):
        logger.debug("Skipping non-dict websocket payload")
        return None

    event_type = payload.get("type")
    if event_type != TRADING_STATE_EVENT_TYPE:
        logger.debug("Ignoring websocket event with unexpected type: %s", event_type)
        return None

    timestamp_raw = payload.get("timestamp")
    try:
        timestamp = int(timestamp_raw)
    except (TypeError, ValueError):
        logger.debug("TradingView event missing/invalid timestamp: %s", payload)
        return None

    interactions_payload = payload.get("interaction")
    if interactions_payload is None:
        interactions_payload = payload.get("interactions")  # backwards compatibility

    event: TradingStateEvent = {
        "type": TRADING_STATE_EVENT_TYPE,
        "timestamp": timestamp,
        "ticker": _normalise_ticker(payload.get("ticker")),
        "price": _normalise_price(payload.get("price")),
        "interaction": _normalise_interaction_state(interactions_payload),
    }

    return event


def _transform_trading_state_event(event: TradingStateEvent) -> Optional[TradingVisionEvent]:
    global _last_event_hash, _last_hover_notification
    
    trading_data = _build_trading_data(event["ticker"], event["price"], event["timestamp"])
    interactions, modal_text, hover_trigger, click_trigger, modal_trigger = _parse_interactions(
        event.get("interaction", {}), event["timestamp"]
    )

    include_trading = trading_data is not None
    should_invoke = include_trading or modal_trigger or hover_trigger or click_trigger

    if not should_invoke:
        return None

    # Debounce hover events - only send if:
    # 1. It's a click (always send)
    # 2. It's a modal (always send)
    # 3. It's a hover but hasn't been sent in last HOVER_COOLDOWN_MS
    if hover_trigger and not click_trigger and not modal_trigger:
        current_time = event["timestamp"]
        
        # Check each interaction target
        for interaction in interactions:
            target = interaction["target"]
            last_sent = _last_hover_notification.get(target, 0)
            
            # Only send if cooldown expired since last hover notification for this target
            # This prevents spam when hovering continuously
            if current_time - last_sent < HOVER_COOLDOWN_MS:
                return None  # Skip this hover event
            
            # Update last sent time
            _last_hover_notification[target] = current_time
    
    # Reset cooldown when target changes (user moved away)
    # Clear hover states for targets that are no longer being hovered
    if interactions:
        current_targets = {interaction["target"] for interaction in interactions if interaction["hovering"]}
        # Remove cooldown entries for targets no longer being hovered
        targets_to_remove = [target for target in _last_hover_notification.keys() 
                            if target not in current_targets]
        for target in targets_to_remove:
            # Only remove if not recently notified (keep cooldown active)
            if event["timestamp"] - _last_hover_notification[target] > HOVER_COOLDOWN_MS:
                del _last_hover_notification[target]

    context: TradingVisionEvent = {
        "event_type": "dom_state_change",
        "timestamp": event["timestamp"],
    }

    if interactions:
        context["interactions"] = interactions

    if include_trading:
        context["trading_data"] = trading_data

    if modal_text is not None:
        context["modal_text"] = modal_text

    return context


def _build_trading_data(
    ticker: TradingStateTickerDict,
    price: TradingStatePriceDict,
    event_timestamp: int,
) -> Optional[TradingDataOutput]:
    # ALWAYS include trading data if we have a symbol
    # Don't require ticker_update == event_timestamp
    symbol = _clean_symbol(ticker.get("symbol"))
    if not symbol:
        return None  # No ticker symbol, can't build trading data

    price_value = _parse_float(price.get("value"))
    if price_value is None:
        logger.debug("TradingView ticker update missing price; defaulting to 0.0")
        price_value = 0.0

    price_value = max(price_value, 0.0)

    ticker_update = _coerce_int(ticker.get("last_update"))
    price_last_update = _coerce_int(price.get("last_update"))

    company_raw = ticker.get("company")
    company = company_raw.strip() if isinstance(company_raw, str) and company_raw.strip() else None

    trading_data: TradingDataOutput = {
        "ticker": {
            "symbol": symbol,
            "company": company,
            "last_update": ticker_update,
        },
        "price": price_value,
        "price_last_update": price_last_update,
        "volume": price_value,
        "platform": "tradingview",
    }

    return trading_data


def _parse_interactions(
    state: RawInteractionState,
    event_timestamp: int,
) -> tuple[List[InteractionOutput], Optional[ModalTextOutput], bool, bool, bool]:
    if not isinstance(state, dict) or not state:
        return [], None, False, False, False

    interactions: List[InteractionOutput] = []
    hover_trigger = False
    click_trigger = False
    modal_trigger = False
    modal_text: Optional[ModalTextOutput] = None

    def _aggregate_hover(keys: List[str]) -> int:
        max_value = 0
        for key in keys:
            value = _coerce_int(state.get(key))
            if value is not None and value > max_value:
                max_value = value
        return max_value

    def _aggregate_bool(keys: List[str]) -> bool:
        return any(_coerce_bool(state.get(key)) for key in keys)

    def _append_interaction(target: Literal["buy_button", "sell_button", "panel"], hover_keys: List[str], click_keys: List[str], hovering_keys: List[str]) -> None:
        nonlocal hover_trigger, click_trigger
        hover_ms = _aggregate_hover(hover_keys)
        clicked = _aggregate_bool(click_keys)
        hovering = _aggregate_bool(hovering_keys)

        if hover_ms <= 0 and not clicked and not hovering:
            return

        interactions.append(
            {
                "target": target,
                "hover_ms": max(hover_ms, 0),
                "clicked": clicked,
                "hovering": hovering,
            }
        )

        if hover_ms >= 1200 and hovering:
            hover_trigger = True
        if clicked:
            click_trigger = True

    _append_interaction(
        "buy_button",
        ["confirm_buy_button_hover_ms", "buy_button_hover_ms"],
        ["confirm_buy_button_clicked", "buy_button_clicked"],
        ["currently_hovering_confirm_buy", "currently_hovering_buy"],
    )

    _append_interaction(
        "sell_button",
        ["confirm_sell_button_hover_ms", "sell_button_hover_ms"],
        ["confirm_sell_button_clicked", "sell_button_clicked"],
        ["currently_hovering_confirm_sell", "currently_hovering_sell"],
    )

    _append_interaction(
        "panel",
        ["chart_canvas_hover_ms"],
        ["chart_canvas_clicked"],
        ["currently_hovering_chart"],
    )

    toast = state.get("trade_toast")
    if isinstance(toast, dict):
        appeared = _coerce_bool(toast.get("appeared"))
        timestamp = _coerce_int(toast.get("timestamp"))
        if appeared and timestamp is not None and timestamp == event_timestamp:
            text_raw = toast.get("text")
            text = text_raw.strip() if isinstance(text_raw, str) else ""
            modal_text = {"text": text, "timestamp": timestamp}
            modal_trigger = True

    return interactions, modal_text, hover_trigger, click_trigger, modal_trigger


def _normalise_ticker(raw: Any) -> TradingStateTickerDict:
    default: TradingStateTickerDict = {"symbol": None, "company": None, "last_update": None}
    if not isinstance(raw, dict):
        return default

    symbol = raw.get("symbol")
    symbol_str = symbol if isinstance(symbol, str) else None

    company_raw = raw.get("company")
    company_str = company_raw if isinstance(company_raw, str) else None

    last_update = _coerce_int(raw.get("last_update"))

    return {"symbol": symbol_str, "company": company_str, "last_update": last_update}


def _normalise_price(raw: Any) -> TradingStatePriceDict:
    default: TradingStatePriceDict = {"value": None, "last_update": None}
    if not isinstance(raw, dict):
        return default

    value = raw.get("value")
    value_str = value if isinstance(value, str) else None

    last_update = _coerce_int(raw.get("last_update"))

    return {"value": value_str, "last_update": last_update}


def _normalise_interaction_state(raw: Any) -> RawInteractionState:
    state: RawInteractionState = {}
    if not isinstance(raw, dict):
        return state

    int_fields = [
        "buy_button_hover_ms",
        "sell_button_hover_ms",
        "confirm_buy_button_hover_ms",
        "confirm_sell_button_hover_ms",
        "chart_canvas_hover_ms",
    ]

    bool_fields = [
        "buy_button_clicked",
        "sell_button_clicked",
        "confirm_buy_button_clicked",
        "confirm_sell_button_clicked",
        "currently_hovering_buy",
        "currently_hovering_sell",
        "currently_hovering_confirm_buy",
        "currently_hovering_confirm_sell",
        "chart_canvas_clicked",
        "currently_hovering_chart",
    ]

    for field in int_fields:
        value = _coerce_int(raw.get(field))
        if value is not None:
            state[field] = value

    for field in bool_fields:
        if field in raw:
            state[field] = _coerce_bool(raw.get(field))

    toast_raw = raw.get("trade_toast")
    if isinstance(toast_raw, dict):
        toast: TradeToastDict = {}
        if "appeared" in toast_raw:
            toast["appeared"] = _coerce_bool(toast_raw.get("appeared"))
        timestamp = _coerce_int(toast_raw.get("timestamp"))
        if timestamp is not None:
            toast["timestamp"] = timestamp
        text = toast_raw.get("text")
        if isinstance(text, str):
            toast["text"] = text
        if toast:
            state["trade_toast"] = toast

    return state


def _clean_symbol(raw: Any) -> Optional[str]:
    if not isinstance(raw, str):
        return None

    candidate = raw.strip()
    if not candidate:
        return None

    if ":" in candidate:
        candidate = candidate.split(":")[-1]

    candidate = "".join(ch for ch in candidate if ch.isalpha())
    candidate = candidate.upper()

    if 1 <= len(candidate) <= 5 and candidate.isalpha():
        return candidate

    return None


def _parse_float(raw: Any) -> Optional[float]:
    if raw is None:
        return None

    if isinstance(raw, (int, float)):
        return float(raw)

    if isinstance(raw, str):
        candidate = raw.replace(",", "").strip()
        if not candidate:
            return None
        try:
            return float(candidate)
        except ValueError:
            return None

    return None


def _coerce_int(value: Any) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        normalised = value.strip().lower()
        return normalised in {"true", "1", "yes", "y"}
    return False


if __name__ == "__main__":
    import pprint

    def _debug_agent_invoker(event: TradingVisionEvent) -> None:
        print("Received TradingView event:")
        pprint.pp(event)
        print()

    set_agent_invoker(_debug_agent_invoker)

    async def _demo() -> None:
        await start_tradingview_listener()
        print("Listening for TradingView events (press Ctrl+C to exit)...")
        while True:
            await asyncio.sleep(60)

    try:
        asyncio.run(_demo())
    except KeyboardInterrupt:
        print("Exiting.")
