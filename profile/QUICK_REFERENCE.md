# Profile Store - Quick Reference

## 🚀 Start Server
```bash
cd /Users/evandabest/projects/hackknight/profile
python3 store.py
```

## 🧪 Run Tests
```bash
# Test database
python3 database.py

# Test API (server must be running)
python3 test_api.py

# Test profile tool
cd ..
python3 -m langgraph.tools.profile_store
```

## 📡 Common API Calls

### Get Profile
```bash
curl http://localhost:5005/profile?user_id=dev | python3 -m json.tool
```

### Update Profile
```bash
curl -X POST http://localhost:5005/profile?user_id=dev \
  -H "Content-Type: application/json" \
  -d '{"strategy":"breakout","max_position_pct":5.0}'
```

### Add Memory
```bash
curl -X POST http://localhost:5005/memory \
  -H "Content-Type: application/json" \
  -d '{
    "user_id":"dev",
    "category":"trading_style",
    "fact":"Prefers breakout entries with volume confirmation"
  }'
```

### Get Memory
```bash
curl http://localhost:5005/memory?user_id=dev | python3 -m json.tool
```

### Get Memory Stats
```bash
curl http://localhost:5005/memory/stats?user_id=dev | python3 -m json.tool
```

### Clear Memory
```bash
curl -X POST http://localhost:5005/memory/clear?user_id=dev
```

## 🐍 Python Usage

```python
from langgraph.tools import get_profile_sync

# Get profile
profile = get_profile_sync("dev")
print(f"Strategy: {profile['strategy']}")
print(f"Memory: {len(profile['memory_items'])} items")

# Or use httpx directly
import httpx
response = httpx.get("http://localhost:5005/profile?user_id=dev")
profile = response.json()
```

## 📊 Memory Categories

- `trading_style` - How user prefers to trade
- `risk_preferences` - Risk management behaviors
- `behavioral_patterns` - Observed trading patterns
- `favorite_tickers` - Frequently traded stocks

## ✅ All Working!

Week 2 Profile Store - COMPLETE ✓

