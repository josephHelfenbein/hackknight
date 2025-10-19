/**
 * DOM Event Simulator for Testing Trading Overlay
 * Simulates real DOM events for development and testing
 */

class DOMEventSimulator {
    constructor() {
        this.isRunning = false;
        this.currentScenario = null;
        this.eventCallbacks = [];
        
        // Mock UI elements (would come from real OCR in production)
        this.mockUIElements = {
            sell_button: { x: 900, y: 520, w: 80, h: 40 },
            buy_button: { x: 800, y: 520, w: 80, h: 40 },
            ticker_display: { x: 50, y: 30, w: 200, h: 50 },
            price_display: { x: 1200, y: 30, w: 200, h: 50 }
        };
        
        // Mock OCR data
        this.mockOCRData = {
            ticker: "AAPL",
            price: 174.35,
            platform: "tradingview"
        };
    }
    
    /**
     * Add callback for DOM events
     */
    onDOMEvent(callback) {
        this.eventCallbacks.push(callback);
    }
    
    /**
     * Emit DOM event to all callbacks
     */
    emitEvent(eventType, data) {
        const event = {
            type: eventType,
            timestamp: Date.now(),
            ...data
        };
        
        this.eventCallbacks.forEach(callback => {
            try {
                callback(event);
            } catch (error) {
                console.error('Error in DOM event callback:', error);
            }
        });
    }
    
    /**
     * Simulate cursor movement and hover
     */
    simulateCursorMovement(x, y, duration = 0) {
        this.emitEvent('cursor_update', {
            cursor: { x, y, timestamp: Date.now() }
        });
        
        if (duration > 0) {
            // Simulate hover by keeping cursor in same position
            setTimeout(() => {
                this.emitEvent('cursor_update', {
                    cursor: { x, y, timestamp: Date.now() }
                });
            }, duration);
        }
    }
    
    /**
     * Simulate click event
     */
    simulateClick(x, y) {
        this.emitEvent('cursor_update', {
            cursor: { x, y, timestamp: Date.now(), click_event: true }
        });
    }
    
    /**
     * Send OCR update (simulates vision system)
     */
    sendOCRUpdate(ocrData = null, uiElements = null) {
        this.emitEvent('scene_analysis', {
            ocr_data: ocrData || this.mockOCRData,
            ui_elements: uiElements || this.mockUIElements
        });
    }
    
    /**
     * Run predefined test scenarios
     */
    async runScenario(scenarioName) {
        console.log(`🎬 Running scenario: ${scenarioName}`);
        this.currentScenario = scenarioName;
        this.isRunning = true;
        
        // Send initial OCR data
        this.sendOCRUpdate();
        await this.sleep(100);
        
        switch (scenarioName) {
            case 'sell_button_hover':
                await this.scenarioSellButtonHover();
                break;
                
            case 'ticker_hover':
                await this.scenarioTickerHover();
                break;
                
            case 'rapid_clicking':
                await this.scenarioRapidClicking();
                break;
                
            case 'buy_button_hesitation':
                await this.scenarioBuyButtonHesitation();
                break;
                
            case 'chart_exploration':
                await this.scenarioChartExploration();
                break;
                
            default:
                console.log(`Unknown scenario: ${scenarioName}`);
        }
        
        this.isRunning = false;
        console.log(`✅ Scenario completed: ${scenarioName}`);
    }
    
    /**
     * Scenario: User hovers over sell button (tests rule violations)
     */
    async scenarioSellButtonHover() {
        console.log('   Moving cursor to sell button...');
        
        // Move cursor gradually to sell button
        const sellButton = this.mockUIElements.sell_button;
        const targetX = sellButton.x + sellButton.w / 2;
        const targetY = sellButton.y + sellButton.h / 2;
        
        // Gradual movement
        for (let i = 0; i <= 10; i++) {
            const x = 500 + (targetX - 500) * (i / 10);
            const y = 300 + (targetY - 300) * (i / 10);
            this.simulateCursorMovement(x, y);
            await this.sleep(50);
        }
        
        console.log('   Hovering on sell button for 3 seconds...');
        
        // Hover for 3 seconds (should trigger intentional hover detection)
        for (let i = 0; i < 30; i++) {
            this.simulateCursorMovement(targetX, targetY);
            await this.sleep(100);
        }
        
        console.log('   Moving cursor away...');
        this.simulateCursorMovement(500, 300);
    }
    
