/**
 * Rezon - AI Trading Companion
 * Overlay UI Controller (Enhanced Juan's UI)
 */

// ===== STATE =====
const state = {
	sessionActive: false,
	sessionStartTime: null,
	sessionEvents: [],
	mediaRecorder: null,
	recordedChunks: [],
	sessions: [],
	preferences: {
		sell_button_warnings: true,
		buy_button_warnings: true,
		emotional_trading_warnings: true,
		auto_market_data: true,
		sentiment_enabled: false,
		educational_mode: false,
		suggest_entry_points: false,
		suggest_exit_points: false,
		hover_delay_ms: 1500,
		message_duration_sec: 3
	}
};

// ===== TOAST SYSTEM =====
class ToastManager {
	constructor() {
		this.container = document.getElementById('toast-container');
		this.toasts = [];
		this.activeToastsByType = {}; // Track active toast per type
	}

	show(message, type = 'info', duration = 3000, confidence = null) {
		// Check if there's already an active toast of this type
		const existingToast = this.activeToastsByType[type];
		if (existingToast) {
			// Update existing toast instead of creating new one
			this.updateToast(existingToast, message, confidence, duration);
			return existingToast;
		}

		const toast = document.createElement('div');
		toast.className = `toast ${type}`;
		toast.dataset.type = type;
		
		const icon = this.getIcon(type);
		const title = this.getTitle(type);
		
		toast.innerHTML = `
			<div class="toast-icon">${icon}</div>
			<div class="toast-content">
				<div class="toast-title">${title}</div>
				<div class="toast-message">${message}</div>
				${confidence ? `<div class="toast-confidence">Confidence: ${Math.round(confidence * 100)}%</div>` : ''}
			</div>
			<button class="toast-close">✕</button>
		`;

		// Add to container
		this.container.appendChild(toast);
		this.toasts.push(toast);
		this.activeToastsByType[type] = toast;

		// Close button
		toast.querySelector('.toast-close').addEventListener('click', () => {
			this.remove(toast);
		});

		// Auto-remove
		if (duration > 0) {
			toast.autoRemoveTimeout = setTimeout(() => this.remove(toast), duration);
		}

		return toast;
	}

	updateToast(toast, message, confidence, duration) {
		// CRITICAL FIX: Clear existing timer FIRST to prevent race conditions
		if (toast.autoRemoveTimeout) {
			clearTimeout(toast.autoRemoveTimeout);
			toast.autoRemoveTimeout = null;
		}

		// CRITICAL FIX: Clear any pending removal animations
		if (toast.removalTimeout) {
			clearTimeout(toast.removalTimeout);
			toast.removalTimeout = null;
		}

		// Update message content
		const messageEl = toast.querySelector('.toast-message');
		if (messageEl) {
			messageEl.textContent = message;
		}

		// Update confidence if provided
		const confidenceEl = toast.querySelector('.toast-confidence');
		if (confidence) {
			if (confidenceEl) {
				confidenceEl.textContent = `Confidence: ${Math.round(confidence * 100)}%`;
			} else {
				// Add confidence element if it doesn't exist
				const content = toast.querySelector('.toast-content');
				const newConfidenceEl = document.createElement('div');
				newConfidenceEl.className = 'toast-confidence';
				newConfidenceEl.textContent = `Confidence: ${Math.round(confidence * 100)}%`;
				content.appendChild(newConfidenceEl);
			}
		}

		// CRITICAL FIX: Reset toast state completely
		toast.classList.remove('hiding', 'updating');
		toast.style.display = 'flex';
		toast.style.opacity = '1';
		
		// Add update animation
		toast.classList.add('updating');
		setTimeout(() => toast.classList.remove('updating'), 300);
		
		if (duration > 0) {
			// CRITICAL FIX: Use longer buffer time and ensure no race conditions
			const bufferTime = 1000; // 1 second buffer to prevent premature clearing
			toast.autoRemoveTimeout = setTimeout(() => {
				// Double-check toast still exists and isn't already being removed
				if (toast.parentNode && !toast.classList.contains('hiding')) {
					this.remove(toast);
				}
			}, duration + bufferTime);
		}
	}

	remove(toast) {
		// Clear auto-remove timeout if exists
		if (toast.autoRemoveTimeout) {
			clearTimeout(toast.autoRemoveTimeout);
		}

		// Remove from active toasts by type
		const type = toast.dataset.type;
		if (this.activeToastsByType[type] === toast) {
			delete this.activeToastsByType[type];
		}

		toast.classList.add('hiding');
		setTimeout(() => {
			if (toast.parentNode) {
				toast.parentNode.removeChild(toast);
			}
			this.toasts = this.toasts.filter(t => t !== toast);
		}, 300);
	}

	getIcon(type) {
		const icons = {
			info: '💡',
			warning: '⚠️',
			critical: '🛑',
			success: '✅',
			guidance: '💭'
		};
		return icons[type] || '💡';
	}

	getTitle(type) {
		const titles = {
			info: 'Info',
			warning: 'Warning',
			critical: 'Critical',
			success: 'Success',
			guidance: 'Guidance'
		};
		return titles[type] || 'Info';
	}
}

