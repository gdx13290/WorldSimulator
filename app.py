import tkinter as tk
from tkinter import ttk, messagebox
import os, json, math, random
from core import DB, Simulator, StoryDirector

BASE_DIR=os.path.dirname(os.path.abspath(__file__))
ASSET_DIR=os.path.join(BASE_DIR,'assets')
os.makedirs(ASSET_DIR, exist_ok=True)

MAP_PATH=os.path.join(ASSET_DIR,'map_world.png')

# Background image is shipped with the portable build, so Pillow is not required.

class MapView(tk.Canvas):
    def __init__(self,parent,app):
        super().__init__(parent,bg='#081525',highlightthickness=0)
        self.app=app; self.s=1.0; self.ox=0; self.oy=0; self.drag=None
        if os.path.exists(MAP_PATH):
            self.map_image=tk.PhotoImage(file=MAP_PATH)
        else:
            self.map_image=tk.PhotoImage(width=1800,height=1200)
            self.map_image.put('#102b49', to=(0,0,1800,1200))
        self.assets={}; self.load_assets()
        self.bind('<ButtonPress-1>',self.left); self.bind('<Double-Button-1>',self.double)
        self.bind('<ButtonPress-2>',self.mid); self.bind('<B2-Motion>',self.pan)
        self.bind('<MouseWheel>',self.zoom); self.bind('<Button-4>',lambda e:self.zoom(e,1)); self.bind('<Button-5>',lambda e:self.zoom(e,-1))
        self.bind('<Configure>',lambda e:self.redraw())
    def load_assets(self):
        names=['city','village','ruin','port','gate','holy','resource','faction','character','storm','event']
        for n in names:
            p=os.path.join(ASSET_DIR,n+'.png')
            if os.path.exists(p):
                try:self.assets[n]=tk.PhotoImage(file=p)
                except:pass
    def p(self,x,y): return self.winfo_width()/2+self.ox+x*self.s, self.winfo_height()/2+self.oy+y*self.s
    def wp(self,x,y): return ((x-self.winfo_width()/2-self.ox)/self.s,(y-self.winfo_height()/2-self.oy)/self.s)
    def left(self,e): self.app.select_at(*self.wp(e.x,e.y))
    def double(self,e): self.app.select_at(*self.wp(e.x,e.y),open_details=True)
    def mid(self,e): self.drag=(e.x,e.y,self.ox,self.oy)
    def pan(self,e):
        if self.drag:
            x,y,ox,oy=self.drag; self.ox=ox+e.x-x; self.oy=oy+e.y-y; self.redraw()
    def zoom(self,e,dir=None):
        delta=e.delta if dir is None else dir; old=self.s; self.s=max(.55,min(1.8,self.s*(1.08 if delta>0 else .93)))
        if self.s!=old:
            wx,wy=self.wp(e.x,e.y); self.ox=e.x-self.winfo_width()/2-wx*self.s; self.oy=e.y-self.winfo_height()/2-wy*self.s; self.redraw()
    def redraw(self):
        self.delete('all')
        # static cinematic background
        cx=self.winfo_width()/2+self.ox; cy=self.winfo_height()/2+self.oy
        # The fantasy illustration is the map surface itself, not a UI background.
        # Its world coordinates span x=-900..900, y=-600..600.
        # Procedural terrain is the map itself; the legacy image is only an optional texture overlay.
        if self.app.layers.get('地形', tk.BooleanVar(value=True)).get() or self.app.layers.get('海洋', tk.BooleanVar(value=True)).get():
            for sh in self.app.db.execute("SELECT s.*, l.name lname FROM shapes s LEFT JOIN layers l ON s.layer=l.id WHERE l.name IN ('海洋','浅海','海岸','平原','森林','荒漠','高原','山脉','雪山','湿地','苔原') ORDER BY s.id"):
                try:
                    pts=json.loads(sh['points'] or '[]')
                    flat=[]
                    for px,py in pts:
                        qx,qy=self.p(px,py); flat += [qx,qy]
                    if len(flat)>=6:
                        fill=sh['color'] or '#234'
                        self.create_polygon(*flat, fill=fill, outline='', tags=('terrain',))
                except Exception:
                    pass
        # Draw rivers above terrain.
        if self.app.layers.get('河流', tk.BooleanVar(value=True)).get():
            for sh in self.app.db.execute("SELECT s.*, l.name lname FROM shapes s LEFT JOIN layers l ON s.layer=l.id WHERE s.name LIKE '河流·%' ORDER BY s.id"):
                try:
                    pts=json.loads(sh['points'] or '[]')
                    if len(pts)>=2:
                        flat=[]
                        for px,py in pts:
                            qx,qy=self.p(px,py); flat += [qx,qy]
                        self.create_line(*flat, fill='#63c8ff', width=max(1,int(2*self.s)), smooth=True)
                except Exception:
                    pass
        # crisp map frame
        self.create_rectangle(3,3,self.winfo_width()-3,self.winfo_height()-3,outline='#8ab7e8',width=2)
        self.draw_entities()
    def icon(self,name): return self.assets.get(name)
    def draw_entities(self):
        db=self.app.db
        # Dynamic country borders are drawn over the illustrated map.
        if self.app.layers.get('国家疆域', tk.BooleanVar(value=True)).get():
            for sh in db.execute('SELECT s.*, l.name lname FROM shapes s LEFT JOIN layers l ON s.layer=l.id WHERE l.name=? ORDER BY s.id', ('国家边界',)):
                try:
                    pts=json.loads(sh['points'] or '[]')
                    flat=[]
                    for px,py in pts:
                        qx,qy=self.p(px,py); flat += [qx,qy]
                    if len(flat)>=6:
                        col=sh['color'] or '#f6c66d'
                        self.create_polygon(*flat, fill='', outline=col, width=max(1,int(2*self.s)))
                except Exception:
                    pass
        # Faction emblems identify current political centers.
        for f in db.execute('SELECT * FROM factions'):
            x,y=self.p(f['x'],f['y']); ico=self.icon('faction')
            if ico:self.create_image(x,y,image=ico)
            self.create_text(x+30*self.s,y-18*self.s,text=f['name'],anchor='w',fill='#fff7dc',font=('Microsoft YaHei UI',max(10,int(12*self.s)),'bold'))
        loc_icon={'城市':'city','村镇':'village','遗迹':'ruin','港口':'port','关隘':'gate','圣地':'holy'}
        if self.app.layers.get('城市/地点', tk.BooleanVar(value=True)).get():
            for l in db.execute('SELECT * FROM locations'):
                x,y=self.p(l['x'],l['y']); ico=self.icon(loc_icon.get(l['kind'],'city'))
                if ico:self.create_image(x,y,image=ico)
                if self.s>=0.72 or self.app.selected.get('id')==l['id']:
                    self.create_text(x,y+30*self.s,text=l['name'],anchor='n',fill='#fff4d6',font=('Microsoft YaHei UI',max(9,int(10*self.s)),'bold'))
        if self.app.layers.get('资源点', tk.BooleanVar(value=True)).get():
            for r in db.execute('SELECT * FROM resources'):
                x,y=self.p(r['x'],r['y']); ico=self.icon('resource')
                if ico:self.create_image(x,y,image=ico)
                if self.s>=0.78 or self.app.selected.get('id')==r['id']:
                    self.create_text(x,y+24*self.s,text=r['name'],anchor='n',fill='#b9ffd3',font=('Microsoft YaHei UI',max(8,int(9*self.s)),'bold'))
        if self.app.layers.get('人物', tk.BooleanVar(value=True)).get():
            for c in db.execute('SELECT * FROM characters WHERE alive=1'):
                x,y=self.p(c['x'],c['y']); ico=self.icon('character')
                if ico:self.create_image(x,y,image=ico)
                if self.app.selected.get('type')=='人物' and self.app.selected.get('id')==c['id']:
                    rr=22*self.s; self.create_oval(x-rr,y-rr,x+rr,y+rr,outline='#fff6a5',width=3)
                if self.s>0.82 or self.app.selected.get('id')==c['id']:
                    self.create_text(x+20*self.s,y,text=f"{c['name']} · {c['stage']}",anchor='w',fill='white',font=('Microsoft YaHei UI',8,'bold'))
        if self.app.layers.get('魄风暴', tk.BooleanVar(value=True)).get():
            for st in db.execute('SELECT * FROM storms WHERE remaining>0'):
                x,y=self.p(st['x'],st['y']); rr=st['radius']*self.s; ico=self.icon('storm')
                if ico:self.create_image(x,y,image=ico)
                self.create_oval(x-rr,y-rr,x+rr,y+rr,outline='#c77dff',width=2,dash=(7,5))
        if self.app.selected.get('x') is not None:
            x,y=self.p(self.app.selected['x'],self.app.selected['y']); self.create_oval(x-10,y-10,x+10,y+10,outline='#ffe79a',width=3)

