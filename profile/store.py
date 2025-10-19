"""
Profile Store Service - FastAPI service for user profiles and memory management
Runs on port 5005
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import json
from datetime import datetime

from models import (
    UserProfile, ProfileUpdate, MemoryItem, MemoryCreate, 
    MemoryUpdate, ProfileResponse, MemoryResponse
)
from database import ProfileDatabase

# Initialize FastAPI app
app = FastAPI(
    title="Profile Store API",
    description="User profile and memory management for Trading Overlay Assistant",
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

# Initialize database
db = ProfileDatabase("profile.db")


# ========== Helper Functions ==========

def parse_json_field(field_value):
    """Parse JSON string fields from database"""
    if isinstance(field_value, str):
        try:
            return json.loads(field_value.replace("'", '"'))
        except:
            return []
    return field_value or []


def build_profile_response(profile_data: dict, memory_items: List[dict]) -> dict:
    """Build complete profile response with memory items"""
    if not profile_data:
        return None
    
    # Parse JSON fields
    biases = parse_json_field(profile_data.get('biases', '[]'))
    session_context = parse_json_field(profile_data.get('session_context'))
    
    return {
        "user_id": profile_data['user_id'],
        "strategy": profile_data['strategy'],
        "risk_tolerance": profile_data['risk_tolerance'],
        "biases": biases,
        "no_sell_minutes": profile_data['no_sell_minutes'],
        "max_position_pct": profile_data['max_position_pct'],
        "memory_items": memory_items,
        "session_context": session_context if isinstance(session_context, dict) else None,
        "created_at": profile_data.get('created_at'),
        "updated_at": profile_data.get('updated_at')
    }


# ========== Health Check ==========

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "profile-store",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


# ========== Profile Endpoints ==========

@app.get("/profile")
def get_profile(user_id: str = Query(default="dev")):
    """
    Get user profile with all memory items
    
    Args:
        user_id: User identifier (default: "dev")
    
    Returns:
        Complete user profile with memory items
    """
    profile_data = db.get_profile(user_id)
    
    # Create default profile if doesn't exist
    if not profile_data:
        profile_data = db.create_profile(user_id)
    
    # Get memory items
    memory_items = db.get_memory_items(user_id)
    
    # Build response
    profile = build_profile_response(profile_data, memory_items)
    
    return profile


@app.post("/profile")
def update_profile(
    update: ProfileUpdate,
    user_id: str = Query(default="dev")
):
    """
    Update user profile settings
    
    Args:
        update: Profile update data
        user_id: User identifier
    
    Returns:
        Updated profile
    """
    # Check if profile exists
    profile_data = db.get_profile(user_id)
    
    if not profile_data:
        # Create profile if doesn't exist
        profile_data = db.create_profile(user_id)
    
    # Update profile
    update_data = update.model_dump(exclude_none=True)
    if update_data:
        profile_data = db.update_profile(user_id, **update_data)
    
    # Get memory items
    memory_items = db.get_memory_items(user_id)
    
    # Build response
    profile = build_profile_response(profile_data, memory_items)
    
    return {
        "status": "success",
        "message": "Profile updated",
        "data": profile
    }


@app.delete("/profile")
def delete_profile(user_id: str = Query(default="dev")):
    """
    Delete user profile and all associated memory items
    
    Args:
        user_id: User identifier
    
    Returns:
        Deletion status
    """
    deleted = db.delete_profile(user_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return {
        "status": "success",
        "message": f"Profile {user_id} deleted"
    }


# ========== Memory Endpoints ==========

@app.get("/memory")
def get_memory(
    user_id: str = Query(default="dev"),
    category: Optional[str] = Query(default=None)
):
    """
    Get all memory items for a user
    
    Args:
        user_id: User identifier
        category: Optional category filter
    
    Returns:
        List of memory items grouped by category
    """
    memory_items = db.get_memory_items(user_id, category)
    
    # Group by category
    grouped = {}
    for item in memory_items:
        cat = item['category']
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(item)
    
    return {
        "user_id": user_id,
        "total_count": len(memory_items),
        "categories": list(grouped.keys()),
        "memory_items": memory_items,
        "grouped": grouped
    }


@app.post("/memory")
def add_memory(memory: MemoryCreate):
    """
    Add a new memory item
    
    Args:
        memory: Memory item data
    
    Returns:
        Created memory item
    """
    # Validate category
    valid_categories = [
        "trading_style",
        "risk_preferences", 
        "behavioral_patterns",
        "favorite_tickers"
    ]
    
    if memory.category not in valid_categories:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Must be one of: {', '.join(valid_categories)}"
        )
    
    # Create memory item
    item = db.create_memory_item(memory.user_id, memory.category, memory.fact)
    
    return {
        "status": "success",
        "message": "Memory item created",
        "memory_id": item['memory_id'],
        "data": item
    }


@app.get("/memory/{memory_id}")
def get_memory_item(memory_id: str):
    """
    Get a specific memory item
    
    Args:
        memory_id: Memory item ID
    
    Returns:
        Memory item details
    """
    item = db.get_memory_item(memory_id)
    
    if not item:
        raise HTTPException(status_code=404, detail="Memory item not found")
    
    return item


@app.patch("/memory/{memory_id}")
def update_memory_item(memory_id: str, update: MemoryUpdate):
    """
    Update a memory item (usage count, stale flag)
    
    Args:
        memory_id: Memory item ID
        update: Update data
    
    Returns:
        Updated memory item
    """
    # Check if exists
    item = db.get_memory_item(memory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Memory item not found")
    
    # Update
    update_data = update.model_dump(exclude_none=True)
    if update_data:
        item = db.update_memory_item(memory_id, **update_data)
    
    return {
        "status": "success",
        "message": "Memory item updated",
        "data": item
    }


@app.post("/memory/{memory_id}/use")
def use_memory_item(memory_id: str):
    """
    Increment usage count for a memory item
    
    Args:
        memory_id: Memory item ID
    
    Returns:
        Updated memory item
    """
    item = db.get_memory_item(memory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Memory item not found")
    
    # Increment usage
    item = db.increment_memory_usage(memory_id)
    
    return {
        "status": "success",
        "message": "Memory usage incremented",
        "data": item
    }


@app.delete("/memory/{memory_id}")
def delete_memory_item(memory_id: str):
    """
    Delete a specific memory item
    
    Args:
        memory_id: Memory item ID
    
    Returns:
        Deletion status
    """
    deleted = db.delete_memory_item(memory_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Memory item not found")
    
    return {
        "status": "success",
        "message": "Memory item deleted",
        "memory_id": memory_id
    }


@app.post("/memory/clear")
def clear_memory(user_id: str = Query(default="dev")):
    """
    Clear all memory items for a user
    
    Args:
        user_id: User identifier
    
    Returns:
        Deletion status with count
    """
    count = db.clear_memory(user_id)
    
    return {
        "status": "success",
        "message": f"Cleared {count} memory items",
        "count": count
    }


@app.get("/memory/stats")
def get_memory_stats(user_id: str = Query(default="dev")):
    """
    Get statistics about user's memory items
    
    Args:
        user_id: User identifier
    
    Returns:
        Memory statistics
    """
    stats = db.get_memory_stats(user_id)
    
    return {
        "user_id": user_id,
        "stats": stats
    }


# Run with: uvicorn store:app --port 5005 --reload
if __name__ == "__main__":
    import uvicorn
    print("Starting Profile Store API on port 5005...")
    uvicorn.run(app, host="0.0.0.0", port=5005)