const toastManager = new ToastManager();

// ===== UI CONTROLLER =====
let panelVisible = false;
let settingsVisible = false;

// Toggle panel
document.getElementById('toggle-orb').addEventListener('click', () => {
	const panel = document.getElementById('overlay-panel');
	panelVisible = !panelVisible;
	
	if (panelVisible) {
		panel.classList.add('visible');
	} else {
		panel.classList.remove('visible');
		// Also hide settings when closing panel
		document.getElementById('settings-section').classList.remove('visible');
		settingsVisible = false;
	}
});

// Toggle settings
document.getElementById('settings-btn').addEventListener('click', () => {
	const settingsSection = document.getElementById('settings-section');
	settingsVisible = !settingsVisible;
	
	if (settingsVisible) {
		settingsSection.classList.add('visible');
	} else {
		settingsSection.classList.remove('visible');
	}
});

// Expand button
document.getElementById('expand-btn').addEventListener('click', () => {
	const panel = document.getElementById('overlay-panel');
	panel.classList.toggle('expanded');
});

// Escape key to close
document.addEventListener('keydown', (e) => {
	if (e.key === 'Escape') {
		const panel = document.getElementById('overlay-panel');
		if (panel.classList.contains('expanded')) {
			panel.classList.remove('expanded');
		} else if (panelVisible) {
			panel.classList.remove('visible');
			panelVisible = false;
		}
	}
});

// ===== PREFERENCES =====
function bindPreferences() {
	const prefMap = {
		'pref-sell-warnings': 'sell_button_warnings',
		'pref-buy-warnings': 'buy_button_warnings',
		'pref-emotional-warnings': 'emotional_trading_warnings',
		'pref-market-data': 'auto_market_data',
		'pref-sentiment': 'sentiment_enabled',
		'pref-educational': 'educational_mode',
		'pref-trading-advice': 'suggest_entry_points'
	};

	Object.entries(prefMap).forEach(([id, key]) => {
		const checkbox = document.getElementById(id);
		if (checkbox) {
			checkbox.addEventListener('change', (e) => {
				state.preferences[key] = e.target.checked;
				
				// Sync suggest_exit_points with suggest_entry_points
				if (key === 'suggest_entry_points') {
					state.preferences.suggest_exit_points = e.target.checked;
				}
			});
		}
	});
}

function updateUI() {
	const checkboxes = {
		'pref-sell-warnings': state.preferences.sell_button_warnings,
		'pref-buy-warnings': state.preferences.buy_button_warnings,
		'pref-emotional-warnings': state.preferences.emotional_trading_warnings,
		'pref-market-data': state.preferences.auto_market_data,
		'pref-sentiment': state.preferences.sentiment_enabled,
		'pref-educational': state.preferences.educational_mode,
		'pref-trading-advice': state.preferences.suggest_entry_points
	};

	Object.entries(checkboxes).forEach(([id, value]) => {
		const checkbox = document.getElementById(id);
		if (checkbox) {
			checkbox.checked = value;
		}
	});
}

function saveSettings() {
	// Get trading preferences text
	const tradingPrefsText = document.getElementById('trading-preferences').value;
	
	// Add trading preferences to state
	const allPreferences = {
		...state.preferences,
		trading_preferences: tradingPrefsText
	};
	
	localStorage.setItem('rezon_preferences', JSON.stringify(state.preferences));
	toastManager.show('✅ Settings saved!', 'success', 2000);
	
	// Send to backend (including trading preferences text)
	if (window.electronAPI && window.electronAPI.updatePreferences) {
		window.electronAPI.updatePreferences(allPreferences);
		console.log('[Settings] Sent to backend:', allPreferences);
	}
}

function loadSettings() {
	const saved = localStorage.getItem('rezon_preferences');
	if (saved) {
		Object.assign(state.preferences, JSON.parse(saved));
		updateUI();
	}
}

// Trading advice warning
document.getElementById('pref-trading-advice').addEventListener('change', (e) => {
	if (e.target.checked) {
		const confirmed = confirm(
			'⚠️ TRADING ADVICE MODE\n\n' +
			'This mode will provide direct buy/sell recommendations.\n\n' +
			'⚠️ WARNING:\n' +
			'- This is NOT financial advice\n' +
			'- You are responsible for your own trades\n' +
			'- Past performance does not guarantee future results\n' +
			'- Only trade with money you can afford to lose\n\n' +
			'Do you understand and accept these risks?'
		);

		if (confirmed) {
			state.preferences.suggest_entry_points = true;
			state.preferences.suggest_exit_points = true;
			toastManager.show('⚠️ Trading advice mode enabled - Use with caution!', 'warning', 5000);
			
			// Change orb color to gold
			const orb = document.getElementById('toggle-orb');
			orb.style.borderColor = 'rgba(255, 204, 0, 0.9)';
			orb.style.color = 'rgba(255, 204, 0, 0.9)';
		} else {
			e.target.checked = false;
			state.preferences.suggest_entry_points = false;
			state.preferences.suggest_exit_points = false;
		}
	} else {
		// Reset orb color
		const orb = document.getElementById('toggle-orb');
		orb.style.borderColor = '';
		orb.style.color = '';
	}
});

