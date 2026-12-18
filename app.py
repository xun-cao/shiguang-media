from media import *
import threading, time
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
K=Qt.ItemDataRole.UserRole
def button(t,fn,style=''):
 a=QPushButton(t);a.setCursor(Qt.PointingHandCursor);a.clicked.connect(fn);a.setObjectName(style);return a
def line(layout,*items):
 row=QHBoxLayout()
 for w in items:row.addWidget(w)
 layout.addLayout(row)
def tile(r):
 m=QPixmap(360,204);m.fill(QColor('#29343f'));p=QPainter(m)
 if r['alpha']:
  for j in range(0,204,18):
   for i in range(0,360,18):
    if (i+j)%36:p.fillRect(i,j,18,18,QColor('#34424d'))
 z=QPixmap(r['icon']);p.drawPixmap((360-z.width())//2,(204-z.height())//2,z)
 p.end();return m
class Scan(QThread):
 found=Signal(object);done=Signal(int)
 def run(self):
  bad=0;seen=set()
  for path,gen in self.sources:
   if self.isInterruptionRequested():break
   root=Path(path)
   for p in root.rglob('*') if root.is_dir() else [root]:
    if self.isInterruptionRequested():break
    if ext(p) not in AUDIO+IMAGE+VIDEO or not p.is_file() or p in seen:continue
    seen.add(p)
    try:
     st=p.stat();stamp=str(st.st_mtime_ns)+'-'+str(st.st_size)
     if self.old.get(str(p))==(stamp,gen):continue
     r=inspect(p,stamp);r['sourcegen']=r['gen']=gen;self.found.emit(r)
    except Exception as e:bad+=1;print(p,e)
  self.done.emit(bad)
class Brain(QObject):
 def start(self):threading.Thread(target=self.run,daemon=True).start()
 result=Signal(str)
 def run(self):
  try:
   url='http://127.0.0.1:11434/api/'
   models=json.load(urllib.request.urlopen(url+'tags',timeout=2))['models']
   body={'model':models[0]['name'],'stream':False,'prompt':'为剪辑素材库搜索扩展关键词，只返回不超过6个中文词，用空格分隔。可用分类：'+str([s for d in RULES.values() for s in d])+'。查询：'+self.q}
   self.result.emit(json.load(urllib.request.urlopen(url+'generate',json.dumps(body).encode(),timeout=45))['response'][:100])
  except Exception:self.result.emit('')
class LibraryTree(QTreeWidget):
 assign=Signal(str,object)
 def startDrag(self,actions):
  node=self.currentItem()
  if not node or not node.data(0,K):return
  m=QMimeData();m.setData('application/x-shiguang-order',node.data(0,K).encode())
  drag=QDrag(self);drag.setMimeData(m);drag.setPixmap(self.viewport().grab(self.visualItemRect(node)))
  drag.setHotSpot(QPoint(12,10));drag.exec(Qt.CopyAction);self.hide_line()
 def hide_line(self):
  if hasattr(self,'marker'):self.marker.hide()
 def destination(self,e):
  self.hide_line()
  node=self.window().nodes.get(bytes(e.mimeData().data('application/x-shiguang-order')).decode())
  pos=e.position().toPoint();target=self.itemAt(pos)
  if not node:return None
  parent=node.parent() or self.invisibleRootItem()
  if not target and self.topLevelItemCount() and pos.y()>self.visualItemRect(parent.child(parent.childCount()-1)).bottom():
   target=parent.child(parent.childCount()-1)
  if not target or target.parent()!=node.parent():return None
  rect=self.visualItemRect(target);after=pos.y()>=rect.center().y() or not target.data(0,K)
  index=parent.indexOfChild(target)+int(after)
  if not hasattr(self,'marker'):
   self.marker=QFrame(self.viewport());self.marker.setAttribute(Qt.WA_TransparentForMouseEvents);self.marker.setStyleSheet('background:#73e4c3')
  self.marker.setGeometry(rect.left(),rect.bottom()-1 if after else rect.top(),rect.width(),3);self.marker.show();self.marker.raise_()
  return node,index-int(index>parent.indexOfChild(node))
 def target(self,e):
  node=self.itemAt(e.position().toPoint())
  return node.data(0,K) if node else None
 def dragEnterEvent(self,e):
  if e.source() is self or (isinstance(e.source(),Grid) and e.mimeData().hasUrls()):e.acceptProposedAction()
  else:e.ignore()
 def dragMoveEvent(self,e):
  if e.source() is self:
   if self.destination(e):e.acceptProposedAction()
   else:e.ignore()
   return
  key=self.target(e)
  self.highlight(key)
  if key:e.acceptProposedAction()
  else:e.ignore()
 def highlight(self,key):
  self.clear_highlight()
  if key:
   self.hovered=self.window().nodes.get(key)
   if self.hovered:self.hovered.setBackground(0,QColor('#236858'))
 def clear_highlight(self):
  if getattr(self,'hovered',None):
   try:self.hovered.setBackground(0,QBrush())
   except RuntimeError:pass
   self.hovered=None
 def dragLeaveEvent(self,e):
  self.hide_line();self.clear_highlight();super().dragLeaveEvent(e)
 def dropEvent(self,e):
  if e.source() is self:
   dest=self.destination(e);self.hide_line()
   if dest:self.window().reorder(*dest);e.acceptProposedAction()
   else:e.ignore()
   return
  self.clear_highlight()
  key=self.target(e)
  if key and isinstance(e.source(),Grid):
   e.setDropAction(Qt.CopyAction);e.accept()
   self.assign.emit(key,[str(Path(u.toLocalFile())) for u in e.mimeData().urls()])
  else:e.ignore()
class Grid(QListWidget):
 again=Signal()
 def mousePressEvent(self,e):
  item=self.itemAt(e.pos())
  if e.button()==Qt.RightButton:return
  self.repeat=bool(item and item==self.currentItem() and item.isSelected() and not item.data(K+1) and e.button()==Qt.LeftButton and not e.modifiers())
  super().mousePressEvent(e)
 def mouseReleaseEvent(self,e):
  repeat=getattr(self,'repeat',False) and self.itemAt(e.pos())==self.currentItem() and e.button()==Qt.LeftButton
  self.repeat=False
  super().mouseReleaseEvent(e)
  if repeat:self.again.emit()

 def startDrag(self,actions):
  self.repeat=False
  urls=[QUrl.fromLocalFile(x.data(K)) for x in self.selectedItems() if x.data(K) and not x.data(K).startswith("v:") and Path(x.data(K)).exists()]
  if not urls:return
  m=QMimeData();m.setUrls(urls);drag=QDrag(self);drag.setMimeData(m);drag.setPixmap(self.currentItem().icon().pixmap(100,56));drag.exec(Qt.CopyAction)
class App(QMainWindow):
 def __init__(self):
  super().__init__();self.setWindowTitle('拾光  /  剪辑素材库');self.resize(1240,785);self.setAcceptDrops(True)
  self.db=sqlite3.connect(DATA/'media.db');self.db.executescript('create table if not exists assets(p text primary key,j text);create table if not exists roots(p text primary key,g int);')
  self.rows={p:json.loads(j) for p,j in self.db.execute('select * from assets')}
  self.sources={p:bool(g) for p,g in self.db.execute('select * from roots')}
  INBOX.mkdir(exist_ok=True);self.sources[str(INBOX)]=True
  self.scope='全部素材';self.current=None;self.worker=None;self.brain=None;self.closing=False;self.pending=0;self.saved=time.monotonic();self.batch=QTimer(self);self.batch.timeout.connect(self.more)
  host=QWidget();self.setCentralWidget(host);main=QHBoxLayout(host);main.setContentsMargins(16,16,16,16);main.setSpacing(16)
  side=QVBoxLayout();main.addLayout(side);title=QLabel('拾光  /  MEDIA');title.setObjectName('brand');side.addWidget(title)
  self.nav=QListWidget();self.nav.addItems(['全部素材','我的收藏','Codex 生成',*RULES]);self.nav.setCurrentRow(0)
  self.tabs=QTabWidget();self.tabs.setFixedWidth(215);side.addWidget(self.tabs)
  self.db.executescript('create table if not exists folders(id integer primary key, name text unique collate nocase);create table if not exists members(id integer,p text,primary key(id,p));')
  self.db.execute('create table if not exists links(dst text,p text,primary key(dst,p))')
  self.backlinks={};self.linked=set()
  self.db.execute('create table if not exists tree_order(parent text primary key,keys_json text)')
  self.tree=LibraryTree();self.tree.setDragDropMode(QAbstractItemView.DragDrop);self.tree.setDragEnabled(True);self.tree.setAcceptDrops(True);self.tree.assign.connect(self.assign)
  self.tree.setContextMenuPolicy(Qt.CustomContextMenu);self.tree.customContextMenuRequested.connect(self.tree_menu)
  self.tree.setToolTip('上下拖动同级文件夹排序，或右键上移、下移。拖入素材只建立关联。')
  self.tree.setHeaderHidden(True);self.tree.setIndentation(15);self.tree.setUniformRowHeights(True)
  self.tree.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel);self.tree.header().setStretchLastSection(False);self.tree.header().setSectionResizeMode(QHeaderView.ResizeToContents)
  self.tabs.addTab(self.nav,'智能分类');self.tabs.addTab(self.tree,'原文件夹')
  self.recursive=QCheckBox('包含子文件夹');self.recursive.setChecked(False);self.recursive.hide();side.addWidget(self.recursive)
  self.nodes={};self.rebuild_tree()
  self.up=button('↑  上一级',self.go_up);side.addWidget(self.up)
  side.addWidget(button('打开生成收件箱',lambda:os.startfile(INBOX)));side.addWidget(button('管理导入来源',self.manage));side.addWidget(button('刷新素材库',self.scan))
  center=QVBoxLayout();main.addLayout(center,1)
  self.q=QLineEdit();self.q.setPlaceholderText('搜索名称、标签或用途，如「强调价格」「转场嗖」');self.q.setClearButtonEnabled(True);self.q.setMinimumWidth(140)
  self.ai=button('本地 AI',self.expand);line(center,self.q,self.ai,button('导入文件',self.files),button('添加目录',self.folder,'primary'))
  self.head=QLabel();self.head.setObjectName('heading');self.head.setMinimumWidth(50);self.head.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred);self.sub=QComboBox();self.sub.setMinimumWidth(116);self.fmt=QComboBox();self.fmt.addItems(['所有格式','动态','静态','音频','透明']);line(center,self.head,self.sub,self.fmt)
  self.grid=g=Grid();g.setViewMode(QListView.IconMode);g.setResizeMode(QListView.Adjust);g.setMovement(QListView.Static);g.setIconSize(QSize(166,94));g.setGridSize(QSize(190,162));g.setSelectionMode(QAbstractItemView.ExtendedSelection);g.setDragEnabled(True);g.setDragDropMode(QAbstractItemView.DragOnly);g.setWordWrap(False);g.setTextElideMode(Qt.ElideMiddle);center.addWidget(g)
  self.status=QLabel('拖动文件夹或素材到左侧分类  ·  仅添加关联');center.addWidget(self.status)
  self.right=QWidget();self.right.setFixedWidth(280);main.addWidget(self.right);right=QVBoxLayout(self.right);right.setContentsMargins(0,0,0,0)
  self.name=QLabel('素材预览');self.name.setObjectName('heading');right.addWidget(self.name)
  self.stack=QStackedWidget();self.stack.setFixedSize(280,208);self.still=QLabel('选择卡片查看素材');self.still.setAlignment(Qt.AlignCenter);self.video=QLabel();self.video.setAlignment(Qt.AlignCenter);self.stack.addWidget(self.still);self.stack.addWidget(self.video);right.addWidget(self.stack)
  self.player=QMediaPlayer(self);self.out=QAudioOutput(self);self.out.setVolume(.55);self.player.setAudioOutput(self.out);from PySide6.QtMultimedia import QVideoSink;self.sink=QVideoSink(self);self.sink.videoFrameChanged.connect(self.display);self.player.setVideoSink(self.sink);self.player.setLoops(-1);self.player.errorOccurred.connect(lambda *a:self.status.setText("预览失败，请检查格式或原文件"))
  self.slide=QSlider(Qt.Horizontal);self.slide.sliderMoved.connect(self.player.setPosition);self.player.durationChanged.connect(lambda d:self.slide.setRange(0,d));self.player.positionChanged.connect(lambda t:self.slide.setValue(t) if not self.slide.isSliderDown() else None)
  self.play=button('播放 / 暂停',self.toggle);line(right,self.play,self.slide)
  self.meta=QLabel();right.addWidget(self.meta)
  right.addWidget(QLabel('分类与标签'));self.kind=QComboBox();self.kind.addItems(RULES.keys());self.category=QComboBox();self.kind.currentTextChanged.connect(self.updatecats);self.updatecats();line(right,self.kind,self.category)
  self.tags=QLineEdit();self.tags.setPlaceholderText('自定标签，空格分隔');right.addWidget(self.tags)
  self.fav=QCheckBox('加入收藏');self.gen=QCheckBox('Codex 生成');line(right,self.fav,self.gen)
  right.addWidget(button('保存当前素材信息',self.save,'primary'));line(right,button('定位原文件',self.locate),button('复制路径',self.copy))
  right.addStretch();note=QLabel('单击播放或暂停，Ctrl 多选拖出。\n导入仅记录路径，不移动原文件。\n生成收件箱每 15 秒自动检查。');note.setObjectName('note');right.addWidget(note)
  self.nav.currentTextChanged.connect(self.scopechange);self.sub.currentTextChanged.connect(self.refresh);self.fmt.currentTextChanged.connect(self.refresh)
  self.delay=QTimer(self);self.delay.setSingleShot(True);self.delay.timeout.connect(self.refresh);self.q.textChanged.connect(lambda:self.delay.start(190))
  g.setContextMenuPolicy(Qt.CustomContextMenu);g.customContextMenuRequested.connect(self.asset_menu);g.again.connect(self.toggle)
  g.currentItemChanged.connect(self.select);g.itemDoubleClicked.connect(self.open_card);QShortcut(QKeySequence('Space'),g,activated=self.toggle)
  self.tabs.currentChanged.connect(self.mode);self.tree.currentItemChanged.connect(self.folder_change);self.recursive.toggled.connect(self.refresh)
  self.tabs.setCurrentIndex(1)
  initial=next((k for k in self.sources if k not in [str(INBOX),] and k in self.nodes),None)
  if initial:self.tree.setCurrentItem(self.nodes[initial])
  self.timer=QTimer(self);self.timer.timeout.connect(lambda:self.scan(True));self.timer.start(15000);QTimer.singleShot(10,self.scan);self.setWindowIcon(QIcon(str(ROOT/"logo.ico")))
 def folders(self):
  return {f'v:{i}':n for i,n in self.db.execute('select id,name from folders order by id')}
 def active_folder(self):
  node=self.tree.currentItem()
  return node.data(0,K+2) if node and self.tabs.currentIndex()==1 else None
 def edit_folder(self,key=None):
  old=self.folders().get(key,'')
  text,ok=QInputDialog.getText(self,'重命名虚拟文件夹' if old else '新建虚拟文件夹','文件夹名称（只在拾光中显示）',text=old)
  text=text.strip()
  if not ok or not text:return
  try:
   if old:self.db.execute('update folders set name=? where id=?',(text,int(key[2:])))
   else:key='v:'+str(self.db.execute('insert into folders(name) values(?)',(text,)).lastrowid)
   self.db.commit()
  except sqlite3.IntegrityError:
   QMessageBox.information(self,'拾光','这个名称已经存在');return
  self.sync_folders();return key
 def sync_folders(self):
  self.tree.blockSignals(True)
  for key,name in self.folders().items():
   node=self.nodes.get(key)
   if node is None:
    node=QTreeWidgetItem();self.tree.insertTopLevelItem(1+sum(k.startswith('v:') for k in self.nodes),node);self.nodes[key]=node
    node.setData(0,K,key);node.setData(0,K+2,key);node.setForeground(0,QColor('#79e6c5'))
   count=self.db.execute('select count(*) from members where id=?',(int(key[2:]),)).fetchone()[0]
   node.setText(0,f'◇ {name}  ({count})');node.setToolTip(0,'虚拟文件夹 · '+name+'，可拖入素材')
  self.tree.blockSignals(False)
 def assign(self,key,paths,remove=False):
  if key not in self.nodes:return
  virtual=key.startswith('v:')
  paths=[p for p in dict.fromkeys(paths) if p and not p.startswith('v:')]
  if not virtual and not remove:
   paths=[p for p in paths if not Path(key).is_relative_to(p) and Path(p).parent!=Path(key)]
   if not paths:self.status.setText('已在此目录内，或目标为自身及下级目录');return
  for path in paths:
   if path not in self.rows and path in self.pending_files:self.add(self.pending_files[path])
  ids=[(int(key[2:]) if virtual else key,p) for p in paths if remove or p in self.rows or p in self.nodes]
  before=self.db.total_changes
  table,col=('members','id') if virtual else ('links','dst')
  self.db.executemany(f'delete from {table} where {col}=? and p=?' if remove else f'insert or ignore into {table} values(?,?)',ids)
  num=self.db.total_changes-before;self.db.commit();self.sync_folders()
  if self.tree.currentItem().data(0,K)==key:self.refresh()
  self.status.setText(('移除' if remove else '新增')+f' {num} 项关联 · 原文件未改动')
 def sibling_keys(self,parent):
  return [parent.child(i).data(0,K) for i in range(parent.childCount()) if parent.child(i).data(0,K)]
 def restore_order(self):
  for name,raw in self.db.execute('select parent,keys_json from tree_order'):
   parent=self.nodes.get(name) if name else self.tree.invisibleRootItem()
   if not parent:continue
   keys=self.sibling_keys(parent);valid=set(keys)
   ordered=[k for k in json.loads(raw) if k in valid]
   for i,k in enumerate(ordered,start=int(not name)):
    node=self.nodes[k];idx=parent.indexOfChild(node)
    if idx!=i:parent.insertChild(i,parent.takeChild(idx))
 def reorder(self,node,index):
  if not node or not node.data(0,K):return
  parent=node.parent() or self.tree.invisibleRootItem()
  old=parent.indexOfChild(node)
  if old==index or not int(node.parent() is None)<=index<parent.childCount():return
  current=self.tree.currentItem()
  expanded=[n for n in self.nodes.values() if n.isExpanded()]
  self.tree.blockSignals(True);parent.insertChild(index,parent.takeChild(old))
  for n in expanded:n.setExpanded(True)
  self.tree.setCurrentItem(current);self.tree.blockSignals(False);self.tree.scrollToItem(node)
  self.db.execute('insert or replace into tree_order values(?,?)',(parent.data(0,K) or '',json.dumps(self.sibling_keys(parent))));self.db.commit()
  if self.tabs.currentIndex()==1 and (current==parent or (not node.parent() and current==self.tree.topLevelItem(0))):self.refresh()
  self.status.setText('已保存文件夹顺序')
 def tree_menu(self,pos):
  node=self.tree.itemAt(pos);key=node.data(0,K+2) if node else None
  m=QMenu(self);create=m.addAction('新建虚拟文件夹')
  if key:
   rename=m.addAction('重命名');delete=m.addAction('删除虚拟文件夹')
  move={}
  if node and node.data(0,K):
   parent=node.parent() or self.tree.invisibleRootItem();i=parent.indexOfChild(node)
   first=int(node.parent() is None);last=parent.childCount()-1
   m.addSeparator()
   for title,j in [('上移',i-1),('下移',i+1),('置顶',first),('置底',last)]:
    action=m.addAction(title);action.setEnabled(first<=j<=last and j!=i);move[action]=j
  act=m.exec(self.tree.viewport().mapToGlobal(pos))
  if act in move:self.reorder(node,move[act]);return
  if act==create:
   new=self.edit_folder()
   if new:self.tree.scrollToItem(self.nodes[new]);self.status.setText('已新建，可拖入素材或右键素材添加')
  elif key and act==rename:
   self.edit_folder(key)
   if self.active_folder()==key:self.refresh()
  elif key and act==delete and QMessageBox.question(self,'删除虚拟文件夹','仅删除分类及关联，原文件会保留。继续吗？')==QMessageBox.Yes:
   for parent,raw in self.db.execute('select parent,keys_json from tree_order').fetchall():
    self.db.execute('update tree_order set keys_json=? where parent=?',(json.dumps([x for x in json.loads(raw) if x!=key]),parent))
   for table in ['members','folders']:self.db.execute('delete from '+table+' where id=?',(int(key[2:]),))
   self.db.commit();self.rebuild_tree();self.refresh()
 def asset_menu(self,pos):
  item=self.grid.itemAt(pos)
  if not item or item.data(K).startswith("v:"):return
  if not item.isSelected():self.grid.clearSelection();item.setSelected(True)
  paths=[i.data(K) for i in self.grid.selectedItems() if not i.data(K).startswith("v:")]
  key=self.active_folder();m=QMenu(self);create=m.addAction('新建虚拟文件夹并添加')
  actions={m.addAction('添加到  ·  '+name):k for k,name in self.folders().items() if k!=key}
  target=self.tree.currentItem().data(0,K) if self.tabs.currentIndex()==1 else None
  attached=[x for x in paths if x in self.linked]
  remove=m.addAction('移除关联（保留原文件）') if target and attached else None
  act=m.exec(self.grid.viewport().mapToGlobal(pos))
  if act==create:
   new=self.edit_folder()
   if new:self.assign(new,paths)
  elif act in actions:self.assign(actions[act],paths)
  elif remove and act==remove:self.assign(target,attached,True)
 def updatecats(self,*a):self.category.clear();self.category.addItems(RULES[self.kind.currentText()].keys())
 def rebuild_tree(self):
  current=self.tree.currentItem()
  previous=current.data(0,K) if current else None
  expanded={key for key,node in self.nodes.items() if node.isExpanded()}
  self.tree.blockSignals(True);self.tree.clear();self.nodes={}
  top=QTreeWidgetItem(self.tree,['全部文件夹']);top.setData(0,K,None)
  roots=set()
  for raw in self.sources:
   path=Path(raw)
   roots.add(path.parent if raw in self.rows or (ext(path) in AUDIO+IMAGE+VIDEO and not path.is_dir()) else path)
  counts={};dirs=set(roots)
  for raw in self.rows:
   folder=Path(raw).parent
   parents=(folder,*folder.parents)
   depth=max((i for i,d in enumerate(parents) if d in roots),default=0)
   for d in parents[:depth+1]:
    dirs.add(d);counts[d]=counts.get(d,0)+1
  self.roots=roots
  for root in roots:
   for parent,children,_ in os.walk(root):
    children[:]=[c for c in children if not os.path.isjunction(os.path.join(parent,c)) and not os.path.islink(os.path.join(parent,c))]
    dirs.update(Path(parent)/c for c in children)
  labels={}
  for d in dirs:
   if d.parent not in dirs or d.parent==d:labels[d.name.lower()]=labels.get(d.name.lower(),0)+1
  collate=QCollator(QLocale('zh_CN'));collate.setNumericMode(True)
  for d in sorted(dirs,key=lambda x:tuple(collate.sortKey(a) for a in x.parts)):
   parent=self.nodes.get(str(d.parent))
   label=d.name or str(d)
   if not parent and labels.get(d.name.lower(),0)>1:label+='  ·  '+str(d.parent)
   node=QTreeWidgetItem(parent or self.tree,[label])
   node.setData(0,K,str(d));node.setToolTip(0,str(d));self.nodes[str(d)]=node
   node.setExpanded(str(d) in expanded or (not parent and not current))
  self.sync_folders();self.tree.blockSignals(True);self.restore_order()
  for key in expanded:
   if key in self.nodes:self.nodes[key].setExpanded(True)
  self.tree.setCurrentItem(self.nodes.get(previous,top));self.tree.blockSignals(False)
 def mode(self,index):
  self.recursive.setVisible(index==1);self.up.setVisible(index==1)
  self.scopechange('原文件夹' if index else self.nav.currentItem().text())
 def go_up(self):
  node=self.tree.currentItem()
  if node:
   previous=self.backlinks.pop(node.data(0,K),None)
   self.tree.setCurrentItem(self.nodes.get(previous) or node.parent() or self.tree.topLevelItem(0))
 def open_card(self,item):
  path=item.data(K)
  if item.data(K+1):
   if path in self.linked:self.backlinks[path]=self.tree.currentItem().data(0,K)
   self.tree.setCurrentItem(self.nodes[path]);self.nodes[path].setExpanded(True)
 def folder_card(self,path):
  icon=QPixmap(166,94);icon.fill(Qt.transparent)
  painter=QPainter(icon);painter.setRenderHint(QPainter.Antialiasing);painter.setPen(Qt.NoPen)
  painter.setBrush(QColor('#de953d'));painter.drawRoundedRect(34,11,45,27,6,6);painter.drawRoundedRect(34,20,98,59,7,7)
  painter.setBrush(QColor('#ffe7ae'));painter.drawRoundedRect(39,24,88,45,4,4)
  painter.setBrush(QColor('#ffca60'));painter.drawRoundedRect(33,30,100,51,7,7);painter.end()
  node=self.nodes[path];item=QListWidgetItem(QIcon(icon),("↗ " if path in self.linked else "")+node.text(0));item.setData(K,path);item.setData(K+1,True);item.setToolTip(path);self.grid.addItem(item)
 def folder_change(self,*a):
  if self.tabs.currentIndex()==1:
   self.q.clear();self.delay.stop();self.refresh()
 def scopechange(self,name):
  self.scope=name;self.sub.blockSignals(True);self.sub.clear();self.sub.addItem('全部细分');self.sub.addItems(RULES[name].keys() if name in RULES else RULES.keys());self.sub.blockSignals(False);self.refresh()
 def refresh(self,*a):
  sub=self.sub.currentText();fmt=self.fmt.currentText();q=self.q.text();data=[]
  folder=self.tree.currentItem().data(0,K) if self.scope=='原文件夹' and self.tree.currentItem() else None
  virtual=self.active_folder()
  members={p for p, in self.db.execute('select p from members where id=?',(int(virtual[2:]),))} if virtual else None
  self.linked=members if virtual else {x for x, in self.db.execute('select p from links where dst=?',(folder,))} if folder else set()
  refdirs=[Path(x) for x in self.linked if x in self.nodes]
  base=Path(folder) if folder and not virtual else None
  direct=not virtual and self.scope=='原文件夹' and not self.recursive.isChecked() and not q.strip()
  children=[];self.up.setEnabled(bool(base or virtual));self.pending_files={}
  if direct:
   children=self.sibling_keys(self.tree.currentItem() if base else self.tree.invisibleRootItem())
   if base:
    try:
     for file in base.iterdir():
      if ext(file) in AUDIO+VIDEO+IMAGE and str(file) not in self.rows and file.is_file():
       kind,sub=classify(file,0,False)
       self.pending_files[str(file)]=dict(path=str(file),kind=kind,sub=sub,stamp='',icon='',dur=0,alpha=False,size='',tags='',fav=False,gen=file.is_relative_to(INBOX))
    except OSError:pass
  if not q.strip() and not self.recursive.isChecked():
   children.extend(str(d) for d in sorted(refdirs) if str(d) not in children)
  entries=self.rows.items() if not direct else [(p,self.rows.get(p) or self.pending_files.get(p)) for p in list(self.rows)+list(self.pending_files) if base and (Path(p).parent==base or p in self.linked)]
  for p,r in entries:
   match=p in self.linked or (not direct and any(Path(p).is_relative_to(d) for d in refdirs) and (q.strip() or self.recursive.isChecked()))
   if virtual and not match:continue
   if base and not match and not (Path(p).is_relative_to(base) if not direct else Path(p).parent==base):continue
   if self.scope in RULES and r['kind']!=self.scope or self.scope=='我的收藏' and not r['fav'] or self.scope=='Codex 生成' and not r['gen']:continue
   if self.sub.currentIndex()>0 and sub not in (r['sub'],r['kind']):continue
   e=ext(Path(p))
   if fmt=='透明' and not r['alpha'] or fmt=='动态' and e not in VIDEO+['gif'] or fmt=='静态' and (e not in IMAGE or e=='gif') or fmt=='音频' and e not in AUDIO:continue
   score=search(q,r)
   if score:data.append((-score,p))
  self.head.setToolTip(folder or self.scope);self.head.setText((self.head.fontMetrics().elidedText(base.name or folder,Qt.ElideMiddle,155) if base else self.scope)+'   '+str(len(data)));self.select(None);self.grid.blockSignals(True);self.grid.clear();self.grid.blockSignals(False)
  if virtual:self.head.setText(self.folders()[virtual]+f"   {len(data)}");self.head.setToolTip(self.folders()[virtual])
  self.grid.setGridSize(QSize(150,125) if children and not data else QSize(190,162))
  self.grid.setIconSize(QSize(130,73) if children and not data else QSize(166,94))
  self.sub.setVisible(not (children and not data));self.fmt.setVisible(not (children and not data))
  if direct:
   self.head.setText(('全部文件夹' if not base else self.head.fontMetrics().elidedText(base.name or folder,Qt.ElideMiddle,170))+'  ·  '+str(len(children))+' 个文件夹'+('  '+str(len(data))+' 个文件' if data else ''))
  for key in children:self.folder_card(key)
  self.data=sorted(data);self.loaded=0;self.batch.stop();self.more()
 def more(self):
  for _,p in self.data[self.loaded:self.loaded+100]:
   r=self.rows.get(p) or self.pending_files[p];n=Path(p);item=QListWidgetItem(QIcon(tile(r)) if r["icon"] else self.style().standardIcon(QStyle.SP_MediaPlay),('↗ ' if p in self.linked else '')+('★ ' if r['fav'] else '')+n.stem[:13]+'\n'+(n.parent.name[:10] if self.scope=='原文件夹' else r['sub'])+'  ·  '+ext(n).upper())
   item.setData(K,p);item.setToolTip(p);self.grid.addItem(item)
  self.loaded+=100
  if self.loaded<len(self.data):self.batch.start(80)
  else:self.batch.stop()
 def select(self,item,*a):
  self.player.stop();self.player.setSource(QUrl());self.stack.setCurrentIndex(0);self.still.clear();self.current=None;self.name.setText('素材预览');self.meta.clear()
  if not item:return
  if item.data(K+1):
   self.still.setPixmap(item.icon().pixmap(166,94));self.name.setText(self.name.fontMetrics().elidedText(item.text(),Qt.ElideMiddle,250));self.meta.setText('双击打开文件夹');return
  p=item.data(K);r=self.current=self.rows.get(p) or self.pending_files[p];n=Path(p);e=ext(n)
  self.name.setText(self.name.fontMetrics().elidedText(n.name,Qt.ElideMiddle,270));self.meta.setText(f"{e.upper()}   {r['size']}   {r['dur']:.1f}s   "+('透明通道' if r['alpha'] else ''))
  self.kind.setCurrentText(r['kind']);self.category.setCurrentText(r['sub']);self.tags.setText(r['tags']);self.fav.setChecked(r['fav']);self.gen.setChecked(r['gen'])
  if not n.exists():self.still.setText('原文件已移动或离线');return
  if r["icon"]:self.still.setPixmap(tile(r).scaled(280,208,Qt.KeepAspectRatio,Qt.SmoothTransformation))
  if e in AUDIO+VIDEO+['gif']:
   if e not in AUDIO:self.stack.setCurrentIndex(1)
   self.player.setSource(QUrl.fromLocalFile(p));self.player.play()
 def display(self,f):
  if not f.isValid():return
  im=f.toImage()
  if im.isNull():return
  z=QPixmap.fromImage(im.scaled(280,208,Qt.KeepAspectRatio,Qt.SmoothTransformation))
  canvas=QPixmap(280,208);canvas.fill(QColor('#283440'));p=QPainter(canvas)
  p.drawPixmap((280-z.width())//2,(208-z.height())//2,z);p.end();self.video.setPixmap(canvas)
 def toggle(self):
  if self.player.isPlaying():self.player.pause()
  elif not self.player.source().isEmpty():self.player.play()
 def locate(self):
  if self.current:sp.Popen(['explorer.exe','/select,',self.current['path']])
 def copy(self):
  if self.current:QApplication.clipboard().setText(self.current['path'])
 def add(self,r):
  old=self.rows.get(r['path'])
  if old:
   for k in ['tags','fav','manual','manualgen']:
    if k in old:r[k]=old[k]
   if old.get('manual'):r.update(kind=old['kind'],sub=old['sub'])
   if old.get('manualgen'):r['gen']=old['gen']
  self.rows[r['path']]=r;self.db.execute('insert or replace into assets values(?,?)',(r['path'],json.dumps(r)));self.changed=True
  self.pending+=1
  if self.pending>=20 or time.monotonic()-self.saved>=2:
   self.db.commit();self.pending=0;self.saved=time.monotonic()
   if not self.closing:self.status.setText(f'正在扫描，已保存 {len(self.rows)} 项   ·   随时可关闭，下次继续')
 def save(self):
  r=self.current
  if r:
   r.update(kind=self.kind.currentText(),sub=self.category.currentText(),tags=self.tags.text(),fav=self.fav.isChecked(),gen=self.gen.isChecked(),manual=True,manualgen=True);self.add(r);self.db.commit();self.refresh();self.status.setText('已保存，原文件未修改')
 def files(self):self.imports(QFileDialog.getOpenFileNames(self,'选择素材')[0])
 def folder(self):
  p=QFileDialog.getExistingDirectory(self,'递归导入文件夹')
  if p:self.imports([p])
 def dragEnterEvent(self,e):
  if e.mimeData().hasUrls():e.acceptProposedAction()
 def dropEvent(self,e):
  if e.source()!=self.grid:self.imports([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]);e.setDropAction(Qt.CopyAction);e.accept()
 def imports(self,paths):
  for p in paths:
   p=str(Path(p));self.sources.setdefault(p,False);self.db.execute('insert or ignore into roots values(?,0)',(p,))
  self.db.commit();self.rebuild_tree()
  if paths:
   node=self.nodes.get(str(Path(paths[0]))) or self.nodes.get(str(Path(paths[0]).parent))
   if node:
    self.tabs.setCurrentIndex(1);self.recursive.setChecked(False);self.tree.setCurrentItem(node);node.setExpanded(True);self.refresh()
  self.scan()
 def manage(self):
  opts=[p for p in self.sources if p !=str(INBOX)]
  if not opts:QMessageBox.information(self,'导入来源','暂无外部来源。生成收件箱自动收录。');return
  s,ok=QInputDialog.getItem(self,'移除索引','从素材库移除以下来源（不删除文件）',opts,0,False)
  if not ok:return
  if self.worker and self.worker.isRunning():self.status.setText('正在扫描，请稍后再移除');return
  self.sources.pop(s);self.db.execute('delete from roots where p=?',(s,))
  for p in list(self.rows):
   if Path(p).is_relative_to(s) and not any(Path(p).is_relative_to(x) for x in self.sources):
    self.db.execute("delete from members where p=?",(p,));del self.rows[p];self.db.execute('delete from assets where p=?',(p,))
  self.db.commit();self.rebuild_tree();self.refresh()
 def scan(self,auto=False):
  if self.closing:return
  if self.worker and self.worker.isRunning():
   if not auto:QTimer.singleShot(1200,self.scan)
   return
  self.changed=False;w=self.worker=Scan(self);w.sources=sorted([(p,g) for p,g in self.sources.items() if not auto or g],key=lambda a:not a[1]);w.old={p:(r['stamp'],r.get('sourcegen',r['gen'])) for p,r in self.rows.items()}
  if not auto:self.status.setText('正在分析素材…')
  w.found.connect(self.add);w.done.connect(lambda n:self.finish(n,auto));w.start()
 def finish(self,n,auto):
  if self.closing:self.db.commit();return
  self.db.commit()
  if self.changed or not auto:self.rebuild_tree();self.refresh()
  if not auto or self.changed:self.status.setText(f'已收录 {len(self.rows)} 项   ·   本次读取失败 {n} 项   ·   拖动卡片到剪映素材区')
 def expand(self):
  if not self.q.text().strip():self.q.setFocus();return
  self.ai.setEnabled(False);self.ai.setText('理解中…');self.brain=Brain(self);self.brain.q=self.q.text();self.brain.result.connect(self.expanded);self.brain.start()
 def expanded(self,t):
  self.ai.setEnabled(True);self.ai.setText('本地 AI')
  if t:self.q.setText(self.q.text()+' '+t)
  else:self.status.setText('未接通本地 Ollama 对话模型。仍可使用内置近义词搜索。')
 def closeEvent(self,e):
  if not self.closing:
   self.closing=True;self.timer.stop();self.delay.stop();self.batch.stop()
   if self.worker:self.worker.requestInterruption()
   self.hide();self.player.stop();self.player.setSource(QUrl())
  self.db.commit()
  if self.worker and self.worker.isRunning():
   e.ignore();QTimer.singleShot(80,self.close);return
  e.accept();QTimer.singleShot(0,QApplication.instance().quit)
def startup():
 app=QApplication.instance() or QApplication(sys.argv)
 app.setStyle('Fusion');QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc');QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyhbd.ttc')
 app.setStyleSheet("""
 QWidget{background:#11161e;color:#e6edf4;font:10pt 'Microsoft YaHei UI'}
 QMainWindow{background:#11161e}
 QLabel#brand{font-size:18px;font-weight:700;color:#73e4c3;padding:6px 10px 20px}
 QLabel#heading{font-size:17px;font-weight:600;padding:12px 0}
 QLabel#note{color:#9dabbf;padding:12px 0}
 QPushButton,QLineEdit,QComboBox{border:1px solid #324050;background:#202a37;padding:9px;border-radius:7px}
 QPushButton:hover{background:#304153} QPushButton#primary{background:#73e4c3;color:#0c2321;font-weight:bold}
 QLineEdit:focus{border:1px solid #73e4c3}
 QListWidget{border:0;background:#161e29;border-radius:10px;outline:none}
 QListWidget::item{padding:10px;border:1px solid transparent;border-radius:8px}
 QListWidget::item:hover{background:#253344} QListWidget::item:selected{background:#203e42;color:#8ef6d9;border:1px solid #53b89e}
 QTreeWidget{background:#161e29;border:0} QTreeWidget::item{padding:7px 3px} QTreeWidget::item:selected{background:#234843;color:#99ffe2}
 QTabWidget::pane{border:0} QTabBar::tab{padding:10px 12px;background:#1a2330;color:#acb9cc} QTabBar::tab:selected{background:#203e42;color:#8ef6d9}
 QSlider::groove:horizontal{height:5px;background:#314251} QSlider::handle:horizontal{width:12px;margin:-4px 0;background:#73e4c3;border-radius:6px}
 """)
 return app
if __name__=='__main__':
 log=open(DATA/'run.log','w',encoding='utf8');sys.stderr=sys.stdout=log
 os.environ['PYTHONDONTWRITEBYTECODE']='1';app=startup();lock=QLockFile(str(DATA/'session.lock'))
 if not lock.tryLock(100):QMessageBox.information(None,'拾光','素材库已打开，请从任务栏切换。');sys.exit()
 win=App();win.show()

 app.exec()