class App:
    def __init__(self,root):
        self.root=root; self.root.title('世界模拟器 · Fantasy World Simulator v14.1'); self.root.geometry('1900x1050'); self.root.minsize(1400,850); self.root.configure(bg='#06111f')
        self.db=DB(); self.sim=Simulator(self.db); self.director=StoryDirector(self.db,self.sim); self.director.setup()
        self.selected={}; self.running=False; self.speed=1.0; self.day_acc=0.0; self.after_id=None
        self.colors={'bg':'#06111f','panel':'#0b1b2f','panel2':'#0e243c','gold':'#e8c66c','text':'#e9f2ff','muted':'#8aa5c6','cyan':'#5bd6ff'}
        self.build(); self.refresh(); self.schedule()
    def style(self):
        s=ttk.Style(); s.theme_use('clam')
        s.configure('TButton',background='#163a5b',foreground=self.colors['text'],padding=(8,5),font=('Segoe UI',10,'bold'),borderwidth=1)
        s.map('TButton',background=[('active','#235c84')])
        s.configure('TLabel',background=self.colors['panel'],foreground=self.colors['text'],font=('Segoe UI',10))
        s.configure('Header.TLabel',background=self.colors['panel'],foreground=self.colors['gold'],font=('Segoe UI',13,'bold'))
        s.configure('TCheckbutton',background=self.colors['panel'],foreground=self.colors['text'],font=('Segoe UI',10))
        s.configure('TCombobox',fieldbackground='#102c48',background='#102c48',foreground='white')
    def panel(self,parent,title):
        f=tk.Frame(parent,bg=self.colors['panel'],highlightbackground='#33506d',highlightthickness=1)
        tk.Label(f,text=title,bg=self.colors['panel2'],fg=self.colors['gold'],font=('Segoe UI',11,'bold'),anchor='w',padx=10,pady=7).pack(fill='x')
        return f
    def build(self):
        self.style()
        top=tk.Frame(self.root,bg='#071827',height=70); top.pack(fill='x')
        tk.Label(top,text='🌐 世界模拟器 v14.1',bg='#071827',fg='#f2d386',font=('Microsoft YaHei UI',22,'bold')).pack(side='left',padx=16)
        self.status=tk.Label(top,bg='#071827',fg='#d9ecff',font=('Microsoft YaHei UI',11,'bold')); self.status.pack(side='left',padx=20)
        self.speed_var=tk.StringVar(value='1'); tk.Label(top,text='流速',bg='#071827',fg='#8fb2d2').pack(side='left')
        ttk.Combobox(top,textvariable=self.speed_var,values=['0.1','0.25','0.5','1','2','5','10','25','50','100','500','1000'],width=7,state='normal').pack(side='left',padx=5)
        self.speed_combo=top.winfo_children()[-1]; self.speed_combo.bind('<<ComboboxSelected>>',self.change_speed); self.speed_combo.bind('<Return>',self.change_speed)
        for t,cmd in [('▶ 开始',self.start),('⏸ 暂停',self.pause),('⏭ 天',lambda:self.step_days(1)),('⏩ 月',lambda:self.step_months(1)),('⏭ 年',lambda:self.step_months(12))]:
            ttk.Button(top,text=t,command=cmd).pack(side='right',padx=3)
        self.time_info=tk.Label(top,text='1× = 1天/秒',bg='#071827',fg='#71d2ff',font=('Segoe UI',10,'bold')); self.time_info.pack(side='right',padx=10)
        body=tk.Frame(self.root,bg=self.colors['bg']); body.pack(fill='both',expand=True)
        left=tk.Frame(body,bg=self.colors['panel'],width=300); left.pack(side='left',fill='y')
        center=tk.Frame(body,bg='#081525'); center.pack(side='left',fill='both',expand=True)
        right=tk.Frame(body,bg=self.colors['panel'],width=380); right.pack(side='right',fill='y')
        # left
        lp=self.panel(left,'世界图层'); lp.pack(fill='x',padx=8,pady=8)
        self.layers={}
        for name in ['地形','海洋','河流','国家疆域','势力徽章','城市/地点','资源点','人物','商路','战争','事件','魄风暴','天气效果']:
            v=tk.BooleanVar(value=True); self.layers[name]=v; tk.Checkbutton(lp,text=name,variable=v,command=self.refresh,bg=self.colors['panel'],fg=self.colors['text'],selectcolor='#1a3d5f',activebackground=self.colors['panel']).pack(anchor='w',padx=10,pady=2)
        mp=self.panel(left,'地图与显示'); mp.pack(fill='x',padx=8,pady=4)
        for t,cmd in [('全局视图',self.reset_view),('随机世界',self.random_world),('保存节点',self.save_snapshot),('回档',self.rollback),('概率事件',self.random_events),('导演模式',self.director_view)]:
            ttk.Button(mp,text=t,command=cmd).pack(fill='x',padx=8,pady=2)
        sp=self.panel(left,'搜索世界'); sp.pack(fill='both',expand=True,padx=8,pady=4)
        row=tk.Frame(sp,bg=self.colors['panel']); row.pack(fill='x',padx=8,pady=5); self.search=tk.StringVar(); tk.Entry(row,textvariable=self.search,bg='#10283f',fg='white',insertbackground='white',relief='flat').pack(side='left',fill='x',expand=True); ttk.Button(row,text='定位',command=self.search_world).pack(side='right',padx=4)
        self.search_list=tk.Listbox(sp,bg='#09192b',fg='#d8e8ff',selectbackground='#2a5d87',relief='flat',font=('Microsoft YaHei UI',10)); self.search_list.pack(fill='both',expand=True,padx=8,pady=5); self.search_list.bind('<Double-Button-1>',self.search_select)
        # center
        self.map=MapView(center,self); self.map.pack(fill='both',expand=True,padx=7,pady=7)
        # bottom stats strip
        self.strip=tk.Frame(center,bg='#081827',height=115); self.strip.pack(fill='x',padx=7,pady=(0,7))
        self.card_labels=[]
        # right panels
        ep=self.panel(right,'世界事件'); ep.pack(fill='both',expand=True,padx=8,pady=8)
        self.events=tk.Listbox(ep,bg='#09192b',fg='#d9ebff',selectbackground='#245a80',relief='flat',font=('Microsoft YaHei UI',10)); self.events.pack(fill='both',expand=True,padx=8,pady=8)
        dp=self.panel(right,'角色 / 地点详情'); dp.pack(fill='both',expand=True,padx=8,pady=4); self.details_box=tk.Text(dp,bg='#09192b',fg='#dcecff',insertbackground='white',relief='flat',wrap='word',font=('Microsoft YaHei UI',10)); self.details_box.pack(fill='both',expand=True,padx=8,pady=8)
        self.tip=tk.Label(self.root,text='左键选择 · 双击详情 · 中键拖动 · 滚轮缩放 · ▶ 开始后世界自动推进',bg='#071827',fg='#80a7c8',anchor='w'); self.tip.pack(fill='x')
    def refresh(self):
        w=self.db.execute('SELECT * FROM world WHERE id=1').fetchone(); state='运行中' if self.running else '已暂停'; self.status.config(text=f"第 {w['year']} 年 {w['month']} 月 · {state} · {self.speed:g}×")
        self.time_info.config(text=f'{self.speed:g}× = {self.speed:g}天/秒' if self.speed>=1 else f'{self.speed:g}× · 慢速')
        self.populate_stats(); self.populate_events(); self.populate_search(); self.map.redraw()
        if self.selected.get('type'): self.show_details(self.selected.get('type'),self.selected.get('id'))
    def populate_stats(self):
        for w in self.strip.winfo_children(): w.destroy()
        vals=[('人口',self.db.execute('SELECT COALESCE(SUM(population),0) n FROM factions').fetchone()['n']),('灵气',self.db.execute('SELECT COALESCE(SUM(amount),0) n FROM resources').fetchone()['n']),('城市',self.db.execute('SELECT COUNT(*) n FROM locations').fetchone()['n']),('人物',self.db.execute('SELECT COUNT(*) n FROM characters').fetchone()['n']),('资源点',self.db.execute('SELECT COUNT(*) n FROM resources').fetchone()['n']),('战争',self.db.execute('SELECT COUNT(*) n FROM wars WHERE active=1').fetchone()['n'])]
        for name,val in vals:
            f=tk.Frame(self.strip,bg='#0b1c2e',highlightbackground='#244666',highlightthickness=1); f.pack(side='left',fill='both',expand=True,padx=3,pady=5); tk.Label(f,text=name,bg='#0b1c2e',fg='#87a8c6',font=('Segoe UI',9,'bold')).pack(pady=(8,0)); tk.Label(f,text=f'{int(val):,}',bg='#0b1c2e',fg='#f0d48e',font=('Segoe UI',15,'bold')).pack(pady=(2,8))
    def populate_events(self):
        self.events.delete(0,'end')
        for r in self.db.execute('SELECT year,month,title,description FROM events ORDER BY id DESC LIMIT 12'):
            self.events.insert('end',f"{r['year']}.{r['month']:02d}  {r['title']}")
    def populate_search(self):
        self.search_list.delete(0,'end'); q=self.search.get().strip().lower(); self.items=[]
        for r in self.db.execute('SELECT id,name,x,y FROM characters ORDER BY name'):
            if not q or q in r['name'].lower(): self.items.append(('人物',r['id'],r['name'],r['x'],r['y']))
        for r in self.db.execute('SELECT id,name,x,y FROM factions ORDER BY name'):
            if not q or q in r['name'].lower(): self.items.append(('势力',r['id'],r['name'],r['x'],r['y']))
        for r in self.db.execute('SELECT id,name,x,y FROM locations ORDER BY name'):
            if not q or q in r['name'].lower(): self.items.append(('地点',r['id'],r['name'],r['x'],r['y']))
        for t,i,n,x,y in self.items[:200]: self.search_list.insert('end',f'{t} · {n}')
    def search_select(self,e=None):
        s=self.search_list.curselection()
        if not s:return
        t,i,n,x,y=self.items[s[0]]; self.selected={'type':t,'id':i,'x':x,'y':y}; self.map.ox=-x*self.map.s; self.map.oy=-y*self.map.s; self.show_details(t,i); self.refresh()
    def search_world(self): self.populate_search()
    def select_at(self,x,y,open_details=False):
        best=None; bd=1e9
        for t,sql in [('人物','SELECT id,name,x,y FROM characters WHERE alive=1'),('势力','SELECT id,name,x,y FROM factions'),('地点','SELECT id,name,x,y FROM locations'),('资源','SELECT id,name,x,y FROM resources')]:
            for r in self.db.execute(sql):
                d=math.hypot(x-r['x'],y-r['y'])
                if d<bd:bd=d;best=(t,r['id'],r['name'],r['x'],r['y'])
        if best and bd<45/max(.7,self.map.s):
            t,i,n,x1,y1=best; self.selected={'type':t,'id':i,'x':x1,'y':y1}; self.show_details(t,i) if open_details else None; self.refresh()
        else:
            self.selected={}; self.refresh()
    def show_details(self,t,i):
        self.details_box.delete('1.0','end')
        if t=='人物':
            r=self.db.execute('SELECT c.*,f.name fn FROM characters c LEFT JOIN factions f ON c.faction_id=f.id WHERE c.id=?',(i,)).fetchone(); txt=f"【人物】 {r['name']}\n\n境界：{r['stage']}\n年龄：{r['age']:.1f}\n状态：{'存活' if r['alive'] else '死亡'}\n生命：{r['health']:.1f}\n魂：{r['hun']:.1f}\n灵：{r['ling']:.1f}\n完整度：{r['integrity']:.1f}\n连续性：{r['continuity']:.1f}\n势力：{r['fn'] or '无'}\n目标：{r['goal']}"
        elif t=='势力':
            r=self.db.execute('SELECT * FROM factions WHERE id=?',(i,)).fetchone(); txt=f"【势力】 {r['name']}\n\n人口：{r['population']:,}\n军力：{r['military']}\n财富：{r['wealth']:.1f}\n稳定：{r['stability']:.1f}\n目标：{r['goal']}"
        elif t=='地点':
            r=self.db.execute('SELECT * FROM locations WHERE id=?',(i,)).fetchone(); txt=f"【地点】 {r['name']}\n\n类型：{r['kind']}\n地形：{r['terrain']}\n人口：{r['population']:,}\n财富：{r['wealth']:.1f}\n描述：{r['description']}"
        else:
            r=self.db.execute('SELECT * FROM resources WHERE id=?',(i,)).fetchone(); txt=f"【资源】 {r['name']}\n\n储量：{r['amount']:.1f}\n增长：{r['growth']:.1f}\n消耗：{r['consumption']:.1f}\n稀有度：{r['rarity']}"
        self.details_box.insert('end',txt)
    def start(self): self.running=True; self.refresh()
    def pause(self): self.running=False; self.refresh()
    def schedule(self):
        if self.after_id: self.root.after_cancel(self.after_id)
        self.after_id=self.root.after(100,self.tick)
    def tick(self):
        try:
            if self.running:
                self.day_acc += self.speed*0.1
                months=int(self.day_acc/30.0)
                if months:
                    self.day_acc -= months*30.0
                    months=min(months,120)
                    for _ in range(months):
                        self.sim.advance()
                    self.refresh()
        except Exception as ex:
            self.running=False; messagebox.showerror('模拟错误',str(ex))
        finally:self.after_id=self.root.after(100,self.tick)
    def change_speed(self,e=None):
        try:self.speed=max(0.01,min(100000,float(self.speed_var.get())))
        except:self.speed=1.0;self.speed_var.set('1')
        self.refresh()
    def step_days(self,n): self.sim.advance(); self.refresh()
    def step_months(self,n):
        for _ in range(n): self.sim.advance()
        self.refresh()
    def reset_view(self): self.map.s=1.0; self.map.ox=0; self.map.oy=0; self.map.redraw()
    def random_world(self):
        seed=random.randint(1,99999999)
        self.sim.generate_random_world(seed=seed,faction_count=10,character_count=50,location_count=30,resource_count=24,reset=True,width=96,height=60); self.selected={}; self.refresh()
    def save_snapshot(self):
        try:self.sim.snapshot('手动节点'); messagebox.showinfo('世界节点','已保存当前世界节点')
        except Exception as e: messagebox.showerror('保存失败',str(e))
    def rollback(self):
        snaps=self.sim.list_snapshots()
        if not snaps: messagebox.showinfo('回档','暂无世界节点'); return
        # most recent
        sid=snaps[0]['id']; self.sim.restore_snapshot(sid); self.running=False; self.refresh()
    def random_events(self): messagebox.showinfo('随机事件','概率事件已由模拟器按月自动判定。')
    def director_view(self): messagebox.showinfo('导演模式','剧情导演已接入模拟器核心，可继续扩展为右侧面板。')

if __name__=='__main__':
    root=tk.Tk(); App(root); root.mainloop()
