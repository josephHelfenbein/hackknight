"""
User Preferences System - Granular control over AI behavior
Controls when and how the AI assists with trading decisions
"""

from typing import Dict, Any, List
from dataclasses import dataclass, asdict
import json
import os

@dataclass
class UserPreferences:
    """Complete user preference configuration"""
    
    # === CORE MODES ===
    educational_mode: bool = False          # Beginner explanations and auto-suggestions
    tool_calling_enabled: bool = True       # Master switch for all API calls
    
    # === PERSONALIZED TRADING PREFERENCES ===
    trading_preferences: str = """I want to hold my trades for at least 30 minutes before making any decisions - no panic selling. I prefer getting useful information about stocks including technical indicators, news sentiment, and volume analysis. Help me avoid emotional trading by reminding me to stick to my plan. I'm interested in momentum plays but warn me if I'm chasing stocks that are already up significantly. Give me context about whether a stock fits my risk tolerance and trading style. I want to learn from each trade and improve my decision-making over time."""
    
    # === TOOL CALLING CONTROLS ===
    # Market Data
    auto_market_data: bool = True           # Always fetch market data for context
    market_data_on_hover: bool = True       # Get market data when hovering tickers
    
    # Sentiment Analysis  
    sentiment_enabled: bool = True          # Enable news sentiment analysis (API calls)
    sentiment_on_ticker_hover: bool = True  # Auto-fetch sentiment when hovering ticker
    sentiment_on_new_chart: bool = True     # Auto-fetch sentiment for new charts
    sentiment_on_trading_buttons: bool = True # Use sentiment for buy/sell decisions
    
    # Web Search & News
    web_search_enabled: bool = True         # Enable web search for news
    auto_news_on_new_chart: bool = True     # Fetch news when opening new chart
    news_on_major_moves: bool = True        # Fetch news on >5% price moves
    
    # === NOTIFICATION CONTROLS ===
    # Safety Warnings
    sell_button_warnings: bool = True       # Warn before selling (rule violations)
    buy_button_warnings: bool = True        # Warn before buying (rule violations)
    emotional_trading_warnings: bool = True # Warn on rapid clicking
    
    # Hover Information
    ticker_hover_info: bool = True          # Show info when hovering tickers
    price_hover_info: bool = False          # Show info when hovering prices
    chart_hover_info: bool = False          # Show info when hovering chart areas
    
    # === EDUCATIONAL CONTROLS ===
    explain_trading_terms: bool = False     # Explain RSI, volume, etc.
    suggest_entry_points: bool = False      # Auto-suggest when to buy
    suggest_exit_points: bool = False       # Auto-suggest when to sell
    explain_market_movements: bool = False  # Explain why prices move
    
    # === TIMING CONTROLS ===
    hover_delay_ms: int = 1500             # How long to hover before triggering
    message_duration_sec: int = 3          # How long messages stay visible
    rapid_click_threshold: int = 4         # Clicks to trigger emotional warning
    
    # === POSITION TRACKING ===
    position_tracking: bool = False        # Track user's trading positions
    position_reminders: bool = False       # Remind about open positions
    stop_loss_suggestions: bool = False    # Suggest stop losses
    
    # === UI PREFERENCES ===
    overlay_position: str = "top_right"    # top_right, top_left, bottom_right, bottom_left
    overlay_opacity: float = 0.9           # 0.1 to 1.0
    dark_mode: bool = True                 # Dark or light theme
    compact_mode: bool = False             # Smaller messages
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserPreferences':
        """Create from dictionary"""
        return cls(**data)
    
    def get_enabled_tools(self) -> List[str]:
        """Get list of enabled tools based on preferences"""
        enabled_tools = []
        
        if not self.tool_calling_enabled:
            return enabled_tools  # No tools if master switch is off
        
        if self.auto_market_data:
            enabled_tools.append("market_data")
        
        if self.sentiment_enabled:
            enabled_tools.append("sentiment")
        
        if self.web_search_enabled:
            enabled_tools.append("web_search")
        
        if self.position_tracking:
            enabled_tools.append("position_data")
        
        return enabled_tools
    
    def should_call_tool_for_context(self, context_type: str, tool_name: str) -> bool:
        """Determine if a tool should be called for a specific context"""
        if not self.tool_calling_enabled:
            return False
        
        # Market data rules
        if tool_name == "market_data":
            if context_type in ["sell_button_hover", "buy_button_hover"]:
                return self.auto_market_data
            elif context_type == "ticker_hover":
                return self.market_data_on_hover
            elif context_type == "new_chart_opened":
                return self.auto_market_data
        
        # Sentiment analysis rules
        elif tool_name == "sentiment":
            if not self.sentiment_enabled:
                return False
            if context_type == "ticker_hover":
                return self.sentiment_on_ticker_hover
            elif context_type == "new_chart_opened":
                return self.sentiment_on_new_chart
            elif context_type in ["sell_button_hover", "buy_button_hover"]:
                return self.sentiment_on_trading_buttons
        
        # Web search rules
        elif tool_name == "web_search":
            if not self.web_search_enabled:
                return False
            if context_type == "new_chart_opened":
                return self.auto_news_on_new_chart
            elif context_type == "major_price_move":
                return self.news_on_major_moves
        
        return False

