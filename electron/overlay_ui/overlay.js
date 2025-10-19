const state = {
	panelVisible: false,
	expanded: false,
	overlaySocket: null,
	lastVisuals: [],
	eventCount: 0,
	overlayPort: 9320,
};

const elements = {
	orb: document.getElementById('toggle-orb'),
	panel: document.getElementById('overlay-panel'),
	expandBtn: document.getElementById('expand-btn'),
	settingsSection: document.getElementById('settings-section'),
	streamStatus: document.getElementById('stream-status'),
	actionTitle: document.getElementById('action-title'),
	shortAdvice: document.getElementById('short-advice'),
	confidence: document.getElementById('confidence'),
	ticker: document.getElementById('ticker-pill'),
	price: document.getElementById('price-pill'),
	events: document.getElementById('event-pill'),
	visuals: document.getElementById('visuals-preview'),
	questionForm: document.getElementById('question-form'),
	questionInput: document.getElementById('question-input'),
};

const formatConfidence = (value) => `${Math.round((value || 0) * 100)}%`;

const togglePanel = () => {
	state.panelVisible = !state.panelVisible;
	elements.panel.classList.toggle('visible', state.panelVisible);
};

const toggleExpand = async () => {
	state.expanded = !state.expanded;
	elements.panel.classList.toggle('expanded', state.expanded);
	elements.expandBtn.textContent = state.expanded ? '◱' : '⛶';
	
	elements.settingsSection.classList.toggle('visible', state.expanded);
	
	if (window.overlayWindow?.toggleFullscreen) {
		try {
			await window.overlayWindow.toggleFullscreen(state.expanded);
		} catch (error) {
			console.error('[overlay] failed to toggle fullscreen', error);
		}
	}
};

const updateVisualsPreview = (visuals) => {
	if (!visuals || visuals.length === 0) {
		elements.visuals.textContent = 'Visual annotations will appear here.';
		return;
	}

	elements.visuals.innerHTML = visuals
		.map((viz) => `• ${viz.type || 'annotation'} — ${viz.description || 'pending description'}`)
		.join('<br />');
};

const handleOverlayMessage = (payload) => {
	const overlayCommand = payload?.overlay_command || payload;
	if (!overlayCommand) {
		return;
	}

	elements.actionTitle.textContent = overlayCommand.recommended_action?.toUpperCase?.() || 'No action';
	elements.shortAdvice.textContent = overlayCommand.short_advice || 'Awaiting more context.';
	elements.confidence.textContent = `Confidence — ${formatConfidence(overlayCommand.confidence)}`;

	if (overlayCommand?.context?.ticker) {
		elements.ticker.textContent = `Ticker: ${overlayCommand.context.ticker}`;
	}

	if (overlayCommand?.context?.price) {
		elements.price.textContent = `Price: ${overlayCommand.context.price}`;
	}

	if (Array.isArray(overlayCommand?.visuals)) {
		state.lastVisuals = overlayCommand.visuals;
		updateVisualsPreview(state.lastVisuals);
	}

	if (Array.isArray(overlayCommand?.events)) {
		state.eventCount += overlayCommand.events.length;
		elements.events.textContent = `Events: ${state.eventCount}`;
	}
};

const resolveOverlayWsUrl = () => `ws://localhost:${state.overlayPort}/overlay`;

	const reconnectOnClose = () => {
		elements.streamStatus.textContent = 'Frames: idle';
		setTimeout(connectOverlaySocket, 2500);
	};

const connectOverlaySocket = () => {
	if (state.overlaySocket) {
		state.overlaySocket.removeEventListener('close', reconnectOnClose);
		state.overlaySocket.close();
	}

	const socket = new WebSocket(resolveOverlayWsUrl());
	state.overlaySocket = socket;
	elements.streamStatus.textContent = 'Frames: connecting…';

	socket.addEventListener('close', reconnectOnClose);

	socket.addEventListener('open', () => {
		elements.streamStatus.textContent = 'Frames: listening';
	});

	socket.addEventListener('message', (event) => {
		try {
			const parsed = JSON.parse(event.data);
			handleOverlayMessage(parsed);
		} catch (error) {
			console.warn('overlay message parse failed', error);
		}
	});

	socket.addEventListener('error', () => {
		socket.close();
	});
};

const handleQuestionSubmit = (event) => {
	event.preventDefault();
	const question = elements.questionInput.value.trim();
	if (!question) {
		return;
	}

	elements.questionInput.value = '';
	// TODO: forward question to LangGraph query endpoint once available.
	if (state.overlaySocket && state.overlaySocket.readyState === WebSocket.OPEN) {
		state.overlaySocket.send(
			JSON.stringify({
				type: 'user_question',
				question,
				timestamp: Date.now(),
			}),
		);
	} else {
		console.log('[overlay] captured user question (socket not ready)', question);
	}
};

const initFrameCaptureSkeleton = async () => {
	if (!window.frameCapture?.start) {
		return;
	}

	try {
		const startResponse = await window.frameCapture.start();
		console.log('[overlay] frame capture initialized', startResponse);
	} catch (error) {
		console.error('[overlay] frame capture failed to start', error);
	}
};

const setupClickThrough = () => {
	// Strategy: Use mousemove to track if we're over interactive elements
	// Only disable click-through when truly over an interactive element
	let isOverInteractive = false;
	
	const checkMouseOver = (e) => {
		// Check if mouse is over orb or panel using elementFromPoint
		const element = document.elementFromPoint(e.clientX, e.clientY);
		const wasOver = isOverInteractive;
		
		// Check if we're over the orb or panel (or any of their children)
		isOverInteractive = !!(
			element &&
			(element === elements.orb || 
			 element === elements.panel ||
			 elements.orb.contains(element) ||
			 elements.panel.contains(element))
		);
		
		// Only update if state changed
		if (wasOver !== isOverInteractive && window.overlayWindow?.setIgnoreMouse) {
			window.overlayWindow.setIgnoreMouse(!isOverInteractive);
		}
	};
	
	// Track mouse movement at document level
	document.addEventListener('mousemove', checkMouseOver);
	
	// Initially, make the window click-through
	if (window.overlayWindow?.setIgnoreMouse) {
		window.overlayWindow.setIgnoreMouse(true);
	}
};

const init = () => {
	elements.orb.addEventListener('click', togglePanel);
	elements.expandBtn.addEventListener('click', toggleExpand);
	elements.questionForm.addEventListener('submit', handleQuestionSubmit);
	
	setupClickThrough();

	let socketInitialized = false;
	const subscribeToConfig = () => {
		if (!window.hackKnightConfig?.subscribe) {
			connectOverlaySocket();
			return;
		}

		window.hackKnightConfig.subscribe((cfg) => {
			const nextPort = cfg?.overlayWsPort ?? state.overlayPort;
			const portChanged = nextPort !== state.overlayPort;
			state.overlayPort = nextPort;

			if (!socketInitialized) {
				socketInitialized = true;
				connectOverlaySocket();
			} else if (portChanged) {
				connectOverlaySocket();
			}
		});
	};

	subscribeToConfig();
	initFrameCaptureSkeleton();
};

window.addEventListener('DOMContentLoaded', init);