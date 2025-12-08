"""
Trading-specific cursor service - always running like Ollama
"""
from fastapi import FastAPI
import asyncio
import json
from typing import Dict, Any
from .realtime_cursor import TradingCursorMonitor

app = FastAPI()

class TradingCursorService:
    def __init__(self):
        self.monitor = TradingCursorMonitor()
        self.current_state = {
            "hovering": None,
            "duration_ms": 0,
            "position": [0, 0],
            "last_event": None
        }
        
        # Set up callbacks
        self.monitor.set_sell_callback(self._on_sell_event)
        self.monitor.set_buy_callback(self._on_buy_event)
        
        # Start monitoring
        self.monitor.start()
    
    def _on_sell_event(self, event_type: str, data: Dict):
        """Handle sell button hover events"""
        if event_type == "hover_start":
            self.current_state.update({
                "hovering": "sell",
                "duration_ms": 0,
                "position": data["position"],
                "last_event": "sell_hover_start"
            })
            
        elif event_type == "hover_long":
            self.current_state.update({
                "hovering": "sell", 
                "duration_ms": data["duration_ms"],
                "position": data["position"],
                "last_event": "sell_hover_long"
            })
            
        elif event_type == "hover_end":
            self.current_state.update({
                "hovering": None,
                "duration_ms": 0,
                "last_event": "sell_hover_end"
            })
    
    def _on_buy_event(self, event_type: str, data: Dict):
        """Handle buy button hover events"""
        if event_type == "hover_start":
            self.current_state.update({
                "hovering": "buy",
                "duration_ms": 0,
                "position": data["position"],
                "last_event": "buy_hover_start"
            })
            
        elif event_type == "hover_long":
            self.current_state.update({
                "hovering": "buy",
                "duration_ms": data["duration_ms"], 
                "position": data["position"],
                "last_event": "buy_hover_long"
            })
            
        elif event_type == "hover_end":
            self.current_state.update({
                "hovering": None,
                "duration_ms": 0,
                "last_event": "buy_hover_end"
            })
    
    def update_button_positions(self, buttons: Dict):
        """Update button positions from screenshot analysis"""
        buy_bbox = buttons.get("buy_button", {"x": 800, "y": 500, "w": 80, "h": 40})
        sell_bbox = buttons.get("sell_button", {"x": 900, "y": 500, "w": 80, "h": 40})
        
        self.monitor.update_buttons(buy_bbox, sell_bbox)
    
    def get_hover_state(self) -> Dict[str, Any]:
        """Get current hover state"""
        return dict(self.current_state)

# Global service instance
cursor_service = TradingCursorService()

@app.get("/cursor/state")
async def get_cursor_state():
    """Get current cursor hover state"""
    return cursor_service.get_hover_state()

@app.post("/cursor/update_buttons")
async def update_button_positions(buttons: Dict):
    """Update button positions from UI detection"""
    cursor_service.update_button_positions(buttons)
    return {"status": "updated"}

@app.get("/health")
async def health_check():
    """Health check"""
    return {"status": "running", "service": "trading_cursor_service"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=5008)