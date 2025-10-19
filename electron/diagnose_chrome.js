#!/usr/bin/env node
// Diagnostic tool to check Chrome CDP connection

const CDP = require('chrome-remote-interface');

const CHROME_DEBUG_PORT = 9222;

async function diagnose() {
	console.log('═══════════════════════════════════════════════════════');
	console.log('  Chrome CDP Diagnostics');
	console.log('═══════════════════════════════════════════════════════\n');

	console.log(`Checking port ${CHROME_DEBUG_PORT}...\n`);

	try {
		// Try to list targets
		const targets = await CDP.List({ port: CHROME_DEBUG_PORT });
		
		console.log(`✅ Chrome debugging is ACTIVE`);
		console.log(`✅ Found ${targets.length} targets/tabs\n`);

		if (targets.length === 0) {
			console.log('⚠️  No tabs found. Open Chrome first!\n');
			return;
		}

		console.log('Available tabs:\n');
		targets.forEach((target, index) => {
			console.log(`${index + 1}. ${target.title || 'Untitled'}`);
			console.log(`   Type: ${target.type}`);
			console.log(`   URL: ${target.url}`);
			console.log(`   ID: ${target.id}`);
			console.log('');
		});

		// Check for TradingView
		const tradingViewTab = targets.find(t => 
			t.url && t.url.includes('tradingview.com')
		);

		if (tradingViewTab) {
			console.log('✅ TradingView tab found!');
			console.log(`   Title: ${tradingViewTab.title}`);
			console.log(`   URL: ${tradingViewTab.url}\n`);
			
			// Try to connect to it
			console.log('Testing connection to TradingView tab...');
			try {
				const client = await CDP({ target: tradingViewTab.id, port: CHROME_DEBUG_PORT });
				await client.Runtime.enable();
				console.log('✅ Successfully connected to TradingView tab!\n');
				
				// Try to evaluate a simple expression
				const result = await client.Runtime.evaluate({
					expression: 'window.location.href',
					returnByValue: true
				});
				console.log('✅ JavaScript execution test passed');
				console.log(`   Current URL: ${result.result.value}\n`);
				
				await client.close();
				
				console.log('═══════════════════════════════════════════════════════');
				console.log('  ✅ All checks passed! Chrome CDP is ready.');
				console.log('═══════════════════════════════════════════════════════\n');
			} catch (error) {
				console.error('❌ Failed to connect to TradingView tab:', error.message, '\n');
			}
		} else {
			console.log('⚠️  No TradingView tab found');
			console.log('   Open https://www.tradingview.com/chart/ in Chrome\n');
		}

	} catch (error) {
		console.error('❌ Chrome debugging NOT available\n');
		console.error('Error:', error.message);
		console.error('Code:', error.code, '\n');

		if (error.code === 'ECONNREFUSED') {
			console.log('Possible causes:');
			console.log('  1. Chrome is not running');
			console.log('  2. Chrome started without --remote-debugging-port=9222');
			console.log('  3. Another process is using port 9222\n');
			
			console.log('To fix:');
			console.log('  1. Close ALL Chrome windows');
			console.log('  2. Run: ./launch_chrome.sh');
			console.log('  3. Run this diagnostic again\n');
		}
	}
}

diagnose().catch(console.error);