# Preset configurations for different user types
PRESET_CONFIGURATIONS = {
    "beginner": UserPreferences(
        educational_mode=True,
        tool_calling_enabled=True,
        sentiment_enabled=True,
        sentiment_on_ticker_hover=True,
        sentiment_on_trading_buttons=True,
        explain_trading_terms=True,
        suggest_entry_points=True,
        suggest_exit_points=True,
        explain_market_movements=True,
        sell_button_warnings=True,
        buy_button_warnings=True,
        message_duration_sec=5
    ),
    
    "intermediate": UserPreferences(
        educational_mode=False,
        tool_calling_enabled=True,
        sentiment_enabled=True,
        sentiment_on_trading_buttons=True,
        auto_market_data=True,
        sell_button_warnings=True,
        buy_button_warnings=True,
        ticker_hover_info=True,
        message_duration_sec=3
    ),
    
    "advanced": UserPreferences(
        educational_mode=False,
        tool_calling_enabled=False,  # Advanced users make their own decisions
        sentiment_enabled=False,
        sell_button_warnings=True,   # Keep safety warnings
        buy_button_warnings=False,
        ticker_hover_info=False,
        message_duration_sec=2,
        compact_mode=True
    ),
    
    "day_trader": UserPreferences(
        educational_mode=False,
        tool_calling_enabled=True,
        sentiment_enabled=True,
        sentiment_on_trading_buttons=True,
        auto_market_data=True,
        position_tracking=True,
        position_reminders=True,
        rapid_click_threshold=6,     # Higher threshold for fast trading
        hover_delay_ms=1000,         # Faster hover detection
        message_duration_sec=2,
        compact_mode=True
    ),
    
    "minimal": UserPreferences(
        educational_mode=False,
        tool_calling_enabled=False,
        sentiment_enabled=False,
        sell_button_warnings=False,
        buy_button_warnings=False,
        ticker_hover_info=False,
        emotional_trading_warnings=True,  # Only emotional trading warnings
        message_duration_sec=1,
        compact_mode=True
    )
}

class PreferenceManager:
    """Manages user preferences with persistence"""
    
    def __init__(self, config_file: str = "user_preferences.json"):
        self.config_file = config_file
        self.preferences = self.load_preferences()
    
    def load_preferences(self) -> UserPreferences:
        """Load preferences from file or create defaults"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                return UserPreferences.from_dict(data)
            except Exception as e:
                print(f"Error loading preferences: {e}")
        
        # Return default preferences
        return UserPreferences()
    
    def save_preferences(self):
        """Save current preferences to file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.preferences.to_dict(), f, indent=2)
        except Exception as e:
            print(f"Error saving preferences: {e}")
    
    def apply_preset(self, preset_name: str):
        """Apply a preset configuration"""
        if preset_name in PRESET_CONFIGURATIONS:
            self.preferences = PRESET_CONFIGURATIONS[preset_name]
            self.save_preferences()
        else:
            raise ValueError(f"Unknown preset: {preset_name}")
    
    def update_preference(self, key: str, value: Any):
        """Update a single preference"""
        if hasattr(self.preferences, key):
            setattr(self.preferences, key, value)
            self.save_preferences()
        else:
            raise ValueError(f"Unknown preference: {key}")
    
    def get_preferences(self) -> UserPreferences:
        """Get current preferences"""
        return self.preferences

# Global preference manager
preference_manager = PreferenceManager()

def get_user_preferences() -> UserPreferences:
    """Get current user preferences"""
    return preference_manager.get_preferences()

def update_user_preference(key: str, value: Any):
    """Update a user preference"""
    preference_manager.update_preference(key, value)

def apply_preset_configuration(preset_name: str):
    """Apply a preset configuration"""
    preference_manager.apply_preset(preset_name)
