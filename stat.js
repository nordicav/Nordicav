/* Besöksstatistik (Cloudflare Web Analytics, utan cookies).
   ?ejstat stänger av statistiken för den här webbläsaren tills ?ejstat=av öppnas. */
(function(){
  var KEY='analytics_excluded', q=/[?&]ejstat(?:=([^&]*))?(?:&|$)/.exec(location.search), off=false, saved=true;
  try{
    if(q){ if(q[1]==='av') localStorage.removeItem(KEY); else localStorage.setItem(KEY,'true'); }
    off=localStorage.getItem(KEY)==='true';
  }catch(e){ saved=false; }
  if(q&&q[1]!=='av') off=true;
  if(q){
    var msg=!saved?'Det gick inte att spara inställningen i den här webbläsaren.':off?'Statistiken är avstängd för den här webbläsaren.':'Statistiken är påslagen igen för den här webbläsaren.';
    var show=function(){var d=document.createElement('div');d.setAttribute('role','status');d.textContent=msg;
      d.style.cssText='position:fixed;left:16px;right:16px;bottom:calc(16px + env(safe-area-inset-bottom,0px));z-index:99;background:#14171b;color:#fff;padding:14px 16px;border-radius:12px;text-align:center;font:600 15px system-ui,sans-serif';
      document.body.appendChild(d);setTimeout(function(){d.remove()},8000)};
    if(document.body) show(); else document.addEventListener('DOMContentLoaded',show);
  }
  if(off) return;
  var s=document.createElement('script');
  s.defer=true; s.src='https://static.cloudflareinsights.com/beacon.min.js';
  s.setAttribute('data-cf-beacon','{"token": "9c023e70b9904fffade505dba3a6375d"}');
  document.head.appendChild(s);
})();
