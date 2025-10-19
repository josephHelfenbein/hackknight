const { app, BrowserWindow, screen, ipcMain, desktopCapturer } = require('electron');
const path = require('path');
const { WebSocketServer, WebSocket } = require('ws');
const ChromeCDPConnector = require('./chromeCDP');

// we need to connect to this websocket to receive TradingView events
const TRADINGVIEW_PORT = Number(process.env.TRADINGVIEW_PORT || 9312);

// this websocket is for getting backend data to display in the UI
const OVERLAY_WS_PORT = Number(process.env.OVERLAY_WS_PORT || 9320);

// Chrome debugging port (user must start Chrome with --remote-debugging-port=9222)
const CHROME_DEBUG_PORT = Number(process.env.CHROME_DEBUG_PORT || 9222);

let overlayWindow;
const overlayClients = new Set();
let overlayPulseInterval = null;

const chromeCDP = new ChromeCDPConnector();

const broadcast = (clients, payload) => {
	const message = typeof payload === 'string' ? payload : JSON.stringify(payload);
	clients.forEach((client) => {
		if (client.readyState === WebSocket.OPEN) {
			client.send(message);
		}
	});
};

const makeStubOverlayCommand = () => ({
	short_advice: 'Monitoring initial price action.',
	recommended_action: 'monitor',
	confidence: Math.max(0.2, Math.min(0.65, Math.random() * 0.7)),
	visuals: [
		{
			type: 'zone',
			description: 'Placeholder entry zone (stubbed overlay server)',
		},
	],
	context: {
		ticker: 'DEMO',
		price: Number(420 + Math.random() * 5).toFixed(2),
	},
	events: [],
});

const startOverlayPulse = () => {
	if (overlayPulseInterval) {
		return;
	}

	overlayPulseInterval = setInterval(() => {
		broadcast(overlayClients, {
			overlay_command: makeStubOverlayCommand(),
			timestamp: Date.now(),
			source: 'overlay_stub',
		});
	}, 5000);
};

const stopOverlayPulse = () => {
	if (!overlayPulseInterval) {
		return;
	}

	clearInterval(overlayPulseInterval);
	overlayPulseInterval = null;
};

const startWebSocketEndpoints = () => {
	const tradingViewServer = new WebSocketServer({ port: TRADINGVIEW_PORT, path: '/tradingview' });
	tradingViewServer.on('connection', (socket) => {
		console.log('[WS] TradingView client connected');

		// Add client to CDP connector for event relay
		chromeCDP.addClient(socket);

		// Send hello message
		socket.send(JSON.stringify({
			type: 'hello',
			message: 'Connected to TradingView event stream (CDP relay)',
			timestamp: Date.now()
		}));

		socket.on('close', () => {
			console.log('[WS] TradingView client disconnected');
			chromeCDP.removeClient(socket);
		});

		socket.on('error', (error) => {
			console.error('[WS] TradingView stream error:', error);
			chromeCDP.removeClient(socket);
		});
	});

	// Overlay command server
	const overlayServer = new WebSocketServer({ port: OVERLAY_WS_PORT, path: '/overlay' });
	overlayServer.on('connection', (socket) => {
		console.log('[Overlay WS] Client connected');
		overlayClients.add(socket);
		
		// Send welcome message
		socket.send(
			JSON.stringify({
				type: 'connected',
				message: 'Connected to Rezon overlay server',
				timestamp: Date.now(),
			}),
		);

		socket.on('message', (raw) => {
			try {
				const parsed = JSON.parse(raw.toString());
				console.log('[Overlay WS] Received:', parsed);
				
				// Broadcast to all other clients
				broadcast(overlayClients, parsed);
				
				if (parsed?.type === 'user_question') {
					// TODO: route question to LangGraph bridge.
				}
			} catch (error) {
				console.warn('[overlay ws] unable to parse message', error);
			}
		});

		socket.on('close', () => {
			console.log('[Overlay WS] Client disconnected');
			overlayClients.delete(socket);
		});

		socket.on('error', (error) => {
			console.error('[Overlay WS] Error:', error);
			overlayClients.delete(socket);
		});
	});

	// Don't start stub pulse - we're getting real data from Python
	// startOverlayPulse();
};

const createOverlayWindow = () => {
	const { width, height } = screen.getPrimaryDisplay().workAreaSize;
	const windowWidth = 560;
	const windowHeight = 650;
	overlayWindow = new BrowserWindow({
		width: windowWidth,
		height: windowHeight,
		x: width - windowWidth - 24,
		y: 40,
		frame: false,
		transparent: true,
		resizable: false,
		alwaysOnTop: true,
		skipTaskbar: true,
		focusable: true,  // CRITICAL FIX: Allow input focus
		hasShadow: false,
		acceptFirstMouse: true,
		show: false,
		backgroundColor: '#00000000',
		webPreferences: {
			preload: path.join(__dirname, 'preload.js'),
			contextIsolation: true,
			nodeIntegration: false,
			devTools: true,
		},
	});

	overlayWindow.loadFile(path.join(__dirname, 'overlay_ui', 'index.html'));
	overlayWindow.setAlwaysOnTop(true, 'screen-saver');
	overlayWindow.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });

	overlayWindow.webContents.on('did-finish-load', () => {
		overlayWindow.webContents.send('overlay:config', {
			overlayWsPort: OVERLAY_WS_PORT,
			frameStreamPort: FRAME_STREAM_PORT,
		});
	});

	overlayWindow.once('ready-to-show', () => {
		if (!overlayWindow) {
			return;
		}

		overlayWindow.showInactive();
	});

	// Handle mouse events dynamically based on what's under cursor
	overlayWindow.webContents.on('did-finish-load', () => {
		// Initially ignore all mouse events
		overlayWindow.setIgnoreMouseEvents(true, { forward: true });
	});

	overlayWindow.on('closed', () => {
		overlayWindow = null;
	});
};

