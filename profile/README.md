# Profile Store - User Preferences & Memory Management

FastAPI service for storing user trading profiles and learned behavioral patterns.

## 📁 Files

- `store.py` - FastAPI server (port 5005)
- `database.py` - SQLite database operations
- `models.py` - Pydantic data models
- `test_api.py` - Comprehensive API tests
- `profile.db` - SQLite database (auto-created)

## 🚀 Quick Start

### 1. Start the server
```bash
cd profile
python3 store.py
```

Server will start on `http://localhost:5005`

### 2. Test the API
```bash
# In another terminal
cd profile
python3 test_api.py
```

### 3. Use from LangGraph
```python
from langgraph.tools.profile_store import get_profile_sync

profile = get_profile_sync("dev")
print(f"Strategy: {profile['strategy']}")
print(f"Memory items: {len(profile['memory_items'])}")
```

## 📡 API Endpoints

### Health Check
```bash
GET /health
```

### Profile Management

**Get Profile**
```bash
GET /profile?user_id=dev

Response:
{
  "user_id": "dev",
  "strategy": "trend-follow",
  "risk_tolerance": "moderate",
  "biases": ["panic_sell"],
  "no_sell_minutes": 30,
  "max_position_pct": 3.0,
  "memory_items": [...]
}
```

**Update Profile**
```bash
POST /profile?user_id=dev
Content-Type: application/json

{
  "strategy": "breakout",
  "risk_tolerance": "aggressive",
  "max_position_pct": 5.0
}
```

**Delete Profile**
```bash
DELETE /profile?user_id=dev
```

### Memory Management

**Get All Memory Items**
```bash
GET /memory?user_id=dev

# Get by category
GET /memory?user_id=dev&category=trading_style
```

**Add Memory Item**
```bash
POST /memory
Content-Type: application/json

{
  "user_id": "dev",
  "category": "trading_style",
  "fact": "Prefers breakout entries with volume confirmation"
}

Categories:
- trading_style
- risk_preferences
- behavioral_patterns
- favorite_tickers
```

**Get Single Memory Item**
```bash
GET /memory/{memory_id}
```

**Update Memory Item**
```bash
PATCH /memory/{memory_id}
Content-Type: application/json

{
  "usage_count": 10,
  "is_stale": false
}
```

**Increment Memory Usage**
```bash
POST /memory/{memory_id}/use
```

**Delete Memory Item**
```bash
DELETE /memory/{memory_id}
```

**Clear All Memory**
```bash
POST /memory/clear?user_id=dev
```

**Get Memory Statistics**
```bash
GET /memory/stats?user_id=dev

Response:
{
  "total_items": 5,
  "active_items": 4,
  "stale_items": 1,
  "avg_usage": 3.2,
  "max_usage": 12
}
```

## 🧪 Testing with curl

```bash
# Health check
curl http://localhost:5005/health

# Get profile
curl http://localhost:5005/profile?user_id=dev

# Add memory item
curl -X POST http://localhost:5005/memory \
  -H "Content-Type: application/json" \
  -d '{"user_id":"dev","category":"trading_style","fact":"Likes breakout trades"}'

# Get memory items
curl http://localhost:5005/memory?user_id=dev

# Increment usage
curl -X POST http://localhost:5005/memory/mem_abc123/use

# Get stats
curl http://localhost:5005/memory/stats?user_id=dev
```

## 💾 Database Schema

### profiles table
```sql
CREATE TABLE profiles (
    user_id TEXT PRIMARY KEY,
    strategy TEXT DEFAULT 'trend-follow',
    risk_tolerance TEXT DEFAULT 'moderate',
    biases TEXT DEFAULT '[]',
    no_sell_minutes INTEGER DEFAULT 30,
    max_position_pct REAL DEFAULT 3.0,
    session_context TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### memory_items table
```sql
CREATE TABLE memory_items (
    memory_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    category TEXT NOT NULL,
    fact TEXT NOT NULL,
    learned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    usage_count INTEGER DEFAULT 0,
    last_used TIMESTAMP,
    is_stale BOOLEAN DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES profiles(user_id)
);
```

## 🔧 Configuration

### Strategies
- `trend-follow` - Follow market trends
- `mean-reversion` - Trade reversions to mean
- `breakout` - Trade breakouts with volume
- `swing` - Multi-day swing trades
- `scalp` - Quick in-and-out trades

### Risk Tolerance
- `conservative` - Low risk, small positions
- `moderate` - Balanced approach
- `aggressive` - Higher risk, larger positions

### Common Biases
- `panic_sell` - Tendency to sell on fear
- `fomo` - Fear of missing out
- `overtrade` - Trading too frequently
- `revenge_trade` - Trading to recover losses
- `confirmation_bias` - Only seeing confirming signals

## 📊 Usage Example

```python
import httpx

# Create a client
client = httpx.Client()

# Get profile
response = client.get("http://localhost:5005/profile?user_id=dev")
profile = response.json()

# Add memory item
memory = {
    "user_id": "dev",
    "category": "behavioral_patterns",
    "fact": "Practicing letting winners run to 8-10% gains"
}
response = client.post("http://localhost:5005/memory", json=memory)
memory_id = response.json()['memory_id']

# Use the memory item (LangGraph agent does this)
client.post(f"http://localhost:5005/memory/{memory_id}/use")

# Get updated stats
response = client.get("http://localhost:5005/memory/stats?user_id=dev")
stats = response.json()
print(f"Total memory items: {stats['stats']['total_items']}")
```

## 🎯 Integration with LangGraph

Team Goated will use this service in the LangGraph agent:

```python
# langgraph/graph.py (Team Goated's code)

from langgraph.tools.profile_store import get_profile

async def fetch_context_node(state):
    # Get user profile and memory
    profile = await get_profile(state['user_id'])
    
    # Use profile data in reasoning
    strategy = profile['strategy']
    memory_items = profile['memory_items']
    
    # Filter relevant memory
    relevant_memory = [
        m for m in memory_items 
        if m['category'] in ['trading_style', 'behavioral_patterns']
    ]
    
    return {
        "profile": profile,
        "relevant_memory": relevant_memory
    }
```

## ✅ Task Completion

- [x] Task 13: Profile Store implementation
- [x] SQLite database with profiles and memory_items tables
- [x] FastAPI service on port 5005
- [x] All CRUD endpoints for profiles
- [x] All CRUD endpoints for memory items
- [x] Memory statistics endpoint
- [x] Profile tool for LangGraph integration
- [x] Comprehensive test suite
- [x] Documentation

## 🚀 Next Steps

Your Week 2 task is **COMPLETE**! 

Next up: **Week 2-3: Logging Service** (Task 14)

---

## 📝 Notes

- Database auto-creates on first run
- Default user_id is "dev"
- Memory items marked as stale are excluded from queries
- Usage count increments automatically when LangGraph agent uses a memory item
- All timestamps are UTC

