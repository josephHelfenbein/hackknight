"""
Real-time cursor detection system - separate from frame OCR
"""
import cv2
import numpy as np
from typing import Dict, Any, Optional, Tuple
import pyautogui
import time
from dataclasses import dataclass

@dataclass
class UIElement:
    name: str
    bbox: Dict[str, int]  # {"x": 100, "y": 200, "w": 80, "h": 40}
    element_type: str     # "button", "input", "chart"

class CursorDetector:
    def __init__(self):
        self.ui_elements = []
        self.hover_start_time = {}
        self.last_cursor_pos = (0, 0)
        
    def detect_ui_elements(self, screenshot: np.ndarray) -> list:
        """
        Detect UI elements using CV (buttons, inputs, etc.)
        This runs SEPARATE from OCR - focused on UI detection
        """
        elements = []
        
        # Method 1: Template matching for common button patterns
        elements.extend(self._detect_buttons_by_template(screenshot))
        
        # Method 2: Color-based detection (green/red buttons)
        elements.extend(self._detect_buttons_by_color(screenshot))
        
        # Method 3: Hardcoded regions for known platforms
        elements.extend(self._get_platform_elements(screenshot))
        
        self.ui_elements = elements
        return elements
    
    def _detect_buttons_by_template(self, img: np.ndarray) -> list:
        """Use template matching to find buy/sell buttons"""
        elements = []
        
        # Load button templates (you'd create these from screenshots)
        # For now, using color-based detection as fallback
        
        return elements
    
    def _detect_buttons_by_color(self, img: np.ndarray) -> list:
        """Detect buttons by color (green=buy, red=sell)"""
        elements = []
        
        # Convert to HSV for better color detection
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        # Green button detection (Buy)
        green_lower = np.array([40, 50, 50])
        green_upper = np.array([80, 255, 255])
        green_mask = cv2.inRange(hsv, green_lower, green_upper)
        
        # Find green contours
        contours, _ = cv2.findContours(green_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if 500 < area < 5000:  # Button-sized areas
                x, y, w, h = cv2.boundingRect(contour)
                elements.append(UIElement(
                    name="buy_button",
                    bbox={"x": x, "y": y, "w": w, "h": h},
                    element_type="button"
                ))
        
        # Red button detection (Sell)
        red_lower1 = np.array([0, 50, 50])
        red_upper1 = np.array([10, 255, 255])
        red_lower2 = np.array([170, 50, 50])
        red_upper2 = np.array([180, 255, 255])
        
        red_mask1 = cv2.inRange(hsv, red_lower1, red_upper1)
        red_mask2 = cv2.inRange(hsv, red_lower2, red_upper2)
        red_mask = cv2.bitwise_or(red_mask1, red_mask2)
        
        contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if 500 < area < 5000:
                x, y, w, h = cv2.boundingRect(contour)
                elements.append(UIElement(
                    name="sell_button", 
                    bbox={"x": x, "y": y, "w": w, "h": h},
                    element_type="button"
                ))
        
        return elements
    
    def _get_platform_elements(self, img: np.ndarray) -> list:
        """Hardcoded UI elements for known platforms"""
        h, w = img.shape[:2]
        
        # TradingView Paper Trading layout
        if self._is_tradingview(img):
            return [
                UIElement("buy_button", {"x": w-200, "y": h-100, "w": 80, "h": 40}, "button"),
                UIElement("sell_button", {"x": w-100, "y": h-100, "w": 80, "h": 40}, "button"),
                UIElement("chart_area", {"x": 200, "y": 100, "w": w-400, "h": h-200}, "chart"),
                UIElement("ticker_display", {"x": 10, "y": 10, "w": 200, "h": 50}, "text"),
                UIElement("price_display", {"x": w-300, "y": 10, "w": 200, "h": 50}, "text")
            ]
        
        return []
    
    def _is_tradingview(self, img: np.ndarray) -> bool:
        """Detect if current screen is TradingView"""
        # Simple detection - look for TradingView-specific colors/patterns
        # You'd implement more sophisticated detection here
        return True  # Placeholder
    
    def get_cursor_position(self) -> Tuple[int, int]:
        """Get current mouse cursor position"""
        try:
            return pyautogui.position()
        except:
            return self.last_cursor_pos
    
    def detect_hover_target(self, cursor_pos: Tuple[int, int]) -> Optional[Dict[str, Any]]:
        """
        Detect what UI element the cursor is hovering over
        """
        x, y = cursor_pos
        
        for element in self.ui_elements:
            bbox = element.bbox
            if (bbox["x"] <= x <= bbox["x"] + bbox["w"] and 
                bbox["y"] <= y <= bbox["y"] + bbox["h"]):
                
                # Track hover duration
                element_key = f"{element.name}_{bbox['x']}_{bbox['y']}"
                current_time = time.time()
                
                if element_key not in self.hover_start_time:
                    self.hover_start_time[element_key] = current_time
                
                hover_duration = (current_time - self.hover_start_time[element_key]) * 1000
                
                return {
                    "element": element.name,
                    "element_type": element.element_type,
                    "bbox": bbox,
                    "hover_duration_ms": int(hover_duration),
                    "cursor_pos": cursor_pos
                }
        
        # Clear hover timers if not hovering over anything
        self.hover_start_time.clear()
        return None
    
    def get_hover_state(self) -> Dict[str, Any]:
        """
        Main function: Get current hover state
        """
        cursor_pos = self.get_cursor_position()
        self.last_cursor_pos = cursor_pos
        
        hover_target = self.detect_hover_target(cursor_pos)
        
        if hover_target:
            return {
                "over_button": hover_target["element"].replace("_button", ""),
                "duration_ms": hover_target["hover_duration_ms"],
                "cursor_position": cursor_pos,
                "target_bbox": hover_target["bbox"]
            }
        
        return {
            "over_button": None,
            "duration_ms": 0,
            "cursor_position": cursor_pos
        }

# Standalone cursor tracking service
class CursorTrackingService:
    def __init__(self):
        self.detector = CursorDetector()
        self.last_screenshot = None
        self.ui_elements_cache = []
        self.cache_timestamp = 0
        
    def update_ui_elements(self, screenshot: np.ndarray):
        """Update UI element detection (call this less frequently)"""
        current_time = time.time()
        
        # Only re-detect UI elements every 2 seconds (they don't move much)
        if current_time - self.cache_timestamp > 2.0:
            self.ui_elements_cache = self.detector.detect_ui_elements(screenshot)
            self.detector.ui_elements = self.ui_elements_cache
            self.cache_timestamp = current_time
            self.last_screenshot = screenshot.copy()
    
    def get_real_time_hover(self) -> Dict[str, Any]:
        """Get hover state without needing new screenshot (fast)"""
        return self.detector.get_hover_state()

# Integration with existing scene extractor
def integrate_cursor_detection():
    """
    How to integrate this with Joe's OCR system
    """
    
    # Option 1: Separate service (RECOMMENDED)
    cursor_service = CursorTrackingService()
    
    # Option 2: Add to scene_extractor.py
    # In scene_extractor.py, add:
    # from .cursor_detector import CursorDetector
    # self.cursor_detector = CursorDetector()
    
    return cursor_service