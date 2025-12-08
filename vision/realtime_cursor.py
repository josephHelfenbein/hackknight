"""
Real-time cursor detection using OS-level mouse hooks
FASTEST method - catches every mouse movement instantly
"""
import time
from typing import Dict, Any, Callable, Optional
from threading import Thread, Lock
import queue

# For macOS - using Quartz (built-in)
try:
    from Quartz import CGEventTapCreate, kCGEventTapOptionDefault, kCGEventMaskForAllEvents
    from Quartz import CGEventGetLocation, kCGHIDEventTap, CFRunLoopRun, CFRunLoopGetCurrent
    from Quartz import CFRunLoopAddSource, CGEventTapCreateRunLoopSource, kCFRunLoopDefaultMode
    QUARTZ_AVAILABLE = True
except ImportError:
    QUARTZ_AVAILABLE = False

# Fallback - pynput (cross-platform)
try:
    from pynput import mouse
    PYNPUT_AVAILABLE = True
except ImportError:
    PYNPUT_AVAILABLE = False

class RealtimeCursorTracker:
    def __init__(self):
        self.current_position = (0, 0)
        self.ui_elements = []
        self.hover_states = {}
        self.callbacks = []
        self.running = False
        self.lock = Lock()
        
        # Event queue for processing
        self.event_queue = queue.Queue(maxsize=1000)
        
    def add_ui_element(self, name: str, bbox: Dict[str, int]):
        """Add UI element to track (button, input, etc.)"""
        with self.lock:
            self.ui_elements.append({
                "name": name,
                "bbox": bbox,
                "hover_start": None
            })
    
    def set_ui_elements(self, elements: list):
        """Set all UI elements at once (from screenshot analysis)"""
        with self.lock:
            self.ui_elements = []
            for elem in elements:
                self.ui_elements.append({
                    "name": elem["name"],
                    "bbox": elem["bbox"], 
                    "hover_start": None
                })
    
    def _mouse_callback_quartz(self, proxy, event_type, event, refcon):
        """macOS Quartz mouse callback - FASTEST"""
        try:
            location = CGEventGetLocation(event)
            x, y = int(location.x), int(location.y)
            
            # Queue the event (don't process here - too slow)
            try:
                self.event_queue.put_nowait(("move", x, y, time.time()))
            except queue.Full:
                pass  # Drop events if queue full
                
        except Exception:
            pass
        
        return event  # Don't consume the event
    
    def _mouse_callback_pynput(self, x, y):
        """pynput mouse callback - cross-platform fallback"""
        try:
            self.event_queue.put_nowait(("move", x, y, time.time()))
        except queue.Full:
            pass
    
    def _process_events(self):
        """Process mouse events in separate thread"""
        while self.running:
            try:
                # Process all queued events
                events_processed = 0
                while not self.event_queue.empty() and events_processed < 10:
                    event_type, x, y, timestamp = self.event_queue.get_nowait()
                    self._update_position(x, y, timestamp)
                    events_processed += 1
                
                # Small sleep to prevent CPU spinning
                time.sleep(0.001)  # 1ms = 1000 FPS max
                
            except queue.Empty:
                time.sleep(0.005)  # 5ms when no events
            except Exception as e:
                print(f"Event processing error: {e}")
                time.sleep(0.01)
    
    def _update_position(self, x: int, y: int, timestamp: float):
        """Update cursor position and check hover states"""
        self.current_position = (x, y)
        
        with self.lock:
            current_hovers = {}
            
            # Check each UI element
            for element in self.ui_elements:
                bbox = element["bbox"]
                name = element["name"]
                
                # Check if cursor is inside this element
                if (bbox["x"] <= x <= bbox["x"] + bbox["w"] and 
                    bbox["y"] <= y <= bbox["y"] + bbox["h"]):
                    
                    # Start hover timer if not already hovering
                    if element["hover_start"] is None:
                        element["hover_start"] = timestamp
                    
                    hover_duration = (timestamp - element["hover_start"]) * 1000
                    current_hovers[name] = {
                        "duration_ms": int(hover_duration),
                        "position": (x, y),
                        "bbox": bbox
                    }
                else:
                    # Reset hover timer if cursor left
                    element["hover_start"] = None
            
            # Update hover states and trigger callbacks
            old_hovers = set(self.hover_states.keys())
            new_hovers = set(current_hovers.keys())
            
            # Trigger callbacks for changes
            for callback in self.callbacks:
                try:
                    callback(current_hovers, old_hovers, new_hovers)
                except Exception:
                    pass
            
            self.hover_states = current_hovers
    
    def start_tracking(self):
        """Start real-time cursor tracking"""
        if self.running:
            return
        
        self.running = True
        
        # Start event processing thread
        self.process_thread = Thread(target=self._process_events, daemon=True)
        self.process_thread.start()
        
        # Start mouse hook
        if QUARTZ_AVAILABLE:
            self._start_quartz_hook()
        elif PYNPUT_AVAILABLE:
            self._start_pynput_hook()
        else:
            raise RuntimeError("No mouse tracking library available")
    
    def _start_quartz_hook(self):
        """Start macOS Quartz mouse hook (fastest)"""
        def run_hook():
            try:
                # Create event tap
                tap = CGEventTapCreate(
                    kCGHIDEventTap,
                    kCGEventTapOptionDefault,
                    kCGEventMaskForAllEvents,
                    self._mouse_callback_quartz,
                    None
                )
                
                if tap:
                    # Add to run loop
                    run_loop_source = CGEventTapCreateRunLoopSource(None, tap, 0)
                    CFRunLoopAddSource(CFRunLoopGetCurrent(), run_loop_source, kCFRunLoopDefaultMode)
                    CFRunLoopRun()
                    
            except Exception as e:
                print(f"Quartz hook error: {e}")
        
        self.hook_thread = Thread(target=run_hook, daemon=True)
        self.hook_thread.start()
    
    def _start_pynput_hook(self):
        """Start pynput mouse hook (fallback)"""
        def run_hook():
            try:
                with mouse.Listener(on_move=self._mouse_callback_pynput) as listener:
                    listener.join()
            except Exception as e:
                print(f"Pynput hook error: {e}")
        
        self.hook_thread = Thread(target=run_hook, daemon=True)
        self.hook_thread.start()
    
    def stop_tracking(self):
        """Stop cursor tracking"""
        self.running = False
    
    def add_callback(self, callback: Callable):
        """Add callback for hover state changes"""
        self.callbacks.append(callback)
    
    def get_current_hover(self) -> Dict[str, Any]:
        """Get current hover state (thread-safe)"""
        with self.lock:
            return dict(self.hover_states)
    
    def is_hovering_button(self, button_name: str) -> bool:
        """Quick check if hovering over specific button"""
        return button_name in self.hover_states

