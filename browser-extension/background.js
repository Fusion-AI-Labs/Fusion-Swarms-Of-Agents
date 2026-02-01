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
    chrome.tabs.create({ url: 'http://localhost:5000/' });
  }
});

// Handle messages from popup
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.action === 'startServer') {
    // Try native messaging to start the server process
    try {
      chrome.nativeMessaging.sendMessage(
        'com.fusionswarms.server',
        { command: 'start' },
        (response) => {
          sendResponse(response || { ok: true });
        }
      );
    } catch {
      sendResponse({ ok: false, error: 'Native messaging not available' });
    }
    return true; // async response
  }
});
