class TradingViewMonitor {
	constructor() {
		this.selectors = {
			ticker: '.title-l31H9iuA.accessible-l31H9iuA',
			symbol: '.title-ZJX9Rmzv', 
			price: '.buttonText-hw_3o_pb',
			buyButton: '.buyButton-hw_3o_pb',
			sellButton: '.sellButton-hw_3o_pb',
			toastList: '.toastList-Hvz5Irky',
			// Final confirmation buttons (appear after clicking buy/sell)
			confirmButton: '.button-pP_E6i3F.button-D4RPB3ZC',
			confirmButtonText: '.primaryText-D4RPB3ZC',
			// Toast element and text span
			toastElement: '.toastCommonBase-zMOxH_8U',
			toastTextSpan: 'span', // span inside the toast
			// Chart canvas - just use the canvas element
			chartCanvas: 'canvas'
		};

		this.state = {
			ticker: { symbol: null, company: null, lastUpdate: 0 },
			price: { value: null, lastUpdate: 0 },
			buyButton: { hoverStart: null, clicked: false, clickTime: 0 },
			sellButton: { hoverStart: null, clicked: false, clickTime: 0 },
			// Final confirmation button tracking
			confirmBuyButton: { hoverStart: null, clicked: false, clickTime: 0 },
			confirmSellButton: { hoverStart: null, clicked: false, clickTime: 0 },
			// Trade toast appearance tracking
			tradeToast: {
				appeared: false,
				timestamp: 0,
				text: null
			},
			// Chart canvas interaction
			chartCanvas: { hoverStart: null, clicked: false, clickTime: 0 },
			lastTrade: null, // 'buy', 'sell', or null
			tradeConfirmedTime: 0,
			currentHover: null // Track currently hovered element
		};

		this.observers = [];
		this.isActive = false;
		this.hoverHistory = []; // Keep track of recent hovers
		this.maxHoverHistory = 50; // Keep last 50 hovers
		
		// Store references to canvas elements
		this.canvasElement = null;
	}

	// Extract ticker symbol and company name
	extractTicker() {
		// Get actual symbol (e.g., "AAPL", "BTCUSD")
		const symbolElement = document.querySelector(this.selectors.symbol);
		const symbol = symbolElement?.textContent?.trim() || null;
		
		// Get company name (e.g., "Apple Inc")
		const companyElement = document.querySelector(this.selectors.ticker);
		const company = companyElement?.textContent?.trim() || null;

		// Check if symbol changed (use symbol as primary identifier)
		if (symbol && symbol !== this.state.ticker.symbol) {
			// RESET all interaction state when ticker changes!
			this.resetInteractionState();
			
			this.state.ticker.symbol = symbol;
			this.state.ticker.company = company;
			this.state.ticker.lastUpdate = Date.now();
			return { changed: true, symbol, company };
		}
		
		// Update company name if it changed but symbol is the same
		if (company !== this.state.ticker.company) {
			this.state.ticker.company = company;
		}
		
		return { changed: false, symbol, company };
	}