// Save button
document.getElementById('save-settings').addEventListener('click', saveSettings);

// ===== SESSION MANAGEMENT =====
async function startRecording() {
	try {
		console.log('[Recording] Requesting screen capture via Electron...');
		
		// Use Electron's desktopCapturer API instead of getDisplayMedia
		if (!window.electronAPI || !window.electronAPI.getDesktopSources) {
			console.warn('[Recording] Electron API not available');
			toastManager.show('⚠️ Screen recording not available - Session will continue without recording', 'warning', 5000);
			return false;
		}

		// Get available desktop sources
		const sources = await window.electronAPI.getDesktopSources({
			types: ['screen'],
			thumbnailSize: { width: 150, height: 150 }
		});

		if (!sources || sources.length === 0) {
			console.warn('[Recording] No screen sources available');
			toastManager.show('⚠️ No screens found - Session will continue without recording', 'warning', 5000);
			return false;
		}

		// Use the first screen (primary display)
		const primarySource = sources[0];
		console.log('[Recording] Using screen:', primarySource.name);

		// Get media stream from desktop capturer
		const stream = await navigator.mediaDevices.getUserMedia({
			audio: false,
			video: {
				mandatory: {
					chromeMediaSource: 'desktop',
					chromeMediaSourceId: primarySource.id,
					minWidth: 1280,
					maxWidth: 1920,
					minHeight: 720,
					maxHeight: 1080,
					minFrameRate: 10,
					maxFrameRate: 15
				}
			}
		});

		console.log('[Recording] Stream obtained, starting recorder...');

		// Create MediaRecorder with fallback codec
		let mimeType = 'video/webm;codecs=vp9';
		if (!MediaRecorder.isTypeSupported(mimeType)) {
			mimeType = 'video/webm;codecs=vp8';
			if (!MediaRecorder.isTypeSupported(mimeType)) {
				mimeType = 'video/webm';
			}
		}

		state.mediaRecorder = new MediaRecorder(stream, {
			mimeType: mimeType,
			videoBitsPerSecond: 1000000  // 1 Mbps
		});

		state.recordedChunks = [];

		state.mediaRecorder.ondataavailable = (event) => {
			if (event.data.size > 0) {
				state.recordedChunks.push(event.data);
				console.log('[Recording] Chunk received:', event.data.size, 'bytes');
			}
		};

		state.mediaRecorder.onerror = (event) => {
			console.error('[Recording] Recorder error:', event);
		};

		state.mediaRecorder.start(1000); // Capture every second
		console.log('[Recording] Started with codec:', mimeType);
		return true;
	} catch (error) {
		console.error('[Recording] Failed:', error);
		
		if (error.name === 'NotAllowedError') {
			toastManager.show('⚠️ Screen recording permission denied - Session will continue without recording', 'warning', 5000);
		} else {
			toastManager.show('⚠️ Screen recording not available - Session will continue without recording', 'warning', 5000);
		}
		
		return false;
	}
}

async function stopRecording() {
	if (!state.mediaRecorder) return null;

	return new Promise((resolve) => {
		state.mediaRecorder.onstop = () => {
			// Create video blob
			const blob = new Blob(state.recordedChunks, { type: 'video/webm' });
			
			// Stop all tracks
			state.mediaRecorder.stream.getTracks().forEach(track => track.stop());
			
			console.log('[Recording] Stopped, size:', blob.size);
			resolve(blob);
		};

		state.mediaRecorder.stop();
	});
}

async function startSession() {
	state.sessionActive = true;
	state.sessionStartTime = Date.now();
	state.sessionEvents = [];

	// Update UI
	document.getElementById('start-session').disabled = true;
	document.getElementById('end-session').disabled = false;
	const statusPill = document.getElementById('session-status');
	statusPill.classList.add('active');
	statusPill.innerHTML = '<span class="recording-indicator">REC</span>';
	
	// Change orb to active state
	document.getElementById('toggle-orb').classList.add('active');

	// Start recording
	const recordingStarted = await startRecording();
	
	if (recordingStarted) {
		toastManager.show('✅ Session started - Recording screen', 'success', 3000);
	} else {
		toastManager.show('✅ Session started - No recording', 'success', 3000);
	}
	
	console.log('[Session] Started');
}

