const { app, BrowserWindow, screen, ipcMain } = require('electron');
const path = require('path');
const { WebSocketServer, WebSocket } = require('ws');

const FRAME_STREAM_PORT = Number(process.env.FRAME_STREAM_PORT || 9310);
const OVERLAY_WS_PORT = Number(process.env.OVERLAY_WS_PORT || 9320);
const FRAME_FPS = 5;

let overlayWindow;
const frameClients = new Set();
const overlayClients = new Set();
let frameTicker = null;
let overlayPulseInterval = null;

const broadcast = (clients, payload) => {
	const message = typeof payload === 'string' ? payload : JSON.stringify(payload);
	clients.forEach((client) => {
		if (client.readyState === WebSocket.OPEN) {
			client.send(message);
		}
	});
};

const makeStubFrame = () => ({
	kind: 'frame_stub',
	timestamp: Date.now(),
	note: 'Replace with real frame buffer',
});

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

const startFrameTicker = () => {
	if (frameTicker) {
		return;
	}

	frameTicker = setInterval(() => {
		broadcast(frameClients, {
			type: 'frame',
			frame: makeStubFrame(),
		});
	}, Math.round(1000 / FRAME_FPS));
};

const stopFrameTicker = () => {
	if (!frameTicker) {
		return;
	}

	clearInterval(frameTicker);
	frameTicker = null;
};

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
	const frameServer = new WebSocketServer({ port: FRAME_STREAM_PORT, path: '/frames' });
	frameServer.on('connection', (socket) => {
		frameClients.add(socket);
		socket.send(
			JSON.stringify({
				type: 'hello',
				message: 'Frame stream connected (stub).',
			}),
		);

		socket.on('close', () => {
			frameClients.delete(socket);
		});

		socket.on('error', () => {
			frameClients.delete(socket);
		});
	});

	const overlayServer = new WebSocketServer({ port: OVERLAY_WS_PORT, path: '/overlay' });
	overlayServer.on('connection', (socket) => {
		overlayClients.add(socket);
		socket.send(
			JSON.stringify({
				overlay_command: makeStubOverlayCommand(),
				timestamp: Date.now(),
				source: 'overlay_stub',
			}),
		);

		socket.on('message', (raw) => {
			try {
				const parsed = JSON.parse(raw.toString());
				if (parsed?.type === 'user_question') {
					// TODO: route question to LangGraph bridge.
				}
			} catch (error) {
				console.warn('[overlay ws] unable to parse message', error);
			}
		});

		socket.on('close', () => {
			overlayClients.delete(socket);
		});

		socket.on('error', () => {
			overlayClients.delete(socket);
		});
	});

	startOverlayPulse();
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
		focusable: false,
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

	overlayWindow.on('closed', () => {
		overlayWindow = null;
	});
};

const setupFrameCaptureSkeleton = () => {
	ipcMain.handle('frame-capture:start', async () => {
		startFrameTicker();
		return { ok: true, port: FRAME_STREAM_PORT };
	});

	ipcMain.handle('frame-capture:stop', async () => {
		stopFrameTicker();
		return { ok: true };
	});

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
};

const setupOverlayLifecycle = () => {
	app.on('browser-window-created', (_, window) => {
		window.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
	});

	app.on('activate', () => {
		if (BrowserWindow.getAllWindows().length === 0) {
			createOverlayWindow();
		}
	});

	app.on('before-quit', () => {
		stopFrameTicker();
		stopOverlayPulse();
	});

	app.on('window-all-closed', () => {
		// Keep background services running for future capture/event loops.
	});
};

app.whenReady().then(() => {
	startWebSocketEndpoints();
	setupFrameCaptureSkeleton();
	createOverlayWindow();
	setupOverlayLifecycle();
});