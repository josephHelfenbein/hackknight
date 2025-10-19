"""
Logging Service - FastAPI service for event logging and session management
Runs on port 5006
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime
import uuid

from models import (
    EventLog, TradeRecord, SessionCreate, SessionEnd,
    SessionReview, Session, LogQuery
)
from database import LoggingDatabase
from jsonl_writer import JSONLWriter

# Initialize FastAPI app
app = FastAPI(
    title="Logging Service API",
    description="Event logging and session management for Trading Overlay Assistant",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database and JSONL writer
db = LoggingDatabase("sessions.db")
jsonl = JSONLWriter("logs", max_size_mb=100)


# ========== Health Check ==========

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "logging-service",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


# ========== Event Logging ==========

@app.post("/log")
def log_event(event: EventLog):
    """
    Log an event to JSONL file
    
    Args:
        event: Event data to log
    
    Returns:
        Status of log operation
    """
    # Add event ID if not present
    if not event.event_id:
        event.event_id = f"evt_{uuid.uuid4().hex[:12]}"
    
    # Convert to dict and write to JSONL
    event_dict = event.model_dump()
    success = jsonl.write_event(event_dict)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to write event to log")
    
    return {
        "status": "success",
        "message": "Event logged",
        "event_id": event.event_id
    }


@app.get("/events")
def get_events(
    session_id: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    ticker: Optional[str] = Query(default=None),
    limit: int = Query(default=100, le=1000)
):
    """
    Get events from logs
    
    Args:
        session_id: Filter by session ID
        event_type: Filter by event type
        ticker: Filter by ticker
        limit: Maximum number of events
    
    Returns:
        List of events
    """
    events = jsonl.read_events(
        session_id=session_id,
        event_type=event_type,
        ticker=ticker,
        limit=limit
    )
    
    return {
        "count": len(events),
        "events": events
    }


@app.get("/events/count")
def count_events(
    session_id: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None)
):
    """Get count of events matching criteria"""
    count = jsonl.count_events(
        session_id=session_id,
        event_type=event_type
    )
    
    return {
        "count": count,
        "session_id": session_id,
        "event_type": event_type
    }


@app.get("/logs/files")
def get_log_files():
    """Get information about log files"""
    files = jsonl.get_log_files()
    
    total_size = sum(f['size_bytes'] for f in files)
    
    return {
        "file_count": len(files),
        "total_size_mb": round(total_size / (1024 * 1024), 2),
        "files": files
    }


# ========== Session Management ==========

@app.post("/sessions/start")
def start_session(session_data: SessionCreate):
    """
    Start a new trading session
    
    Args:
        session_data: Session creation data
    
    Returns:
        Created session
    """
    session = db.create_session(
        user_id=session_data.user_id,
        tickers_watched=session_data.tickers_watched,
        notes=session_data.notes
    )
    
    # Log session start event
    event = {
        "event_id": f"evt_{uuid.uuid4().hex[:12]}",
        "session_id": session['session_id'],
        "user_id": session_data.user_id,
        "timestamp": session['start_ts'],
        "event_type": "session_start",
        "data": {
            "tickers_watched": session_data.tickers_watched,
            "notes": session_data.notes
        }
    }
    jsonl.write_event(event)
    
    return {
        "status": "success",
        "message": "Session started",
        "session": session
    }


@app.post("/sessions/{session_id}/end")
def end_session(session_id: str, session_end: SessionEnd):
    """
    End a trading session
    
    Args:
        session_id: Session ID
        session_end: Session end data
    
    Returns:
        Updated session
    """
    session = db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Add trades if provided
    if session_end.trades_executed:
        for trade_data in session_end.trades_executed:
            db.create_trade(
                session_id=session_id,
                ticker=trade_data.ticker,
                action=trade_data.action,
                quantity=trade_data.quantity,
                price=trade_data.price,
                timestamp=trade_data.timestamp,
                detection_method=trade_data.detection_method,
                followed_recommendation=trade_data.followed_recommendation,
                notes=trade_data.notes
            )
    
    # End session
    session = db.end_session(
        session_id,
        total_pnl=session_end.total_pnl,
        rating=session_end.rating,
        summary_text=session_end.summary_text,
        notes=session_end.notes
    )
    
    # Log session end event
    event = {
        "event_id": f"evt_{uuid.uuid4().hex[:12]}",
        "session_id": session_id,
        "user_id": session['user_id'],
        "timestamp": session['end_ts'],
        "event_type": "session_end",
        "data": {
            "duration_minutes": session['duration_minutes'],
            "total_pnl": session_end.total_pnl,
            "rating": session_end.rating,
            "trade_count": len(session_end.trades_executed)
        }
    }
    jsonl.write_event(event)
    
    return {
        "status": "success",
        "message": "Session ended",
        "session": session
    }


@app.get("/sessions/{session_id}")
def get_session(session_id: str):
    """
    Get session details
    
    Args:
        session_id: Session ID
    
    Returns:
        Session data with trades
    """
    session = db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Get trades for this session
    trades = db.get_session_trades(session_id)
    session['trades'] = trades
    
    return session


@app.get("/sessions")
def get_sessions(
    user_id: Optional[str] = Query(default=None),
    limit: int = Query(default=30, le=100),
    offset: int = Query(default=0)
):
    """
    Get sessions list
    
    Args:
        user_id: Filter by user ID
        limit: Maximum number of sessions
        offset: Pagination offset
    
    Returns:
        List of sessions
    """
    sessions = db.get_sessions(user_id=user_id, limit=limit, offset=offset)
    
    return {
        "count": len(sessions),
        "limit": limit,
        "offset": offset,
        "sessions": sessions
    }


@app.patch("/sessions/{session_id}")
def update_session(session_id: str, update_data: dict):
    """
    Update session data
    
    Args:
        session_id: Session ID
        update_data: Fields to update
    
    Returns:
        Updated session
    """
    session = db.update_session(session_id, **update_data)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "status": "success",
        "message": "Session updated",
        "session": session
    }


@app.post("/sessions/{session_id}/review")
def submit_review(session_id: str, review: SessionReview):
    """
    Submit session review
    
    Args:
        session_id: Session ID
        review: Review data
    
    Returns:
        Updated session
    """
    session = db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Build notes from review
    notes_parts = []
    if review.main_goal:
        notes_parts.append(f"Goal: {review.main_goal}")
    if review.deviation_reason:
        notes_parts.append(f"Deviation: {review.deviation_reason}")
    if review.additional_notes:
        notes_parts.append(review.additional_notes)
    
    combined_notes = " | ".join(notes_parts)
    
    # Update session
    update_data = {
        "notes": combined_notes
    }
    if review.helpfulness_rating:
        update_data["rating"] = review.helpfulness_rating
    
    session = db.update_session(session_id, **update_data)
    
    return {
        "status": "success",
        "message": "Review submitted",
        "session": session
    }


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    """
    Delete a session
    
    Args:
        session_id: Session ID
    
    Returns:
        Deletion status
    """
    deleted = db.delete_session(session_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "status": "success",
        "message": "Session deleted",
        "session_id": session_id
    }


# ========== Replay ==========

@app.get("/replay/{session_id}")
def replay_session(session_id: str):
    """
    Replay all events for a session
    
    Args:
        session_id: Session ID
    
    Returns:
        All events for the session in chronological order
    """
    # Get session data
    session = db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Get all events for this session
    events = jsonl.read_session_events(session_id)
    
    # Get trades
    trades = db.get_session_trades(session_id)
    
    return {
        "session_id": session_id,
        "session": session,
        "event_count": len(events),
        "events": events,
        "trades": trades
    }


# ========== Statistics ==========

@app.get("/stats")
def get_statistics(user_id: Optional[str] = Query(default=None)):
    """
    Get statistics about sessions and events
    
    Args:
        user_id: Optional user ID filter
    
    Returns:
        Statistics
    """
    # Get session stats from database
    session_stats = db.get_stats(user_id=user_id)
    
    # Get event counts from logs
    total_events = jsonl.count_events()
    
    # Get log file info
    log_files = jsonl.get_log_files()
    total_log_size = sum(f['size_bytes'] for f in log_files)
    
    return {
        "user_id": user_id,
        "sessions": session_stats,
        "events": {
            "total_count": total_events,
            "log_file_count": len(log_files),
            "total_size_mb": round(total_log_size / (1024 * 1024), 2)
        }
    }


# ========== Maintenance ==========

@app.post("/maintenance/cleanup")
def cleanup_old_logs(keep_days: int = Query(default=30, ge=1, le=365)):
    """
    Cleanup old log files
    
    Args:
        keep_days: Number of days to keep
    
    Returns:
        Cleanup status
    """
    deleted_count = jsonl.cleanup_old_logs(keep_days=keep_days)
    
    return {
        "status": "success",
        "message": f"Cleaned up logs older than {keep_days} days",
        "deleted_count": deleted_count
    }


# Run with: uvicorn service:app --port 5006 --reload
if __name__ == "__main__":
    import uvicorn
    print("Starting Logging Service API on port 5006...")
    uvicorn.run(app, host="0.0.0.0", port=5006)

