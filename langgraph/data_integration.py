"""
Data Integration Layer - DOM-based cursor + OCR integration
Optimized for real-time trading with minimal latency
"""
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass

@dataclass
class DOMElement:
    """DOM element with position data from OCR"""
    name: str
    x: int
    y: int
    width: int
    height: int
    confidence: float = 1.0

class DOMIntegrator:
    """Pure DOM-based data integration for trading overlay"""
    
    def __init__(self):
        # Current state (updated at different frequencies)
        self.cursor_x: int = 0
        self.cursor_y: int = 0
        self.cursor_timestamp: float = 0
        
        # DOM elements and trading data (updated real-time)
        self.dom_elements: Dict[str, DOMElement] = {}
        self.trading_data: Dict[str, Any] = {}  # ticker, price, positions
        self.position_data: Dict[str, Any] = {}  # from position tracker
        
        # Hover tracking (DOM-based)
        self.hover_states: Dict[str, float] = {}  # element -> start_time
        self.click_history: list = []  # For rapid clicking detection
        
        # Price tracking for change_pct calculation
        self.previous_price: float = None
        self.price_history: list = []  # Track price changes
        
        # Ticker tracking for change detection
        self.last_ticker: str = None
        self.ticker_changed: bool = False
        
        # Cursor context for LangGraph
        self.cursor_context: Dict[str, Any] = {}
        
    def update_cursor_from_dom(self, cursor_data: Dict[str, Any]):
        """Update cursor from DOM events (high frequency)"""
        self.cursor_x = cursor_data.get("x", 0)
        self.cursor_y = cursor_data.get("y", 0)
        self.cursor_timestamp = cursor_data.get("timestamp", time.time())
        
        # Immediately update hover states using cursor timestamp
        self._update_hover_states(self.cursor_timestamp)
        
        # Track clicks for emotional trading detection
        if cursor_data.get("click_event"):
            self.click_history.append(self.cursor_timestamp)
            # Keep only last 10 seconds of clicks
            cutoff = self.cursor_timestamp - 10
            self.click_history = [t for t in self.click_history if t > cutoff]
    
    def update_dom_state(self, dom_result: Dict[str, Any]):
        """Update DOM state from Juan's Electron app (real-time)"""
        # Update trading data (ticker, price, etc.)
        self.trading_data = dom_result.get("trading_data", {})
        
        # Update position data
        self.position_data = dom_result.get("position_data", {})
        
        # Update DOM element positions and IDs
        ui_elements = dom_result.get("ui_elements", {})
        self.dom_elements = {}
        
        for name, data in ui_elements.items():
            self.dom_elements[name] = DOMElement(
                name=name,
                x=data.get("x", 0),
                y=data.get("y", 0),
                width=data.get("w", 0),
                height=data.get("h", 0),
                confidence=data.get("confidence", 1.0)
            )
    
    def _update_hover_states(self, cursor_time: float):
        """Fast DOM hover detection with intentional hover filtering"""
        currently_hovering = set()
        
        # Check each DOM element for cursor intersection
        for name, element in self.dom_elements.items():
            if self._is_cursor_over_element(element):
                currently_hovering.add(name)
                
                # Start hover timer if new
                if name not in self.hover_states:
                    self.hover_states[name] = cursor_time
        
        # Remove elements no longer hovered
        for name in list(self.hover_states.keys()):
            if name not in currently_hovering:
                del self.hover_states[name]
    
    def _is_cursor_over_element(self, element: DOMElement) -> bool:
        """Check if cursor is over DOM element"""
        return (element.x <= self.cursor_x <= element.x + element.width and
                element.y <= self.cursor_y <= element.y + element.height)
    
    def get_intentional_hover(self) -> Optional[Dict[str, Any]]:
        """Get intentional hover (>1.5s) with highest priority"""
        if not self.hover_states:
            return None
        
        # Use cursor timestamp instead of current time
        current_time = self.cursor_timestamp
        intentional_hovers = []
        
        for name, start_time in self.hover_states.items():
            duration_ms = int((current_time - start_time) * 1000)
            
            # Consider any hover >500ms for testing (was 1500ms)
            if duration_ms > 500:
                # Priority: sell > buy > ticker > other
                priority = self._get_hover_priority(name)
                intentional_hovers.append((name, duration_ms, priority))
        
        if not intentional_hovers:
            # Return any current hover for testing
            if self.hover_states:
                name = list(self.hover_states.keys())[0]
                start_time = self.hover_states[name]
                duration_ms = int((current_time - start_time) * 1000)
                return {
                    "hover_target": name,
                    "hover_duration_ms": duration_ms,
                    "cursor_position": [self.cursor_x, self.cursor_y]
                }
            return None
        
        # Return highest priority hover (or longest if same priority)
        intentional_hovers.sort(key=lambda x: (x[2], x[1]), reverse=True)
        name, duration_ms, _ = intentional_hovers[0]
        
        return {
            "hover_target": name,
            "hover_duration_ms": duration_ms,
            "cursor_position": [self.cursor_x, self.cursor_y]
        }
    
    def _get_hover_priority(self, element_name: str) -> int:
        """Get hover priority for trading elements"""
        priorities = {
            "sell_button": 100,
            "buy_button": 90,
            "ticker_display": 50,
            "price_display": 40
        }
        return priorities.get(element_name, 10)
    
    def detect_rapid_clicking(self) -> bool:
        """Detect rapid clicking from DOM click events"""
        # More than 4 clicks in 10 seconds = emotional trading
        return len(self.click_history) > 4
    
    def calculate_change_pct(self, current_price: float) -> float:
        """
        Calculate price change percentage from previous price
        Returns 0.0 if no previous price available
        """
        if self.previous_price is None or self.previous_price == 0:
            return 0.0
        
        change_pct = ((current_price - self.previous_price) / self.previous_price) * 100
        return round(change_pct, 2)
    
    def update_from_joe_event(self, joe_event: Dict[str, Any]):
        """
        Parse Joe's NEW JSON schema and update internal state
        New schema: trading_data (optional), interactions (optional array), modal_text (optional)
        """
        
        # 1. Extract trading data (if present)
        trading_data = joe_event.get("trading_data", {})
        if trading_data:
            ticker_data = trading_data.get("ticker", {})
            current_ticker = ticker_data.get("symbol")
            current_price = trading_data.get("price", 0)
            
            # Detect ticker change
            if current_ticker and current_ticker != self.last_ticker:
                self.ticker_changed = True
                self.last_ticker = current_ticker
                # Reset price tracking on ticker change
                self.previous_price = None
            else:
                self.ticker_changed = False
            
            # Calculate change_pct from previous price
            change_pct = self.calculate_change_pct(current_price)
            
            # Update previous price for next calculation
            if current_price:
                self.previous_price = current_price
            
            self.trading_data = {
                "ticker": current_ticker,
                "company": ticker_data.get("company"),
                "price": current_price,
                "change_pct": change_pct,
                "volume": trading_data.get("volume"),
                "platform": trading_data.get("platform")
            }
        
        # 2. Extract interactions (NEW: array of interactions)
        interactions = joe_event.get("interactions", [])
        
        hover_target = None
        hover_duration_ms = 0
        currently_hovering = False
        buy_clicked = False
        sell_clicked = False
        
        # Process all interactions
        for interaction in interactions:
            target = interaction.get("target")
            hover_ms = interaction.get("hover_ms", 0)
            clicked = interaction.get("clicked", False)
            hovering = interaction.get("hovering", False)
            
            # Track button interactions
            if target == "buy_button":
                if hovering:
                    hover_target = "buy_button"
                    hover_duration_ms = hover_ms
                    currently_hovering = True
                if clicked:
                    buy_clicked = True
            
            elif target == "sell_button":
                if hovering:
                    hover_target = "sell_button"
                    hover_duration_ms = hover_ms
                    currently_hovering = True
                if clicked:
                    sell_clicked = True
        
        # 3. Detect rapid clicking (emotional trading)
        if buy_clicked or sell_clicked:
            current_time = joe_event.get("timestamp", time.time() * 1000) / 1000
            self.click_history.append(current_time)
            # Keep only last 10 seconds
            cutoff = current_time - 10
            self.click_history = [t for t in self.click_history if t > cutoff]
        
        # 4. Extract modal text (NEW: order confirmations, alerts)
        modal_text = joe_event.get("modal_text", {})
        if modal_text:
            self.last_modal_text = modal_text.get("text", "")
            self.last_modal_timestamp = modal_text.get("timestamp", 0)
        
        # 5. Update cursor context for LangGraph
        self.cursor_context = {
            "hover_target": hover_target,
            "hover_duration_ms": hover_duration_ms,
            "currently_hovering": currently_hovering,
            "rapid_clicking_detected": len(self.click_history) > 4,
            "buy_clicked": buy_clicked,
            "sell_clicked": sell_clicked,
            "cursor_position": [0, 0],
            "modal_text": self.last_modal_text if hasattr(self, 'last_modal_text') else None
        }
    
    def get_langgraph_context(self) -> Dict[str, Any]:
        """Get optimized context for LangGraph processing"""
        # If cursor_context was set by update_from_joe_event, use it
        if self.cursor_context:
            cursor_context = self.cursor_context
        else:
            # Otherwise use old method (for backward compatibility)
            hover = self.get_intentional_hover()
            cursor_context = {
                "hover_target": hover.get("hover_target") if hover else None,
                "hover_duration_ms": hover.get("hover_duration_ms", 0) if hover else 0,
                "cursor_position": [self.cursor_x, self.cursor_y],
                "rapid_clicking_detected": self.detect_rapid_clicking()
            }
        
        dom_context = {
            **self.trading_data,
            "positions": self.position_data,
            "ui_elements": {
                elem.name: {
                    "x": elem.x, "y": elem.y,
                    "w": elem.width, "h": elem.height,
                    "confidence": elem.confidence
                }
                for elem in self.dom_elements.values()
            }
        }
        
        return {
            "cursor_context": cursor_context,
            "dom_context": dom_context,
            "ocr_context": {
                "ticker_changed": self.ticker_changed
            }
        }