	// Reset all interaction state (called on ticker change)
	resetInteractionState() {
		console.log('[TradingView Monitor] Resetting interaction state due to ticker change');
		
		this.state.buyButton = {
			hoverStart: null,
			clicked: false,
			clickTime: 0
		};
		
		this.state.sellButton = {
			hoverStart: null,
			clicked: false,
			clickTime: 0
		};
		
		this.state.confirmBuyButton = {
			hoverStart: null,
			clicked: false,
			clickTime: 0
		};
		
		this.state.confirmSellButton = {
			hoverStart: null,
			clicked: false,
			clickTime: 0
		};
		
		this.state.chartCanvas = {
			hoverStart: null,
			clicked: false,
			clickTime: 0
		};
		
		this.state.tradeToast = {
			appeared: false,
			timestamp: 0,
			text: null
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

	// Extract toast data (continuously check for toast presence)
	extractToast() {
		const toastElement = document.querySelector(this.selectors.toastElement);
		
		if (toastElement) {
			// Toast exists, extract text from span inside it
			const spanElement = toastElement.querySelector(this.selectors.toastTextSpan);
			const toastText = spanElement?.textContent?.trim() || toastElement.textContent?.trim() || null;
			
			// Update state
			const now = Date.now();
			const wasAppeared = this.state.tradeToast.appeared;
			
			this.state.tradeToast.appeared = true;
			this.state.tradeToast.text = toastText;
			
			// Only update timestamp if this is a new toast
			if (!wasAppeared || this.state.tradeToast.text !== toastText) {
				this.state.tradeToast.timestamp = now;
			}
			
			return { present: true, text: toastText };
		} else {
			// No toast present
			// Don't reset appeared flag - keep last toast info
			return { present: false, text: this.state.tradeToast.text };
		}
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
					// Just reset hover start (don't accumulate)
					this.state.buyButton.hoverStart = null;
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
					// Just reset hover start (don't accumulate)
					this.state.sellButton.hoverStart = null;
				}
			});
		}
		
		// Reset all hovers when window loses focus (user switches apps)
		window.addEventListener('blur', () => {
			console.log('[TradingView Monitor] Window lost focus - resetting all hovers');
			this.state.buyButton.hoverStart = null;
			this.state.sellButton.hoverStart = null;
			this.state.confirmBuyButton.hoverStart = null;
			this.state.confirmSellButton.hoverStart = null;
			this.state.chartCanvas.hoverStart = null;
		});
		
		if (false) {  // Placeholder to maintain structure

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

	// Setup tracking for final confirmation buttons and canvas
	setupConfirmationButtonsAndCanvas() {
		// Use interval to watch for confirmation buttons appearing (they're dynamic)
		const observeConfirmButtons = () => {
			const checkInterval = setInterval(() => {
				const confirmButtons = document.querySelectorAll(this.selectors.confirmButton);
				
				confirmButtons.forEach(button => {
					// Skip if already tracked
					if (button.dataset.tracked) return;
					button.dataset.tracked = 'true';
					
					// Check if this is buy or sell by looking at the text inside
					const textElement = button.querySelector(this.selectors.confirmButtonText);
					const buttonText = textElement?.textContent?.toLowerCase() || '';
					const isBuy = buttonText.includes('buy');
					const isSell = buttonText.includes('sell');
					
					if (!isBuy && !isSell) return; // Not a trade button
					
					const stateKey = isBuy ? 'confirmBuyButton' : 'confirmSellButton';
					
					console.log(`[TradingView Monitor] Found confirm ${isBuy ? 'buy' : 'sell'} button, setting up tracking`);
					
					// Hover tracking with mouseenter/mouseleave
					button.addEventListener('mouseenter', () => {
						this.state[stateKey].hoverStart = Date.now();
						console.log(`[TradingView Monitor] Confirm ${isBuy ? 'buy' : 'sell'} hover started`);
					});
					
					button.addEventListener('mouseleave', () => {
						if (this.state[stateKey].hoverStart) {
							const duration = Date.now() - this.state[stateKey].hoverStart;
							this.state[stateKey].totalHoverMs += duration;
							this.state[stateKey].hoverStart = null;
							console.log(`[TradingView Monitor] Confirm ${isBuy ? 'buy' : 'sell'} hover ended, duration:`, duration + 'ms');
						}
					});
					
					// Click tracking
					button.addEventListener('click', () => {
						this.state[stateKey].clicked = true;
						this.state[stateKey].clickTime = Date.now();
						console.log(`[TradingView Monitor] Confirm ${isBuy ? 'buy' : 'sell'} clicked`);
						
						// Auto-expire after 10 seconds
						setTimeout(() => {
							if (this.state[stateKey].clicked && Date.now() - this.state[stateKey].clickTime > 9000) {
								this.state[stateKey].clicked = false;
							}
						}, 10000);
					});
				});
			}, 500); // Check every 500ms for new buttons
			
			// Store interval so we can clear it later
			this.confirmButtonInterval = checkInterval;
		};
		
		// Canvas tracking uses global tracking (handled in recordHover and global click listener)
		const canvases = document.querySelectorAll(this.selectors.chartCanvas);
		console.log('[TradingView Monitor] Found', canvases.length, 'canvas elements');
		
		if (canvases.length > 0) {
			// Store reference to first canvas (main chart)
			this.canvasElement = canvases[0];
			console.log('[TradingView Monitor] Tracking canvas element via global hover/click tracking');
		} else {
			console.warn('[TradingView Monitor] No canvas elements found!');
		}
		
		observeConfirmButtons();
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
		
		// Global click tracking to capture canvas clicks
		document.addEventListener('click', (event) => {
			const element = event.target;
			
			// Check if canvas was clicked
			if (element.tagName.toLowerCase() === 'canvas') {
				this.state.chartCanvas.clicked = true;
				this.state.chartCanvas.clickTime = Date.now();
				console.log('[TradingView Monitor] Canvas clicked (via global tracking)');
				
				// Auto-expire after 5 seconds
				setTimeout(() => {
					if (this.state.chartCanvas.clicked && Date.now() - this.state.chartCanvas.clickTime > 4000) {
						this.state.chartCanvas.clicked = false;
					}
				}, 5000);
			}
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
		
		// Check if this is a canvas element and update canvas hover state
		if (element.tagName.toLowerCase() === 'canvas') {
			if (isEnter) {
				// Canvas hover started
				this.state.chartCanvas.hoverStart = Date.now();
				console.log('[TradingView Monitor] Canvas hover started (via global tracking)');
			} else {
				// Canvas hover ended
				if (this.state.chartCanvas.hoverStart) {
					const hoverDuration = Date.now() - this.state.chartCanvas.hoverStart;
					this.state.chartCanvas.totalHoverMs += hoverDuration;
					this.state.chartCanvas.hoverStart = null;
					console.log('[TradingView Monitor] Canvas hover ended, duration:', hoverDuration + 'ms', 'total:', this.state.chartCanvas.totalHoverMs + 'ms');
				}
			}
		}
	}

	// Monitor toast list for trade confirmations
	setupToastMonitor() {
		const toastList = document.querySelector(this.selectors.toastList);
		if (!toastList) {
			console.warn('[TradingView Monitor] Toast list not found');
			return;
		}

		console.log('[TradingView Monitor] Toast monitor setup on:', toastList);

		const observer = new MutationObserver((mutations) => {
			for (const mutation of mutations) {
				if (mutation.addedNodes.length > 0) {
					// New toast appeared
					const toast = mutation.addedNodes[0];
					const toastText = toast?.textContent?.trim() || '';
					const toastTextLower = toastText.toLowerCase();
					
					console.log('[TradingView Monitor] 🔔 Toast detected!');
					console.log('  Text:', toastText);
					console.log('  Classes:', toast.className);
					console.log('  Tag:', toast.tagName);
					
					// Check for toastCommonBase-zMOxH_8U class anywhere in the toast
					let hasToastClass = false;
					if (toast.className && typeof toast.className === 'string') {
						hasToastClass = toast.className.includes('toastCommonBase');
					}
					
					// Also check all child elements
					const hasChildWithClass = toast.querySelector && toast.querySelector('[class*="toastCommonBase"]');
					
					console.log('  Has toast class:', hasToastClass);
					console.log('  Has child with class:', !!hasChildWithClass);

					// ALWAYS capture ANY toast that appears in the toast list
					const now = Date.now();
					this.state.tradeToast.appeared = true;
					this.state.tradeToast.timestamp = now;
					this.state.tradeToast.text = toastText;
					console.log('[TradingView Monitor] ✅ Toast captured:', toastText.substring(0, 50));

					// Determine if it was a buy or sell based on recent clicks
					let tradeType = null;
					const recentBuyClick = this.state.buyButton.clicked && (now - this.state.buyButton.clickTime < 10000);
					const recentSellClick = this.state.sellButton.clicked && (now - this.state.sellButton.clickTime < 10000);
					const recentConfirmBuy = this.state.confirmBuyButton.clicked && (now - this.state.confirmBuyButton.clickTime < 10000);
					const recentConfirmSell = this.state.confirmSellButton.clicked && (now - this.state.confirmSellButton.clickTime < 10000);

					if (recentBuyClick || recentConfirmBuy) {
						tradeType = 'buy';
					} else if (recentSellClick || recentConfirmSell) {
						tradeType = 'sell';
					} else {
						// Try to infer from toast text
						if (toastTextLower.includes('buy') || toastTextLower.includes('bought') || toastTextLower.includes('long')) {
							tradeType = 'buy';
						} else if (toastTextLower.includes('sell') || toastTextLower.includes('sold') || toastTextLower.includes('short')) {
							tradeType = 'sell';
						}
					}

					console.log('[TradingView Monitor] Trade type:', tradeType);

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
					this.state.confirmBuyButton.clicked = false;
					this.state.confirmSellButton.clicked = false;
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
		// Poll every 100ms for ticker/price/toast changes
		this.dataPollInterval = setInterval(() => {
			const ticker = this.extractTicker();
			const price = this.extractPrice();
			const toast = this.extractToast(); // Continuously check for toast

			if (ticker?.changed || price?.changed) {
				this.onDataUpdate({
					ticker: ticker,
					price: price,
					toast: toast,
					timestamp: Date.now()
				});
			}
		}, 100);
	}

	// Generate current state snapshot
	getStateSnapshot() {
		const now = Date.now();
		
		// Calculate CURRENT hover times only (don't accumulate)
		const buyHoverMs = this.state.buyButton.hoverStart 
			? now - this.state.buyButton.hoverStart 
			: 0;
		const sellHoverMs = this.state.sellButton.hoverStart 
			? now - this.state.sellButton.hoverStart 
			: 0;
		const confirmBuyHoverMs = this.state.confirmBuyButton.hoverStart 
			? now - this.state.confirmBuyButton.hoverStart 
			: 0;
		const confirmSellHoverMs = this.state.confirmSellButton.hoverStart 
			? now - this.state.confirmSellButton.hoverStart 
			: 0;
		const canvasHoverMs = this.state.chartCanvas.hoverStart 
			? now - this.state.chartCanvas.hoverStart 
			: 0;
		
		// Click flags only true for 1 second after click
		// (Joe's middleware filters duplicates, so 1s is enough)
		const buyClicked = this.state.buyButton.clicked && 
			(now - this.state.buyButton.clickTime < 1000);
		const sellClicked = this.state.sellButton.clicked && 
			(now - this.state.sellButton.clickTime < 1000);
		const confirmBuyClicked = this.state.confirmBuyButton.clicked && 
			(now - this.state.confirmBuyButton.clickTime < 1000);
		const confirmSellClicked = this.state.confirmSellButton.clicked && 
			(now - this.state.confirmSellButton.clickTime < 1000);
		const canvasClicked = this.state.chartCanvas.clicked && 
			(now - this.state.chartCanvas.clickTime < 1000);
		
		return {
			type: 'trading_state',
			timestamp: now,
			ticker: {
				symbol: this.state.ticker.symbol,
				company: this.state.ticker.company,
				last_update: this.state.ticker.lastUpdate
			},
			price: {
				value: this.state.price.value,
				last_update: this.state.price.lastUpdate
			},
			interaction: {
				// Initial buy/sell buttons
				buy_button_hover_ms: buyHoverMs,
				sell_button_hover_ms: sellHoverMs,
				buy_button_clicked: buyClicked,
				sell_button_clicked: sellClicked,
				currently_hovering_buy: this.state.buyButton.hoverStart !== null,
				currently_hovering_sell: this.state.sellButton.hoverStart !== null,
				
				// Final confirmation buttons (appear after initial buy/sell click)
				confirm_buy_button_hover_ms: confirmBuyHoverMs,
				confirm_sell_button_hover_ms: confirmSellHoverMs,
				confirm_buy_button_clicked: confirmBuyClicked,
				confirm_sell_button_clicked: confirmSellClicked,
				currently_hovering_confirm_buy: this.state.confirmBuyButton.hoverStart !== null,
				currently_hovering_confirm_sell: this.state.confirmSellButton.hoverStart !== null,
				
				// Chart canvas interaction
				chart_canvas_hover_ms: canvasHoverMs,
				chart_canvas_clicked: canvasClicked,
				currently_hovering_chart: this.state.chartCanvas.hoverStart !== null,
				
				// Trade toast appearance (final confirmation that trade executed)
				trade_toast: {
					appeared: this.state.tradeToast.appeared,
					timestamp: this.state.tradeToast.timestamp,
					text: this.state.tradeToast.text
				}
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
			this.setupConfirmationButtonsAndCanvas(); // Track confirmation buttons and canvas
			this.setupGlobalHoverTracking(); // Add global hover tracking
			// Toast is now checked continuously in setupDataMonitor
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

		// Clear intervals
		if (this.dataPollInterval) {
			clearInterval(this.dataPollInterval);
			this.dataPollInterval = null;
		}
		
		if (this.confirmButtonInterval) {
			clearInterval(this.confirmButtonInterval);
			this.confirmButtonInterval = null;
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
