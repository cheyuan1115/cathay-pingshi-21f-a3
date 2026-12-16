from PIL import Image,ImageStat
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json,time
def verify(i):
 p=Path('walk8/views')/str(i)
 for t in range(180):
  if p.with_suffix('.jpg').exists():break
  time.sleep(1)
 src=p.with_suffix('.jpg')
 with Image.open(src) as im:
  assert im.size==(5120,2560)
  im.draft('RGB',(1280,640))
  im.load()
  im.resize((1280,640),Image.Resampling.LANCZOS).save('walk8/quick/%s.jpg'%i,quality=81,optimize=True)
  contrast=ImageStat.Stat(im.convert('L')).stddev[0]
 with Image.open(p.with_suffix('.png')) as d:
  assert d.size==(768,384)
  gray=d.convert('L')
  if d.mode!='L': gray.save(p.with_suffix('.png'),optimize=True)
  near=gray.crop((0,180,768,204)).getextrema()[1]
 return (i,round(contrast,2),round(255/max(near,1)-1,2),sha256(src.read_bytes()).hexdigest())
with ThreadPoolExecutor(5) as pool:
 a=list(pool.map(verify,range(len(json.load(open('walk8/nav.json'))['points']))))
print(len(a),len(set(i[3] for i in a)),sorted((i[1],i[0]) for i in a)[:6],sorted((i[2],i[0]) for i in a)[:6])
