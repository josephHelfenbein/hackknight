// Test client for TradingView event stream
// Connects to ws://localhost:9312/tradingview

const WebSocket = require('ws');

const TRADINGVIEW_PORT = 9312;
let eventCount = 0;

console.log('🔌 Connecting to TradingView stream at ws://localhost:' + TRADINGVIEW_PORT + '/tradingview');

const ws = new WebSocket('ws://localhost:' + TRADINGVIEW_PORT + '/tradingview');

ws.on('open', () => {
	console.log('✅ Connected to TradingView stream!');
	console.log('📡 Monitoring TradingView...\n');
});

ws.on('message', (data) => {
	try {
		const event = JSON.parse(data.toString());
		eventCount++;

		if (event.type === 'hello') {
			console.log('👋', event.message);
			console.log('');
			return;
		}

		if (event.type === 'cursor') {
			// Don't log cursor updates (too noisy)
			return;
		}

		if (event.type === 'trading_state') {
			console.log('\n📊 ========================================');
			console.log('TICKER:');
			console.log('  symbol:', event.ticker.symbol);
			console.log('  company:', event.ticker.company);
			console.log('  last_update:', event.ticker.last_update);
			
			console.log('\nINTERACTION:');
			console.log('  Initial Buttons:');
			console.log('    buy_button_hover_ms:', event.interaction.buy_button_hover_ms);
			console.log('    buy_button_clicked:', event.interaction.buy_button_clicked);
			console.log('    currently_hovering_buy:', event.interaction.currently_hovering_buy);
			console.log('    sell_button_hover_ms:', event.interaction.sell_button_hover_ms);
			console.log('    sell_button_clicked:', event.interaction.sell_button_clicked);
			console.log('    currently_hovering_sell:', event.interaction.currently_hovering_sell);
			
			console.log('  Confirmation Buttons:');
			console.log('    confirm_buy_button_hover_ms:', event.interaction.confirm_buy_button_hover_ms);
			console.log('    confirm_buy_button_clicked:', event.interaction.confirm_buy_button_clicked);
			console.log('    currently_hovering_confirm_buy:', event.interaction.currently_hovering_confirm_buy);
			console.log('    confirm_sell_button_hover_ms:', event.interaction.confirm_sell_button_hover_ms);
			console.log('    confirm_sell_button_clicked:', event.interaction.confirm_sell_button_clicked);
			console.log('    currently_hovering_confirm_sell:', event.interaction.currently_hovering_confirm_sell);
			
			console.log('  Chart Canvas:');
			console.log('    chart_canvas_hover_ms:', event.interaction.chart_canvas_hover_ms);
			console.log('    chart_canvas_clicked:', event.interaction.chart_canvas_clicked);
			console.log('    currently_hovering_chart:', event.interaction.currently_hovering_chart);
			
			console.log('  Trade Toast:');
			console.log('    appeared:', event.interaction.trade_toast.appeared);
			console.log('    timestamp:', event.interaction.trade_toast.timestamp);
			console.log('    text:', event.interaction.trade_toast.text);
			console.log('========================================\n');
			
			return;
		}

		if (event.type === 'hover_update') {
			if (event.isEnter && event.hover) {
				const h = event.hover;
				console.log('\n👆 Hovering:', h.tag + (h.id ? '#' + h.id : ''),
				            h.classes.length > 0 ? '.' + h.classes.slice(0, 2).join('.') : '',
				            h.text ? `"${h.text.substring(0, 40)}..."` : '');
			}
			return;
		}

		if (event.type === 'data_update') {
			if (event.ticker?.changed) {
				console.log('\n🏷️  Ticker Changed:', event.ticker.symbol);
			}
			if (event.price?.changed) {
				console.log('\n💰 Price Changed:', event.price.price);
			}
			return;
		}

		if (event.type === 'interaction') {
			console.log('\n🖱️  Interaction:', event.action, 
			            event.duration > 0 ? `(${event.duration}ms)` : '');
			return;
		}

		if (event.type === 'trade_confirmed') {
			console.log('\n🎉 TRADE CONFIRMED!');
			console.log('   Type:', event.trade.type ? event.trade.type.toUpperCase() : 'UNKNOWN');
			console.log('   Time:', new Date(event.trade.timestamp).toLocaleTimeString());
			console.log('   Toast:', event.trade.toastText?.substring(0, 100));
			console.log('');
			return;
		}

	} catch (error) {
		console.error('❌ Error parsing event:', error);
	}
});

ws.on('error', (error) => {
	console.error('❌ WebSocket error:', error.message);
});

ws.on('close', () => {
	console.log('\n🔌 Disconnected from TradingView stream');
	console.log(`📊 Total events: ${eventCount}`);
	process.exit(0);
});

// Handle Ctrl+C
process.on('SIGINT', () => {
	console.log('\n\n🛑 Shutting down test client...\n');
	ws.close();
});
