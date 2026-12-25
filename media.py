from pathlib import Path
import os,re,json,subprocess as sp,hashlib,sqlite3,shutil,urllib.request,sys,traceback
ROOT=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
def _data_dir():
    if os.environ.get('SHIGUANG_DATA'):return Path(os.environ['SHIGUANG_DATA'])
    if os.environ.get('LOCALAPPDATA'):return Path(os.environ['LOCALAPPDATA'])/'ShiguangCommunity'
    return Path.home()/'.local'/'share'/'ShiguangCommunity'
DATA=_data_dir()
DATA.mkdir(exist_ok=True,parents=True)


AUDIO='mp3 wav wma m4a flac ogg aac opus aif aiff'.split()
IMAGE='png webp jpg jpeg bmp gif tif tiff'.split()
VIDEO='mov mp4 m4v mkv webm avi mxf'.split()

def _valid_rules(data):
    rules=data.get('rules');syn=data.get('synonyms',{})
    if not isinstance(rules,dict) or not rules:return False
    for subs in rules.values():
        if not isinstance(subs,dict):return False
        if not all(isinstance(v,str) for v in subs.values()):return False
    return isinstance(syn,dict) and all(isinstance(v,str) for v in syn.values())

def load_rules():
    """User rules in DATA/rules.json win; fall back to the bundled rules.json."""
    for candidate in (DATA/'rules.json',ROOT/'rules.json'):
        try:
            data=json.loads(candidate.read_text(encoding='utf-8'))
            if _valid_rules(data):
                rules={k:dict(v) for k,v in data['rules'].items()}
                for subs in rules.values():subs.setdefault('其他','')
                return rules,dict(data.get('synonyms',{}))
        except (OSError,ValueError):
            continue
    return {'其他':{'其他':''}},{}

def user_rules_path():
    """Copy the bundled rules into DATA on first use so the user can edit them."""
    target=DATA/'rules.json'
    if not target.exists():
        try:shutil.copyfile(ROOT/'rules.json',target)
        except OSError:pass
    return target

RULES,EXTRA=load_rules()
def ext(p):return p.suffix[1:].lower()
def run(cmd):
 from PySide6.QtCore import QThread
 import time
 thread=QThread.currentThread()
 if thread.isInterruptionRequested():raise InterruptedError
 with sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.DEVNULL,creationflags=getattr(sp,'CREATE_NO_WINDOW',0)) as proc:
  deadline=time.monotonic()+18
  while True:
   if thread.isInterruptionRequested() or time.monotonic()>deadline:
    proc.kill();proc.communicate();raise InterruptedError
   try:return proc.communicate(timeout=.12)[0]
   except sp.TimeoutExpired:pass
def tool(n):
    exe=n+'.exe' if os.name=='nt' else n
    for base in (ROOT,Path(sys.executable).resolve().parent):
        bundled=base/'tools'/exe
        if bundled.exists():return str(bundled)
    found=shutil.which(n)
    if found:return found
    if os.environ.get('LOCALAPPDATA'):
        return str(Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Links'/(n+'.exe'))
    return n
def classify(p,dur,alpha):
 e=ext(p);s=' '.join(p.parts[-3:]).lower()
 if e in AUDIO:
  k='音乐' if re.search('音乐|配乐|bgm|music|伴奏',s) else '音效' if re.search('音效|sfx|sound effect',s) or dur<29 else '音乐'
 elif alpha or e=='gif' or '贴纸' in s:k='贴纸'
 else:k='图片' if e in IMAGE else '视频'
 for group in (p.stem.lower(),s):
  for sub,words in RULES[k].items():
   if any(v in group for v in words.split()):return k,sub
 return k,'其他'
def inspect(p,stamp):
 e=ext(p);aud=e in AUDIO
 info=json.loads(run([tool('ffprobe'),'-v','error','-show_entries','stream=pix_fmt,width,height:format=duration','-of','json',str(p)]) or '{}')
 if not info.get('streams'):raise ValueError('无法解码')
 v=next((x for x in info['streams'] if x.get('width')),{})
 dur=float(info.get('format',{}).get('duration',0));alpha=v.get('pix_fmt','').startswith(('rgba','bgra','yuva','argb','gbrap','ya','abgr'))
 kind,sub=classify(p,dur,alpha)
 icon=DATA/(hashlib.sha1((str(p)+stamp).encode()).hexdigest()+'.png')
 cmd=[tool('ffmpeg'),'-loglevel','error','-y','-threads','2']
 if not aud and dur>.6:cmd+=['-ss',str(min(1,dur*.4))]
 cmd+=['-i',str(p)]
 if aud:cmd+=['-filter_complex','[0:a]atrim=end=90,aresample=8000,showwavespic=s=360x130:colors=0x66e1c4:scale=sqrt[out]','-map','[out]']
 else:cmd+=['-vf','scale=360:204:force_original_aspect_ratio=decrease,format=rgba']
 run(cmd+['-frames:v','1',str(icon)])
 return dict(path=str(p),stamp=stamp,kind=kind,sub=sub,icon=str(icon),dur=dur,alpha=alpha,size=str(v.get('width',''))+'×'+str(v.get('height','')) if v else '',tags='',fav=False)
def words(r):
 p=Path(r['path']);k=r['kind'];sub=r['sub'];s=' '.join(p.parts[-3:]).lower()
 return ' '.join([s,k,sub,RULES[k].get(sub,''),r['tags'],'透明' if r['alpha'] else '','动态 动图 动效' if ext(p) in VIDEO+['gif'] else '静态' if ext(p) in IMAGE else '',*[v for a,v in EXTRA.items() if a in p.stem]])
def search(q,r):
 s=words(r);q=q.lower().strip()
 if not q:return 1
 if q in Path(r['path']).stem.lower():return 100
 if q in s:return 70
 tokens=re.findall('[a-z0-9]+|[一-鿿]+',q)
 hits=set()
 for token in tokens:
  if token in s:hits.add(token)
  elif not token.isascii():
   hits.update(token[i:i+2] for i in range(len(token)-1) if token[i:i+2] in s)
 return len(hits)