// Connect to Chrome via CDP and inject monitoring script
const connectToChrome = async (retryCount = 0, maxRetries = 3) => {
	console.log('\n🔍 Looking for Chrome with remote debugging enabled...');
	console.log(`   Port: ${CHROME_DEBUG_PORT}`);
	console.log(`   Attempt: ${retryCount + 1}/${maxRetries + 1}`);

	// Check if Chrome is available
	const isAvailable = await ChromeCDPConnector.checkChromeDebugger(CHROME_DEBUG_PORT);

	if (!isAvailable) {
		if (retryCount < maxRetries) {
			console.log(`\n⏳ Chrome not ready yet, retrying in 2 seconds...`);
			await new Promise(resolve => setTimeout(resolve, 2000));
			return connectToChrome(retryCount + 1, maxRetries);
		}

		console.error('\n❌ Chrome debugging not available after multiple attempts!');
		console.error('\n📝 To enable Chrome remote debugging:');
		console.error('   1. Close ALL Chrome windows');
		console.error('   2. Run: ./launch_chrome.sh');
		console.error('   3. Restart this app\n');
		console.error('⚠️  The app will continue running (overlay only), but TradingView monitoring is disabled.\n');
		return false;
	}

	// List available targets for debugging
	console.log('');
	await ChromeCDPConnector.listTargets(CHROME_DEBUG_PORT);

	try {
		// Connect to Chrome
		const connected = await chromeCDP.connect(CHROME_DEBUG_PORT);
		if (!connected) {
			console.error('❌ Failed to connect to Chrome CDP');
			return false;
		}

		// Wait a moment for page to be ready
		await new Promise(resolve => setTimeout(resolve, 1000));

		// Inject monitoring script
		console.log('\n💉 Injecting TradingView monitoring script...');
		const injected = await chromeCDP.injectMonitorScript();

		if (injected) {
			console.log('✅ Chrome CDP connected and monitoring active!');
			console.log(`📊 TradingView events → ws://localhost:${TRADINGVIEW_PORT}/tradingview\n`);
			return true;
		} else {
			console.error('❌ Failed to inject monitoring script');
			return false;
		}
	} catch (error) {
		console.error('❌ Chrome CDP error:', error.message);
		return false;
	}
};

const setupIpcHandlers = () => {
	// Overlay window controls
	ipcMain.handle('overlay:toggle-fullscreen', async (_, isFullscreen) => {
		if (!overlayWindow) {
			return { ok: false };
		}

		const { width, height } = screen.getPrimaryDisplay().workAreaSize;

		if (isFullscreen) {
			const fsWidth = Math.round(width * 0.75);
			const fsHeight = Math.round(height * 0.85);
			const fsX = Math.round((width - fsWidth) / 2);
			const fsY = Math.round((height - fsHeight) / 2);
			overlayWindow.setBounds({ x: fsX, y: fsY, width: fsWidth, height: fsHeight });
		} else {
			const windowWidth = 560;
			const windowHeight = 650;
			overlayWindow.setBounds({
				x: width - windowWidth - 24,
				y: 40,
				width: windowWidth,
				height: windowHeight,
			});
		}

		return { ok: true };
	});

	ipcMain.on('overlay:set-ignore-mouse', (_, ignore) => {
		if (overlayWindow) {
			overlayWindow.setIgnoreMouseEvents(ignore, { forward: true });
		}
	});

	// Chrome CDP handlers
	ipcMain.handle('chrome:connect', async () => {
		return await connectToChrome();
	});

	ipcMain.handle('chrome:get-state', async () => {
		try {
			return await chromeCDP.getStateSnapshot();
		} catch (error) {
			console.error('[IPC] Failed to get Chrome state:', error);
			return null;
		}
	});

	ipcMain.handle('chrome:disconnect', async () => {
		await chromeCDP.disconnect();
		return { ok: true };
	});

	// Preferences handler
	ipcMain.handle('preferences:update', async (_, preferences) => {
		console.log('[IPC] Updating preferences:', preferences);
		// TODO: Send to Python backend via WebSocket or HTTP
		// For now, just acknowledge
		return { ok: true, preferences };
	});

	// Mouse event handler - allow clicks on specific elements
	ipcMain.on('set-ignore-mouse-events', (event, ignore, options) => {
		if (overlayWindow) {
			overlayWindow.setIgnoreMouseEvents(ignore, options);
		}
	});
};

const setupAppLifecycle = () => {
	app.on('browser-window-created', (_, window) => {
		window.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
	});

	app.on('activate', () => {
		if (BrowserWindow.getAllWindows().length === 0) {
			createOverlayWindow();
		}
	});

	app.on('before-quit', async () => {
		await chromeCDP.disconnect();
		stopOverlayPulse();
	});

	app.on('window-all-closed', () => {
		// Keep background services running
	});
};

app.whenReady().then(async () => {
	startWebSocketEndpoints();
	setupIpcHandlers();
	createOverlayWindow();
	setupAppLifecycle();

	// Try to connect to Chrome after a short delay
	setTimeout(async () => {
		await connectToChrome();
	}, 2000);
});

// IPC handler for desktop capturer (added for screen recording)
ipcMain.handle('desktop-capturer:get-sources', async (event, options) => {
	try {
		const sources = await desktopCapturer.getSources(options);
		return sources;
	} catch (error) {
		console.error('[Desktop Capturer] Error:', error);
		return [];
	}
});
