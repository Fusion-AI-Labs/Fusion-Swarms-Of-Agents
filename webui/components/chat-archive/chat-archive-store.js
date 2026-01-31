import { createStore } from "/js/AlpineStore.js";
import { sendJsonData, toastFetchError, justToast } from "/index.js";

const model = {
  activeTab: "archive",
  search: "",
  items: [],
  stats: { archive_count: 0, archive_size_bytes: 0, trash_count: 0, trash_size_bytes: 0 },
  loading: false,
  _initialized: false,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.load();
  },

  async load() {
    this.loading = true;
    try {
      const resp = await sendJsonData("/chat_archive_list", {
        tab: this.activeTab,
        search: this.search,
      });
      this.items = resp.items || [];
      this.stats = resp.stats || this.stats;
    } catch (e) {
      toastFetchError("Error loading archive", e);
    } finally {
      this.loading = false;
    }
  },

  switchTab(tab) {
    this.activeTab = tab;
    this.search = "";
    this.load();
  },

  doSearch() {
    this.load();
  },

  async restoreChat(ctxid) {
    try {
      await sendJsonData("/chat_archive_restore", {
        ctxid,
        from_trash: this.activeTab === "trash",
      });
      justToast("Chat restored successfully", "success", 2000, "archive-restore");
      this.load();
    } catch (e) {
      toastFetchError("Error restoring chat", e);
    }
  },

  async permanentDelete(ctxid) {
    if (!confirm("Permanently delete this chat? This cannot be undone.")) return;
    try {
      await sendJsonData("/chat_trash_delete", { ctxid });
      justToast("Chat permanently deleted", "success", 2000, "archive-delete");
      this.load();
    } catch (e) {
      toastFetchError("Error deleting chat", e);
    }
  },

  formatSize(bytes) {
    if (!bytes || bytes === 0) return "0 B";
    const units = ["B", "KB", "MB", "GB"];
    let i = 0;
    let size = bytes;
    while (size >= 1024 && i < units.length - 1) {
      size /= 1024;
      i++;
    }
    return size.toFixed(i === 0 ? 0 : 1) + " " + units[i];
  },

  formatDate(iso) {
    if (!iso) return "-";
    try {
      const d = new Date(iso);
      return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
        + " " + d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
    } catch {
      return iso;
    }
  },
};

export const store = createStore("chatArchive", model);
