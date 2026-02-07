#!/usr/bin/env python3
"""
Immediate hot-patch for running Fusion Swarms UI.
Injects CSS and re-renders existing messages WITHOUT browser refresh.

Since the hot_patch socket listener may not be registered yet,
this script prints a one-liner to paste in the browser console.

Usage: python hot_patch_now.py
"""

PATCH_SCRIPT = r"""
(function(){
  /* 1. Reload all CSS with cache-busting */
  document.querySelectorAll('link[rel="stylesheet"]').forEach(function(l){
    var h=l.getAttribute('href');
    if(h){var u=new URL(h,location);u.searchParams.set('_hp',Date.now());l.href=u.toString();}
  });

  /* 2. Re-render existing process step content */
  var fixed=0;
  document.querySelectorAll('.process-step-detail-content').forEach(function(step){

    /* Fix tool-arg-values with code (multi-line >200 chars) */
    step.querySelectorAll('.tool-arg-value:not(.tool-arg-code-block)').forEach(function(v){
      var t=v.textContent||'';
      if(t.indexOf('\n')!==-1 && t.length>200){
        v.classList.add('tool-arg-code-block');
        v.style.cssText='grid-column:1/-1;margin-top:4px;opacity:1';
        var p=document.createElement('pre');
        p.className='lp-neon-code tool-args-code';
        p.style.cssText='max-height:70vh;overflow-y:auto;border-radius:6px;font-size:0.78rem;line-height:1.5';
        var c=document.createElement('code');
        c.textContent=t; p.appendChild(c); v.textContent=''; v.appendChild(p);
        fixed++;
      }
    });

    /* Fix step-kvp-values with multi-line text — render with structure */
    step.querySelectorAll('.step-kvp-value').forEach(function(v){
      var t=v.textContent||'';
      if(t.indexOf('\n')!==-1 && t.length>120 && !v.querySelector('pre') && !v.classList.contains('step-kvp-value-rich')){
        v.classList.add('step-kvp-value-rich');
        v.style.cssText='grid-column:1/-1;white-space:normal;opacity:1;font-size:0.8rem;line-height:1.6;padding:4px 0';
        var h=t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
          .replace(/```([\s\S]*?)```/g,'<pre class="lp-neon-code" style="margin:6px 0;border-radius:6px;max-height:60vh;overflow-y:auto"><code>$1</code></pre>')
          .replace(/`([^`]+)`/g,'<code style="background:rgba(255,255,255,0.06);padding:1px 5px;border-radius:3px;font-size:0.78rem">$1</code>')
          .replace(/^- (.+)$/gm,'<li style="margin:2px 0">$1</li>')
          .replace(/^(#{1,3}) (.+)$/gm,function(_,hh,tt){return '<h'+hh.length+' style="margin:6px 0;font-size:'+(1.0-hh.length*0.05)+'rem;color:var(--color-primary,#8be9fd)">'+tt+'</h'+hh.length+'>';})
          .replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>')
          .replace(/\n/g,'<br>');
        if(h.indexOf('<li')!==-1){h=h.replace(/((?:<li[^>]*>.*?<\/li>\s*<br>?\s*)+)/g,'<ul style="margin:4px 0;padding-left:1.5em">$1</ul>');}
        v.innerHTML=h;
        fixed++;
      }
    });

    /* Fix terminal-output — add neon code styling */
    step.querySelectorAll('.terminal-output:not(.lp-neon-code)').forEach(function(p){
      if(p.textContent && p.textContent.length>80){
        p.classList.add('lp-neon-code');
        p.style.lineHeight='1.5';
        p.style.fontSize='0.78rem';
        fixed++;
      }
    });
  });

  /* 3. Also fix old-style KVP table values */
  document.querySelectorAll('.kvps-val pre span').forEach(function(s){
    var t=s.textContent||'';
    if(t.indexOf('\n')!==-1 && t.length>200 && !s.querySelector('code')){
      s.parentElement.classList.add('lp-neon-code');
      s.parentElement.style.cssText='max-height:60vh;overflow-y:auto;border-radius:6px;font-size:0.78rem;line-height:1.5;white-space:pre-wrap';
      fixed++;
    }
  });

  /* 4. Register hot_patch listener for future patches */
  if(window._fusionSocket && !window._hotPatchRegistered){
    window._fusionSocket.on('hot_patch',function(data){
      console.log('[HOT_PATCH] Received');
      if(data.css!==false){
        document.querySelectorAll('link[rel="stylesheet"]').forEach(function(l){
          var h=l.getAttribute('href');if(h){var u=new URL(h,location);u.searchParams.set('_hp',Date.now());l.href=u.toString();}
        });
      }
      if(data.js){try{new Function(data.js)();}catch(e){console.error('[HOT_PATCH]',e);}}
    });
    window._hotPatchRegistered=true;
    console.log('[HOT_PATCH] Socket listener registered for future patches');
  }

  console.log('[HOT_PATCH] Done: re-rendered '+fixed+' elements, CSS reloaded');
})();
""".strip()

if __name__ == "__main__":
    # Minify slightly for console paste
    oneliner = PATCH_SCRIPT.replace('\n  ', '\n')

    print("=" * 70)
    print("  FUSION SWARMS UI — HOT PATCH (no refresh needed)")
    print("=" * 70)
    print()
    print("Paste this into your browser console (F12 → Console):")
    print()
    print(oneliner)
    print()
    print("=" * 70)
    print("This will:")
    print("  1. Reload all CSS with updated styles")
    print("  2. Re-render existing compressed text as formatted markdown")
    print("  3. Add code blocks with proper formatting to tool outputs")
    print("  4. Register hot_patch socket listener for future auto-patches")
    print("=" * 70)
