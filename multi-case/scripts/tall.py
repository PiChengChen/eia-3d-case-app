import sys,json; from test import *; from PIL import Image
ids=[c['id'] for c in json.load(open('app/cases.json'))]if isinstance(json.load(open('app/cases.json')),list) else [c['id'] for c in json.load(open('app/cases.json'))['cases']]
async def s(pg):
  await pg.set_viewport_size({'width':390,'height':780}); k=0; o=Image.new('RGB',(390*4,780*3))
  for id in ids+[ids[-1]]:
    if id=='0920572A': continue
    await pg.evaluate(f"__app.openCase('{id}')")
    for _ in range(80):
      await pg.wait_for_timeout(500)
      if await pg.evaluate(f"__app.C&&__app.C.id=='{id}'&&document.getElementById('load').style.display=='none'"): break
    else: print('NOTLOADED',id)
    await pg.click('[data-b=sat]'); await pg.wait_for_timeout(3000)
    print(id,await pg.evaluate("document.documentElement.scrollWidth-innerWidth"),await pg.evaluate("__app.info()"),flush=True)
    await pg.evaluate("(()=>{for(let k=0;k<3;k++)__app.frame(.1)})()"); print("  after",await pg.evaluate("__app.info()"),flush=True)
    f=f"/tmp/m{k}.png"; await pg.screenshot(path=f); 
    if k<12: o.paste(Image.open(f).resize((390,780)),((k%4)*390,k//4*780))
    k+=1; o.save('shots/M.jpg')
asyncio.run(run(s))
