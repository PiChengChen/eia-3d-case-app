import asyncio,sys,http.server,threading,functools,json
from playwright.async_api import async_playwright
W='/home/claude/eia/app'
CSP='<meta http-equiv="Content-Security-Policy" content="default-src \'self\' https://cdn.jsdelivr.net https://fonts.googleapis.com https://fonts.gstatic.com; img-src \'self\' data: blob:; connect-src \'self\' blob:; script-src \'self\' \'unsafe-inline\' https://cdn.jsdelivr.net; style-src \'self\' \'unsafe-inline\' https://fonts.googleapis.com">'
class H(http.server.SimpleHTTPRequestHandler):
  def __init__(s,*a,**k): super().__init__(*a,directory=W,**k)
  def log_message(s,*a): pass
  def do_GET(s):
    if s.path.split('?')[0]=='/t.html':
      b=open(W+'/index.html',encoding='utf-8').read().replace('<meta charset="utf-8">','<meta charset="utf-8">'+CSP,1).encode(); s.send_response(200); s.send_header('Content-Type','text/html'); s.end_headers(); s.wfile.write(b)
    else: super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
async def run(steps,vp=(1400,860)):
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    pg=await b.new_page(viewport={'width':vp[0],'height':vp[1]}); errs=[]
    pg.on('console',lambda m: errs.append(m.type+': '+m.text[:400]) if m.type in('error','warning') else None); pg.on('pageerror',lambda e: errs.append('PAGEERR '+str(e)[:600]))
    await pg.add_init_script('window.__hold=true')
    await pg.goto(f'http://127.0.0.1:{srv.server_port}/t.html'); 
    try: await pg.wait_for_function("window.__app&&window.__app.C&&document.getElementById('load').style.display=='none'",timeout=60000)
    except Exception as e: print('LOADFAIL',str(e)[:100])
    await steps(pg); print('ERRS',len(errs)); print('\n'.join(dict.fromkeys(errs))[:3000]); await b.close()
async def shot(pg,name,i=None,secs=1):
  if i is not None: await pg.evaluate(f"(()=>{{__app.theme({i},true)}})()")
  await pg.evaluate("(()=>{for(let k=0;k<6;k++)__app.frame(.1)})()"); await pg.screenshot(path=f'/home/claude/eia/shots/{name}.jpg',type='jpeg',quality=82)
