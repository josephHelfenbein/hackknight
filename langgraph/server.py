#!/usr/bin/env python3
"""
LangGraph WebSocket Server
Receives events from Juan's Electron (which gets them from Joe's vision)
Processes through LangGraph and sends recommendations back
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
import asyncio
import time
from typing import Dict, Any

# Import your LangGraph components
from langgraph.graph import agent
from langgraph.data_integration import DOMIntegrator
from langgraph.user_preferences import get_user_preferences

app = FastAPI(title="LangGraph Trading Assistant")

# Enable CORS for Electron
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global DOM integrator
dom_integrator = DOMIntegrator()

# Track connected clients
connected_clients = set()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "langgraph-trading-assistant",
        "connected_clients": len(connected_clients)
    }

@app.websocket("/events")
async def websocket_endpoint(websocket: WebSocket):
    """
    Main WebSocket endpoint for receiving Joe's events from Juan's Electron
    """
    await websocket.accept()
    connected_clients.add(websocket)
    
    print(f"✅ Client connected. Total clients: {len(connected_clients)}")
    
    try:
        while True:
            # Receive Joe's event from Juan's Electron
            data = await websocket.receive_text()
            joe_event = json.loads(data)
            
            print(f"\n📥 Received event: {joe_event.get('event_type')}")
            print(f"   Ticker: {joe_event.get('trading_data', {}).get('ticker', {}).get('symbol')}")
            
            # Process through your LangGraph
            start_time = time.time()
            
            try:
                # 1. Parse Joe's event
                dom_integrator.update_from_joe_event(joe_event)
                context = dom_integrator.get_langgraph_context()
                
                # 2. Get user preferences
                user_prefs = get_user_preferences()
                
                # 3. Run through LangGraph agent
                result = await agent.ainvoke({
                    **context,
                    "user_memory": [],  # TODO: Load from profile store
                    "user_preferences": user_prefs.to_dict(),
                    "use_mocks": False,  # Use real Evan's APIs
                    "processing_start_time": start_time
                })
                
                processing_time = (time.time() - start_time) * 1000
                
                # 4. Extract recommendation
                message = result.get("message_content", {})
                
                if message.get("show_overlay"):
                    # Send recommendation back to Juan's UI
                    response = {
                        "type": "recommendation",
                        "data": message,
                        "processing_time_ms": round(processing_time, 2),
                        "timestamp": time.time() * 1000
                    }
                    
                    await websocket.send_text(json.dumps(response))
                    
                    print(f"📤 Sent recommendation: {message.get('message_type')}")
                    print(f"   Advice: {message.get('short_advice')}")
                    print(f"   Processing time: {processing_time:.1f}ms")
                else:
                    print(f"   No overlay needed (monitoring mode)")
                
            except Exception as e:
                print(f"❌ Error processing event: {e}")
                import traceback
                traceback.print_exc()
                
                # Send error response
                error_response = {
                    "type": "error",
                    "error": str(e),
                    "timestamp": time.time() * 1000
                }
                await websocket.send_text(json.dumps(error_response))
    
    except WebSocketDisconnect:
        connected_clients.remove(websocket)
        print(f"❌ Client disconnected. Total clients: {len(connected_clients)}")
    
    except Exception as e:
        print(f"❌ WebSocket error: {e}")
        if websocket in connected_clients:
            connected_clients.remove(websocket)

@app.post("/test")
async def test_endpoint():
    """
    Test endpoint to verify LangGraph is working
    Simulates a Joe event
    """
    # Sample Joe event
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": time.time() * 1000,
        "trading_data": {
            "ticker": {"symbol": "AAPL", "company": "Apple Inc"},
            "price": 174.35,
            "volume": 520000,
            "platform": "tradingview"
        },
        "interaction": {
            "buy_button_hover_ms": 0,
            "sell_button_hover_ms": 2500,
            "buy_button_clicked": False,
            "sell_button_clicked": False,
            "currently_hovering_buy": False,
            "currently_hovering_sell": True
        }
    }
    
    # Process through LangGraph
    dom_integrator.update_from_joe_event(joe_event)
    context = dom_integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        "user_memory": [{"fact": "don't sell AAPL before 30 minutes"}],
        "use_mocks": True
    })
    
    return {
        "status": "success",
        "recommendation": result.get("message_content"),
        "context": context
    }

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting LangGraph Trading Assistant Server")
    print("   WebSocket: ws://localhost:5004/events")
    print("   Health: http://localhost:5004/health")
    print("   Test: http://localhost:5004/test")
    
    uvicorn.run(app, host="0.0.0.0", port=5004, log_level="info")
