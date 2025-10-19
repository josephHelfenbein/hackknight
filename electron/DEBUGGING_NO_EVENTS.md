# Debugging: No Events Flowing

## Step-by-Step Debugging

### Step 1: Verify Chrome is Running with Debugging

```bash
lsof -i :9222
```

**Expected:** Should show Chrome process
**If not:** Run `./launch_chrome.sh`

---

### Step 2: Verify Electron WebSocket Server is Running

When you run `npm start`, you should see:
```
[WS] TradingView client connected
```

This appears when ANY client connects (Chrome monitoring script OR test client).

---

### Step 3: Check Chrome DevTools Console

1. In Chrome (with TradingView open), press **F12** or **Cmd+Option+I**
2. Go to **Console** tab
3. Look for these messages:

**✅ Success - You should see:**
```
🚀 TradingView Monitor - Starting via CDP...
✅ Connected to event stream
✅ TradingView Monitor ACTIVE (via CDP)!
📊 Events will be sent to ws://localhost:9312/tradingview
```

**❌ Problem - If you see:**
```
❌ WebSocket error: Error: ...
```
This means the monitoring script CAN'T connect to the Electron WebSocket server.

**❌ Problem - If you see NOTHING:**
The script wasn't injected. Check Electron console for injection errors.

---

### Step 4: Check Electron Console Output

When `npm start` runs, you should see:

```
✅ Chrome debugging active on port 9222!

Found X Chrome targets:
  1. TradingView - Chart
     URL: https://www.tradingview.com/chart/...

💉 Injecting TradingView monitoring script...
✅ Monitor script injected successfully
💡 Check Chrome DevTools Console (F12) for monitoring status
```

---

### Step 5: Manual WebSocket Test

**Terminal 1:** Keep `npm start` running

**Terminal 2:** Run the test client
```bash
cd /Users/juan/Desktop/hackknight/electron
node test_tradingview_client.js
```

**Expected:**
```
✅ Connected to TradingView stream!
👋 Connected to TradingView event stream
```

If you see the hello message, the WebSocket server is working!

---

### Step 6: Check WebSocket Connection Count

In Electron console, count how many times you see:
```
[WS] TradingView client connected
```

**Should see:**
- At least 1 connection (test client)
- Ideally 2 connections (Chrome monitoring script + test client)

**If you only see 1 connection:**
The Chrome monitoring script is NOT connecting to the WebSocket.

---

## Common Problems & Solutions

### Problem: Script Not Injecting

**Symptoms:**
- No console messages in Chrome DevTools
- Electron says "injected successfully" but nothing happens

**Solution:**
```bash
# 1. Close Chrome completely
killall "Google Chrome"

# 2. Restart Chrome
./launch_chrome.sh

# 3. Wait for TradingView to fully load (wait 5-10 seconds)

# 4. Restart Electron
npm start
```

---

### Problem: WebSocket Connection Refused in Chrome

**Symptoms:**
- Chrome console shows: `❌ WebSocket error`
- Error mentions "connection refused" or "ECONNREFUSED"

**Solution:**
1. Make sure `npm start` is running FIRST
2. Then inject the script
3. Check that port 9312 is listening:
   ```bash
   lsof -i :9312
   ```

---

### Problem: Mixed Content (HTTP/HTTPS)

**Symptoms:**
- Chrome console shows: `Mixed Content` error
- WebSocket can't connect due to security policy

**TradingView is HTTPS, but WebSocket is WS (not WSS)**

**This shouldn't be a problem** because:
- We're using `--user-data-dir` which disables some security
- localhost connections are usually allowed

**If it IS a problem:**
The monitoring script would need to connect via a secure WebSocket (WSS), which requires setting up certificates.

---

### Problem: Script Running But Not Sending Events

**Symptoms:**
- Chrome console shows monitoring is active
- Chrome console shows "Connected to event stream"
- But test client receives no events

**Debug:**
1. In Chrome DevTools Console, manually check:
   ```javascript
   window.getTradingViewState()
   ```
   
   Should return a JSON object with ticker, price, etc.

2. If that works, the monitor is running but WebSocket isn't sending.

3. Check if WebSocket is actually open:
   ```javascript
   // In Chrome console, after script runs
   // (The ws variable is in closure, so we can't access it directly)
   // But you should see connection messages
   ```

---

## Manual Injection Test

If CDP injection isn't working, try **manual injection**:

1. Open Chrome to TradingView
2. Open DevTools Console (F12)
3. Copy the ENTIRE contents of `browser_inject.js`
4. Paste into Console and press Enter
5. Look for success messages
6. Check if `node test_tradingview_client.js` now receives events

**If manual injection works but CDP injection doesn't:**
- There's an issue with the CDP injection timing
- Try adding a longer delay before injection

---

## Verify Test Client is Working

Create a simple test to verify the test client can receive messages:

**Terminal 1:** Keep `npm start` running

**Terminal 2:** Test with simulator
```bash
cd /Users/juan/Desktop/hackknight/electron
# Start simulator (sends fake events)
node test_chrome_simulator.js
```

**Terminal 3:** Run test client
```bash
cd /Users/juan/Desktop/hackknight/electron
node test_tradingview_client.js
```

**Expected:** Test client should receive the fake events from simulator.

**If this works:** WebSocket plumbing is fine, problem is with Chrome monitoring script.

**If this doesn't work:** WebSocket broadcasting has a bug.

---

## Nuclear Option: Full Reset

```bash
# 1. Kill everything
killall "Google Chrome"
killall node

# 2. Clear Chrome profile
rm -rf ~/.chrome-trading-profile

# 3. Restart from scratch
./launch_chrome.sh
# Log into TradingView
# Wait for page to fully load

# 4. In another terminal
npm start

# 5. Check Chrome console immediately (F12)
# Should see injection messages within 2-3 seconds

# 6. In third terminal
node test_tradingview_client.js
```

---

## Success Checklist

Run through this checklist:

- [ ] `lsof -i :9222` shows Chrome
- [ ] `lsof -i :9312` shows node (Electron)
- [ ] Chrome DevTools Console shows "TradingView Monitor ACTIVE"
- [ ] Chrome DevTools Console shows "Connected to event stream"
- [ ] Electron console shows "Monitor script injected successfully"
- [ ] Electron console shows "[WS] TradingView client connected" (at least once)
- [ ] `node test_tradingview_client.js` shows "Connected to TradingView stream!"
- [ ] Test client receives "hello" message
- [ ] Test client receives events (trading_state, etc.)

If all checked ✅ = System working!

If some are ❌ = Use this guide to debug which step is failing.
