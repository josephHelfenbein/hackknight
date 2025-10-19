"""
Pydantic Models for Logging Service
Defines data structures for events, sessions, and trades
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class EventLog(BaseModel):
    """A single event log entry"""
    event_id: Optional[str] = None
    session_id: Optional[str] = None
    user_id: str = "dev"
    timestamp: str
    event_type: str = Field(..., description="Type: scene_update, market_update, event_detected, recommendation_generated, user_action")
    ticker: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "session_abc123",
                "user_id": "dev",
                "timestamp": "2025-10-18T14:03:12.123Z",
                "event_type": "recommendation_generated",
                "ticker": "AAPL",
                "data": {
                    "action": "hold",
                    "confidence": 0.78
                }
            }
        }


class TradeRecord(BaseModel):
    """A single trade execution"""
    trade_id: Optional[str] = None
    session_id: str
    ticker: str
    action: str = Field(..., description="'buy' or 'sell'")
    quantity: int
    price: float
    timestamp: str
    detection_method: str = Field(default="manual", description="'screen', 'manual', 'api'")
    followed_recommendation: Optional[bool] = None
    notes: Optional[str] = None


class SessionCreate(BaseModel):
    """Request to create a new session"""
    user_id: str = "dev"
    tickers_watched: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class SessionEnd(BaseModel):
    """Request to end a session"""
    trades_executed: List[TradeRecord] = Field(default_factory=list)
    total_pnl: Optional[float] = None
    rating: Optional[int] = Field(None, ge=1, le=5)
    summary_text: Optional[str] = None
    notes: Optional[str] = None


class SessionReview(BaseModel):
    """Session review form data"""
    main_goal: Optional[str] = None
    helpfulness_rating: Optional[int] = Field(None, ge=1, le=5)
    deviation_reason: Optional[str] = None
    additional_notes: Optional[str] = None


class Session(BaseModel):
    """Complete session record"""
    session_id: str
    user_id: str
    start_ts: str
    end_ts: Optional[str] = None
    duration_minutes: Optional[int] = None
    tickers_watched: List[str] = Field(default_factory=list)
    trades_executed: List[TradeRecord] = Field(default_factory=list)
    recommendations_given: int = 0
    recommendations_followed: int = 0
    total_pnl: Optional[float] = None
    rating: Optional[int] = None
    summary_text: Optional[str] = None
    created_at: Optional[str] = None


class SessionSummary(BaseModel):
    """Summary statistics for a session"""
    session_id: str
    duration: str
    tickers: List[str]
    trade_count: int
    pnl: Optional[float]
    win_rate: Optional[float]
    recommendations: Dict[str, int]
    key_events: List[Dict[str, Any]]


class LogQuery(BaseModel):
    """Query parameters for log retrieval"""
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    event_type: Optional[str] = None
    ticker: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    limit: int = Field(default=100, le=1000)

