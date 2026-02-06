import { createStore } from "/js/AlpineStore.js";
import { getContext } from "/index.js";
import { store as chatsStore } from "/components/sidebar/chats/chats-store.js";
import { store as memoryStore } from "/components/modals/memory/memory-dashboard-store.js";
import { store as projectsStore } from "/components/projects/projects-store.js";
import * as API from "/js/api.js";

const model = {
  // State
  isVisible: true,
  banners: [],
  bannersLoading: false,
  lastBannerRefresh: 0,

  init() {
    // Initialize visibility based on current context
    this.updateVisibility();

    if (this.isVisible) {
      this.refreshBanners();
    }

    // Watch for context changes — use a moderate interval to avoid DOM thrashing
    setInterval(() => {
      this.updateVisibility();
    }, 1000);
  },

  // Update visibility based on current context
  updateVisibility() {
    const hasContext = !!getContext();
    const wasVisible = this.isVisible;
    this.isVisible = !hasContext;

    if (this.isVisible && !wasVisible) {
      this.refreshBanners();
    }
    // Stop splash animation when welcome screen hides (saves ~12 req/s)
    if (!this.isVisible && wasVisible) {
      const logoEl = document.querySelector('[x-init*="animateLogo"]');
      if (logoEl && logoEl._animInterval) {
        clearInterval(logoEl._animInterval);
        logoEl._animInterval = null;
      }
    }
  },

  // Hide welcome screen
  hide() {
    this.isVisible = false;
  },

  // Show welcome screen
  show() {
    this.isVisible = true;
    this.refreshBanners();
  },

  // Build frontend context to send to backend
  buildFrontendContext() {
    return {
      url: window.location.href,
      protocol: window.location.protocol,
      hostname: window.location.hostname,
      port: window.location.port,
      browser: navigator.userAgent,
      timestamp: new Date().toISOString(),
    };
  },

  // Frontend banner checks (most checks are on backend; add browser-only checks here)
  runFrontendBannerChecks() {
    return [];
  },

  // Call backend API for additional banners
  async runBackendBannerChecks(frontendBanners, frontendContext) {
    try {
      const response = await API.callJsonApi("/banners", {
        banners: frontendBanners,
        context: frontendContext,
      });
      return response?.banners || [];
    } catch (error) {
      console.error("Failed to fetch backend banners:", error);
      return [];
    }
  },

  // Get list of dismissed banner IDs from storage
  getDismissedBannerIds() {
    const permanent = JSON.parse(localStorage.getItem('dismissed_banners') || '[]');
    const temporary = JSON.parse(sessionStorage.getItem('dismissed_banners') || '[]');
    return new Set([...permanent, ...temporary]);
  },

  // Merge and filter banners: deduplicate by ID, skip dismissed, sort by priority
  mergeBanners(frontendBanners, backendBanners) {
    const dismissed = this.getDismissedBannerIds();
    const bannerMap = new Map();
    
    for (const banner of frontendBanners) {
      if (banner.id && !dismissed.has(banner.id)) {
        bannerMap.set(banner.id, banner);
      }
    }
    for (const banner of backendBanners) {
      if (banner.id && !dismissed.has(banner.id)) {
        bannerMap.set(banner.id, banner);
      }
    }
    
    return Array.from(bannerMap.values()).sort((a, b) => (b.priority || 0) - (a.priority || 0));
  },

  // Refresh banners: frontend checks → backend checks → merge
  async refreshBanners() {
    const now = Date.now();
    if (now - this.lastBannerRefresh < 1000) return;
    this.lastBannerRefresh = now;
    this.bannersLoading = true;
    
    try {
      const frontendContext = this.buildFrontendContext();
      const frontendBanners = this.runFrontendBannerChecks();
      const backendBanners = await this.runBackendBannerChecks(frontendBanners, frontendContext);
      this.banners = this.mergeBanners(frontendBanners, backendBanners);
    } catch (error) {
      console.error("Failed to refresh banners:", error);
      this.banners = this.runFrontendBannerChecks();
    } finally {
      this.bannersLoading = false;
    }
  },

  get sortedBanners() {
    return [...this.banners].sort((a, b) => (b.priority || 0) - (a.priority || 0));
  },

  /**
   * Dismiss a banner by ID.
   * 
   * Usage:
   *   dismissBanner('banner-id')         - Temporary dismiss (sessionStorage, cleared on browser close)
   *   dismissBanner('banner-id', true)   - Permanent dismiss (localStorage, persists across sessions)
   * 
   * Dismissed banners are filtered out in mergeBanners() and won't appear until storage is cleared.
   * 
   * @param {string} bannerId - The unique ID of the banner to dismiss
   * @param {boolean} permanent - If true, store in localStorage; if false, store in sessionStorage
   */
  dismissBanner(bannerId, permanent = false) {
    this.banners = this.banners.filter(b => b.id !== bannerId);
    
    const storage = permanent ? localStorage : sessionStorage;
    const dismissed = JSON.parse(storage.getItem('dismissed_banners') || '[]');
    if (!dismissed.includes(bannerId)) {
      dismissed.push(bannerId);
      storage.setItem('dismissed_banners', JSON.stringify(dismissed));
    }
  },

  getBannerClass(type) {
    const classes = {
      info: 'banner-info',
      warning: 'banner-warning',
      error: 'banner-error',
    };
    return classes[type] || 'banner-info';
  },

  getBannerIcon(type) {
    const icons = {
      info: 'info',
      warning: 'warning',
      error: 'error',
    };
    return icons[type] || 'info';
  },

  // Execute an action by ID
  executeAction(actionId) {
    switch (actionId) {
      case "new-chat":
        chatsStore.newChat();
        break;
      case "settings":
        // Open settings modal
        const settingsButton = document.getElementById("settings");
        if (settingsButton) {
          settingsButton.click();
        }
        break;
      case "projects":
        projectsStore.openProjectsModal();
        break;
      case "memory":
        memoryStore.openModal();
        break;
      case "website":
        window.open("https://fusion-swarms.ai", "_blank");
        break;
      case "github":
        window.open("https://github.com/SquareandCompass/Fusion-Swarms-Of-Agents", "_blank");
        break;
    }
  },

  animateLogo(el) {
    const totalFrames = 145;
    let currentFrame = 0;
    const frameInterval = 83; // ~12fps instead of 24fps — halves server load

    if (el._animInterval) clearInterval(el._animInterval);

    el._animInterval = setInterval(() => {
        // Stop animation entirely when welcome screen is hidden
        if (!this.isVisible) {
          clearInterval(el._animInterval);
          el._animInterval = null;
          return;
        }
        el.src = '/splash_images/seq_0_' + currentFrame + '.png';
        currentFrame = (currentFrame + 1) % totalFrames;
    }, frameInterval);
  },
};

// Create and export the store
const store = createStore("welcomeStore", model);
export { store };
