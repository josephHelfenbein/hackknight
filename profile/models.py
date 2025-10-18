"""
Pydantic Models for Profile Store
Defines data structures for user profiles and memory items
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class MemoryItem(BaseModel):
    """A single memory item representing learned user behavior"""
    memory_id: Optional[str] = None
    user_id: str = "dev"
    category: str = Field(..., description="Category: trading_style, risk_preferences, behavioral_patterns, favorite_tickers")
    fact: str = Field(..., description="The learned fact or behavior")
    learned_at: Optional[str] = None
    usage_count: int = 0
    last_used: Optional[str] = None
    is_stale: bool = False
    
    class Config:
        json_schema_extra = {
            "example": {
                "category": "trading_style",
                "fact": "Prefers breakout entries with volume confirmation",
                "usage_count": 12,
                "last_used": "2025-10-18T14:03:00Z"
            }
        }


class UserProfile(BaseModel):
    """Complete user profile with preferences and session context"""
    user_id: str = "dev"
    strategy: str = Field(default="trend-follow", description="Trading strategy: trend-follow, mean-reversion, breakout, swing, scalp")
    risk_tolerance: str = Field(default="moderate", description="Risk tolerance: conservative, moderate, aggressive")
    biases: List[str] = Field(default_factory=list, description="Known behavioral biases: panic_sell, overtrade, fomo, etc.")
    no_sell_minutes: int = Field(default=30, description="Minimum minutes before allowing sell after buy")
    max_position_pct: float = Field(default=3.0, description="Maximum position size as % of account")
    memory_items: List[MemoryItem] = Field(default_factory=list)
    session_context: Optional[dict] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "dev",
                "strategy": "trend-follow",
                "risk_tolerance": "moderate",
                "biases": ["panic_sell"],
                "no_sell_minutes": 30,
                "max_position_pct": 3.0,
                "memory_items": [],
                "session_context": {
                    "current_goal": "Practice letting winners run to 8-10% gains",
                    "focus_tickers": ["AAPL", "TSLA"],
                    "avoid_today": ["earnings plays"]
                }
            }
        }


class ProfileUpdate(BaseModel):
    """Request model for updating profile settings"""
    strategy: Optional[str] = None
    risk_tolerance: Optional[str] = None
    biases: Optional[List[str]] = None
    no_sell_minutes: Optional[int] = None
    max_position_pct: Optional[float] = None
    session_context: Optional[dict] = None


class MemoryCreate(BaseModel):
    """Request model for creating a new memory item"""
    category: str
    fact: str
    user_id: str = "dev"


class MemoryUpdate(BaseModel):
    """Request model for updating a memory item"""
    usage_count: Optional[int] = None
    is_stale: Optional[bool] = None


class ProfileResponse(BaseModel):
    """Response model for profile endpoints"""
    status: str
    message: str
    data: Optional[dict] = None


class MemoryResponse(BaseModel):
    """Response model for memory endpoints"""
    status: str
    message: str
    memory_id: Optional[str] = None
    data: Optional[dict] = None

