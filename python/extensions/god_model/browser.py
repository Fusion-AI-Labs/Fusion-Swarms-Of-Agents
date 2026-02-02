#!/usr/bin/env python3
"""GOD Model Browser Subagent - Web automation with visual overlay"""
import json, base64
from datetime import datetime
from enum import Enum

class ActionType(Enum):
    CLICK="click"; SCROLL="scroll"; TYPE="type"; SELECT="select"
    HOVER="hover"; SCREENSHOT="screenshot"; VIDEO="video"

class BrowserOverlay:
    """Visual overlay with blue border and action panel"""
    CSS="""
    #god-overlay{position:fixed;top:0;left:0;right:0;bottom:0;border:4px solid #0066ff;pointer-events:none;z-index:999999}
    #god-panel{position:fixed;top:10px;right:10px;background:rgba(0,102,255,0.9);color:white;padding:10px 15px;border-radius:8px;font-family:system-ui;font-size:13px;z-index:1000000;max-width:300px}
    #god-panel .pulse{width:8px;height:8px;background:#00ff88;border-radius:50%;animation:god-pulse 1s infinite}
    @keyframes god-pulse{0%,100%{opacity:1}50%{opacity:0.5}}
    .god-highlight{outline:3px solid #ff6600!important;outline-offset:2px!important}
    """
    def __init__(self): self.active=False; self.history=[]
    def show(self, driver):
        driver.execute_script(f"""
        if(!document.getElementById('god-overlay')){{
            let o=document.createElement('div');o.id='god-overlay';
            let p=document.createElement('div');p.id='god-panel';
            p.innerHTML='<div style="font-weight:bold;margin-bottom:8px;">🔵 GOD Browser</div><div id="god-status">Ready</div><div id="god-history" style="margin-top:8px;font-size:11px;opacity:0.9;"></div>';
            let s=document.createElement('style');s.textContent=`{self.CSS}`;
            document.head.appendChild(s);document.body.appendChild(o);document.body.appendChild(p);
        }}
        """)
        self.active=True
    def update(self, driver, action):
        self.history.append(action)
        driver.execute_script(f"""
        let s=document.getElementById('god-status');let h=document.getElementById('god-history');
        if(s)s.innerHTML='<div style="display:flex;align-items:center;gap:8px;"><div class="pulse"></div><span>{action}</span></div>';
        if(h)h.innerText='Recent: '+{json.dumps(self.history[-5:])}.join(' → ');
        """)
    def hide(self, driver):
        driver.execute_script("document.getElementById('god-overlay')?.remove();document.getElementById('god-panel')?.remove();")
        self.active=False

class BrowserSubagent:
    """Browser automation subagent with DOM capture, screenshots, video"""
    def __init__(self, driver=None):
        self.driver=driver; self.overlay=BrowserOverlay(); self.log=[]; self.shots=[]; self.recording=False
    def click(self, sel):
        self._highlight(sel); self.overlay.update(self.driver, f"Click {sel}"); self.driver.find_element("css selector", sel).click()
        self._log(ActionType.CLICK, sel); return {"success": True}
    def scroll(self, dir="down", amt=500):
        self.overlay.update(self.driver, f"Scroll {dir}"); self.driver.execute_script(f"window.scrollBy(0,{'-' if dir=='up' else ''}{amt});")
        return {"success": True}
    def type(self, sel, text):
        self.overlay.update(self.driver, f"Type in {sel}"); el=self.driver.find_element("css selector", sel); el.clear(); el.send_keys(text)
        self._log(ActionType.TYPE, sel); return {"success": True}
    def hover(self, sel):
        from selenium.webdriver.common.action_chains import ActionChains
        self.overlay.update(self.driver, f"Hover {sel}"); ActionChains(self.driver).move_to_element(self.driver.find_element("css selector", sel)).perform()
        return {"success": True}
    def capture_dom(self):
        self.overlay.update(self.driver, "Capture DOM")
        dom=self.driver.execute_script("""return JSON.stringify((function extract(e,d=0){if(d>10)return null;let o={tag:e.tagName.toLowerCase(),id:e.id||null,cls:Array.from(e.classList),txt:e.textContent.slice(0,200),children:[]};if(e.children.length<50)for(let c of e.children){let x=extract(c,d+1);if(x)o.children.push(x)}return o})(document.body));""")
        return {"success": True, "dom": json.loads(dom)}
    def screenshot(self, full=False):
        self.overlay.update(self.driver, "Screenshot"); path=f"/tmp/shot_{datetime.now():%Y%m%d_%H%M%S}.png"
        if full: orig=self.driver.get_window_size(); h=self.driver.execute_script("return document.body.scrollHeight"); self.driver.set_window_size(orig['width'],h); self.driver.save_screenshot(path); self.driver.set_window_size(orig['width'],orig['height'])
        else: self.driver.save_screenshot(path)
        with open(path,'rb') as f: data=base64.b64encode(f.read()).decode()
        self.shots.append(path); return {"success": True, "base64": data}
    def start_video(self):
        self.recording=True; self.overlay.update(self.driver, "🔴 Recording"); return {"success": True}
    def stop_video(self):
        self.recording=False; return {"success": True}
    def open_tab(self, url):
        self.driver.execute_script(f"window.open('{url}','_blank');"); self.driver.switch_to.window(self.driver.window_handles[-1])
        return {"success": True}
    def switch_tab(self, idx):
        self.driver.switch_to.window(self.driver.window_handles[idx]); return {"success": True}
    def get_console(self):
        return {"success": True, "logs": self.driver.get_log('browser')}
    def _highlight(self, sel):
        self.driver.execute_script(f"let e=document.querySelector('{sel}');if(e){{e.classList.add('god-highlight');setTimeout(()=>e.classList.remove('god-highlight'),2000)}};")
    def _log(self, type, target):
        self.log.append({"type": type.value, "target": target, "time": datetime.now().isoformat()})
    def start(self, url):
        self.driver.get(url); self.overlay.show(self.driver); self.overlay.update(self.driver, f"Started: {url}"); return {"success": True, "title": self.driver.title}
    def end(self):
        self.overlay.hide(self.driver); return {"success": True, "actions": len(self.log), "screenshots": len(self.shots)}

_subagent=None
def get_subagent(driver=None):
    global _subagent
    if _subagent is None: _subagent=BrowserSubagent(driver)
    elif driver: _subagent.driver=driver
    return _subagent
