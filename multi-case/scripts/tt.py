import sys; from test import *; from PIL import Image
# tt.py out  id:themeName,... 
J=[a.split(':') for a in sys.argv[2:]]
async def s(pg):
  cur=None; n=len(J); W=700;H=533; o=Image.new('RGB',(W*3,H*((n+2)//3)))
  for k,(id,nm) in enumerate(J):
    if id!=cur:
      await pg.evaluate(f"__app.openCase('{id}')")
      for _ in range(90):
        await pg.wait_for_timeout(400)
        if await pg.evaluate(f"__app.C&&__app.C.id=='{id}'&&document.getElementById('load').style.display=='none'"): break
      else: print('NOTLOADED',id,await pg.inner_text('#load'))
      cur=id
    i=await pg.evaluate(f"(__app.C.themes||[]).findIndex(t=>t.n=='{nm}')") if not nm.isdigit() else int(nm)
    if i<0: print('no theme',nm); continue
    await shot(pg,f'k{k}',i); o.paste(Image.open(f'/home/claude/eia/shots/k{k}.jpg').crop((0,60,1050,860)).resize((W,H)),((k%3)*W,k//3*H)); o.save('/home/claude/eia/shots/'+sys.argv[1])
asyncio.run(run(s))