# Usage example
class TradingCursorMonitor:
    def __init__(self):
        self.tracker = RealtimeCursorTracker()
        self.sell_hover_callback = None
        self.buy_hover_callback = None
        
        # Add callback for trading-specific logic
        self.tracker.add_callback(self._on_hover_change)
    
    def _on_hover_change(self, current_hovers, old_hovers, new_hovers):
        """Handle hover state changes for trading"""
        
        # SELL button hover detection
        if "sell_button" in new_hovers and "sell_button" not in old_hovers:
            # Just started hovering over sell
            if self.sell_hover_callback:
                self.sell_hover_callback("hover_start", current_hovers["sell_button"])
        
        elif "sell_button" in old_hovers and "sell_button" not in new_hovers:
            # Stopped hovering over sell
            if self.sell_hover_callback:
                self.sell_hover_callback("hover_end", None)
        
        elif "sell_button" in current_hovers:
            # Still hovering - check duration
            duration = current_hovers["sell_button"]["duration_ms"]
            if duration > 2000:  # 2 second warning
                if self.sell_hover_callback:
                    self.sell_hover_callback("hover_long", current_hovers["sell_button"])
        
        # Same logic for BUY button
        if "buy_button" in new_hovers and "buy_button" not in old_hovers:
            if self.buy_hover_callback:
                self.buy_hover_callback("hover_start", current_hovers["buy_button"])
    
    def set_sell_callback(self, callback):
        """Set callback for sell button hover events"""
        self.sell_hover_callback = callback
    
    def set_buy_callback(self, callback):
        """Set callback for buy button hover events"""
        self.buy_hover_callback = callback
    
    def update_buttons(self, buy_bbox: Dict, sell_bbox: Dict):
        """Update button positions from screenshot analysis"""
        self.tracker.set_ui_elements([
            {"name": "buy_button", "bbox": buy_bbox},
            {"name": "sell_button", "bbox": sell_bbox}
        ])
    
    def start(self):
        """Start monitoring"""
        self.tracker.start_tracking()
    
    def stop(self):
        """Stop monitoring"""
        self.tracker.stop_tracking()

# Test the system
if __name__ == "__main__":
    monitor = TradingCursorMonitor()
    
    def on_sell_hover(event_type, data):
        if event_type == "hover_start":
            print("🚨 Started hovering over SELL!")
        elif event_type == "hover_long":
            print(f"⚠️ Hovering over SELL for {data['duration_ms']}ms")
        elif event_type == "hover_end":
            print("✅ Stopped hovering over SELL")
    
    monitor.set_sell_callback(on_sell_hover)
    
    # Set button positions (from screenshot analysis)
    monitor.update_buttons(
        buy_bbox={"x": 800, "y": 500, "w": 80, "h": 40},
        sell_bbox={"x": 900, "y": 500, "w": 80, "h": 40}
    )
    
    monitor.start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        monitor.stop()