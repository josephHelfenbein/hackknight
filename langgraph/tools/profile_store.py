"""
Profile Tool - Fetches user profile from Profile Store
Used by LangGraph agent to get user preferences and memory
"""

import httpx
from typing import Dict, Optional


async def get_profile(user_id: str = "dev") -> Optional[Dict]:
    """
    Fetch user profile and memory from Profile Store
    
    Args:
        user_id: User identifier
    
    Returns:
        User profile dict with memory items or None if unavailable
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"http://localhost:5005/profile",
                params={"user_id": user_id},
                timeout=2.0
            )
            if response.status_code == 200:
                return response.json()
            return None
    except Exception as e:
        print(f"Error fetching profile: {e}")
        return get_mock_profile(user_id)


def get_profile_sync(user_id: str = "dev") -> Optional[Dict]:
    """
    Synchronous version of get_profile for testing
    
    Args:
        user_id: User identifier
    
    Returns:
        User profile dict or mock data
    """
    try:
        response = httpx.get(
            f"http://localhost:5005/profile",
            params={"user_id": user_id},
            timeout=2.0
        )
        if response.status_code == 200:
            return response.json()
        return get_mock_profile(user_id)
    except Exception as e:
        print(f"Error fetching profile: {e}")
        return get_mock_profile(user_id)


def get_mock_profile(user_id: str = "dev") -> Dict:
    """
    Generate mock profile for testing/demo
    
    Args:
        user_id: User identifier
    
    Returns:
        Mock profile dict
    """
    return {
        "user_id": user_id,
        "strategy": "trend-follow",
        "risk_tolerance": "moderate",
        "biases": ["panic_sell"],
        "no_sell_minutes": 30,
        "max_position_pct": 3.0,
        "memory_items": [
            {
                "memory_id": "mem_mock1",
                "user_id": user_id,
                "category": "trading_style",
                "fact": "Prefers breakout entries with volume confirmation",
                "usage_count": 12,
                "last_used": "2025-10-18T14:03:00Z",
                "is_stale": False
            },
            {
                "memory_id": "mem_mock2",
                "user_id": user_id,
                "category": "risk_preferences",
                "fact": "Uses stop-losses consistently",
                "usage_count": 8,
                "last_used": "2025-10-18T13:45:00Z",
                "is_stale": False
            },
            {
                "memory_id": "mem_mock3",
                "user_id": user_id,
                "category": "behavioral_patterns",
                "fact": "Practicing letting winners run to 8-10% gains",
                "usage_count": 3,
                "last_used": "2025-10-18T12:30:00Z",
                "is_stale": False
            }
        ],
        "session_context": {
            "current_goal": "Practice letting winners run to 8-10% gains",
            "focus_tickers": ["AAPL", "TSLA"],
            "avoid_today": ["earnings plays"]
        }
    }


async def increment_memory_usage(memory_id: str) -> bool:
    """
    Increment usage count for a memory item
    
    Args:
        memory_id: Memory item ID
    
    Returns:
        True if successful
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"http://localhost:5005/memory/{memory_id}/use",
                timeout=1.0
            )
            return response.status_code == 200
    except Exception as e:
        print(f"Error incrementing memory usage: {e}")
        return False


# Command-line testing
if __name__ == "__main__":
    import json
    
    print("Testing profile tool...")
    print("NOTE: Profile Store must be running on port 5005")
    print()
    
    profile = get_profile_sync("dev")
    
    if profile:
        print("✓ Profile retrieved successfully!")
        print()
        print(f"User: {profile['user_id']}")
        print(f"Strategy: {profile['strategy']}")
        print(f"Risk Tolerance: {profile['risk_tolerance']}")
        print(f"Max Position: {profile['max_position_pct']}%")
        print()
        print(f"Memory Items ({len(profile.get('memory_items', []))}):")
        for item in profile.get('memory_items', []):
            print(f"  - [{item['category']}] {item['fact']}")
            print(f"    Used {item['usage_count']} times")
        print()
        if profile.get('session_context'):
            print("Session Context:")
            print(json.dumps(profile['session_context'], indent=2))
    else:
        print("✗ Could not retrieve profile (Profile Store may not be running)")
        print("  Using mock data instead")