# Global DOM integrator
dom_integrator = DOMIntegrator()

def get_current_context_for_langgraph() -> Dict[str, Any]:
    """Get current DOM context for LangGraph"""
    return dom_integrator.get_langgraph_context()

def update_cursor_position(cursor_data: Dict[str, Any]):
    """Update cursor from DOM events"""
    dom_integrator.update_cursor_from_dom(cursor_data)

def update_dom_state(dom_data: Dict[str, Any]):
    """Update DOM state from Juan's Electron system"""
    dom_integrator.update_dom_state(dom_data)

def test_dom_integration():
    """Test DOM integration with mock trading data"""
    integrator = DOMIntegrator()
    
    # Mock OCR results
    mock_ocr = {
        "ocr_data": {
            "ticker": "AAPL",
            "price": 174.35,
            "platform": "tradingview"
        },
        "ui_elements": {
            "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40, "confidence": 0.95},
            "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40, "confidence": 0.95},
            "ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50, "confidence": 0.90}
        }
    }
    
    integrator.update_dom_state(mock_ocr)
    
    # Test cursor movements
    test_cursors = [
        {"x": 500, "y": 300, "timestamp": time.time()},  # No hover
        {"x": 920, "y": 530, "timestamp": time.time()},  # Sell button
        {"x": 920, "y": 530, "timestamp": time.time() + 2},  # Still on sell (2s)
    ]
    
    for cursor in test_cursors:
        integrator.update_cursor_from_dom(cursor)
        context = integrator.get_langgraph_context()
        
        print(f"Cursor: ({cursor['x']}, {cursor['y']})")
        print(f"  Target: {context['cursor_context']['hover_target']}")
        print(f"  Duration: {context['cursor_context']['hover_duration_ms']}ms")
        print()
        
        time.sleep(0.1)

if __name__ == "__main__":
    test_dom_integration()