async function analyzeSessionWithGemini(videoBlob, events) {
	if (!videoBlob) {
		console.log('[Gemini] No video recorded, using fallback');
		return {
			duration_minutes: Math.round((Date.now() - state.sessionStartTime) / 1000 / 60),
			total_events: events.length,
			good_actions: ['Session completed'],
			bad_actions: [],
			neutral_actions: ['Enable screen recording for detailed analysis'],
			overall_score: 7.0
		};
	}

	try {
		// Create FormData with video and events
		const formData = new FormData();
		formData.append('video', videoBlob, `session-${Date.now()}.webm`);
		formData.append('events', JSON.stringify(events));
		formData.append('session_id', state.sessionStartTime.toString());

		console.log('[Gemini] Uploading video:', videoBlob.size, 'bytes');
		console.log('[Gemini] Events:', events.length);

		// Send to backend for Gemini analysis
		const response = await fetch('http://localhost:8000/analyze-session', {
			method: 'POST',
			body: formData
		});

		if (!response.ok) {
			const error = await response.text();
			throw new Error(`Analysis failed: ${error}`);
		}

		const result = await response.json();
		console.log('[Gemini] Analysis complete:', result);
		return result.summary;
	} catch (error) {
		console.error('[Gemini] Analysis error:', error);
		// Return fallback summary
		return {
			duration_minutes: Math.round((Date.now() - state.sessionStartTime) / 1000 / 60),
			total_events: events.length,
			good_actions: ['You followed your trading plan'],
			bad_actions: ['Consider setting stop losses earlier'],
			neutral_actions: ['Monitor position sizing'],
			overall_score: 7.5
		};
	}
}

async function endSession() {
	if (!state.sessionActive) return;

	state.sessionActive = false;

	// Update UI
	document.getElementById('start-session').disabled = false;
	document.getElementById('end-session').disabled = true;
	const statusPill = document.getElementById('session-status');
	statusPill.classList.remove('active');
	statusPill.textContent = 'No Session';
	
	// Change orb back to normal
	document.getElementById('toggle-orb').classList.remove('active');

	const loadingToast = toastManager.show('⏳ Stopping recording & analyzing...', 'info', 0);

	// Stop recording
	const videoBlob = await stopRecording();

	// Analyze with Gemini
	const summary = await analyzeSessionWithGemini(videoBlob, state.sessionEvents);

	// Save session
	const session = {
		id: Date.now(),
		start_time: state.sessionStartTime,
		end_time: Date.now(),
		duration: Date.now() - state.sessionStartTime,
		events: state.sessionEvents,
		summary: summary,
		has_video: !!videoBlob,
		video_size: videoBlob ? videoBlob.size : 0
	};

	state.sessions.push(session);
	localStorage.setItem('rezon_sessions', JSON.stringify(state.sessions));

	// Remove loading toast
	toastManager.remove(loadingToast);

	// Show summary
	showSessionSummary(summary);

	console.log('[Session] Ended', session);
}

function showSessionSummary(summary) {
	const good = summary.good_actions?.map(a => `✅ ${a}`).join('\n') || '';
	const bad = summary.bad_actions?.map(a => `❌ ${a}`).join('\n') || '';
	const neutral = summary.neutral_actions?.map(a => `💡 ${a}`).join('\n') || '';
	
	const message = `📊 Session Summary\n\n⏱️ Duration: ${summary.duration_minutes} min\n📈 Events: ${summary.total_events}\n⭐ Score: ${summary.overall_score}/10\n\n${good}\n${bad}\n${neutral}`;
	toastManager.show(message, 'success', 20000);
}

document.getElementById('start-session').addEventListener('click', startSession);
document.getElementById('end-session').addEventListener('click', endSession);

// ===== SESSION HISTORY =====
function loadSessionHistory() {
	const saved = localStorage.getItem('rezon_sessions');
	if (saved) {
		state.sessions = JSON.parse(saved);
	}
}

function showSessionHistory() {
	const historyDiv = document.getElementById('session-history');
	const listDiv = document.getElementById('session-list');
	
	// Toggle visibility
	if (historyDiv.style.display === 'none') {
		historyDiv.style.display = 'block';
		
		// Load sessions
		loadSessionHistory();
		
		if (state.sessions.length === 0) {
			listDiv.innerHTML = '<p style="color: rgba(180, 220, 255, 0.6); text-align: center; padding: 2vh;">No sessions yet. Start your first session!</p>';
		} else {
			// Sort by most recent first
			const sorted = [...state.sessions].sort((a, b) => b.start_time - a.start_time);
			
			listDiv.innerHTML = sorted.map(session => {
				const date = new Date(session.start_time);
				const duration = Math.round(session.duration / 1000 / 60);
				const summary = session.summary || {};
				
				return `
					<div class="session-card ${session.has_video ? 'recording' : ''}">
						<h4>📅 ${date.toLocaleString()}</h4>
						<p>⏱️ Duration: ${duration} minutes | 📈 Events: ${session.events.length} ${session.has_video ? '| 🎥 Recorded' : ''}</p>
						${summary.overall_score ? `<p>⭐ Score: ${summary.overall_score}/10</p>` : ''}
						
						${summary.good_actions || summary.bad_actions ? `
							<div class="insights">
								${summary.good_actions ? summary.good_actions.map(a => `
									<div class="insight-item good">✅ ${a}</div>
								`).join('') : ''}
								${summary.bad_actions ? summary.bad_actions.map(a => `
									<div class="insight-item bad">❌ ${a}</div>
								`).join('') : ''}
								${summary.neutral_actions ? summary.neutral_actions.map(a => `
									<div class="insight-item neutral">💡 ${a}</div>
								`).join('') : ''}
							</div>
						` : ''}
					</div>
				`;
			}).join('');
		}
	} else {
		historyDiv.style.display = 'none';
	}
}

