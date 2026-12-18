from pathlib import Path
import os,re,json,subprocess as sp,hashlib,sqlite3,shutil,urllib.request,sys,traceback
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('SHIGUANG_DATA',str(Path(os.environ['LOCALAPPDATA'])/'ShiguangCommunity')))
DATA.mkdir(exist_ok=True,parents=True)
INBOX=DATA/'Codex生成'

AUDIO='mp3 wav wma m4a flac ogg aac opus aif aiff'.split()
IMAGE='png webp jpg jpeg bmp gif tif tiff'.split()
VIDEO='mov mp4 m4v mkv webm avi mxf'.split()
RULES={
'音效':{'转场':'转场 呼啸 划过 嗖 whoosh swoosh 滑动 swish','点击':'点击 按钮 键盘 鼠标 click tap 敲击','提示':'提示 消息 叮 铃声 ding pop 通知','冲击':'冲击 爆炸 震撼 impact hit boom 重击','搞笑':'搞笑 尴尬 乌鸦 表情 搞怪 笑声','氛围':'环境 雨声 海浪 风声 脚步 nature ambience','交易':'金币 收银 硬币 钱 cash'},
'音乐':{'轻快':'轻快 欢快 活力 可爱 happy 俏皮 轻松','舒缓':'温柔 舒缓 钢琴 治愈 piano calm 纯音乐','动感':'动感 鼓点 卡点 节奏 dance beat','情绪':'伤感 悲伤 抒情 走心','大气':'史诗 电影 大气 epic cinematic','国风':'国风 古风 琵琶 古筝'},
'贴纸':{'促销价格':'价格 到手 优惠 促销 折扣 买二 赠品 秒杀 福利','产品卖点':'即食 小时 肉厚 口感 卖点 品质 海参切面','指示标注':'箭头 手绘圈 划线 指示 标注 重点 圈出 arrow','情绪表情':'问号 疑问 惊讶 表情 震惊 emoji','文字花字':'字幕 花字 标题 文字','装饰':'爱心 星星 光效 彩带 装饰'},
'视频':{'产品实拍':'实拍 产品 美食 细节 特写','人物口播':'达人 口播 人物','场景空镜':'空镜 工厂 风景 城市 自然','转场':'转场 transition'},
'图片':{'商品':'商品 包装 产品 白底','资料':'证书 报告 截图 检测','背景':'背景 壁纸 风景'}}
for d in RULES.values():d['其他']=''
EXTRA={'开袋':'方便 直接吃 免煮 不用泡','两小时':'加工 锁鲜 捕捞 新鲜 2小时','肉厚':'肉质 刺挺 肥美','口感':'弹嫩 筋道 试吃','买二':'买赠 买2送2 买二送二 送两份','到手':'报价 多少钱 低价 钱','手绘圈':'画圈 圈一下 强调','划线':'下划线 突出 强调','疑问':'质疑 反问 不相信 问号','箭头':'指向 指一下 引导'}
def ext(p):return p.suffix[1:].lower()
def run(cmd):
 from PySide6.QtCore import QThread
 import time
 thread=QThread.currentThread()
 if thread.isInterruptionRequested():raise InterruptedError
 with sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.DEVNULL,creationflags=sp.CREATE_NO_WINDOW) as proc:
  deadline=time.monotonic()+18
  while True:
   if thread.isInterruptionRequested() or time.monotonic()>deadline:
    proc.kill();proc.communicate();raise InterruptedError
   try:return proc.communicate(timeout=.12)[0]
   except sp.TimeoutExpired:pass
def tool(n):return shutil.which(n) or str(Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Links'/(n+'.exe'))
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
 return ' '.join([s,k,sub,RULES[k].get(sub,''),r['tags'],'透明' if r['alpha'] else '','动态 动图 动效' if ext(p) in VIDEO+['gif'] else '静态' if ext(p) in IMAGE else '', '生成 codex' if r['gen'] else '',*[v for a,v in EXTRA.items() if a in p.stem]])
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

