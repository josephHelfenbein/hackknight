#!/usr/bin/env node
// Manual test to simulate Chrome monitoring script sending events

const WebSocket = require('ws');

const TRADINGVIEW_PORT = 9312;

console.log('🧪 Manual WebSocket Test - Simulating Chrome monitoring script\n');
console.log('Connecting to ws://localhost:' + TRADINGVIEW_PORT + '/tradingview as Chrome would...\n');

const chromeSimulator = new WebSocket('ws://localhost:' + TRADINGVIEW_PORT + '/tradingview');

chromeSimulator.on('open', () => {
	console.log('✅ Connected as "Chrome monitoring script"');
	console.log('📤 Sending test events...\n');

	// Send a test trading_state event
	const testEvent = {
		type: 'trading_state',
		timestamp: Date.now(),
		cursor: { x: 100, y: 200 },
		ticker: { symbol: 'BTCUSD', last_update: Date.now() },
		price: { value: '42,150.50', last_update: Date.now() },
		interaction: {
			buy_button_hover_ms: 1500,
			sell_button_hover_ms: 500,
			buy_button_clicked: false,
			sell_button_clicked: false,
			currently_hovering_buy: false,
			currently_hovering_sell: false
		},
		last_trade: { type: null, confirmed_at: 0 },
		hover: { current: null, recent_history: [] }
	};

	// Send event every second
	setInterval(() => {
		testEvent.timestamp = Date.now();
		testEvent.ticker.last_update = Date.now();
		chromeSimulator.send(JSON.stringify(testEvent));
		console.log('📤 Sent trading_state event');
	}, 1000);
});

chromeSimulator.on('message', (data) => {
	const msg = JSON.parse(data.toString());
	if (msg.type === 'hello') {
		console.log('👋 Received hello from server:', msg.message);
		console.log('');
	}
});

chromeSimulator.on('error', (error) => {
	console.error('❌ WebSocket error:', error.message);
});

chromeSimulator.on('close', () => {
	console.log('\n🔌 Disconnected from server');
	process.exit(0);
});

// Handle Ctrl+C
process.on('SIGINT', () => {
	console.log('\n\n🛑 Shutting down simulator...\n');
	chromeSimulator.close();
});

console.log('💡 Now run "node test_tradingview_client.js" in another terminal');
console.log('💡 You should see the test events flowing!\n');
