// Chrome DevTools Protocol (CDP) connector
// Connects to Chrome running with --remote-debugging-port and injects TradingView monitor

const CDP = require('chrome-remote-interface');
const fs = require('fs');
const path = require('path');

class ChromeCDPConnector {
	constructor() {
		this.client = null;
		this.targetId = null;
		this.isConnected = false;
		this.monitoringActive = false;
		this.eventPollInterval = null;
		this.wsClients = new Set();
	}

	/**
	 * Add WebSocket client to receive relayed events
	 */
	addClient(client) {
		this.wsClients.add(client);
		console.log(`[CDP] WebSocket client added (total: ${this.wsClients.size})`);
	}

	/**
	 * Remove WebSocket client
	 */
	removeClient(client) {
		this.wsClients.delete(client);
		console.log(`[CDP] WebSocket client removed (total: ${this.wsClients.size})`);
	}

	/**
	 * Broadcast event to all connected WebSocket clients
	 */
	broadcastEvent(event) {
		const message = JSON.stringify(event);
		this.wsClients.forEach((client) => {
			if (client.readyState === 1) { // WebSocket.OPEN
				client.send(message);
			}
		});
	}

	/**
	 * Connect to Chrome CDP and find TradingView tab
	 * @param {number} port - Chrome debugging port (default: 9222)
	 */
	async connect(port = 9222) {
		try {
			console.log(`[CDP] Connecting to Chrome on port ${port}...`);

			// List all targets (tabs)
			const targets = await CDP.List({ port });
			console.log(`[CDP] Found ${targets.length} Chrome tabs`);

			// Find TradingView tab
			const tradingViewTab = targets.find(target => 
				target.url && target.url.includes('tradingview.com')
			);

			if (!tradingViewTab) {
				throw new Error('TradingView tab not found. Please open TradingView in Chrome first.');
			}

			console.log(`[CDP] Found TradingView tab: ${tradingViewTab.title}`);
			this.targetId = tradingViewTab.id;

			// Connect to the specific tab
			this.client = await CDP({ target: this.targetId, port });
			console.log('[CDP] Connected to TradingView tab');

			// Enable Runtime domain
			await this.client.Runtime.enable();
			console.log('[CDP] Runtime enabled');

			// Enable Console domain to see script logs
			await this.client.Console.enable();
			this.client.Console.messageAdded((params) => {
				const msg = params.message;
				if (msg.text && (msg.text.includes('TradingView Monitor') || msg.text.includes('event stream'))) {
					console.log(`[Chrome Console] ${msg.text}`);
				}
			});

			this.isConnected = true;
			return true;

		} catch (error) {
			console.error('[CDP] Connection failed:', error.message);
			
			if (error.code === 'ECONNREFUSED') {
				console.error('\n⚠️  Chrome is not running with remote debugging enabled!');
				console.error('Start Chrome with:');
				console.error('  /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome \\');
				console.error('    --remote-debugging-port=9222 \\');
				console.error('    --user-data-dir=/tmp/chrome-debug \\');
				console.error('    https://www.tradingview.com/chart/\n');
			}
			
			return false;
		}
	}

	/**
	 * Inject TradingView monitoring script into the page
	 */
	async injectMonitorScript() {
		if (!this.isConnected) {
			throw new Error('Not connected to Chrome. Call connect() first.');
		}

		try {
			console.log('[CDP] Injecting TradingView monitor script...');

			// Read the monitor script
			const monitorScriptPath = path.join(__dirname, 'tradingViewMonitor.js');
			const monitorScript = fs.readFileSync(monitorScriptPath, 'utf8');

			// Create the injection wrapper using CDP event relay instead of WebSocket
			const injectionScript = `
(function() {
	console.log('🚀 TradingView Monitor - Starting via CDP (Event Relay Mode)...');

	// Store events in a queue that CDP can read
	window.__tradingViewEvents = [];
	window.__tradingViewEventQueue = [];
	
	function queueEvent(event) {
		window.__tradingViewEventQueue.push(event);
		// Keep only last 100 events to prevent memory issues
		if (window.__tradingViewEventQueue.length > 100) {
			window.__tradingViewEventQueue.shift();
		}
	}

	// Embed TradingView Monitor class
	${monitorScript}

	// Create monitor instance
	const monitor = new TradingViewMonitor();

	// Setup callbacks to queue events (CDP will poll these)
	monitor.onDataUpdate = (data) => queueEvent({ type: 'data_update', ...data });
	monitor.onInteractionUpdate = (action, duration) => queueEvent({ type: 'interaction', action, duration, timestamp: Date.now() });
	monitor.onTradeConfirmed = (trade) => queueEvent({ type: 'trade_confirmed', trade, timestamp: Date.now() });
	monitor.onHoverUpdate = (hoverInfo, isEnter) => queueEvent({ type: 'hover_update', hover: hoverInfo, isEnter, timestamp: Date.now() });

	// Expose functions for CDP to call
	window.getTradingViewState = () => monitor.getStateSnapshot();
	window.getTradingViewEvents = () => {
		const events = [...window.__tradingViewEventQueue];
		window.__tradingViewEventQueue = []; // Clear queue after reading
		return events;
	};

	// Start monitoring
	monitor.start();

	console.log('✅ TradingView Monitor ACTIVE (CDP Event Relay Mode)!');
	console.log('📊 Events will be polled via CDP and relayed to WebSocket server');
})();
`;

			// Execute the script in the page context
			const result = await this.client.Runtime.evaluate({
				expression: injectionScript,
				returnByValue: false,
				awaitPromise: false
			});

			if (result.exceptionDetails) {
				console.error('[CDP] Script injection failed:', result.exceptionDetails);
				throw new Error('Failed to inject monitoring script');
			}

			console.log('[CDP] ✅ Monitor script injected successfully');
			console.log('[CDP] 💡 Using CDP event relay (bypasses CSP restrictions)');
			this.monitoringActive = true;
			
			// Start polling for events
			this.startEventPolling();
			
			return true;

		} catch (error) {
			console.error('[CDP] Injection failed:', error);
			return false;
		}
	}

