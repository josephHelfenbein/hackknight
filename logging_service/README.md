# Logging Service - Event Logging & Session Management

FastAPI service for logging all system events to JSONL files and managing trading sessions in SQLite.

## 📁 Files

- `service.py` - FastAPI server (port 5006)
- `database.py` - SQLite database operations
- `jsonl_writer.py` - JSONL file operations
- `models.py` - Pydantic data models
- `sessions.db` - SQLite database (auto-created)
- `logs/` - JSONL log files (auto-created)

## 🚀 Quick Start

### Start the server
```bash
cd logging
python3 service.py
```

Server will start on `http://localhost:5006`

### Test the components
```bash
# Test JSONL writer
python3 jsonl_writer.py

# Test database
python3 database.py
```

## 📡 API Endpoints

### Health Check
```bash
GET /health
```

### Event Logging

**Log an Event**
```bash
POST /log
Content-Type: application/json

{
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

Event Types:
- session_start
- session_end
- scene_update
- market_update
- event_detected
- recommendation_generated
- user_action
```

**Get Events**
```bash
GET /events?session_id={id}&event_type={type}&ticker={ticker}&limit=100
```

**Count Events**
```bash
GET /events/count?session_id={id}&event_type={type}
```

**Get Log Files Info**
```bash
GET /logs/files
```

### Session Management

**Start Session**
```bash
POST /sessions/start
Content-Type: application/json

{
  "user_id": "dev",
  "tickers_watched": ["AAPL", "TSLA"],
  "notes": "Practice session"
}

Response:
{
  "status": "success",
  "session": {
    "session_id": "session_abc123",
    "user_id": "dev",
    "start_ts": "2025-10-18T14:00:00Z",
    ...
  }
}
```

**End Session**
```bash
POST /sessions/{session_id}/end
Content-Type: application/json

{
  "trades_executed": [
    {
      "ticker": "AAPL",
      "action": "buy",
      "quantity": 10,
      "price": 174.35,
      "timestamp": "2025-10-18T14:23:00Z",
      "detection_method": "screen",
      "followed_recommendation": true
    },
    {
      "ticker": "AAPL",
      "action": "sell",
      "quantity": 5,
      "price": 177.50,
      "timestamp": "2025-10-18T14:45:00Z",
      "detection_method": "manual",
      "followed_recommendation": false
    }
  ],
  "total_pnl": 17.00,
  "rating": 4,
  "summary_text": "Good session, practiced patience"
}
```

**Get Session**
```bash
GET /sessions/{session_id}

Response includes session data and all trades
```

**Get Sessions List**
```bash
GET /sessions?user_id=dev&limit=30&offset=0
```

**Update Session**
```bash
PATCH /sessions/{session_id}
Content-Type: application/json

{
  "recommendations_given": 5,
  "recommendations_followed": 3,
  "rating": 4
}
```

**Submit Session Review**
```bash
POST /sessions/{session_id}/review
Content-Type: application/json

{
  "main_goal": "practice strategy",
  "helpfulness_rating": 4,
  "deviation_reason": "risk management",
  "additional_notes": "Wanted to practice letting winners run"
}
```

**Delete Session**
```bash
DELETE /sessions/{session_id}
```

### Replay

**Replay Session Events**
```bash
GET /replay/{session_id}

Response:
{
  "session_id": "session_abc123",
  "session": {...},
  "event_count": 42,
  "events": [...],
  "trades": [...]
}
```

### Statistics

**Get Statistics**
```bash
GET /stats?user_id=dev

Response:
{
  "user_id": "dev",
  "sessions": {
    "total_sessions": 24,
    "avg_duration": 67.5,
    "total_recommendations": 120,
    "total_followed": 85,
    "avg_pnl": 12.50,
    "avg_rating": 4.2
  },
  "events": {
    "total_count": 1542,
    "log_file_count": 3,
    "total_size_mb": 15.6
  }
}
```

### Maintenance

**Cleanup Old Logs**
```bash
POST /maintenance/cleanup?keep_days=30

Deletes log files older than specified days
```

## 🧪 Testing with curl

```bash
# Start session
curl -X POST http://localhost:5006/sessions/start \
  -H "Content-Type: application/json" \
  -d '{"user_id":"dev","tickers_watched":["AAPL"]}'

# Log an event
curl -X POST http://localhost:5006/log \
  -H "Content-Type: application/json" \
  -d '{
    "session_id":"session_abc123",
    "user_id":"dev",
    "timestamp":"2025-10-18T14:03:12Z",
    "event_type":"recommendation_generated",
    "ticker":"AAPL",
    "data":{"action":"hold"}
  }'

# Get events
curl "http://localhost:5006/events?session_id=session_abc123&limit=10"

# Get statistics
curl "http://localhost:5006/stats?user_id=dev"

# Replay session
curl "http://localhost:5006/replay/session_abc123"
```

## 💾 Database Schema

