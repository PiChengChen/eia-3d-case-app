import sys; from test import *; from PIL import Image
id=sys.argv[1]; pick=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 and sys.argv[2] else None; sat=len(sys.argv)>3 and 's' in sys.argv[3]
async def s(pg):
  await pg.evaluate(f"__app.openCase('{id}')"); 
  for _ in range(60):
    await pg.wait_for_timeout(500)
    if await pg.evaluate(f"__app.C&&__app.C.id=='{id}'&&document.getElementById('load').style.display=='none'"): break
  else: print('NOTLOADED',await pg.inner_text('#load'))
  if sat: await pg.click('[data-b=sat]'); await pg.wait_for_timeout(2500)
  n=await pg.evaluate("__app.C.themes.length"); P=pick or list(range(n)); print(n,await pg.evaluate("__app.C.themes.map(t=>t.n).join()"), await pg.evaluate("__app.info()"))
  for i in P: await shot(pg,f'g{i}',i)
  if await pg.evaluate("!!document.querySelector('#t1')"):
    for t in(0,1,2):
      await pg.click(f'#t{t}'); await pg.evaluate(f"document.getElementById('p{t}').style.cssText='overflow:visible;height:auto;max-height:none'"); h=await pg.evaluate(f"document.getElementById('p{t}').scrollHeight"); 
    print('hscroll', await pg.evaluate("document.documentElement.scrollWidth-innerWidth"))
  w=1050;h=800;r=(len(P)+1)//2; o=Image.new('RGB',(w*2,h*r))
  for k,i in enumerate(P): o.paste(Image.open(f'/home/claude/eia/shots/g{i}.jpg').crop((0,60,1050,860)),((k%2)*w,(k//2)*h))
  o.save('/home/claude/eia/shots/G.jpg',quality=80)
asyncio.run(run(s))
