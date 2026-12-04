import asyncio, sys, http.server, threading, functools, os
from playwright.async_api import async_playwright
WEB='/home/claude/kh/web'
# CSP like artifact: inject meta
src=open(f'{WEB}/index.html',encoding='utf-8').read()
csp='<meta http-equiv="Content-Security-Policy" content="default-src \'self\' https://cdn.jsdelivr.net https://fonts.googleapis.com https://fonts.gstatic.com; img-src \'self\' blob:; connect-src \'self\' blob:; script-src \'self\' \'unsafe-inline\' https://cdn.jsdelivr.net; style-src \'self\' \'unsafe-inline\' https://fonts.googleapis.com">'
open(f'{WEB}/_t.html','w',encoding='utf-8').write(src.replace('<meta charset="utf-8">','<meta charset="utf-8">'+csp,1))
H=functools.partial(http.server.SimpleHTTPRequestHandler,directory=WEB)
H.log_message=lambda *a:None
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8765),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    pg=await b.new_page(viewport={'width':1500,'height':950})
    errs=[]; pg.on('console',lambda m: errs.append(m.type+': '+m.text) if m.type in('error','warning') else None); pg.on('pageerror',lambda e: errs.append('PAGEERR '+str(e)))
    await pg.goto('http://127.0.0.1:8765/_t.html'); await pg.wait_for_timeout(14000)
    await pg.screenshot(path='/home/claude/kh/impact/s1.png')
    # zoom to 南星路 area
    await pg.evaluate("""()=>{}""")
    for a in sys.argv[1:]:
      ns={}; exec("async def _f(pg):\n  "+a, ns); await ns["_f"](pg)
    print('\n'.join(errs[:20]))
    await b.close()
asyncio.run(main())