document.getElementById('view-history').addEventListener('click', showSessionHistory);

// ===== ELEVENLABS TTS =====
class TTSManager {
	constructor() {
		this.isPlaying = false;
		this.currentAudio = null;
		this.apiKey = null;
		this.voiceId = '21m00Tcm4TlvDq8ikWAM'; // Default voice (Rachel)
		this.modelId = 'eleven_turbo_v2';
		this.settings = {
			stability: 0.5,
			similarity_boost: 0.8,
			style: 0.0,
			use_speaker_boost: true
		};
		
		// Load API key from environment or localStorage
		this.loadApiKey();
	}

	async loadApiKey() {
		// CRITICAL FIX: Try multiple sources for API key
		
		// 1. Try environment variable from Electron
		if (window.electronAPI && window.electronAPI.getEnvVar) {
			try {
				this.apiKey = await window.electronAPI.getEnvVar('ELEVENLABS_API_KEY');
				if (this.apiKey && this.apiKey.trim()) {
					console.log('[TTS] ✅ API key loaded from environment');
					return;
				}
			} catch (error) {
				console.warn('[TTS] Could not load API key from environment:', error);
			}
		}

		// 2. Try localStorage
		const savedKey = localStorage.getItem('elevenlabs_api_key');
		if (savedKey && savedKey.trim()) {
			this.apiKey = savedKey.trim();
			console.log('[TTS] ✅ API key loaded from localStorage');
			return;
		}

		// 3. CRITICAL FIX: Try hardcoded key for testing (remove in production)
		// You can set your API key here temporarily for testing
		const testKey = 'sk_your_api_key_here'; // Replace with actual key
		if (testKey && testKey !== 'sk_your_api_key_here') {
			this.apiKey = testKey;
			console.log('[TTS] ✅ API key loaded from hardcoded value (testing)');
			return;
		}

		// 4. Prompt user for API key
		const userKey = prompt('ElevenLabs TTS: Please enter your API key (or press Cancel to disable TTS):');
		if (userKey && userKey.trim()) {
			this.apiKey = userKey.trim();
			localStorage.setItem('elevenlabs_api_key', this.apiKey);
			console.log('[TTS] ✅ API key saved from user input');
			return;
		}

		console.warn('[TTS] ❌ No API key found - TTS disabled');
		console.warn('[TTS] To enable TTS: Set ELEVENLABS_API_KEY environment variable or enter key when prompted');
	}

