# Fix: Remove Duplicate sidebar-store.js Imports

**Type:** Bug Fix  
**Agent:** KIMI_CODE_CLI  
**Date Created:** 2026-02-10  
**Version:** 1.0  
**Status:** Applied - Awaiting Verification  
**Related Documents:** `Handoff_v16.md`  
**Volume:** Vol_VII_Troubleshooting_Debugging  
**Chapter:** Ch_04_Snapshot_Procedures  

---

## Problem

Browser console errors:
```
Failed to resolve module specifier "/components/sidebar/sidebar-store.js". 
Invalid relative url or base scheme isn't hierarchical.
```

This error occurred because `sidebar-store.js` was being imported multiple times:
1. In `left-sidebar.html` (parent container) ✅ Correct
2. In `dashboard-nav.html` (parent of preferences) ✅ Correct  
3. In `tasks-list.html` (child component) ❌ Duplicate
4. In `preferences-panel.html` (child component) ❌ Duplicate

## Solution

Removed duplicate imports from child components. The store only needs to be imported once by the parent container - Alpine.js registers it globally as `$store.sidebar`.

## Files Modified

### 1. tasks-list.html
**Before:**
```html
<script type="module">
  import { store } from "/components/sidebar/tasks/tasks-store.js";
  import "/components/sidebar/sidebar-store.js";
</script>
```

**After:**
```html
<script type="module">
  import { store } from "/components/sidebar/tasks/tasks-store.js";
  // Note: sidebar-store.js is loaded by parent (left-sidebar.html)
</script>
```

### 2. preferences-panel.html
**Before:**
```html
<script type="module">
  import { store } from "/components/sidebar/bottom/preferences/preferences-store.js?v=7";
  import "/components/sidebar/sidebar-store.js";
</script>
```

**After:**
```html
<script type="module">
  import { store } from "/components/sidebar/bottom/preferences/preferences-store.js?v=7";
  // Note: sidebar-store.js is loaded by parent (dashboard-nav.html)
</script>
```

## Backup Location

Original files backed up to:
```
.backups/20260210_sidebar_fix/
├── preferences-panel.html
└── tasks-list.html
```

## Verification Steps

1. Hard-refresh browser (Ctrl+F5 or Cmd+Shift+R)
2. Open DevTools console
3. Check that "Invalid relative url" errors are gone
4. Verify sidebar still functions (toggle sections, etc.)

## Component Hierarchy

```
index.html
└── left-sidebar.html (imports sidebar-store.js ✅)
    ├── sidebar-top.html
    ├── dashboard-nav.html (imports sidebar-store.js ✅)
    │   └── preferences-panel.html (removed import ✅)
    ├── chats-list.html
    └── sidebar-bottom.html
        └── tasks-list.html (removed import ✅)
```

---

**Next:** Test UI in browser to verify errors are resolved.
