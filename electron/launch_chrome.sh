#!/bin/bash
# Launch Chrome with remote debugging enabled for TradingView monitoring
# Uses a persistent test profile at ~/.chrome-trading-profile

PROFILE_DIR="$HOME/.chrome-trading-profile"

echo "🚀 Launching Chrome with remote debugging..."
echo "   Port: 9222"
echo "   Profile: $PROFILE_DIR"
echo ""

# Create profile directory if it doesn't exist
if [ ! -d "$PROFILE_DIR" ]; then
    echo "📁 Creating new Chrome profile for trading..."
    echo "   This profile will persist between sessions"
    echo "   You can log into TradingView and it will stay logged in"
    mkdir -p "$PROFILE_DIR"
    echo ""
fi

# Check if port is already in use
if lsof -i :9222 > /dev/null 2>&1; then
    echo "✅ Chrome debugging already running on port 9222"
    echo ""
    exit 0
fi

echo "Starting Chrome with persistent profile..."
echo ""

# Launch Chrome with persistent profile and CSP disabled for localhost WebSocket
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
  --remote-debugging-port=9222 \
  --user-data-dir="$PROFILE_DIR" \
  --disable-web-security \
  --disable-features=IsolateOrigins,site-per-process \
  https://www.tradingview.com/chart/ &

CHROME_PID=$!

echo "Chrome started (PID: $CHROME_PID)"
echo ""
echo "⏳ Waiting for debugging port to become available..."

# Wait up to 10 seconds for port to open
for i in {1..10}; do
    if lsof -i :9222 > /dev/null 2>&1; then
        echo "✅ Chrome debugging active on port 9222!"
        echo ""
        if [ ! -f "$PROFILE_DIR/.logged-in" ]; then
            echo "ℹ️  First time setup:"
            echo "   1. Log into TradingView in the Chrome window"
            echo "   2. Navigate to a trading chart"
            echo "   3. Your login will be saved for future sessions"
            echo ""
        fi
        echo "You can now run: npm start"
        echo ""
        exit 0
    fi
    echo "   Checking... ($i/10)"
    sleep 1
done

echo ""
echo "❌ Chrome debugging port did not become available"
echo "   Chrome may have failed to start with debugging enabled"
echo ""
echo "Troubleshooting:"
echo "  1. Try closing ALL Chrome windows and running this again"
echo "  2. Check if another process is using port 9222:"
echo "     lsof -i :9222"
echo ""
exit 1
