const { contextBridge, ipcRenderer } = require('electron');

let config = {
  overlayWsPort: 9320,
  tradingViewPort: 9312,
};

const configSubscribers = new Set();

ipcRenderer.on('overlay:config', (_, payload) => {
  config = { ...config, ...(payload || {}) };
  configSubscribers.forEach((subscriber) => {
    try {
      subscriber({ ...config });
    } catch (error) {
      console.error('[preload] config subscriber failed', error);
    }
  });
});

contextBridge.exposeInMainWorld('overlayWindow', {
  toggleFullscreen: (isFullscreen) => ipcRenderer.invoke('overlay:toggle-fullscreen', isFullscreen),
  setIgnoreMouse: (ignore) => ipcRenderer.send('overlay:set-ignore-mouse', ignore),
});

contextBridge.exposeInMainWorld('hackKnightConfig', {
  get: () => ({ ...config }),
  subscribe: (callback) => {
    if (typeof callback !== 'function') {
      return () => {};
    }

    configSubscribers.add(callback);
    callback({ ...config });

    return () => {
      configSubscribers.delete(callback);
    };
  },
});

contextBridge.exposeInMainWorld('electronAPI', {
  sendTradingViewEvent: (event) => ipcRenderer.send('tradingview:event', event),
  updatePreferences: (preferences) => ipcRenderer.invoke('preferences:update', preferences),
  setIgnoreMouseEvents: (ignore, options) => ipcRenderer.send('set-ignore-mouse-events', ignore, options),
  getDesktopSources: (options) => ipcRenderer.invoke('desktop-capturer:get-sources', options),
});
