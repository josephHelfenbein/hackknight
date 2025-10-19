/**
 * Pure DOM Hover Tracker - Perfect for Trading Use Case
 * No cursor coordinates needed - DOM handles everything
 */

class TradingHoverTracker {
    constructor() {
        this.hoverTimers = new Map();
        this.hoverThreshold = 1500; // 1.5 seconds for intentional hover
        this.callbacks = new Map();
        
        this.setupDOMListeners();
    }
    
    setupDOMListeners() {
        // Listen for all mouseover events
        document.addEventListener('mouseover', (event) => {
            this.handleMouseOver(event);
        });
        
        // Listen for all mouseout events  
        document.addEventListener('mouseout', (event) => {
            this.handleMouseOut(event);
        });
    }
    
    handleMouseOver(event) {
        const elementType = this.identifyTradingElement(event.target);
        
        if (elementType) {
            // Start hover timer for intentional detection
            this.startHoverTimer(elementType, event.target);
        }
    }
    
    handleMouseOut(event) {
        const elementType = this.identifyTradingElement(event.target);
        
        if (elementType) {
            // Clear hover timer - user moved away
            this.clearHoverTimer(elementType);
        }
    }
    
    identifyTradingElement(element) {
        // Identify TradingView elements by class, text, or attributes
        
        // Sell button detection
        if (element.matches('.sell-button, [data-name="sell"], .js-sell') ||
            element.textContent?.toLowerCase().includes('sell')) {
            return 'sell_button';
        }
        
        // Buy button detection
        if (element.matches('.buy-button, [data-name="buy"], .js-buy') ||
            element.textContent?.toLowerCase().includes('buy')) {
            return 'buy_button';
        }
        
        // Ticker symbol detection
        if (element.matches('.symbol-name, .ticker, [data-symbol]') ||
            /^[A-Z]{2,5}$/.test(element.textContent?.trim())) {
            return 'ticker_symbol';
        }
        
        // Price display detection
        if (element.matches('.price, .last-price, [data-field="last_price"]') ||
            /^\$?\d+\.\d{2}$/.test(element.textContent?.trim())) {
            return 'price_display';
        }
        
        return null;
    }
    
    startHoverTimer(elementType, element) {
        // Clear existing timer if any
        this.clearHoverTimer(elementType);
        
        // Start new timer for intentional hover detection
        const timer = setTimeout(() => {
            this.triggerIntentionalHover(elementType, element);
        }, this.hoverThreshold);
        
        this.hoverTimers.set(elementType, {
            timer,
            startTime: Date.now(),
            element
        });
    }
    
    clearHoverTimer(elementType) {
        const timerData = this.hoverTimers.get(elementType);
        if (timerData) {
            clearTimeout(timerData.timer);
            this.hoverTimers.delete(elementType);
        }
    }
    
    triggerIntentionalHover(elementType, element) {
        const hoverData = {
            element_type: elementType,
            element_text: element.textContent?.trim(),
            element_classes: Array.from(element.classList),
            hover_duration_ms: Date.now() - this.hoverTimers.get(elementType)?.startTime,
            ticker: this.extractTicker(element),
            price: this.extractPrice(element)
        };
        
        // Send to LangGraph
        this.sendToLangGraph(hoverData);
        
        // Trigger callbacks
        const callback = this.callbacks.get(elementType);
        if (callback) {
            callback(hoverData);
        }
    }
    
    extractTicker(element) {
        // Try to find ticker from element or nearby elements
        const tickerElement = element.closest('[data-symbol]') || 
                            document.querySelector('.symbol-name, .ticker');
        return tickerElement?.textContent?.trim() || 
               tickerElement?.dataset?.symbol || 
               'UNKNOWN';
    }
    
    extractPrice(element) {
        // Try to find current price
        const priceElement = element.matches('.price, .last-price') ? element :
                           document.querySelector('.last-price, .price, [data-field="last_price"]');
        
        const priceText = priceElement?.textContent?.trim();
        const priceMatch = priceText?.match(/\$?(\d+\.?\d*)/);
        return priceMatch ? parseFloat(priceMatch[1]) : null;
    }
    
    sendToLangGraph(hoverData) {
        // Send intentional hover data to LangGraph
        const payload = {
            type: 'intentional_hover',
            timestamp: Date.now(),
            hover_data: hoverData,
            dom_context: {
                ticker: hoverData.ticker,
                price: hoverData.price,
                platform: 'tradingview'
            }
        };
        
        // WebSocket to LangGraph
        if (this.langGraphSocket?.readyState === WebSocket.OPEN) {
            this.langGraphSocket.send(JSON.stringify(payload));
        }
    }
    
    // Public API
    onSellButtonHover(callback) {
        this.callbacks.set('sell_button', callback);
    }
    
    onBuyButtonHover(callback) {
        this.callbacks.set('buy_button', callback);
    }
    
    onTickerHover(callback) {
        this.callbacks.set('ticker_symbol', callback);
    }
    
    setHoverThreshold(milliseconds) {
        this.hoverThreshold = milliseconds;
    }
    
    connectToLangGraph(websocketUrl) {
        this.langGraphSocket = new WebSocket(websocketUrl);
        
        this.langGraphSocket.onopen = () => {
            console.log('Connected to LangGraph');
        };
        
        this.langGraphSocket.onmessage = (event) => {
            const response = JSON.parse(event.data);
            if (response.type === 'contextual_message') {
                this.displayOverlayMessage(response.payload);
            }
        };
    }
    
    displayOverlayMessage(message) {
        // Display LangGraph response in overlay
        const overlay = document.getElementById('trading-overlay');
        if (overlay && message.show_overlay) {
            overlay.innerHTML = `
                <div class="message ${message.message_type}">
                    <div class="advice">${message.short_advice}</div>
                    <div class="confidence">Confidence: ${Math.round(message.confidence * 100)}%</div>
                </div>
            `;
            overlay.style.display = 'block';
            
            // Auto-hide after duration
            setTimeout(() => {
                overlay.style.display = 'none';
            }, message.display_duration * 1000 || 3000);
        }
    }
}

// Usage
const hoverTracker = new TradingHoverTracker();

// Set up callbacks for different elements
hoverTracker.onSellButtonHover((data) => {
    console.log('User intentionally hovering sell button:', data);
});

hoverTracker.onBuyButtonHover((data) => {
    console.log('User intentionally hovering buy button:', data);
});

hoverTracker.onTickerHover((data) => {
    console.log('User hovering ticker:', data);
});

// Connect to LangGraph
hoverTracker.connectToLangGraph('ws://localhost:5004/ws/hover');

// Export for use in main process
if (typeof module !== 'undefined') {
    module.exports = TradingHoverTracker;
}