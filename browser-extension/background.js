// Context menu to open Fusion Swarms in a new tab
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: 'openFusionSwarms',
    title: 'Open Fusion Swarms Of Agents Tab',
    contexts: ['all']
  });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId === 'openFusionSwarms') {
    chrome.tabs.create({ url: 'http://localhost:9009/' });
  }
});

// Handle messages from popup
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.action === 'startServer' || msg.action === 'stopServer') {
    const command = msg.action === 'stopServer' ? 'stop' : 'start';
    chrome.runtime.sendNativeMessage(
      'com.fusionswarms.server',
      { command },
      (response) => {
        if (chrome.runtime.lastError) {
          console.error('Native messaging error:', chrome.runtime.lastError.message);
          sendResponse({ ok: false, error: chrome.runtime.lastError.message });
        } else {
          sendResponse(response || { ok: true });
        }
      }
    );
    return true; // async response
  }
});