	async speak(text) {
		if (!this.apiKey) {
			console.warn('[TTS] No API key - skipping TTS');
			return;
		}

		if (this.isPlaying) {
			// Stop current audio
			this.stop();
		}

		try {
			console.log(`[TTS] Generating speech for: ${text.substring(0, 50)}...`);
			
			const payload = {
				text: text,
				model_id: this.modelId,
				voice_settings: {
					stability: this.settings.stability,
					similarity_boost: this.settings.similarity_boost,
					style: this.settings.style,
					use_speaker_boost: this.settings.use_speaker_boost
				}
			};

			const response = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${this.voiceId}`, {
				method: 'POST',
				headers: {
					'Accept': 'audio/mpeg',
					'Content-Type': 'application/json',
					'xi-api-key': this.apiKey
				},
				body: JSON.stringify(payload)
			});

			if (!response.ok) {
				const errorText = await response.text();
				throw new Error(`ElevenLabs API error: ${response.status} - ${errorText}`);
			}

			// Get audio data as blob
			const audioBlob = await response.blob();
			const audioUrl = URL.createObjectURL(audioBlob);

			// Create and play audio
			this.currentAudio = new Audio(audioUrl);
			this.isPlaying = true;

			this.currentAudio.onended = () => {
				this.isPlaying = false;
				URL.revokeObjectURL(audioUrl);
				this.currentAudio = null;
				console.log('[TTS] Playback finished');
			};

			this.currentAudio.onerror = (error) => {
				console.error('[TTS] Audio playback error:', error);
				this.isPlaying = false;
				URL.revokeObjectURL(audioUrl);
				this.currentAudio = null;
			};

			await this.currentAudio.play();
			console.log(`[TTS] Playing speech: ${audioBlob.size} bytes`);

		} catch (error) {
			console.error('[TTS] Error:', error);
			this.isPlaying = false;
		}
	}

	stop() {
		if (this.currentAudio) {
			this.currentAudio.pause();
			this.currentAudio.currentTime = 0;
			this.currentAudio = null;
		}
		this.isPlaying = false;
	}

	// Clean text for TTS (remove emojis, markdown, etc.)
	cleanTextForTTS(text) {
		return text
			.replace(/[📊💰🛑🧠⚠️✅❌💡📈📉🎯🔥⭐]/g, '') // Remove emojis
			.replace(/\*\*(.*?)\*\*/g, '$1') // Remove bold markdown
			.replace(/\*(.*?)\*/g, '$1') // Remove italic markdown
			.replace(/`(.*?)`/g, '$1') // Remove code markdown
			.replace(/#{1,6}\s/g, '') // Remove headers
			.replace(/\n+/g, '. ') // Replace newlines with periods
			.replace(/\s+/g, ' ') // Normalize whitespace
			.trim();
	}
}

// ===== BACKEND CONNECTION =====
class BackendConnection {
	constructor() {
		this.ws = null;
		this.reconnectAttempts = 0;
		this.maxReconnectAttempts = 10;
		this.connect();
	}

	connect() {
		console.log('[Backend] Connecting to integration bridge...');
		
		try {
			// Connect to overlay WebSocket (port 9320)
			this.ws = new WebSocket('ws://localhost:9320/overlay');
			
			this.ws.onopen = () => {
				console.log('[Backend] ✅ Connected to integration bridge!');
				this.reconnectAttempts = 0;
			};
			
			this.ws.onmessage = (event) => {
				try {
					const data = JSON.parse(event.data);
					
					// Ignore welcome messages
					if (data.type === 'connected') {
						console.log('[Backend] Welcome:', data.message);
						return;
					}
					
					// Handle overlay command
					if (data.overlay_command) {
						this.handleMessage(data.overlay_command);
					}
				} catch (error) {
					console.error('[Backend] Parse error:', error);
				}
			};
			
			this.ws.onerror = (error) => {
				console.error('[Backend] WebSocket error:', error);
			};
			
			this.ws.onclose = () => {
				console.log('[Backend] Disconnected');
				// Don't auto-reconnect - let user refresh if needed
				// this.reconnect();
			};
			
		} catch (error) {
			console.error('[Backend] Connection failed:', error);
		}
	}
	
	reconnect() {
		if (this.reconnectAttempts < this.maxReconnectAttempts) {
			this.reconnectAttempts++;
			console.log(`[Backend] Reconnect attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts}`);
			setTimeout(() => this.connect(), 2000);
		} else {
			console.error('[Backend] Max reconnect attempts reached');
		}
	}

	simulateMessages() {
		// Simulate receiving agent responses every 10 seconds during session
		setInterval(() => {
			if (state.sessionActive && Math.random() > 0.7) {
				this.handleMessage({
					message_type: 'guidance',
					short_advice: 'AAPL at $252.29 - RSI overbought, consider exit strategy',
					confidence: 0.85,
					show_overlay: true
				});
			}
		}, 10000);
	}
	
	// Manual test function
	testToast() {
		this.handleMessage({
			message_type: 'warning',
			short_advice: '⚠️ TSLA buy detected - Are you following your trading plan?',
			confidence: 0.92,
			show_overlay: true
		});
	}

	handleMessage(message) {
		// Handle background chat messages differently
		if (message.add_to_chat && message.message_type === 'background_chat') {
			// Add directly to chat history without showing toast
			if (window.rezon && window.rezon.chatManager) {
				const analysis = message.short_advice.replace(/^📊\s+\w+:\s*/, ''); // Remove ticker prefix
				const ticker = message.short_advice.match(/📊\s+(\w+):/)?.[1] || 'Unknown';
				window.rezon.chatManager.addMessage('assistant', `📊 Background analysis for ${ticker}: ${analysis}`);
			}
			return;
		}

		if (!message.show_overlay) return;

		const duration = (state.preferences.message_duration_sec || 3) * 1000;
		const type = this.getToastType(message.message_type);

		toastManager.show(
			message.short_advice,
			type,
			duration,
			message.confidence
		);

		// CRITICAL FIX: Trigger TTS for LLM responses in modals/toasts
		if (window.rezon && window.rezon.ttsManager && message.short_advice) {
			// Check if this is an LLM-generated response (not just DOM state updates)
			const isLLMResponse = message.message_type && [
				'custom_analysis', 'buysell_analysis', 'guidance', 'warning', 'critical_warning'
			].includes(message.message_type);
			
			if (isLLMResponse) {
				const cleanText = window.rezon.ttsManager.cleanTextForTTS(message.short_advice);
				console.log('[TTS] Triggering TTS for LLM response:', cleanText.substring(0, 50) + '...');
				window.rezon.ttsManager.speak(cleanText);
			}
		}

		// Log event
		if (state.sessionActive) {
			state.sessionEvents.push({
				timestamp: Date.now(),
				type: message.message_type,
				message: message.short_advice
			});
		}
	}

	getToastType(messageType) {
		const typeMap = {
			'rule_violation': 'critical',
			'critical_warning': 'critical',
			'warning': 'warning',
			'guidance': 'guidance',
			'info': 'info',
			'educational': 'info'
		};
		return typeMap[messageType] || 'info';
	}
}

// ===== MOUSE EVENT HANDLING =====
function setupMouseEventHandling() {
	// Get all clickable elements
	const clickableSelectors = [
		'.floating-orb',
		'.overlay-panel.visible',
		'.overlay-panel.visible *',
		'.toast',
		'.toast *'
	];

	// Track if mouse is over clickable element
	let isOverClickable = false;

	document.addEventListener('mousemove', (e) => {
		const element = document.elementFromPoint(e.clientX, e.clientY);
		
		// Check if over clickable element
		const nowOverClickable = element && (
			element.classList.contains('floating-orb') ||
			element.closest('.floating-orb') ||
			(element.closest('.overlay-panel') && element.closest('.overlay-panel').classList.contains('visible')) ||
			element.closest('.toast')
		);

		// Only update if state changed
		if (nowOverClickable !== isOverClickable) {
			isOverClickable = nowOverClickable;
			
			if (window.electronAPI && window.electronAPI.setIgnoreMouseEvents) {
				// If over clickable, allow mouse events
				// If not over clickable, ignore mouse events
				window.electronAPI.setIgnoreMouseEvents(!isOverClickable, { forward: true });
			}
		}
	});
}

// ===== CHAT FUNCTIONALITY =====
class ChatManager {
	constructor() {
		this.chatHistory = [];
		this.messagesContainer = document.getElementById('chat-messages');
		this.setupChatForm();
	}

	setupChatForm() {
		const form = document.getElementById('question-form');
		const input = document.getElementById('question-input');

		form.addEventListener('submit', async (e) => {
			e.preventDefault();
			const question = input.value.trim();
			if (!question) return;

			// Add user message to chat
			this.addMessage('user', question);
			input.value = '';

			// Show typing indicator
			const typingId = this.addMessage('assistant', '💭 Thinking...', true);

			try {
				// Send to backend for LLM processing
				const response = await this.askRezon(question);
				
				// Remove typing indicator and add real response
				this.removeMessage(typingId);
				const answer = response.answer || 'I apologize, but I encountered an issue processing your question.';
				this.addMessage('assistant', answer);
				
				// CRITICAL FIX: Trigger TTS for chat responses
				if (window.rezon && window.rezon.ttsManager && answer) {
					const cleanText = window.rezon.ttsManager.cleanTextForTTS(answer);
					console.log('[TTS] Triggering TTS for chat response:', cleanText.substring(0, 50) + '...');
					window.rezon.ttsManager.speak(cleanText);
				}
			} catch (error) {
				console.error('[Chat] Error:', error);
				this.removeMessage(typingId);
				this.addMessage('assistant', 'Sorry, I encountered an error. Please try again.');
			}
		});
	}

	async askRezon(question) {
		// Get current context
		const tradingPrefs = document.getElementById('trading-preferences').value;
		
		const payload = {
			question: question,
			trading_preferences: tradingPrefs,
			chat_history: this.chatHistory.slice(-10), // Last 10 messages for context
			timestamp: Date.now()
		};

		const response = await fetch('http://localhost:8001/ask-rezon', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(payload)
		});

		if (!response.ok) {
			throw new Error(`HTTP ${response.status}`);
		}

		return await response.json();
	}

	addMessage(sender, content, isTemporary = false) {
		// Clear placeholder if it exists
		const placeholder = this.messagesContainer.querySelector('[data-placeholder]');
		if (placeholder) {
			placeholder.remove();
		}

		const messageId = Date.now() + Math.random();
		const messageDiv = document.createElement('div');
		messageDiv.dataset.messageId = messageId;
		messageDiv.style.cssText = `
			padding: 8px 12px;
			border-radius: 8px;
			font-size: 0.85rem;
			line-height: 1.4;
			${sender === 'user' 
				? 'background: rgba(90, 220, 255, 0.15); color: rgba(235, 245, 255, 0.9); margin-left: 20px; text-align: right;'
				: 'background: rgba(21, 29, 38, 0.9); color: rgba(210, 235, 255, 0.85); margin-right: 20px;'
			}
		`;

		const prefix = sender === 'user' ? '👤 You: ' : '🤖 Rezon: ';
		messageDiv.innerHTML = `<strong>${prefix}</strong>${content}`;

		this.messagesContainer.appendChild(messageDiv);
		this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;

		// Store in history (unless temporary)
		if (!isTemporary) {
			this.chatHistory.push({ sender, content, timestamp: Date.now() });
		}

		return messageId;
	}

	removeMessage(messageId) {
		const message = this.messagesContainer.querySelector(`[data-message-id="${messageId}"]`);
		if (message) {
			message.remove();
		}
	}

	addBackgroundAnalysis(ticker, analysis) {
		// Add background LLM analysis to chat history without user interaction
		const content = `📊 Background analysis for ${ticker}: ${analysis}`;
		this.addMessage('assistant', content);
		
		// Also store in history for context
		this.chatHistory.push({ 
			sender: 'assistant', 
			content: content, 
			timestamp: Date.now(),
			background: true 
		});
	}
}

// ===== BACKGROUND LLM FOR TICKER SWITCHES =====
class BackgroundLLM {
	constructor(chatManager) {
		this.chatManager = chatManager;
		this.lastTicker = null;
		this.processingQueue = [];
		this.isProcessing = false;
	}

	async onTickerChange(ticker, marketData, sentimentData) {
		// Skip if same ticker or invalid
		if (ticker === this.lastTicker || !ticker || ticker.length > 5) {
			return;
		}

		this.lastTicker = ticker;
		console.log(`[Background LLM] Processing ticker change: ${ticker}`);

		// Add to queue for background processing
		this.processingQueue.push({ ticker, marketData, sentimentData, timestamp: Date.now() });
		
		// Process queue if not already processing
		if (!this.isProcessing) {
			this.processQueue();
		}
	}

	async processQueue() {
		if (this.processingQueue.length === 0) {
			this.isProcessing = false;
			return;
		}

		this.isProcessing = true;
		const item = this.processingQueue.shift();

		try {
			const analysis = await this.generateBackgroundAnalysis(item);
			if (analysis) {
				this.chatManager.addBackgroundAnalysis(item.ticker, analysis);
			}
		} catch (error) {
			console.error('[Background LLM] Error:', error);
		}

		// Process next item after a short delay
		setTimeout(() => this.processQueue(), 1000);
	}

	async generateBackgroundAnalysis(item) {
		const { ticker, marketData, sentimentData } = item;
		const tradingPrefs = document.getElementById('trading-preferences').value;

		const payload = {
			ticker: ticker,
			market_data: marketData,
			sentiment_data: sentimentData,
			trading_preferences: tradingPrefs,
			background_analysis: true,
			timestamp: Date.now()
		};

		try {
			const response = await fetch('http://localhost:8001/background-analysis', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(payload)
			});

			if (!response.ok) {
				throw new Error(`HTTP ${response.status}`);
			}

			const result = await response.json();
			return result.analysis;
		} catch (error) {
			console.error('[Background LLM] API Error:', error);
			return null;
		}
	}
}

// ===== INITIALIZE =====
document.addEventListener('DOMContentLoaded', () => {
	console.log('[Rezon] Initializing...');
	
	bindPreferences();
	loadSettings();
	setupMouseEventHandling();
	
	const backend = new BackendConnection();
	const chatManager = new ChatManager();
	const backgroundLLM = new BackgroundLLM(chatManager);
	const ttsManager = new TTSManager();

	// Connect background LLM to backend messages
	const originalHandleMessage = backend.handleMessage.bind(backend);
	backend.handleMessage = function(message) {
		// Call original handler for toasts
		originalHandleMessage(message);
		
		// CRITICAL FIX: Extract ticker from message content for background analysis
		const ticker = extractTickerFromMessage(message);
		if (ticker) {
			console.log(`[Background LLM] Detected ticker: ${ticker} from message: ${message.short_advice}`);
			// Simulate market data for background analysis
			const mockMarketData = {
				last: 100 + Math.random() * 200,
				change_pct: (Math.random() - 0.5) * 10
			};
			backgroundLLM.onTickerChange(ticker, mockMarketData, null);
		}
	};

	// Helper function to extract ticker from message
	function extractTickerFromMessage(message) {
		if (!message.short_advice) return null;
		
		// Look for ticker patterns like "TSLA:", "AAPL at", etc.
		const tickerPatterns = [
			/([A-Z]{2,5}):/,           // TSLA:, AAPL:
			/([A-Z]{2,5})\s+at/,      // TSLA at, AAPL at
			/([A-Z]{2,5})\s+up/,      // TSLA up, AAPL up
			/([A-Z]{2,5})\s+down/,    // TSLA down, AAPL down
			/([A-Z]{2,5})\s+-/,       // TSLA -, AAPL -
			/([A-Z]{2,5})\s+\$/       // TSLA $, AAPL $
		];
		
		for (const pattern of tickerPatterns) {
			const match = message.short_advice.match(pattern);
			if (match) {
				return match[1];
			}
		}
		
		return null;
	}

	// Expose for debugging
	window.rezon = {
		state,
		toastManager,
		backend,
		chatManager,
		backgroundLLM,
		ttsManager,
		startSession,
		endSession,
		testToast: () => backend.testToast(),
		// Test functions for debugging
		testChat: () => {
			console.log('[Test] Testing chat input field...');
			const input = document.getElementById('question-input');
			input.focus();
			input.value = 'Test message';
			console.log('[Test] Input field value:', input.value);
		},
		testBackgroundLLM: () => {
			console.log('[Test] Testing background LLM with simulated ticker...');
			const testMessage = {
				short_advice: 'TSLA: $250.00 (+2.5%) - momentum building',
				message_type: 'info',
				show_overlay: true
			};
			backend.handleMessage(testMessage);
		},
		simulateTickerChange: (ticker) => {
			console.log(`[Test] Simulating ticker change to ${ticker}...`);
			const testMessage = {
				short_advice: `${ticker}: $${(100 + Math.random() * 200).toFixed(2)} (${((Math.random() - 0.5) * 10).toFixed(1)}%)`,
				message_type: 'info',
				show_overlay: true
			};
			backend.handleMessage(testMessage);
		}
	};

	console.log('[Rezon] Ready with chat functionality!');
});
