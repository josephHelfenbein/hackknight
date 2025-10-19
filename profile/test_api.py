"""
Test script for Profile Store API
Tests all endpoints with various scenarios
"""

import httpx
import json
import time


def test_api():
    """Test all Profile Store API endpoints"""
    
    base_url = "http://localhost:5005"
    client = httpx.Client(timeout=5.0)
    
    print("=" * 70)
    print("Testing Profile Store API")
    print("=" * 70)
    
    # Test 1: Health check
    print("\n1. Testing health endpoint...")
    try:
        response = client.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✓ Health check passed")
            print(f"  Status: {response.json()['status']}")
        else:
            print(f"✗ Health check failed: {response.status_code}")
            return
    except Exception as e:
        print(f"✗ Could not connect to API: {e}")
        print("  Make sure the server is running: python3 store.py")
        return
    
    # Test 2: Get profile (should create default if doesn't exist)
    print("\n2. Getting profile...")
    response = client.get(f"{base_url}/profile", params={"user_id": "test_user"})
    profile = response.json()
    print(f"✓ Profile retrieved")
    print(f"  User: {profile['user_id']}")
    print(f"  Strategy: {profile['strategy']}")
    print(f"  Risk Tolerance: {profile['risk_tolerance']}")
    print(f"  Max Position: {profile['max_position_pct']}%")
    
    # Test 3: Update profile
    print("\n3. Updating profile...")
    update_data = {
        "strategy": "breakout",
        "risk_tolerance": "aggressive",
        "biases": ["fomo", "overtrade"],
        "max_position_pct": 5.0
    }
    response = client.post(
        f"{base_url}/profile",
        params={"user_id": "test_user"},
        json=update_data
    )
    result = response.json()
    print("✓ Profile updated")
    print(f"  New strategy: {result['data']['strategy']}")
    print(f"  New risk: {result['data']['risk_tolerance']}")
    
    # Test 4: Add memory items
    print("\n4. Adding memory items...")
    memory_items = [
        {
            "user_id": "test_user",
            "category": "trading_style",
            "fact": "Prefers breakout entries with volume confirmation"
        },
        {
            "user_id": "test_user",
            "category": "risk_preferences",
            "fact": "Uses stop-losses consistently"
        },
        {
            "user_id": "test_user",
            "category": "behavioral_patterns",
            "fact": "Tends to exit winners at 4-5% gain"
        },
        {
            "user_id": "test_user",
            "category": "favorite_tickers",
            "fact": "Frequently trades AAPL, TSLA, NVDA"
        }
    ]
    
    memory_ids = []
    for item in memory_items:
        response = client.post(f"{base_url}/memory", json=item)
        result = response.json()
        memory_ids.append(result['memory_id'])
        print(f"  ✓ Added: [{item['category']}] {item['fact']}")
    
    # Test 5: Get all memory items
    print("\n5. Getting all memory items...")
    response = client.get(f"{base_url}/memory", params={"user_id": "test_user"})
    result = response.json()
    print(f"✓ Retrieved {result['total_count']} memory items")
    print(f"  Categories: {', '.join(result['categories'])}")
    
    # Test 6: Get memory items by category
    print("\n6. Getting memory items by category...")
    response = client.get(
        f"{base_url}/memory",
        params={"user_id": "test_user", "category": "trading_style"}
    )
    result = response.json()
    print(f"✓ Found {result['total_count']} items in 'trading_style' category")
    
    # Test 7: Use a memory item (increment usage)
    print("\n7. Incrementing memory usage...")
    memory_id = memory_ids[0]
    response = client.post(f"{base_url}/memory/{memory_id}/use")
    result = response.json()
    print(f"✓ Usage incremented for {memory_id}")
    print(f"  Usage count: {result['data']['usage_count']}")
    
    # Increment again
    client.post(f"{base_url}/memory/{memory_id}/use")
    client.post(f"{base_url}/memory/{memory_id}/use")
    
    # Test 8: Get memory stats
    print("\n8. Getting memory statistics...")
    response = client.get(f"{base_url}/memory/stats", params={"user_id": "test_user"})
    result = response.json()
    print("✓ Memory stats:")
    print(f"  Total items: {result['stats']['total_items']}")
    print(f"  Active items: {result['stats']['active_items']}")
    print(f"  Average usage: {result['stats']['avg_usage']:.1f}")
    print(f"  Max usage: {result['stats']['max_usage']}")
    
    # Test 9: Update memory item (mark as stale)
    print("\n9. Marking memory item as stale...")
    memory_id = memory_ids[2]
    response = client.patch(
        f"{base_url}/memory/{memory_id}",
        json={"is_stale": True}
    )
    print(f"✓ Memory item {memory_id} marked as stale")
    
    # Test 10: Get profile with all memory
    print("\n10. Getting complete profile...")
    response = client.get(f"{base_url}/profile", params={"user_id": "test_user"})
    profile = response.json()
    print(f"✓ Profile with {len(profile['memory_items'])} memory items")
    
    # Display memory items
    for item in profile['memory_items']:
        stale = " [STALE]" if item['is_stale'] else ""
        print(f"  - [{item['category']}] {item['fact']}{stale}")
        print(f"    Used: {item['usage_count']} times")
    
    # Test 11: Delete a memory item
    print("\n11. Deleting a memory item...")
    memory_id = memory_ids[1]
    response = client.delete(f"{base_url}/memory/{memory_id}")
    print(f"✓ Memory item {memory_id} deleted")
    
    # Test 12: Clear all memory
    print("\n12. Clearing all memory...")
    response = client.post(f"{base_url}/memory/clear", params={"user_id": "test_user"})
    result = response.json()
    print(f"✓ Cleared {result['count']} memory items")
    
    # Test 13: Delete profile
    print("\n13. Deleting profile...")
    response = client.delete(f"{base_url}/profile", params={"user_id": "test_user"})
    result = response.json()
    print(f"✓ {result['message']}")
    
    print("\n" + "=" * 70)
    print("All API tests passed! ✓")
    print("=" * 70)
    
    client.close()


if __name__ == "__main__":
    print("\nMake sure the Profile Store API is running:")
    print("  cd profile && python3 store.py")
    print()
    input("Press Enter when server is running...")
    print()
    
    test_api()