	/**
	 * Start polling for events from Chrome page
	 */
	startEventPolling() {
		if (this.eventPollInterval) {
			return;
		}

		console.log('[CDP] Starting event polling...');

		// Poll for state snapshots every second
		this.eventPollInterval = setInterval(async () => {
			try {
				// Get state snapshot
				const stateResult = await this.client.Runtime.evaluate({
					expression: 'window.getTradingViewState ? window.getTradingViewState() : null',
					returnByValue: true
				});

				if (stateResult.result.value) {
					this.broadcastEvent(stateResult.result.value);
				}

				// Get queued events
				const eventsResult = await this.client.Runtime.evaluate({
					expression: 'window.getTradingViewEvents ? window.getTradingViewEvents() : []',
					returnByValue: true
				});

				if (eventsResult.result.value && Array.isArray(eventsResult.result.value)) {
					eventsResult.result.value.forEach(event => {
						this.broadcastEvent(event);
					});
				}

			} catch (error) {
				console.error('[CDP] Event polling error:', error.message);
			}
		}, 1000);

		console.log('[CDP] Event polling active (1 Hz state snapshots)');
	}

	/**
	 * Stop polling for events
	 */
	stopEventPolling() {
		if (this.eventPollInterval) {
			clearInterval(this.eventPollInterval);
			this.eventPollInterval = null;
			console.log('[CDP] Event polling stopped');
		}
	}

	/**
	 * Get state snapshot from the page
	 */
	async getStateSnapshot() {
		if (!this.isConnected) {
			throw new Error('Not connected to Chrome');
		}

		try {
			const result = await this.client.Runtime.evaluate({
				expression: 'window.getTradingViewState ? window.getTradingViewState() : null',
				returnByValue: true
			});

			return result.result.value;
		} catch (error) {
			console.error('[CDP] Failed to get state:', error);
			return null;
		}
	}

	/**
	 * Stop monitoring and disconnect
	 */
	async disconnect() {
		this.stopEventPolling();
		
		if (this.client) {
			try {
				// Try to stop the monitor
				await this.client.Runtime.evaluate({
					expression: 'if (window.monitor) { window.monitor.stop(); }',
					returnByValue: false
				});
			} catch (error) {
				// Ignore errors during cleanup
			}

			await this.client.close();
			this.client = null;
			this.isConnected = false;
			this.monitoringActive = false;
			console.log('[CDP] Disconnected');
		}
	}

	/**
	 * Check if Chrome is running with debugging enabled
	 * @param {number} port - Chrome debugging port
	 */
	static async checkChromeDebugger(port = 9222) {
		try {
			const targets = await CDP.List({ port });
			console.log(`[CDP] Chrome debugging check: found ${targets.length} targets`);
			return targets.length > 0;
		} catch (error) {
			console.log(`[CDP] Chrome debugging check failed: ${error.code || error.message}`);
			return false;
		}
	}

	/**
	 * List all available Chrome targets for debugging
	 * @param {number} port - Chrome debugging port
	 */
	static async listTargets(port = 9222) {
		try {
			const targets = await CDP.List({ port });
			console.log(`\n[CDP] Found ${targets.length} Chrome targets:`);
			targets.forEach((target, index) => {
				console.log(`  ${index + 1}. ${target.title || 'Untitled'}`);
				console.log(`     URL: ${target.url}`);
				console.log(`     Type: ${target.type}`);
			});
			return targets;
		} catch (error) {
			console.error(`[CDP] Failed to list targets:`, error.message);
			return [];
		}
	}
}

module.exports = ChromeCDPConnector;