### sessions table
```sql
CREATE TABLE sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    start_ts TIMESTAMP NOT NULL,
    end_ts TIMESTAMP,
    duration_minutes INTEGER,
    tickers_watched TEXT,          -- JSON array
    trades_executed TEXT,           -- JSON array
    recommendations_given INTEGER DEFAULT 0,
    recommendations_followed INTEGER DEFAULT 0,
    total_pnl REAL,
    rating INTEGER,                 -- 1-5 stars
    summary_text TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### trades table
```sql
CREATE TABLE trades (
    trade_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    ticker TEXT NOT NULL,
    action TEXT NOT NULL,           -- 'buy' or 'sell'
    quantity INTEGER NOT NULL,
    price REAL NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    detection_method TEXT DEFAULT 'manual',  -- 'screen', 'manual', 'api'
    followed_recommendation BOOLEAN,
    notes TEXT,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
);
```

## 📝 JSONL Log Format

Events are stored in daily log files: `logs/events_YYYY-MM-DD.jsonl`

Each line is a JSON object:
```json
{
  "event_id": "evt_abc123456789",
  "session_id": "session_xyz789",
  "user_id": "dev",
  "timestamp": "2025-10-18T14:03:12.123Z",
  "event_type": "recommendation_generated",
  "ticker": "AAPL",
  "data": {
    "action": "hold",
    "confidence": 0.78,
    "reasoning": "Price pulled back 2% but volume is below average..."
  }
}
```

## 🔧 Log Rotation

- Automatic rotation when files reach 100MB
- Rotated files are renamed with timestamp: `events_2025-10-18_143012.jsonl`
- Old logs can be cleaned up via `/maintenance/cleanup` endpoint
- Default retention: 30 days

## 📊 Usage Example

```python
import httpx

client = httpx.Client(base_url="http://localhost:5006")

# Start a session
response = client.post("/sessions/start", json={
    "user_id": "dev",
    "tickers_watched": ["AAPL", "TSLA"]
})
session = response.json()["session"]
session_id = session["session_id"]

# Log events during the session
client.post("/log", json={
    "session_id": session_id,
    "user_id": "dev",
    "timestamp": "2025-10-18T14:03:12Z",
    "event_type": "scene_update",
    "ticker": "AAPL",
    "data": {"price": 174.35}
})

# End the session with trades
client.post(f"/sessions/{session_id}/end", json={
    "trades_executed": [
        {
            "ticker": "AAPL",
            "action": "buy",
            "quantity": 10,
            "price": 174.35,
            "timestamp": "2025-10-18T14:23:00Z"
        }
    ],
    "total_pnl": 17.00,
    "rating": 4
})

# Get session history
sessions = client.get("/sessions?user_id=dev").json()

# Replay a session
replay = client.get(f"/replay/{session_id}").json()
print(f"Session had {replay['event_count']} events")
```

## 🎯 Integration with Other Services

### LangGraph Agent
```python
# Log when agent generates recommendations
async def log_recommendation(session_id, recommendation):
    event = {
        "session_id": session_id,
        "user_id": "dev",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "event_type": "recommendation_generated",
        "ticker": recommendation['ticker'],
        "data": {
            "action": recommendation['recommended_action'],
            "confidence": recommendation['confidence'],
            "short_advice": recommendation['short_advice']
        }
    }
    
    async with httpx.AsyncClient() as client:
        await client.post("http://localhost:5006/log", json=event)
```

### Vision Service
```python
# Log scene updates
async def log_scene_update(session_id, scene):
    event = {
        "session_id": session_id,
        "timestamp": scene['ts'],
        "event_type": "scene_update",
        "ticker": scene['ticker'],
        "data": {
            "price": scene['price'],
            "hover": scene.get('hover')
        }
    }
    
    async with httpx.AsyncClient() as client:
        await client.post("http://localhost:5006/log", json=event)
```

## ✅ Task Completion

- [x] Task 14: Logging Service implementation
- [x] JSONL file operations with rotation
- [x] SQLite database for sessions and trades
- [x] FastAPI service on port 5006
- [x] Event logging endpoints
- [x] Session management (start/end/update)
- [x] Session replay functionality
- [x] Statistics and analytics
- [x] Maintenance endpoints
- [x] Comprehensive test suite
- [x] Documentation

## 🎯 All API Kid Tasks COMPLETE! 

Congratulations! You've completed all assigned tasks:
- ✅ Week 1: Market Tool (yfinance, indicators)
- ✅ Week 1-2: Web Search Tool (DuckDuckGo, sentiment)
- ✅ Week 2: Profile Store (SQLite, memory management)
- ✅ Week 2-3: Logging Service (JSONL, sessions, replay)

**Total: 100% complete!** 🎉

---

## 📝 Notes

- Events are written to JSONL files for efficient append-only logging
- Sessions and trades are stored in SQLite for relational queries
- Log files rotate automatically at 100MB
- All timestamps are UTC with 'Z' suffix
- Session replay combines JSONL events with SQLite session data
- Trades are optional - sessions can be tracked without trade data
- Statistics aggregate data from both JSONL and SQLite

