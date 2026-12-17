import requests,html,re,json,datetime,concurrent.futures,sys,pathlib,os
from urllib.parse import urlparse
path=pathlib.Path('verified.json')
old=json.loads(path.read_text('utf8'))['tracks'] if path.exists() else []
day=datetime.date.today().toordinal()
genres=['Rock','Pop','Jazz','Electronic','Classical','Hip-Hop','Folk','Instrumental','Blues','Soul-RnB']
def fetch(url,hosts,stream=False):
 for _ in range(5):
  u=urlparse(url)
  if u.scheme!='https' or u.netloc not in hosts:raise ValueError()
  r=requests.get(url,timeout=10,stream=stream,allow_redirects=False,headers={'Range':'bytes=0-2047'} if stream else {})
  if not r.is_redirect:
   r.raise_for_status()
   return r
  url=requests.compat.urljoin(url,r.headers['Location']);r.close()
 raise ValueError()
fma=['freemusicarchive.org','files.freemusicarchive.org']
def check(t):
 try:
  if not t[5]:
   page=fetch(t[3],fma).text
   t[5]=re.search(r'rel="license"[^>]+href="(https://creativecommons.org/(?:licenses|publicdomain)/[^"]+)"',page)[1]
  with fetch(t[4],fma+['prod-1.storage.jamendo.com','www.soundhelix.com'],True) as r:
   b=next(r.iter_content(2048))
   if len(b)>=512 and r.headers.get('Content-Type','').startswith('audio/') and (b.startswith(b'ID3') or (b[0]==255 and b[1]&224==224)):return t
 except Exception:pass
def batch(i):
 g=genres[i%len(genres)]
 page=1+i//len(genres)%10
 try:
  data=fetch('https://freemusicarchive.org/genre/'+g+'/?page='+str(page),fma).text
  for s in re.findall("data-track-info='([^']+)'",data)[:12]:
   x=json.loads(html.unescape(s))
   site=x['url'].replace(x['artistUrl']+'/',x['artistUrl']+'single/')
   if site.startswith('https://freemusicarchive.org/music/') and x['playbackUrl'].startswith('https://freemusicarchive.org/track/'):
    yield ['Free Music Archive',x['title'],x['artistName'],site,x['playbackUrl'],'',g]
 except Exception as e:print(type(e).__name__)
 try:
  data=fetch('https://api.openverse.org/v1/audio/?source=jamendo&category=music&page_size=20&page='+str(page)+'&q='+g,['api.openverse.org']).json()
  for x in data['results']:
   if not x['mature'] and x['creator'] and x['duration']>=90000 and x['license_url'].startswith('https://creativecommons.org/') and x['foreign_landing_url'].startswith('https://www.jamendo.com/'):
    yield ['Jamendo',html.unescape(x['title']),html.unescape(x['creator']),x['foreign_landing_url'],x['url'],x['license_url'],g]
 except Exception as e:print(type(e).__name__)
pool=concurrent.futures.ThreadPoolExecutor(4)
tested=old[:10]
for i in ([0,1,2,3] if 'seed' in sys.argv else [day%100]):
 tested.extend(batch(i))
if not old:
 for i in range(1,17):
  tested.append(['SoundHelix','SoundHelix Song '+str(i),'T. Schürger','https://www.soundhelix.com/audio-examples','https://www.soundhelix.com/examples/mp3/SoundHelix-Song-'+str(i)+'.mp3','https://www.soundhelix.com/audio-examples','Electronic'])
ok=list(filter(None,pool.map(check,tested)))
if not ok:sys.exit('No verified streams')
tracks={t[4]:t for t in old[10:]+ok}
path.write_text(json.dumps({'tracks':list(tracks.values())[-2500:]},ensure_ascii=False,separators=(',',':')),'utf8')
print(len(tracks),{s:sum(r[0]==s for r in tracks.values()) for s in set(r[0] for r in tracks.values())})
