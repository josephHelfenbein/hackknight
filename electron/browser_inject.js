
// TradingView Browser Monitor
// Paste this entire script into Chrome DevTools Console on TradingView

(function() {
	console.log('🚀 TradingView Monitor - Starting...');

	const WEBSOCKET_URL = 'ws://localhost:9312/tradingview';
	let ws = null;

	function connectWebSocket() {
		ws = new WebSocket(WEBSOCKET_URL);
		ws.onopen = () => console.log('✅ Connected to event stream');
		ws.onerror = (err) => console.error('❌ WebSocket error:', err);
		ws.onclose = () => {
			console.log('🔌 Disconnected, reconnecting...');
			setTimeout(connectWebSocket, 2000);
		};
	}

	function sendEvent(event) {
		if (ws && ws.readyState === WebSocket.OPEN) {
			ws.send(JSON.stringify(event));
		}
	}

	// Embed TradingView Monitor
	// TradingView-specific DOM monitor
// Tracks ticker, price, buy/sell interactions, and trade confirmations

class TradingViewMonitor {
	constructor() {
		// Selectors for TradingView elements
		this.selectors = {
			ticker: '.title-l31H9iuA.accessible-l31H9iuA',
			price: '.buttonText-hw_3o_pb',
			buyButton: '.buyButton-hw_3o_pb',
			sellButton: '.sellButton-hw_3o_pb',
			toastList: '.toastList-Hvz5Irky'
		};

		// State tracking
		this.state = {
			ticker: { symbol: null, lastUpdate: 0 },
			price: { value: null, lastUpdate: 0 },
			buyButton: { hoverStart: null, totalHoverMs: 0, clicked: false, clickTime: 0 },
			sellButton: { hoverStart: null, totalHoverMs: 0, clicked: false, clickTime: 0 },
			lastTrade: null, // 'buy', 'sell', or null
			tradeConfirmedTime: 0,
			currentHover: null // Track currently hovered element
		};

		this.observers = [];
		this.isActive = false;
		this.hoverHistory = []; // Keep track of recent hovers
		this.maxHoverHistory = 50; // Keep last 50 hovers
	}

	// Extract ticker symbol
	extractTicker() {
		const element = document.querySelector(this.selectors.ticker);
		if (!element) return null;

		const symbol = element.textContent?.trim();
		if (symbol && symbol !== this.state.ticker.symbol) {
			// RESET all interaction state when ticker changes!
			this.resetInteractionState();
			
			this.state.ticker.symbol = symbol;
			this.state.ticker.lastUpdate = Date.now();
			return { changed: true, symbol };
		}
		return { changed: false, symbol };
	}

	// Reset all interaction state (called on ticker change)
	resetInteractionState() {
		console.log('[TradingView Monitor] Resetting interaction state due to ticker change');
		
		this.state.buyButton = {
			hoverStart: null,
			totalHoverMs: 0,
			clicked: false,
			clickTime: 0
		};
		
		this.state.sellButton = {
			hoverStart: null,
			totalHoverMs: 0,
			clicked: false,
			clickTime: 0
		};
		
		this.state.lastTrade = null;
		this.state.tradeConfirmedTime = 0;
	}

	// Extract price
	extractPrice() {
		const element = document.querySelector(this.selectors.price);
		if (!element) return null;

		const price = element.textContent?.trim();
		if (price && price !== this.state.price.value) {
			this.state.price.value = price;
			this.state.price.lastUpdate = Date.now();
			return { changed: true, price };
		}
		return { changed: false, price };
	}

	// Setup hover tracking for buy/sell buttons
	setupButtonTracking() {
		const buyButton = document.querySelector(this.selectors.buyButton);
		const sellButton = document.querySelector(this.selectors.sellButton);

		if (buyButton) {
			// Hover tracking
			buyButton.addEventListener('mouseenter', () => {
				this.state.buyButton.hoverStart = Date.now();
			});

			buyButton.addEventListener('mouseleave', () => {
				if (this.state.buyButton.hoverStart) {
					const duration = Date.now() - this.state.buyButton.hoverStart;
					this.state.buyButton.totalHoverMs += duration;
					this.state.buyButton.hoverStart = null;
					this.onInteractionUpdate('buy_hover', duration);
				}
			});

			// Click tracking with auto-expire after 10 seconds
			buyButton.addEventListener('click', () => {
				this.state.buyButton.clicked = true;
				this.state.buyButton.clickTime = Date.now();
				this.onInteractionUpdate('buy_click', 0);
				
				// Auto-expire click state after 10 seconds if no trade confirmation
				setTimeout(() => {
					if (this.state.buyButton.clicked && Date.now() - this.state.buyButton.clickTime > 9000) {
						this.state.buyButton.clicked = false;
						console.log('[TradingView Monitor] Buy click expired (no trade)');
					}
				}, 10000);
			});
		}

		if (sellButton) {
			// Hover tracking
			sellButton.addEventListener('mouseenter', () => {
				this.state.sellButton.hoverStart = Date.now();
			});

			sellButton.addEventListener('mouseleave', () => {
				if (this.state.sellButton.hoverStart) {
					const duration = Date.now() - this.state.sellButton.hoverStart;
					this.state.sellButton.totalHoverMs += duration;
					this.state.sellButton.hoverStart = null;
					this.onInteractionUpdate('sell_hover', duration);
				}
			});

			// Click tracking with auto-expire after 10 seconds
			sellButton.addEventListener('click', () => {
				this.state.sellButton.clicked = true;
				this.state.sellButton.clickTime = Date.now();
				this.onInteractionUpdate('sell_click', 0);
				
				// Auto-expire click state after 10 seconds if no trade confirmation
				setTimeout(() => {
					if (this.state.sellButton.clicked && Date.now() - this.state.sellButton.clickTime > 9000) {
						this.state.sellButton.clicked = false;
						console.log('[TradingView Monitor] Sell click expired (no trade)');
					}
				}, 10000);
			});
		}
	}

	// Setup global hover tracking for ALL elements
	setupGlobalHoverTracking() {
		let lastHoveredElement = null;
		let hoverStartTime = null;

		document.addEventListener('mouseover', (event) => {
			const element = event.target;
			
			// Skip if same element
			if (element === lastHoveredElement) {
				return;
			}

			// Record hover exit for previous element
			if (lastHoveredElement && hoverStartTime) {
				const duration = Date.now() - hoverStartTime;
				this.recordHover(lastHoveredElement, duration, false);
			}

			// Record hover enter for new element
			lastHoveredElement = element;
			hoverStartTime = Date.now();
			
			const hoverInfo = this.extractHoverInfo(element);
			this.state.currentHover = hoverInfo;
			this.recordHover(element, 0, true);
			this.onHoverUpdate(hoverInfo, true);
		});

		document.addEventListener('mouseleave', () => {
			if (lastHoveredElement && hoverStartTime) {
				const duration = Date.now() - hoverStartTime;
				this.recordHover(lastHoveredElement, duration, false);
				this.onHoverUpdate(null, false);
			}
			lastHoveredElement = null;
			hoverStartTime = null;
			this.state.currentHover = null;
		});
	}

	// Extract hover information from an element
	extractHoverInfo(element) {
		return {
			tag: element.tagName.toLowerCase(),
			id: element.id || null,
			classes: Array.from(element.classList),
			text: element.textContent?.trim().substring(0, 100) || null,
			attributes: this.getRelevantHoverAttributes(element),
			position: {
				x: Math.round(element.getBoundingClientRect().x),
				y: Math.round(element.getBoundingClientRect().y),
				width: Math.round(element.getBoundingClientRect().width),
				height: Math.round(element.getBoundingClientRect().height)
			},
			timestamp: Date.now()
		};
	}

	// Get relevant attributes for hover tracking
	getRelevantHoverAttributes(element) {
		const attrs = {};
		for (const attr of element.attributes) {
			if (attr.name.startsWith('data-') || 
			    attr.name === 'aria-label' ||
			    attr.name === 'title' ||
			    attr.name === 'role' ||
			    attr.name === 'type') {
				attrs[attr.name] = attr.value;
			}
		}
		return attrs;
	}

	// Record hover in history
	recordHover(element, duration, isEnter) {
		const hoverRecord = {
			...this.extractHoverInfo(element),
			duration: duration,
			entered: isEnter ? Date.now() : null,
			exited: isEnter ? null : Date.now()
		};

		this.hoverHistory.unshift(hoverRecord);

		// Keep only last N hovers
		if (this.hoverHistory.length > this.maxHoverHistory) {
			this.hoverHistory.pop();
		}
	}

	// Monitor toast list for trade confirmations
	setupToastMonitor() {
		const toastList = document.querySelector(this.selectors.toastList);
		if (!toastList) {
			console.warn('[TradingView Monitor] Toast list not found');
			return;
		}

		const observer = new MutationObserver((mutations) => {
			for (const mutation of mutations) {
				if (mutation.addedNodes.length > 0) {
					// New toast appeared = trade confirmed!
					const toast = mutation.addedNodes[0];
					const toastText = toast?.textContent?.toLowerCase() || '';

					// Determine if it was a buy or sell based on recent clicks
					let tradeType = null;
					const now = Date.now();
					const recentBuyClick = this.state.buyButton.clicked && (now - this.state.buyButton.clickTime < 5000);
					const recentSellClick = this.state.sellButton.clicked && (now - this.state.sellButton.clickTime < 5000);

					if (recentBuyClick) {
						tradeType = 'buy';
					} else if (recentSellClick) {
						tradeType = 'sell';
					} else {
						// Try to infer from toast text
						if (toastText.includes('buy') || toastText.includes('bought')) {
							tradeType = 'buy';
						} else if (toastText.includes('sell') || toastText.includes('sold')) {
							tradeType = 'sell';
						}
					}

					this.state.lastTrade = tradeType;
					this.state.tradeConfirmedTime = now;

					this.onTradeConfirmed({
						type: tradeType,
						timestamp: now,
						toastText: toastText
					});

					// Reset click states after trade
					this.state.buyButton.clicked = false;
					this.state.sellButton.clicked = false;
				}
			}
		});

		observer.observe(toastList, {
			childList: true,
			subtree: false
		});

		this.observers.push(observer);
	}

	// Monitor ticker and price changes
	setupDataMonitor() {
		// Poll every 100ms for ticker/price changes
		this.dataPollInterval = setInterval(() => {
			const ticker = this.extractTicker();
			const price = this.extractPrice();

			if (ticker?.changed || price?.changed) {
				this.onDataUpdate({
					ticker: ticker,
					price: price,
					timestamp: Date.now()
				});
			}
		}, 100);
	}

	// Generate current state snapshot
	getStateSnapshot() {
		return {
			type: 'trading_state',
			timestamp: Date.now(),
			ticker: {
				symbol: this.state.ticker.symbol,
				last_update: this.state.ticker.lastUpdate
			},
			price: {
				value: this.state.price.value,
				last_update: this.state.price.lastUpdate
			},
			interaction: {
				buy_button_hover_ms: this.state.buyButton.totalHoverMs,
				sell_button_hover_ms: this.state.sellButton.totalHoverMs,
				buy_button_clicked: this.state.buyButton.clicked,
				sell_button_clicked: this.state.sellButton.clicked,
				currently_hovering_buy: this.state.buyButton.hoverStart !== null,
				currently_hovering_sell: this.state.sellButton.hoverStart !== null
			},
			last_trade: {
				type: this.state.lastTrade,
				confirmed_at: this.state.tradeConfirmedTime
			},
			hover: {
				current: this.state.currentHover,
				recent_history: this.hoverHistory.slice(0, 10) // Last 10 hovers
			}
		};
	}

	// Start monitoring
	start() {
		if (this.isActive) {
			console.warn('[TradingView Monitor] Already active');
			return;
		}

		console.log('[TradingView Monitor] Starting...');

		// Wait for page to load
		setTimeout(() => {
			this.setupButtonTracking();
			this.setupGlobalHoverTracking(); // Add global hover tracking
			this.setupToastMonitor();
			this.setupDataMonitor();
			this.isActive = true;
			console.log('[TradingView Monitor] Active');
		}, 1000);
	}

	// Stop monitoring
	stop() {
		if (!this.isActive) return;

		// Disconnect all observers
		for (const observer of this.observers) {
			observer.disconnect();
		}

		// Clear interval
		if (this.dataPollInterval) {
			clearInterval(this.dataPollInterval);
			this.dataPollInterval = null;
		}

		this.observers = [];
		this.isActive = false;
		console.log('[TradingView Monitor] Stopped');
	}

	// Callbacks (override these or set externally)
	onDataUpdate(data) {
		console.log('[TradingView Monitor] Data updated:', data);
	}

	onInteractionUpdate(action, duration) {
		console.log('[TradingView Monitor] Interaction:', action, duration + 'ms');
	}

	onTradeConfirmed(trade) {
		console.log('[TradingView Monitor] Trade confirmed:', trade);
	}

	onHoverUpdate(hoverInfo, isEnter) {
		console.log('[TradingView Monitor] Hover:', isEnter ? 'entered' : 'exited', hoverInfo);
	}
}

// Export for use in Electron renderer or as injected script
if (typeof module !== 'undefined' && module.exports) {
	module.exports = TradingViewMonitor;
}


	// Create monitor
	const monitor = new TradingViewMonitor();

	// Setup callbacks
	monitor.onDataUpdate = (data) => sendEvent({ type: 'data_update', ...data });
	monitor.onInteractionUpdate = (action, duration) => sendEvent({ type: 'interaction', action, duration, timestamp: Date.now() });
	monitor.onTradeConfirmed = (trade) => sendEvent({ type: 'trade_confirmed', trade, timestamp: Date.now() });
	monitor.onHoverUpdate = (hoverInfo, isEnter) => sendEvent({ type: 'hover_update', hover: hoverInfo, isEnter, timestamp: Date.now() });

	window.getTradingViewState = () => monitor.getStateSnapshot();

	// Connect and start
	connectWebSocket();
	monitor.start();

	// Send state every second
	setInterval(() => {
		const state = window.getTradingViewState();
		if (state) sendEvent(state);
	}, 1000);

	console.log('✅ TradingView Monitor ACTIVE!');
	console.log('📊 Events will be sent to ws://localhost:9312/tradingview');
	console.log('🛑 To stop: reload the page');
})();
