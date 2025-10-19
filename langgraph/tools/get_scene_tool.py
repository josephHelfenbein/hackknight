"""
Scene Tool - Fetches latest scene data from Vision Service
TO BE IMPLEMENTED BY TEAM GOATED
"""

import httpx
from typing import Dict, Optional


async def get_scene() -> Optional[Dict]:
    """
    Fetch the latest scene_json from the Vision Service
    
    Returns:
        scene_json dict or None if unavailable
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:5001/scene/latest", timeout=2.0)
            if response.status_code == 200:
                return response.json()
            return None
    except Exception as e:
        print(f"Error fetching scene: {e}")
        return None


# Synchronous version for testing
def get_scene_sync() -> Optional[Dict]:
    """
    Synchronous version of get_scene for testing
    """
    try:
        response = httpx.get("http://localhost:5001/scene/latest", timeout=2.0)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        print(f"Error fetching scene: {e}")
        return None


if __name__ == "__main__":
    print("Testing scene tool...")
    print("NOTE: Vision Service must be running on port 5001")
    
    scene = get_scene_sync()
    if scene:
        import json
        print(json.dumps(scene, indent=2))
    else:
        print("No scene data available (Vision Service may not be running)")

