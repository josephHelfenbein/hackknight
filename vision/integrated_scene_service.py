"""
Integrated scene service combining Joe's OCR + Cursor Detection
"""
from fastapi import FastAPI, BackgroundTasks
import asyncio
import time
from typing import Dict, Any
import cv2
import numpy as np

from .scene_extractor import SceneExtractor  # Joe's OCR system
from .cursor_detector import CursorTrackingService

app = FastAPI()

class IntegratedSceneService:
    def __init__(self):
        # Joe's OCR system (processes frames for ticker/price)
        self.ocr_extractor = SceneExtractor()
        
        # Your cursor system (tracks mouse position)
        self.cursor_service = CursorTrackingService()
        
        # Combined state
        self.latest_scene = {
            "ocr_data": {},      # From Joe's system
            "cursor_data": {},   # From cursor tracking
            "combined": {}       # Merged result
        }
        
        # Background task for cursor tracking
        self.cursor_task = None
        
    async def start_cursor_tracking(self):
        """Start background cursor tracking (runs independently)"""
        self.cursor_task = asyncio.create_task(self._cursor_tracking_loop())
    
    async def _cursor_tracking_loop(self):
        """Background loop for real-time cursor tracking"""
        while True:
            try:
                # Get cursor state (no screenshot needed - uses cached UI elements)
                cursor_state = self.cursor_service.get_real_time_hover()
                self.latest_scene["cursor_data"] = cursor_state
                
                # Update combined scene
                self._update_combined_scene()
                
                # Run at 30 FPS for responsive cursor tracking
                await asyncio.sleep(1/30)
                
            except Exception as e:
                print(f"Cursor tracking error: {e}")
                await asyncio.sleep(0.1)
    
    def process_frame(self, frame_data: bytes) -> Dict[str, Any]:
        """
        Process frame through BOTH systems
        """
        try:
            # 1. Joe's OCR system (ticker, price, chart analysis)
            ocr_result = self.ocr_extractor.process_frame(frame_data)
            self.latest_scene["ocr_data"] = ocr_result
            
            # 2. Update UI elements for cursor detection (less frequent)
            if frame_data:
                # Decode frame for cursor system
                import base64
                img_data = base64.b64decode(frame_data)
                nparr = np.frombuffer(img_data, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if img is not None:
                    # Update UI element detection (cached for 2 seconds)
                    self.cursor_service.update_ui_elements(img)
            
            # 3. Combine results
            combined_scene = self._create_combined_scene()
            self.latest_scene["combined"] = combined_scene
            
            return combined_scene
            
        except Exception as e:
            return {"error": f"Frame processing failed: {str(e)}"}
    
    def _create_combined_scene(self) -> Dict[str, Any]:
        """Merge OCR data + cursor data into final scene"""
        ocr_data = self.latest_scene.get("ocr_data", {})
        cursor_data = self.latest_scene.get("cursor_data", {})
        
        # Base scene from OCR
        scene = {
            "ts": ocr_data.get("ts", time.time()),
            "source": "integrated_scene_service",
            "platform": ocr_data.get("platform", "unknown"),
            
            # From Joe's OCR system
            "ticker": ocr_data.get("ticker", "UNKNOWN"),
            "price": ocr_data.get("price"),
            "detected_elements": ocr_data.get("detected_elements", []),
            
            # From cursor tracking system  
            "hover": {
                "over_button": cursor_data.get("over_button"),
                "duration_ms": cursor_data.get("duration_ms", 0),
                "cursor_position": cursor_data.get("cursor_position", [0, 0])
            },
            
            # Analysis flags
            "analysis": {
                "user_hovering_sell": cursor_data.get("over_button") == "sell",
                "user_hovering_buy": cursor_data.get("over_button") == "buy", 
                "hover_duration_long": cursor_data.get("duration_ms", 0) > 2000,
                "price_available": ocr_data.get("price") is not None,
                "ticker_detected": ocr_data.get("ticker") != "UNKNOWN"
            }
        }
        
        return scene
    
    def _update_combined_scene(self):
        """Update combined scene with latest cursor data"""
        if self.latest_scene.get("ocr_data"):
            self.latest_scene["combined"] = self._create_combined_scene()

# Global service instance
integrated_service = IntegratedSceneService()

@app.on_event("startup")
async def startup_event():
    """Start cursor tracking on service startup"""
    await integrated_service.start_cursor_tracking()

@app.get("/scene/latest")
async def get_latest_scene():
    """Return the most recent combined scene analysis"""
    return integrated_service.latest_scene.get("combined", {"status": "no_data"})

@app.get("/scene/ocr_only")
async def get_ocr_data():
    """Get just the OCR data (Joe's system)"""
    return integrated_service.latest_scene.get("ocr_data", {"status": "no_ocr_data"})

@app.get("/scene/cursor_only") 
async def get_cursor_data():
    """Get just the cursor data"""
    return integrated_service.latest_scene.get("cursor_data", {"status": "no_cursor_data"})

@app.post("/frame")
async def process_frame_endpoint(frame_data: dict):
    """Process a new frame through both systems"""
    result = integrated_service.process_frame(frame_data.get("data", ""))
    return {"status": "processed", "scene": result}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=5001)