    /**
     * Scenario: User hovers over ticker (tests educational mode)
     */
    async scenarioTickerHover() {
        console.log('   Moving cursor to ticker display...');
        
        const ticker = this.mockUIElements.ticker_display;
        const targetX = ticker.x + ticker.w / 2;
        const targetY = ticker.y + ticker.h / 2;
        
        // Quick movement to ticker
        this.simulateCursorMovement(targetX, targetY);
        await this.sleep(100);
        
        console.log('   Hovering on ticker for 2 seconds...');
        
        // Hover for 2 seconds
        for (let i = 0; i < 20; i++) {
            this.simulateCursorMovement(targetX, targetY);
            await this.sleep(100);
        }
        
        this.simulateCursorMovement(500, 300);
    }
    
    /**
     * Scenario: Rapid clicking (tests emotional trading detection)
     */
    async scenarioRapidClicking() {
        console.log('   Simulating rapid clicking pattern...');
        
        const sellButton = this.mockUIElements.sell_button;
        const targetX = sellButton.x + sellButton.w / 2;
        const targetY = sellButton.y + sellButton.h / 2;
        
        // 6 rapid clicks in 8 seconds
        for (let i = 0; i < 6; i++) {
            console.log(`   Click ${i + 1}/6`);
            this.simulateClick(targetX + Math.random() * 10 - 5, targetY + Math.random() * 10 - 5);
            await this.sleep(1000 + Math.random() * 500); // 1-1.5 second intervals
        }
    }
    
    /**
     * Scenario: Buy button hesitation (tests extended hover)
     */
    async scenarioBuyButtonHesitation() {
        console.log('   Moving to buy button with hesitation...');
        
        const buyButton = this.mockUIElements.buy_button;
        const targetX = buyButton.x + buyButton.w / 2;
        const targetY = buyButton.y + buyButton.h / 2;
        
        // Move to buy button
        this.simulateCursorMovement(targetX, targetY);
        await this.sleep(500);
        
        console.log('   Long hesitation hover (6 seconds)...');
        
        // Very long hover (6 seconds = clear hesitation)
        for (let i = 0; i < 60; i++) {
            // Small random movements to simulate natural mouse behavior
            const jitterX = targetX + (Math.random() - 0.5) * 5;
            const jitterY = targetY + (Math.random() - 0.5) * 5;
            this.simulateCursorMovement(jitterX, jitterY);
            await this.sleep(100);
        }
        
        console.log('   Moving away without clicking...');
        this.simulateCursorMovement(500, 300);
    }
    
    /**
     * Scenario: Chart exploration (tests new chart detection)
     */
    async scenarioChartExploration() {
        console.log('   Simulating new chart opened...');
        
        // Change ticker to simulate new chart
        this.mockOCRData.ticker = "TSLA";
        this.mockOCRData.price = 245.67;
        
        this.sendOCRUpdate({
            ...this.mockOCRData,
            new_chart_detected: true
        });
        
        await this.sleep(1000);
        
        console.log('   Exploring different areas of chart...');
        
        // Move around chart area
        const chartAreas = [
            { x: 600, y: 200 }, // Price area
            { x: 800, y: 400 }, // Chart center
            { x: 1000, y: 300 }, // Right side
            { x: 400, y: 500 }  // Bottom area
        ];
        
        for (const area of chartAreas) {
            this.simulateCursorMovement(area.x, area.y);
            await this.sleep(800);
        }
        
        // Reset new chart flag
        this.sendOCRUpdate({
            ...this.mockOCRData,
            new_chart_detected: false
        });
    }
    
    /**
     * Stop current scenario
     */
    stop() {
        this.isRunning = false;
        this.currentScenario = null;
        console.log('🛑 Scenario stopped');
    }
    
    /**
     * Utility: Sleep for specified milliseconds
     */
    sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
    
    /**
     * Get available scenarios
     */
    getAvailableScenarios() {
        return [
            'sell_button_hover',
            'ticker_hover', 
            'rapid_clicking',
            'buy_button_hesitation',
            'chart_exploration'
        ];
    }
}

// Export for use in Node.js or browser
if (typeof module !== 'undefined' && module.exports) {
    module.exports = DOMEventSimulator;
} else if (typeof window !== 'undefined') {
    window.DOMEventSimulator = DOMEventSimulator;
}

// Example usage for testing
if (require.main === module) {
    const simulator = new DOMEventSimulator();
    
    // Add event listener
    simulator.onDOMEvent((event) => {
        console.log('DOM Event:', event.type, event);
    });
    
    // Run test scenario
    (async () => {
        console.log('🚀 Starting DOM Event Simulator Test');
        await simulator.runScenario('sell_button_hover');
        console.log('✅ Test completed');
    })();
}