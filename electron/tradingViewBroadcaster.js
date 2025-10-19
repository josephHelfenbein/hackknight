// TradingView Event Broadcaster
// Manages WebSocket connections and broadcasts TradingView-specific events

const { screen } = require('electron');
const fs = require('fs');
const path = require('path');

class TradingViewBroadcaster {
	constructor() {
		this.clients = new Set();
		this.isActive = false;
		this.cursorTicker = null;
		this.targetWindow = null;
		this.lastState = null;
	}

	// Add WebSocket client
	addClient(socket) {
		this.clients.add(socket);
		console.log('[TradingView Broadcaster] Client connected, total:', this.clients.size);

		socket.send(JSON.stringify({
			type: 'hello',
			message: 'TradingView event stream connected',
			timestamp: Date.now()
		}));
	}

	// Remove WebSocket client
	removeClient(socket) {
		this.clients.delete(socket);
		console.log('[TradingView Broadcaster] Client disconnected, total:', this.clients.size);

		if (this.clients.size === 0) {
			this.stop();
		}
	}

	// Broadcast message to all clients
	broadcast(payload) {
		const message = JSON.stringify(payload);
		this.clients.forEach((client) => {
			if (client.readyState === 1) { // WebSocket.OPEN
				client.send(message);
			}
		});
	}

	// Get cursor position
	getCursorPosition() {
		try {
			const cursorPoint = screen.getCursorScreenPoint();
			return { x: cursorPoint.x, y: cursorPoint.y };
		} catch (error) {
			return { x: 0, y: 0 };
		}
	}

	// Start cursor tracking at 60Hz
	startCursorTracking() {
		if (this.cursorTicker) return;

		this.cursorTicker = setInterval(() => {
			const cursor = this.getCursorPosition();
			this.broadcast({
				type: 'cursor',
				cursor: cursor,
				timestamp: Date.now()
			});
		}, Math.round(1000 / 60)); // 60Hz
	}

	// Stop cursor tracking
	stopCursorTracking() {
		if (this.cursorTicker) {
			clearInterval(this.cursorTicker);
			this.cursorTicker = null;
		}
	}

	// Inject TradingView monitor script
	async injectMonitorScript(browserWindow) {
		this.targetWindow = browserWindow;

		const monitorScript = fs.readFileSync(
			path.join(__dirname, 'tradingViewMonitor.js'),
			'utf-8'
		);

		await browserWindow.webContents.executeJavaScript(`
			${monitorScript}

			// Create monitor instance
			const tvMonitor = new TradingViewMonitor();

			// Setup callbacks
			tvMonitor.onDataUpdate = (data) => {
				if (window.electronAPI?.sendTradingViewEvent) {
					window.electronAPI.sendTradingViewEvent({
						type: 'data_update',
						ticker: data.ticker,
						price: data.price,
						timestamp: data.timestamp
					});
				}
			};

			tvMonitor.onInteractionUpdate = (action, duration) => {
				if (window.electronAPI?.sendTradingViewEvent) {
					window.electronAPI.sendTradingViewEvent({
						type: 'interaction',
						action: action,
						duration: duration,
						timestamp: Date.now()
					});
				}
			};

			tvMonitor.onTradeConfirmed = (trade) => {
				if (window.electronAPI?.sendTradingViewEvent) {
					window.electronAPI.sendTradingViewEvent({
						type: 'trade_confirmed',
						trade: trade,
						timestamp: Date.now()
					});
				}
			};

			tvMonitor.onHoverUpdate = (hoverInfo, isEnter) => {
				if (window.electronAPI?.sendTradingViewEvent) {
					window.electronAPI.sendTradingViewEvent({
						type: 'hover_update',
						hover: hoverInfo,
						isEnter: isEnter,
						timestamp: Date.now()
					});
				}
			};

			// Start monitoring
			tvMonitor.start();

			// Also expose method to get current state
			window.getTradingViewState = () => tvMonitor.getStateSnapshot();

			console.log('[TradingView Monitor] Injected and started');
			true;
		`);

		console.log('[TradingView Broadcaster] Monitor script injected');

		// Poll for state snapshots every second and broadcast
		this.statePollInterval = setInterval(async () => {
			try {
				const state = await browserWindow.webContents.executeJavaScript(
					'window.getTradingViewState ? window.getTradingViewState() : null'
				);
				
				if (state) {
					// Add cursor to state
					state.cursor = this.getCursorPosition();
					
					// Only broadcast if state changed
					const stateStr = JSON.stringify(state);
					if (stateStr !== this.lastState) {
						this.lastState = stateStr;
						this.broadcast(state);
					}
				}
			} catch (error) {
				console.error('[TradingView Broadcaster] Error getting state:', error);
			}
		}, 1000); // Send full state every 1 second
	}

	// Handle events from renderer
	handleEvent(event) {
		// Add cursor position
		event.cursor = this.getCursorPosition();
		this.broadcast(event);
	}

	// Start broadcaster
	async start(browserWindow) {
		if (this.isActive) {
			return { ok: true, message: 'Already active' };
		}

		console.log('[TradingView Broadcaster] Starting...');

		this.startCursorTracking();

		if (browserWindow) {
			await this.injectMonitorScript(browserWindow);
		}

		this.isActive = true;

		return {
			ok: true,
			message: 'TradingView broadcaster started'
		};
	}

	// Stop broadcaster
	stop() {
		if (!this.isActive) {
			return { ok: true, message: 'Not active' };
		}

		this.stopCursorTracking();
		
		if (this.statePollInterval) {
			clearInterval(this.statePollInterval);
			this.statePollInterval = null;
		}

		this.isActive = false;
		this.lastState = null;

		console.log('[TradingView Broadcaster] Stopped');
		return { ok: true, message: 'Stopped' };
	}
}

module.exports = TradingViewBroadcaster;
