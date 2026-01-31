// Open Fusion Swarms Of Agents in a new tab when the extension icon is clicked
chrome.action.onClicked.addListener((tab) => {
  chrome.tabs.create({ url: 'http://localhost:5000/' });
});

// Also support context menu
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
