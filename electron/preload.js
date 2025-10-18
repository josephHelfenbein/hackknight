const { contextBridge, ipcRenderer } = require('electron');

let config = {
  overlayWsPort: 9320,
  frameStreamPort: 9310,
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

contextBridge.exposeInMainWorld('frameCapture', {
  start: () => ipcRenderer.invoke('frame-capture:start'),
  stop: () => ipcRenderer.invoke('frame-capture:stop'),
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
