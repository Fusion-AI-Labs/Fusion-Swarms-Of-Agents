#!/usr/bin/env python3
"""GOD Model Vision Browser"""
import os, re
from datetime import datetime

class VisionBrowser:
    def __init__(self, base_path='.'): self.base = base_path; self.snaps = {}

    def snap(self, path):
        if not os.path.exists(path): return {'error': 'Not found'}
        with open(path, 'r', errors='ignore') as f: html = f.read()

        snap = {
            'path': path, 'size': len(html), 'time': datetime.now().isoformat(),
            'structure': {
                'doctype': '<!DOCTYPE' in html.upper(),
                'html': '<html' in html.lower(),
                'head': '<head' in html.lower(),
                'body': '<body' in html.lower(),
                'title': '<title>' in html.lower(),
                'nav': '<nav' in html.lower()
            },
            'issues': self._issues(html),
            'links': list(set(re.findall(r"""href=["']([^"']+)["']""", html))),
            'resources': {
                'css': re.findall(r"""href=["']([^"']+\.css)["']""", html),
                'js': re.findall(r"""src=["']([^"']+\.js)["']""", html)
            }
        }
        self.snaps[path] = snap
        return snap

    def _issues(self, html):
        issues = []
        if html.count('<html') != html.count('</html>'): issues.append('Unclosed html')
        if html.count('<div') > html.count('</div>'): issues.append('Unclosed divs')
        if '<!DOCTYPE' not in html.upper(): issues.append('No DOCTYPE')
        return issues

    def report(self, snap):
        lines = [f"SNAPSHOT: {snap['path']}", f"Size: {snap['size']} bytes", "", "STRUCTURE:"]
        for k, v in snap['structure'].items():
            lines.append(f"  {k}: {'✓' if v else '✗'}")
        issue_lines = [f"  ⚠ {i}" for i in snap['issues']] or ["  ✓ None"]
        lines.extend(["", "ISSUES:", *issue_lines, "", f"Links: {len(snap['links'])}", f"CSS: {len(snap['resources']['css'])}", f"JS: {len(snap['resources']['js'])}"])
        return "\n".join(lines)

_browser = None
def get_browser(base='.'):
    global _browser
    if _browser is None: _browser = VisionBrowser(base)
    return _browser
