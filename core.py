import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, colorchooser
import sqlite3, json, random, math, os
from worldgen import generate as generate_procedural_map, TERRAIN_COLORS

BASE_DIR=os.path.dirname(os.path.abspath(__file__))
DB_PATH=os.path.join(BASE_DIR,"world.db")
STAGES=["凡人","一阶","二阶","三阶","四阶","五阶","六阶","七阶","八阶","九阶·离躯"]

RULES={
"魄":"魄负责维持当前境界的基础结构，不能单靠资源无限突破。",
"魂":"魂是持续变化的结构，会受经历、伤势、时间和突破影响。",
"精":"五阶以后精开始承担更强的修魂作用；个体适配比数量更重要。",
"灵":"灵来自真实而持续的生命经历，不应被简单视为可购买资源。",
"熵散":"魂会缓慢熵散；灵越完整，熵散越慢。极端熵散会损伤灵魂连续性。",
"九阶":"九阶·离躯：灵魂脱离肉身并能够自我维持、自我修正。",
"死亡":"九阶死亡可以留下强大灵魂残留；若死亡导致魂结构连续性彻底断裂，则普通重生无法回归。"
}

LAYERS=[
("海洋","#2B6CB0"),("大陆","#68A357"),("平原","#A7C957"),("森林","#2F855A"),
("荒漠","#D69E2E"),("高原","#B7791F"),("山脉","#718096"),("雪山","#E2E8F0"),
("河流","#4299E1"),("道路","#C4A484"),("国家边界","#E53E3E"),("城市","#F6AD55"),
("资源","#38A169"),("人物","#ECC94B"),("军事","#9F7AEA"),("事件","#ED64A6")
]

class DB:
    def __init__(self):
        self.c=sqlite3.connect(DB_PATH);self.c.row_factory=sqlite3.Row
        self.c.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS world(
          id INTEGER PRIMARY KEY CHECK(id=1),name TEXT DEFAULT '我的世界',
          year INTEGER DEFAULT 1,month INTEGER DEFAULT 1,era TEXT DEFAULT '远古时代');
        INSERT OR IGNORE INTO world(id) VALUES(1);
        CREATE TABLE IF NOT EXISTS layers(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT UNIQUE,color TEXT,visible INTEGER DEFAULT 1,z INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS shapes(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,layer INTEGER,points TEXT,color TEXT DEFAULT '',description TEXT DEFAULT '',
          FOREIGN KEY(layer) REFERENCES layers(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS places(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,kind TEXT,x REAL,y REAL,layer INTEGER,description TEXT DEFAULT '',
          FOREIGN KEY(layer) REFERENCES layers(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS factions(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,x REAL DEFAULT 0,y REAL DEFAULT 0,
          population INTEGER DEFAULT 1000,military INTEGER DEFAULT 100,wealth REAL DEFAULT 100,
          stability REAL DEFAULT 70,goal TEXT DEFAULT '',color TEXT DEFAULT '#C53030',layer INTEGER,
          FOREIGN KEY(layer) REFERENCES layers(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS characters(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,x REAL DEFAULT 0,y REAL DEFAULT 0,
          stage TEXT DEFAULT '凡人',age INTEGER DEFAULT 18,alive INTEGER DEFAULT 1,
          po REAL DEFAULT 10,hun REAL DEFAULT 10,jing REAL DEFAULT 10,ling REAL DEFAULT 0,
          entropy REAL DEFAULT 0,continuity REAL DEFAULT 100,integrity REAL DEFAULT 0,
          health REAL DEFAULT 100,potential REAL DEFAULT 50,experience REAL DEFAULT 0,
          goal TEXT DEFAULT '',faction_id INTEGER,layer INTEGER,
          FOREIGN KEY(faction_id) REFERENCES factions(id) ON DELETE SET NULL,
          FOREIGN KEY(layer) REFERENCES layers(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS resources(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,x REAL DEFAULT 0,y REAL DEFAULT 0,
          amount REAL DEFAULT 100,growth REAL DEFAULT 1,consumption REAL DEFAULT 0,
          rarity INTEGER DEFAULT 50,layer INTEGER,
          FOREIGN KEY(layer) REFERENCES layers(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS events(
          id INTEGER PRIMARY KEY AUTOINCREMENT,year INTEGER,month INTEGER,title TEXT,
          description TEXT,importance INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS history(
          id INTEGER PRIMARY KEY AUTOINCREMENT,year INTEGER,month INTEGER,title TEXT,body TEXT);
        CREATE TABLE IF NOT EXISTS random_event_rules(
          id INTEGER PRIMARY KEY AUTOINCREMENT,category TEXT,name TEXT,probability REAL DEFAULT 0.05,
          min_year INTEGER DEFAULT 1,cooldown INTEGER DEFAULT 0,enabled INTEGER DEFAULT 1,description TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS random_event_log(
          id INTEGER PRIMARY KEY AUTOINCREMENT,rule_id INTEGER,year INTEGER,month INTEGER,
          title TEXT,description TEXT, FOREIGN KEY(rule_id) REFERENCES random_event_rules(id) ON DELETE SET NULL);
        """)
        for i,(n,c) in enumerate(LAYERS):
            self.c.execute("INSERT OR IGNORE INTO layers(name,color,z) VALUES(?,?,?)",(n,c,i))
        self._ensure_random_event_rules()
        self.c.commit()

    def _ensure_random_event_rules(self):
        defaults=[
          ("自然","丰收年",0.035,1,6,1,"气候适宜，多个地区粮食与人口增长。"),
          ("自然","干旱",0.025,1,8,1,"部分地区资源产量下降，可能引发迁徙与不满。"),
          ("自然","地震",0.012,1,12,1,"局部地区遭遇地震，城市财富与人口受到影响。"),
          ("自然","洪水",0.018,1,10,1,"河流沿岸发生洪水，部分城市受损。"),
          ("社会","商贸繁荣",0.030,1,6,1,"贸易活跃，部分势力财富增加。"),
          ("社会","疫病传闻",0.012,1,18,1,"局部地区出现疫病传闻，人口与稳定度受到影响。"),
          ("政治","宫廷政变",0.008,5,24,1,"高不稳定势力可能发生权力更替。"),
          ("政治","边境冲突",0.022,1,6,1,"两个邻近势力发生边境摩擦。"),
          ("探索","遗迹发现",0.020,1,8,1,"探险者发现古代遗迹，可能产生后续剧情。"),
          ("超凡","灵潮",0.010,1,24,1,"世界局部灵性浓度异常上升，修炼者获得机遇。"),
          ("超凡","魂潮",0.006,1,36,1,"魂结构活跃度异常，少数高阶人物获得突破契机。"),
          ("灾难","魄风暴前兆",0.004,1,48,1,"魄风暴活动迹象出现，可在后续月份形成真正风暴。"),
        ]
        cur=self.c.execute("SELECT COUNT(*) n FROM random_event_rules").fetchone()
        if cur[0]==0:
            self.c.executemany("INSERT INTO random_event_rules(category,name,probability,min_year,cooldown,enabled,description) VALUES(?,?,?,?,?,?,?)",defaults)

    def execute(self, sql, params=()):
        """Execute SQL through the underlying SQLite connection."""
        return self.c.execute(sql, params)

    def commit(self):
        """Commit the current SQLite transaction."""
        self.c.commit()

    def layer(self,name):
        return self.c.execute("SELECT * FROM layers WHERE name=?",(name,)).fetchone()

class Simulator:
    """Autonomous world simulation engine.

    Each month:
      world clock -> resources -> factions -> characters -> actions -> relationships/events.
    The engine is intentionally deterministic enough to inspect, but uses small randomness
    so the world does not feel static.
    """
    def __init__(self,db):
        self.db=db
        self.ensure_schema()

    def ensure_schema(self):
        self.db.c.executescript("""
        CREATE TABLE IF NOT EXISTS relationships(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          a INTEGER,b INTEGER,type TEXT,value REAL DEFAULT 0,
          UNIQUE(a,b,type),
          FOREIGN KEY(a) REFERENCES characters(id) ON DELETE CASCADE,
          FOREIGN KEY(b) REFERENCES characters(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS actions(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          character_id INTEGER,year INTEGER,month INTEGER,
          action TEXT,target TEXT,result TEXT,
          FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS quests(
          id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,description TEXT,
          x REAL DEFAULT 0,y REAL DEFAULT 0,difficulty INTEGER DEFAULT 1,
          reward REAL DEFAULT 0,active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS world_flags(
          key TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE IF NOT EXISTS storms(
          id INTEGER PRIMARY KEY AUTOINCREMENT,year INTEGER,month INTEGER,x REAL,y REAL,
          radius REAL,intensity REAL,duration INTEGER,remaining INTEGER,description TEXT);
        CREATE TABLE IF NOT EXISTS locations(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,kind TEXT,x REAL,y REAL,
          terrain TEXT,population INTEGER DEFAULT 0,wealth REAL DEFAULT 0,
          owner_faction INTEGER,layer INTEGER,description TEXT DEFAULT '',
          FOREIGN KEY(owner_faction) REFERENCES factions(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS trade_routes(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,a_location INTEGER,b_location INTEGER,
          distance REAL DEFAULT 0,value REAL DEFAULT 0,active INTEGER DEFAULT 1,
          FOREIGN KEY(a_location) REFERENCES locations(id) ON DELETE SET NULL,
          FOREIGN KEY(b_location) REFERENCES locations(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS wars(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,attacker INTEGER,defender INTEGER,
          progress REAL DEFAULT 0,active INTEGER DEFAULT 1,year INTEGER,month INTEGER,
          FOREIGN KEY(attacker) REFERENCES factions(id) ON DELETE SET NULL,
          FOREIGN KEY(defender) REFERENCES factions(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS story_threads(
          id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,stage TEXT DEFAULT '进行中',
          tension INTEGER DEFAULT 1,summary TEXT DEFAULT '',last_event INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS snapshots(
          id INTEGER PRIMARY KEY AUTOINCREMENT,label TEXT,year INTEGER,month INTEGER,
          db_blob BLOB,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS world_seeds(
          id INTEGER PRIMARY KEY AUTOINCREMENT,seed INTEGER NOT NULL,
          year INTEGER,month INTEGER,description TEXT DEFAULT '',created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS branches(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,source_snapshot INTEGER,
          created_year INTEGER,created_month INTEGER,status TEXT DEFAULT 'active',
          FOREIGN KEY(source_snapshot) REFERENCES snapshots(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS chapter_drafts(
          id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,year INTEGER,month INTEGER,
          source_plot_ids TEXT DEFAULT '',draft TEXT DEFAULT '',status TEXT DEFAULT '草稿');
        CREATE TABLE IF NOT EXISTS author_notes(
          id INTEGER PRIMARY KEY AUTOINCREMENT,topic TEXT,note TEXT,updated_at TEXT);
        CREATE TABLE IF NOT EXISTS locations(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,kind TEXT,x REAL,y REAL,
          terrain TEXT,population INTEGER DEFAULT 0,wealth REAL DEFAULT 0,
          owner_faction INTEGER,layer INTEGER,description TEXT DEFAULT '',
          FOREIGN KEY(owner_faction) REFERENCES factions(id) ON DELETE SET NULL);

        CREATE TABLE IF NOT EXISTS protagonists(
          id INTEGER PRIMARY KEY AUTOINCREMENT,character_id INTEGER UNIQUE,
          role TEXT DEFAULT '主角',priority INTEGER DEFAULT 100,
          FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS story_directives(
          id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT,kind TEXT,
          target TEXT,priority INTEGER DEFAULT 50,active INTEGER DEFAULT 1,
          deadline_year INTEGER DEFAULT 0,deadline_month INTEGER DEFAULT 0,
          description TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS plot_candidates(
          id INTEGER PRIMARY KEY AUTOINCREMENT,year INTEGER,month INTEGER,
          title TEXT,category TEXT,score REAL DEFAULT 0,
          participants TEXT DEFAULT '',summary TEXT DEFAULT '',
          status TEXT DEFAULT '待审核');
        CREATE TABLE IF NOT EXISTS canon_events(
          id INTEGER PRIMARY KEY AUTOINCREMENT,plot_id INTEGER,title TEXT,
          chapter_hint TEXT DEFAULT '',note TEXT DEFAULT '',
          FOREIGN KEY(plot_id) REFERENCES plot_candidates(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS character_memory(
          id INTEGER PRIMARY KEY AUTOINCREMENT,character_id INTEGER,
          year INTEGER,month INTEGER,event TEXT,weight REAL DEFAULT 1,
          FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE);

        """)
        # Lightweight schema migration for v13 databases created before
        # snapshot timestamps were added.
        cols={r["name"] for r in self.db.execute("PRAGMA table_info(snapshots)")}
        if "created_at" not in cols:
            self.db.execute("ALTER TABLE snapshots ADD COLUMN created_at TEXT")
            self.db.execute("UPDATE snapshots SET created_at=CURRENT_TIMESTAMP WHERE created_at IS NULL")
        # v13.3 migrations
        lcols={r["name"] for r in self.db.execute("PRAGMA table_info(locations)")}
        if "layer" not in lcols:
            self.db.execute("ALTER TABLE locations ADD COLUMN layer INTEGER")
        shcols={r["name"] for r in self.db.execute("PRAGMA table_info(shapes)")}
        if "color" not in shcols:
            self.db.execute("ALTER TABLE shapes ADD COLUMN color TEXT DEFAULT ''")
        fcols={r["name"] for r in self.db.execute("PRAGMA table_info(factions)")}
        if "color" not in fcols:
            self.db.execute("ALTER TABLE factions ADD COLUMN color TEXT DEFAULT '#C53030'")
        city_layer=self.layer_id("城市")
        if city_layer:
            self.db.execute("UPDATE locations SET layer=? WHERE layer IS NULL",(city_layer,))
        self.db.commit()

    def add_event(self,y,m,title,body,importance=1):
        self.db.execute(
            "INSERT INTO events(year,month,title,description,importance) VALUES(?,?,?,?,?)",
            (y,m,title,body,importance))
        self.db.execute(
            "INSERT INTO history(year,month,title,body) VALUES(?,?,?,?)",
            (y,m,title,body))

    def distance(self,a,b):
        return math.hypot((a["x"] or 0)-(b["x"] or 0),(a["y"] or 0)-(b["y"] or 0))

    def choose_action(self,ch, factions, resources):
        """Simple goal-driven behavior. Later this can be replaced by a richer planner."""
        goal=(ch["goal"] or "").lower()
        stage=STAGES.index(ch["stage"]) if ch["stage"] in STAGES else 0

        if not ch["alive"]:
            return ("观望","", "死亡状态")

        if ch["health"]<30:
            return ("疗伤","", "优先恢复生命")
        if "修炼" in goal or "突破" in goal:
            return ("修炼","", "专注提升自身结构")
        if "寻找" in goal or "遗迹" in goal or "资源" in goal:
            if resources:
                r=random.choice(resources)
                return ("探索",r["name"],"前往探索资源点")
        if "战争" in goal or "征战" in goal:
            if factions:
                f=random.choice(factions)
                return ("征战",f["name"],"参与势力冲突")
        if "旅行" in goal or "游历" in goal:
            return ("游历","", "前往附近区域")
        # natural fallback
        choices=[("修炼","","积累修炼经历"),("游历","","寻找新经历"),("社交","","接触其他人物")]
        return random.choice(choices)

    def move_character(self,ch,tx,ty):
        dx,dy=tx-ch["x"],ty-ch["y"]
        dist=math.hypot(dx,dy)
        if dist<1:return 0
        # Higher realm has better movement efficiency, but terrain can be added later.
        stage=STAGES.index(ch["stage"]) if ch["stage"] in STAGES else 0
        step=min(dist,3+stage*0.7)
        # Nearby terrain can slow or speed travel.
        near=self.db.execute(
            "SELECT terrain FROM locations ORDER BY ((x-?)*(x-?)+(y-?)*(y-?)) LIMIT 1",
            (ch["x"],ch["x"],ch["y"],ch["y"])).fetchone()
        if near:
            step*=self.terrain_modifier(near["terrain"],"游历")
        chx=ch["x"]+dx/dist*step
        chy=ch["y"]+dy/dist*step
        self.db.execute("UPDATE characters SET x=?,y=? WHERE id=?",(chx,chy,ch["id"]))
        return step

    def terrain_modifier(self,terrain,action):
        mods={
          "平原":{"游历":1.0,"征战":1.0,"探索":1.0},
          "森林":{"游历":0.65,"征战":0.8,"探索":1.25},
          "山脉":{"游历":0.45,"征战":0.7,"探索":1.35},
          "荒漠":{"游历":0.55,"征战":0.75,"探索":1.15},
          "高原":{"游历":0.6,"征战":0.8,"探索":1.1},
          "雪山":{"游历":0.3,"征战":0.5,"探索":1.4},
          "河流":{"游历":0.7,"征战":0.65,"探索":1.1}
        }
        return mods.get(terrain,{}).get(action,1.0)

    def update_locations_and_trade(self):
        # City growth depends on wealth and nearby trade routes.
        for loc in self.db.execute("SELECT * FROM locations"):
            routes=self.db.execute(
                "SELECT COUNT(*) n FROM trade_routes WHERE active=1 AND (a_location=? OR b_location=?)",
                (loc["id"],loc["id"])).fetchone()["n"]
            growth=0.001+routes*0.0008
            pop=max(0,int(loc["population"]*(1+growth)))
            wealth=max(0,loc["wealth"]+routes*0.5+pop*0.0001)
            self.db.execute("UPDATE locations SET population=?,wealth=? WHERE id=?",
                             (pop,wealth,loc["id"]))
        # Trade routes lose value if inactive or city wealth collapses.
        for tr in self.db.execute("SELECT * FROM trade_routes WHERE active=1"):
            a=self.db.execute("SELECT wealth FROM locations WHERE id=?",(tr["a_location"],)).fetchone()
            b=self.db.execute("SELECT wealth FROM locations WHERE id=?",(tr["b_location"],)).fetchone()
            if not a or not b: continue
            value=max(0,(a["wealth"]+b["wealth"])/(1+tr["distance"])*0.1)
            self.db.execute("UPDATE trade_routes SET value=? WHERE id=?",(value,tr["id"]))

    def update_wars(self,y,m):
        for war in self.db.execute("SELECT * FROM wars WHERE active=1"):
            a=self.db.execute("SELECT * FROM factions WHERE id=?",(war["attacker"],)).fetchone()
            d=self.db.execute("SELECT * FROM factions WHERE id=?",(war["defender"],)).fetchone()
            if not a or not d: continue
            # Strength uses military, stability, wealth.
            ascore=a["military"]*(0.6+a["stability"]/250)+a["wealth"]*0.03
            dscore=d["military"]*(0.6+d["stability"]/250)+d["wealth"]*0.03
            swing=random.uniform(-3,3)+(ascore-dscore)/100
            progress=max(-100,min(100,war["progress"]+swing))
            self.db.execute("UPDATE wars SET progress=? WHERE id=?",(progress,war["id"]))
            if progress>=80 or progress<=-80:
                winner=a if progress>=80 else d
                loser=d if progress>=80 else a
                self.db.execute("UPDATE wars SET active=0 WHERE id=?",(war["id"],))
                self.add_event(y,m,"战争结束",
                    f"{winner['name']}在与{loser['name']}的战争中取得决定性优势，战线结束。",4)

    def advance(self):
        w=self.db.c.execute("SELECT * FROM world WHERE id=1").fetchone()
        y,m=w["year"],w["month"]+1
        if m>12:y,m=y+1,1
        self.db.c.execute("UPDATE world SET year=?,month=? WHERE id=1",(y,m))

        # 1) Resources
        for r in self.db.execute("SELECT * FROM resources"):
            amount=max(0,r["amount"]+r["growth"]-r["consumption"])
            # rare resources fluctuate slightly
            if random.random()<0.03:
                amount=max(0,amount*(1-r["rarity"]/5000))
            self.db.execute("UPDATE resources SET amount=? WHERE id=?",(amount,r["id"]))

        # 2) Factions: population, wealth, stability
        factions=list(self.db.execute("SELECT * FROM factions"))
        for f in factions:
            growth=(f["stability"]-40)/50000
            pop=max(0,int(f["population"]*(1+growth)))
            wealth=max(0,f["wealth"]+pop*0.0002-f["military"]*0.01)
            stability=max(0,min(100,f["stability"]+random.uniform(-0.7,0.7)))
            # occasional crisis
            if random.random()<0.015:
                stability=max(0,stability-random.uniform(5,15))
                self.add_event(y,m,"势力动荡",
                               f"{f['name']}的稳定度下降，可能影响人口、经济与战争倾向。",2)
            self.db.execute(
                "UPDATE factions SET population=?,wealth=?,stability=? WHERE id=?",
                (pop,wealth,stability,f["id"]))

        # 3) Characters: goals + autonomous action
        chars=list(self.db.execute("SELECT * FROM characters WHERE alive=1"))
        resources=list(self.db.execute("SELECT * FROM resources"))
        factions=list(self.db.execute("SELECT * FROM factions"))

        for ch in chars:
            si=STAGES.index(ch["stage"]) if ch["stage"] in STAGES else 0
            action,target,result=self.choose_action(ch,factions,resources)

            # Experience changes soul structure. High-tier characters have more self-control.
            exp_gain=random.uniform(0.3,1.5)
            if action=="修炼": exp_gain*=1.4
            if action=="探索": exp_gain*=1.2
            if action=="征战": exp_gain*=1.1
            new_exp=ch["experience"]+exp_gain

            # Soul entropy
            entropy=ch["entropy"]+0.025+exp_gain*0.002
            # Ling emerges from meaningful sustained experience.
            ling_gain=0
            if si>=6:
                ling_gain=max(0,exp_gain-0.5)*0.025
            ling=min(100,ch["ling"]+ling_gain)

            # Spirit/essence repair after fifth stage.
            if si>=5:
                entropy=max(0,entropy-(ch["jing"]*0.0015))

            # More complete Ling slows entropy.
            entropy*=max(0.12,1-ling/160)

            continuity=ch["continuity"]
            integrity=ch["integrity"]

            # Extreme entropy damages continuity.
            if entropy>75:
                continuity=max(0,continuity-0.08*(entropy-75)/10)

            # Ninth stage self-maintenance.
            if si>=9:
                integrity=min(100,integrity+0.15)
                continuity=min(100,continuity+0.04)

            # Life events.
            health=ch["health"]
            if action=="征战":
                dmg=random.uniform(2,15)
                # high stage reduces ordinary damage
                dmg/=max(1,1+si*0.15)
                health=max(0,health-dmg)
            elif action=="疗伤":
                health=min(100,health+random.uniform(5,15))

            # Move toward a selected target.
            if action in ("探索","征战") and target:
                target_row=None
                if action=="探索":
                    target_row=next((r for r in resources if r["name"]==target),None)
                else:
                    target_row=next((f for f in factions if f["name"]==target),None)
                if target_row:
                    self.move_character(ch,target_row["x"],target_row["y"])

            self.db.execute("""UPDATE characters SET experience=?,ling=?,entropy=?,
                continuity=?,integrity=?,health=?,age=age+1.0/12 WHERE id=?""",
                (new_exp,ling,entropy,continuity,integrity,health,ch["id"]))

            self.db.execute("""INSERT INTO actions(character_id,year,month,action,target,result)
                VALUES(?,?,?,?,?,?)""",
                (ch["id"],y,m,action,target,result))

            # Random breakthrough opportunity.
            potential=max(1,ch["potential"])
            threshold=40+si*35
            if new_exp>threshold and si<len(STAGES)-1 and random.random()<0.035:
                old=ch["stage"];new=STAGES[si+1]
                self.db.execute("UPDATE characters SET stage=?,experience=0 WHERE id=?",
                                (new,ch["id"]))
                self.add_event(y,m,f"{ch['name']}境界突破",
                               f"{ch['name']}从{old}突破至{new}。经历积累、魂结构变化与潜能共同促成突破。",3)

            # Death / soul residue
            if health<=0:
                self.death(ch,y,m)

        # 4) Relationships: nearby characters may form or change bonds.
        alive=list(self.db.execute("SELECT * FROM characters WHERE alive=1"))
        for i,a in enumerate(alive):
            for b in alive[i+1:]:
                if self.distance(a,b)<100 and random.random()<0.05:
                    types=["盟友","朋友","竞争者","陌生关系"]
                    typ=random.choice(types)
                    value=random.uniform(5,20)
                    self.db.execute("""INSERT INTO relationships(a,b,type,value)
                      VALUES(?,?,?,?)
                      ON CONFLICT(a,b,type) DO UPDATE SET value=value+excluded.value""",
                      (a["id"],b["id"],typ,value))

        # 5) World-level event
        if random.random()<0.18:
            titles=[
                ("商路变化","贸易路线出现变化，部分城市开始调整资源流向。"),
                ("自然异变","局部区域出现异常自然现象，可能孕育新的事件。"),
                ("人物传闻","世界各地开始流传关于强者或遗迹的消息。"),
                ("边境摩擦","两个势力的边境出现摩擦，战争风险上升。")
            ]
            title,body=random.choice(titles)
            self.add_event(y,m,title,body,random.randint(1,2))

        self.random_probability_events(y,m)
        self.db.commit()

    def random_probability_events(self,y,m):
        """Monthly weighted event rolls. Probabilities are per-month base chances and can be edited in DB/UI."""
        rules=list(self.db.execute("SELECT * FROM random_event_rules WHERE enabled=1 AND min_year<=?",(y,)))
        for rule in rules:
            last=self.db.execute("SELECT year,month FROM random_event_log WHERE rule_id=? ORDER BY id DESC LIMIT 1",(rule["id"],)).fetchone()
            if last and (y*12+m)-(last["year"]*12+last["month"]) < rule["cooldown"]:
                continue
            if random.random() >= max(0,min(1,float(rule["probability"]))):
                continue
            title=rule["name"]; body=rule["description"]
            # Conditional effects make events matter rather than just being news.
            if title=="丰收年":
                for f in self.db.execute("SELECT id FROM factions"):
                    self.db.execute("UPDATE factions SET population=CAST(population*1.015 AS INTEGER),wealth=wealth*1.04,stability=MIN(100,stability+2) WHERE id=?",(f["id"],))
                body += " 各势力人口、财富与稳定度获得小幅提升。"
            elif title=="干旱":
                for r in self.db.execute("SELECT id FROM resources ORDER BY RANDOM() LIMIT 5"):
                    self.db.execute("UPDATE resources SET amount=amount*0.72 WHERE id=?",(r["id"],))
                body += " 随机资源点储量下降。"
            elif title=="地震":
                for loc in self.db.execute("SELECT id FROM locations ORDER BY RANDOM() LIMIT 3"):
                    self.db.execute("UPDATE locations SET wealth=wealth*0.8,population=CAST(population*0.95 AS INTEGER) WHERE id=?",(loc["id"],))
                body += " 数个城市受损。"
            elif title=="洪水":
                for loc in self.db.execute("SELECT id FROM locations WHERE terrain IN ('湿地','平原','河流') ORDER BY RANDOM() LIMIT 4"):
                    self.db.execute("UPDATE locations SET wealth=wealth*0.85 WHERE id=?",(loc["id"],))
            elif title=="商贸繁荣":
                self.db.execute("UPDATE factions SET wealth=wealth*1.025 WHERE stability>45")
            elif title=="疫病传闻":
                self.db.execute("UPDATE factions SET population=CAST(population*0.99 AS INTEGER),stability=MAX(0,stability-2) WHERE stability<75")
            elif title=="宫廷政变":
                f=self.db.execute("SELECT * FROM factions WHERE stability<40 ORDER BY stability LIMIT 1").fetchone()
                if not f: continue
                self.db.execute("UPDATE factions SET stability=MAX(0,stability-10),military=CAST(military*0.92 AS INTEGER) WHERE id=?",(f["id"],)); body=f"{f['name']}内部发生权力斗争。"
            elif title=="边境冲突":
                fs=list(self.db.execute("SELECT * FROM factions ORDER BY RANDOM() LIMIT 2"))
                if len(fs)<2: continue
                self.db.execute("UPDATE factions SET stability=MAX(0,stability-3) WHERE id IN (?,?)",(fs[0]["id"],fs[1]["id"]))
                body=f"{fs[0]['name']}与{fs[1]['name']}边境发生冲突。"
            elif title=="遗迹发现":
                self.db.execute("INSERT INTO locations(name,kind,x,y,terrain,population,wealth,layer,description) VALUES(?,?,?,?,?,?,?,?,?)",(f"新发现遗迹·{y}-{m}","遗迹",random.uniform(-900,900),random.uniform(-600,600),"未知",0,random.uniform(500,5000),self.layer_id("城市"),"随机概率事件发现的遗迹"))
            elif title=="灵潮":
                self.db.execute("UPDATE characters SET experience=experience+?,ling=MIN(100,ling+?),continuity=MIN(100,continuity+?) WHERE alive=1 AND stage IN ('六阶','七阶','八阶','九阶·离躯')",(random.uniform(3,10),random.uniform(0.5,2),0.3))
            elif title=="魂潮":
                self.db.execute("UPDATE characters SET experience=experience+? WHERE alive=1 AND stage IN ('七阶','八阶','九阶·离躯')",(random.uniform(5,15),))
            elif title=="魄风暴前兆":
                self.db.execute("INSERT INTO events(year,month,title,description,importance) VALUES(?,?,?,?,?)",(y,m,"魄风暴前兆","魄风暴活动增强，未来数月可能形成随机路径的魄风暴。",4))
                body += " 建议关注地图上的风暴活动。"
            self.add_event(y,m,title,body,random.randint(1,4))
            self.db.execute("INSERT INTO random_event_log(rule_id,year,month,title,description) VALUES(?,?,?,?,?)",(rule["id"],y,m,title,body))

    def snapshot(self,label):
        """Save a complete SQLite state so it can be restored later."""
        dump=self.db.c.serialize()
        w=self.db.c.execute("SELECT year,month FROM world WHERE id=1").fetchone()
        self.db.execute("INSERT INTO snapshots(label,year,month,db_blob) VALUES(?,?,?,?)",
                        (label,w["year"],w["month"],dump))
        self.db.commit()
        return self.db.c.execute("SELECT last_insert_rowid()").fetchone()[0]

    def list_snapshots(self):
        return list(self.db.execute("SELECT id,label,year,month,created_at FROM snapshots ORDER BY id DESC"))

    def restore_snapshot(self,snapshot_id):
        """Restore the world database from a saved snapshot."""
        row=self.db.c.execute("SELECT db_blob FROM snapshots WHERE id=?",(snapshot_id,)).fetchone()
        if not row or not row["db_blob"]:
            raise ValueError("找不到世界节点")
        blob=bytes(row["db_blob"])
        # deserialize() replaces the current main database while keeping the
        # same Python connection object, so the GUI's DB handle remains valid.
        self.db.c.deserialize(blob)
        self.db.c.row_factory=sqlite3.Row
        self.db.c.execute("PRAGMA foreign_keys=ON")
        # Recreate any tables introduced after the snapshot was made.
        self.ensure_schema()
        self.db.execute("CREATE TABLE IF NOT EXISTS storms(id INTEGER PRIMARY KEY AUTOINCREMENT,year INTEGER,month INTEGER,x REAL,y REAL,radius REAL,intensity REAL,duration INTEGER,remaining INTEGER,description TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
        self.db.commit()

    def delete_snapshot(self,snapshot_id):
        self.db.execute("DELETE FROM snapshots WHERE id=?",(snapshot_id,))
        self.db.commit()

    def create_branch(self,snapshot_id,name):
        s=self.db.c.execute("SELECT * FROM snapshots WHERE id=?",(snapshot_id,)).fetchone()
        if not s:
            raise ValueError("找不到世界节点")
        w=self.db.c.execute("SELECT year,month FROM world WHERE id=1").fetchone()
        self.db.execute("INSERT INTO branches(name,source_snapshot,created_year,created_month) VALUES(?,?,?,?)",
                        (name,snapshot_id,w["year"],w["month"]))
        self.db.commit()
        return self.db.c.execute("SELECT last_insert_rowid()").fetchone()[0]

    def random_seed(self,seed,description=""):
        w=self.db.c.execute("SELECT year,month FROM world WHERE id=1").fetchone()
        self.db.execute("INSERT INTO world_seeds(seed,year,month,description) VALUES(?,?,?,?)",
                        (seed,w["year"],w["month"],description))
        self.db.commit()
        random.seed(seed)
        return seed

    def generate_random_world(self,seed=None,faction_count=8,character_count=30,location_count=24,resource_count=20,reset=True,width=80,height=50):
        """Generate a deterministic procedural world: continents, terrain, rivers and territories."""
        if seed is None:
            seed=random.randint(1,999999999)
        rng=random.Random(seed)
        if reset:
            for table in ["relationships","actions","quests","world_flags","trade_routes","wars","story_threads","chapter_drafts","author_notes","protagonists","story_directives","plot_candidates","canon_events","character_memory","events","history","locations","characters","factions","resources","shapes","storms","branches"]:
                self.db.execute(f"DELETE FROM {table}")
            self.db.execute("DELETE FROM world_seeds")
            self.db.execute("UPDATE world SET name='随机程序世界',year=1,month=1,era='远古时代' WHERE id=1")

        world=generate_procedural_map(seed,width,height)
        terrain_names=list(TERRAIN_COLORS)
        for zi,t in enumerate(terrain_names):
            self.db.execute("INSERT OR IGNORE INTO layers(name,color,z) VALUES(?,?,?)",(t,TERRAIN_COLORS[t],zi+1))
        for t in terrain_names:
            self.db.execute("UPDATE layers SET color=? WHERE name=?",(TERRAIN_COLORS[t],t))
        border_layer=self.layer_id("国家边界") or self.layer_id("大陆")
        terrain_cells=[]
        sx,sy=1800/width,1200/height
        for y in range(height):
            for x in range(width):
                pts=[(-900+x*sx,-600+y*sy),(-900+(x+1)*sx,-600+y*sy),(-900+(x+1)*sx,-600+(y+1)*sy),(-900+x*sx,-600+(y+1)*sy)]
                t=world['terrain'][y][x]
                self.db.execute("INSERT INTO shapes(name,layer,points,color,description) VALUES(?,?,?,?,?)",(t,self.layer_id(t) or self.layer_id("平原"),json.dumps(pts),TERRAIN_COLORS[t],f"程序化地形·Seed {seed}"))
                terrain_cells.append((x,y,pts,t))
        # Rivers are explicit map shapes.
        river_layer=self.layer_id("河流") or self.layer_id("湿地") or self.layer_id("水系")
        for rid,path in enumerate(world['rivers'],1):
            pts=[(-900+(x+0.5)*sx,-600+(y+0.5)*sy) for x,y in path]
            self.db.execute("INSERT INTO shapes(name,layer,points,color,description) VALUES(?,?,?,?,?)",(f"河流·{rid}",river_layer,json.dumps(pts),'#63c8ff','程序化河流'))

        # Candidate centers prefer habitable land.
        land=[(x,y,world['terrain'][y][x]) for y in range(height) for x in range(width) if world['terrain'][y][x] not in ('海洋','浅海')]
        def cell_pos(c): return (-900+(c[0]+0.5)*sx,-600+(c[1]+0.5)*sy)
        hab=[c for c in land if c[2] in ('平原','森林','海岸','湿地','高原')]
        if not hab: hab=land
        centers=[]
        for c in rng.sample(hab,min(len(hab),max(faction_count*2,18))):
            if all((c[0]-q[0])**2+(c[1]-q[1])**2 > (min(width,height)*0.12)**2 for q in centers):
                centers.append(c)
            if len(centers)>=faction_count: break

        faction_ids=[]
        fwords=["天穹","苍岚","赤炎","玄霜","北辰","青冥","云海","太初","幽都","龙渊","星河","离火"]
        faction_colors=["#C53030","#2B6CB0","#805AD5","#2F855A","#B7791F","#C05621","#285E61","#97266D","#4A5568","#744210"]
        for i in range(faction_count):
            c0=centers[i] if i<len(centers) else rng.choice(hab)
            cx,cy,_=c0
            x,y=cell_pos(c0)
            name=fwords[i%len(fwords)]+("国" if i%3==0 else "域" if i%3==1 else "盟")
            color=faction_colors[i%len(faction_colors)]
            self.db.execute("INSERT INTO factions(name,x,y,population,military,wealth,stability,goal,color,layer) VALUES(?,?,?,?,?,?,?,?,?,?)",(name,x,y,rng.randint(20000,900000),rng.randint(500,15000),rng.uniform(500,120000),rng.uniform(45,90),rng.choice(["扩张疆域","发展贸易","守护圣地","寻找遗迹","积蓄军力"]),color,border_layer))
            faction_ids.append(self.db.execute("SELECT last_insert_rowid()").fetchone()[0])

        fs=list(self.db.execute("SELECT id,x,y,color,name FROM factions"))
        # Assign each land cell to nearest faction center; ocean remains neutral.
        for x,y,pts,t in terrain_cells:
            if t in ('海洋','浅海'): continue
            if not fs: break
            cx,cy=cell_pos((x,y,t))
            owner=min(fs,key=lambda f:(cx-f['x'])**2+(cy-f['y'])**2)
            if rng.random()<0.035: continue
            self.db.execute("INSERT INTO shapes(name,layer,points,color,description) VALUES(?,?,?,?,?)",(owner['name'],border_layer,json.dumps(pts),owner['color'],f"程序化疆域·{owner['name']}"))

        loc_words=["城","关","镇","谷","港","遗迹","古都","山城","圣地","集市"]
        resources=["灵石","魂晶","赤金","寒髓","青木灵根","魄玉","星砂","天火石","玄水珠","月华草"]
        for i in range(location_count):
            c=rng.choice(hab); x,y=cell_pos(c); terrain=c[2]
            kind=rng.choices(["城市","村镇","遗迹","关隘","港口","圣地"],weights=[38,28,12,7,8,7])[0]
            if kind=="港口" and terrain not in ("海岸","湿地"): kind="城市"
            if kind=="关隘" and terrain not in ("山脉","雪山","高原"): kind="城市"
            name=rng.choice(["青","赤","玄","白","苍","天","月","星","龙","云"])+rng.choice(["阳","陵","川","华","岚","河","霄","原","谷","城"])+rng.choice(loc_words)
            owner=rng.choice(faction_ids) if faction_ids and rng.random()<0.78 else None
            self.db.execute("INSERT INTO locations(name,kind,terrain,x,y,population,wealth,owner_faction,layer,description) VALUES(?,?,?,?,?,?,?,?,?,?)",(name,kind,terrain,x,y,rng.randint(100,800000),rng.uniform(50,50000),owner,self.layer_id("城市"),f"Seed {seed} · {terrain} 地形上的{kind}"))

        resource_terrain={"灵石":('高原','山脉'),'魂晶':('山脉','雪山'),'赤金':('荒漠','高原'),'寒髓':('雪山',),'青木灵根':('森林',),'魄玉':('山脉','荒漠'),'星砂':('荒漠',),'天火石':('山脉',),'玄水珠':('湿地','海岸'),'月华草':('森林','湿地')}
        for i in range(resource_count):
            name=rng.choice(resources); valid=resource_terrain[name]; candidates=[c for c in land if c[2] in valid] or hab
            c=rng.choice(candidates); x,y=cell_pos(c)
            self.db.execute("INSERT INTO resources(name,x,y,amount,growth,consumption,rarity,layer) VALUES(?,?,?,?,?,?,?,?)",(name,x,y,rng.uniform(30,2000),rng.uniform(.2,8),rng.uniform(0,3),rng.randint(5,100),self.layer_id("资源")))

        surn=["李","沈","顾","苏","林","萧","秦","陆","叶","周","楚","韩","白","柳","陈","温"]
        giv=["婉僮","闻泰","玄夜","青璃","长歌","明川","云昭","若尘","星河","清月","天衡","晚舟","归藏","临渊","子墨","无忧"]
        def pick_stage(): return rng.choices(STAGES,weights=[34,18,14,10,7,5,4,3,2,1])[0]
        for i in range(character_count):
            c=rng.choice(land); x,y=cell_pos(c); stage=pick_stage(); si=STAGES.index(stage); faction=rng.choice(faction_ids) if faction_ids and rng.random()<0.65 else None
            name=surn[i%len(surn)]+giv[(i*7+seed)%len(giv)]
            self.db.execute("INSERT INTO characters(name,x,y,stage,age,alive,po,hun,jing,ling,entropy,continuity,integrity,health,potential,experience,goal,faction_id,layer) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(name,x,y,stage,rng.randint(14,120),1,10+si*10,10+si*10,10+si*9,max(0,si*8),rng.uniform(0,20),rng.uniform(60,100),rng.uniform(20,100),rng.uniform(55,100),rng.uniform(35,100),rng.uniform(0,90),rng.choice(["修炼突破","游历世界","寻找遗迹","守护家族","探索资源","参与战争"]),faction,self.layer_id("人物")))

        locs=list(self.db.execute("SELECT id,x,y FROM locations"))
        for i,a in enumerate(locs[:-1]):
            if rng.random()<.55:
                b=locs[i+1]; d=self.distance(a,b); self.db.execute("INSERT INTO trade_routes(name,a_location,b_location,distance,value) VALUES(?,?,?,?,?)",(f"商路·{i+1}",a['id'],b['id'],d,rng.uniform(10,500)))
        chars=list(self.db.execute("SELECT id FROM characters"))
        for _ in range(min(len(chars)*2,120)):
            if len(chars)<2: break
            a,b=rng.sample(chars,2); typ=rng.choice(["友好","师徒","盟友","竞争","仇恨"]); val=rng.uniform(10,90)*(1 if typ in ["友好","师徒","盟友"] else -1); self.db.execute("INSERT OR IGNORE INTO relationships(a,b,type,value) VALUES(?,?,?,?)",(a['id'],b['id'],typ,val))
        self.add_event(1,1,"程序化世界诞生",f"Seed {seed} 生成 {width}×{height} 地形网格、河流、国家疆域、城市与资源。",5)
        self.random_seed(seed,"程序化世界生成·地形/河流/疆域")
        self.db.commit()
        return {"seed":seed,"factions":len(faction_ids),"characters":character_count,"locations":location_count,"resources":resource_count,"terrain_cells":len(terrain_cells),"rivers":len(world['rivers'])}

    def layer_id(self,name):
        row=self.db.c.execute("SELECT id FROM layers WHERE name=?",(name,)).fetchone()
        return row[0] if row else None

    def death(self,ch,y,m):
        si=STAGES.index(ch["stage"]) if ch["stage"] in STAGES else 0
        # Ninth-stage death creates a residue only if soul continuity survives.
        if si>=9 and ch["continuity"]>15:
            title=f"{ch['name']}死亡：形成灵魂残留"
            body=(f"{ch['name']}肉身死亡，但魂结构连续性仍为{ch['continuity']:.1f}%。"
                  "九阶结构没有通过普通重生立即回归，而是留下强大灵魂残留。")
        else:
            title=f"{ch['name']}死亡"
            body=(f"{ch['name']}死亡。魂结构连续性={ch['continuity']:.1f}%。"
                  "若连续性最终彻底断裂，则普通重生无法使其恢复为原本的九阶生命。")
        self.db.execute("UPDATE characters SET alive=0 WHERE id=?",(ch["id"],))
        self.add_event(y,m,title,body,4)

class Map(tk.Canvas):
    """Visual map editor: users place things by clicking the map, not by entering XY coordinates."""
    def __init__(self,parent,app):
        super().__init__(parent,bg="#2B6CB0",highlightthickness=0)
        self.app=app
        self.s=1.0; self.ox=0; self.oy=0
        self.drag=None; self.poly=[]; self.mode=""
        self.bind("<ButtonPress-1>",self.left_down)
        self.bind("<ButtonRelease-1>",self.left_up)
        self.bind("<B2-Motion>",self.pan)
        self.bind("<ButtonPress-2>",self.middle_down)
        self.bind("<Button-3>",self.cancel_or_finish)
        self.bind("<MouseWheel>",self.zoom)
        self.bind("<Configure>",lambda e:self.draw())

    def p(self,x,y):
        return self.winfo_width()/2+self.ox+x*self.s,self.winfo_height()/2+self.oy+y*self.s

    def wp(self,x,y):
        return ((x-self.winfo_width()/2-self.ox)/self.s,(y-self.winfo_height()/2-self.oy)/self.s)

    def left_down(self,e):
        if self.mode == "poly":
            self.poly.append(self.wp(e.x,e.y)); self.draw(); return
        if self.mode.startswith("place:"):
            self.app.place_at(self.mode.split(":",1)[1], self.wp(e.x,e.y))
            return

    def left_up(self,e):
        pass

    def middle_down(self,e):
        self.drag=(e.x,e.y,self.ox,self.oy)

    def pan(self,e):
        if self.drag:
            x,y,ox,oy=self.drag
            self.ox=ox+e.x-x; self.oy=oy+e.y-y
            self.draw()

    def cancel_or_finish(self,e=None):
        if self.mode=="poly" and len(self.poly)>=3:
            self.app.save_shape(self.poly); self.poly=[]; self.mode=""; self.draw()
        elif self.mode:
            self.poly=[]; self.mode=""; self.app.update_map_mode()

    def zoom(self,e):
        old=self.s
        self.s=max(.25,min(8.0,self.s*(1.12 if e.delta>0 else .89)))
        # Zoom around the mouse cursor.
        if self.s != old:
            wx,wy=self.wp(e.x,e.y)
            self.ox=e.x-self.winfo_width()/2-wx*self.s
            self.oy=e.y-self.winfo_height()/2-wy*self.s
            self.draw()

    def draw(self):
        self.delete("all")
        ocean=self.app.layer("海洋")["color"]
        self.configure(bg=ocean)
        # No visible XY grid: the map is intentionally location-by-click.
        for sh in self.app.db.execute("""SELECT sh.*,l.color,l.visible,l.z FROM shapes sh
                LEFT JOIN layers l ON sh.layer=l.id ORDER BY COALESCE(l.z,0),sh.id"""):
            if sh["layer"] and not sh["visible"]: continue
            pts=json.loads(sh["points"]); coords=[]
            for x,y in pts: coords += list(self.p(x,y))
            if len(coords)>=6:
                self.create_polygon(*coords,fill=sh["color"] or "#718096",outline="#FFFFFF")
                cx=sum(x for x,y in pts)/len(pts); cy=sum(y for x,y in pts)/len(pts)
                a,b=self.p(cx,cy); self.create_text(a,b,text=sh["name"],fill="#17202A",font=("Segoe UI",9,"bold"))
        for p in self.app.db.execute("""SELECT p.*,l.color,l.visible FROM places p LEFT JOIN layers l ON p.layer=l.id"""):
            if p["layer"] and not p["visible"]: continue
            x,y=self.p(p["x"],p["y"]); r=max(5,8*self.s)
            self.create_oval(x-r,y-r,x+r,y+r,fill=p["color"] or "#F6AD55",outline="#1A202C")
            self.create_text(x,y-r-8,text=p["name"],fill="#17202A")
        for f in self.app.db.execute("""SELECT f.*,l.color,l.visible FROM factions f LEFT JOIN layers l ON f.layer=l.id"""):
            if f["layer"] and not f["visible"]: continue
            x,y=self.p(f["x"],f["y"]); r=max(5,8*self.s)
            self.create_polygon(x,y-r,x+r,y,x,y+r,x-r,y,fill=f["color"] or "#E53E3E",outline="white")
            self.create_text(x+12*self.s,y,text=f["name"],anchor="w",fill="white")
        for r0 in self.app.db.execute("""SELECT r.*,l.color,l.visible FROM resources r LEFT JOIN layers l ON r.layer=l.id"""):
            if r0["layer"] and not r0["visible"]: continue
            x,y=self.p(r0["x"],r0["y"]); q=max(4,6*self.s)
            self.create_rectangle(x-q,y-q,x+q,y+q,fill=r0["color"] or "#38A169",outline="white")
            self.create_text(x+10*self.s,y,text=r0["name"],anchor="w",fill="white")
        for ch in self.app.db.execute("""SELECT c.*,l.color,l.visible FROM characters c LEFT JOIN layers l ON c.layer=l.id WHERE c.alive=1"""):
            if ch["layer"] and not ch["visible"]: continue
            x,y=self.p(ch["x"],ch["y"]); q=max(4,5*self.s)
            self.create_oval(x-q,y-q,x+q,y+q,fill=ch["color"] or "#ECC94B",outline="white")
            self.create_text(x+9*self.s,y,text=f"{ch['name']} [{ch['stage']}]",anchor="w",fill="white")
        if self.poly:
            coords=[]
            for pt in self.poly: coords += list(self.p(*pt))
            if len(coords)>=4: self.create_line(*coords,fill="white",width=3,dash=(6,3))
        if self.mode:
            text={"poly":"区域绘制中：左键添加点，右键完成","place:character":"创建人物：请在地图上左键点击位置",
                  "place:faction":"创建势力：请在地图上左键点击位置","place:resource":"创建资源：请在地图上左键点击位置",
                  "place:location":"创建地点：请在地图上左键点击位置"}.get(self.mode,"")
            self.create_text(12,12,anchor="nw",text=text,fill="white",font=("Segoe UI",11,"bold"))


class StoryDirector:
    """Turns simulation output into author-facing plot candidates."""
    def __init__(self,db,sim):
        self.db=db
        self.sim=sim

    def setup(self):
        # Seed a few useful directive examples only if none exist.
        if self.db.execute("SELECT COUNT(*) n FROM story_directives").fetchone()["n"]==0:
            self.db.execute("""INSERT INTO story_directives(title,kind,target,priority,description)
                VALUES(?,?,?,?,?)""",
                ("主角成长线","角色","主角",100,"主角的关键经历应优先形成剧情候选。"))
        self.db.commit()

    def protagonist_ids(self):
        return [r["character_id"] for r in self.db.execute("SELECT character_id FROM protagonists")]

    def create_candidate(self,y,m,title,category,score,participants,summary):
        self.db.execute("""INSERT INTO plot_candidates
            (year,month,title,category,score,participants,summary)
            VALUES(?,?,?,?,?,?,?)""",
            (y,m,title,category,score,participants,summary))

    def analyze_month(self,y,m):
        chars=list(self.db.execute("SELECT * FROM characters"))
        pros=set(self.protagonist_ids())
        # Major character transitions.
        for c in chars:
            if c["id"] in pros and c["alive"]:
                if c["stage"]=="九阶·离躯" and c["integrity"]>50:
                    self.create_candidate(y,m,f"{c['name']}触及离躯境界","主角成长",95,c["name"],
                        f"{c['name']}已经进入九阶·离躯，灵魂自我维持能力成为新的剧情核心。")
                if c["ling"]>60:
                    self.create_candidate(y,m,f"{c['name']}的灵开始显现","灵魂成长",82,c["name"],
                        f"{c['name']}的灵达到较高程度，真实经历开始产生稳定的精神结构。")
                if c["continuity"]<35:
                    self.create_candidate(y,m,f"{c['name']}的魂结构出现危机","生死危机",90,c["name"],
                        f"灵魂连续性下降至 {c['continuity']:.1f}，可能影响未来重生与高阶存在。")

        # Wars, deaths, faction crises.
        for e in self.db.execute("""SELECT * FROM events WHERE year=? AND month=? ORDER BY id DESC""",(y,m)):
            score=50
            cat="世界事件"
            low=(e["title"]+" "+e["description"]).lower()
            if "死亡" in e["title"] or "战争结束" in e["title"]:
                score=88;cat="重大事件"
            elif "突破" in e["title"]:
                score=86;cat="角色成长"
            elif "动荡" in e["title"] or "边境" in e["title"]:
                score=72;cat="势力冲突"
            self.create_candidate(y,m,e["title"],cat,score,"",e["description"])

        # Relationship changes can become romance/rivalry hooks.
        for r in self.db.execute("""SELECT r.*,a.name an,b.name bn
            FROM relationships r JOIN characters a ON r.a=a.id JOIN characters b ON r.b=b.id
            WHERE r.value>=25 ORDER BY r.value DESC LIMIT 10"""):
            score=65
            if r["a"] in pros or r["b"] in pros: score+=15
            self.create_candidate(y,m,f"{r['an']}与{r['bn']}关系加深","人物关系",score,
                f"{r['an']},{r['bn']}",f"关系类型：{r['type']}，关系强度：{r['value']:.1f}")

        self.db.commit()

    def approve(self,pid,chapter_hint="",note=""):
        row=self.db.execute("SELECT * FROM plot_candidates WHERE id=?",(pid,)).fetchone()
        if not row:return
        self.db.execute("UPDATE plot_candidates SET status='已纳入正史' WHERE id=?",(pid,))
        self.db.execute("""INSERT INTO canon_events(plot_id,title,chapter_hint,note)
            VALUES(?,?,?,?)""",(pid,row["title"],chapter_hint,note))
        self.db.commit()

    def reject(self,pid):
        self.db.execute("UPDATE plot_candidates SET status='已否决' WHERE id=?",(pid,))
        self.db.commit()

    def get_candidates(self,status="待审核"):
        return list(self.db.execute("""SELECT * FROM plot_candidates
            WHERE status=? ORDER BY score DESC,id DESC""",(status,)))

class App:
    def __init__(self,root):
        self.root=root;root.title("世界模拟器 v7 · 小说世界运行器");root.geometry("1800x1000"); root.minsize(1200,760)
        self.db=DB();self.sim=Simulator(self.db);self.director=StoryDirector(self.db,self.sim)
        self.director.setup();self.build();self.refresh()
    def build(self):
        top=ttk.Frame(self.root,padding=6);top.pack(fill="x")
        self.status=ttk.Label(top,font=("Segoe UI",11,"bold"));self.status.pack(side="left")
        self.map_hint=ttk.Label(top,text="地图操作：创建人物/势力/资源/地点后，直接在地图上点击放置；中键拖动，滚轮缩放，右键取消/完成区域",foreground="#4A5568"); self.map_hint.pack(side="left",padx=15)
        for t,c in [("推进1月",self.advance),("创建人物",self.character),("创建势力",self.faction),
                    ("创建资源",self.resource),("创建地点",self.location), ("画地图区域",self.poly_mode),("世界观规则",self.rules),
                    ("历史时间线",self.timeline)]:
            ttk.Button(top,text=t,command=c).pack(side="right",padx=3)
        pan=ttk.PanedWindow(self.root,orient="horizontal");pan.pack(fill="both",expand=True)
        left=ttk.Frame(pan,width=280);center=ttk.Frame(pan);right=ttk.Frame(pan,width=400)
        pan.add(left,weight=0);pan.add(center,weight=1);pan.add(right,weight=0)
        ttk.Label(left,text="地图图层",font=("Segoe UI",12,"bold")).pack(anchor="w",padx=6,pady=5)
        self.tree=ttk.Treeview(left,columns=("show","color"),show="tree headings")
        self.tree.heading("#0",text="图层");self.tree.heading("show",text="显示");self.tree.heading("color",text="颜色")
        self.tree.column("show",width=45);self.tree.column("color",width=85);self.tree.pack(fill="both",expand=True,padx=5)
        ttk.Button(left,text="显示/隐藏",command=self.toggle).pack(fill="x",padx=5,pady=2)
        ttk.Button(left,text="修改颜色",command=self.color).pack(fill="x",padx=5,pady=2)
        ttk.Button(left,text="新建图层",command=self.new_layer).pack(fill="x",padx=5,pady=2)
        self.map=Map(center,self);self.map.pack(fill="both",expand=True)
        self.panel=tk.Text(right,wrap="word");self.panel.pack(fill="both",expand=True,padx=5,pady=5)
        self.tree.bind("<<TreeviewSelect>>",lambda e:self.layer_info())
    def refresh(self):
        w=self.db.c.execute("SELECT * FROM world WHERE id=1").fetchone()
        self.status.config(text=f"{w['name']} | {w['era']} | {w['year']}年{w['month']}月")
        for i in self.tree.get_children():self.tree.delete(i)
        for l in self.db.execute("SELECT * FROM layers ORDER BY z,id"):
            self.tree.insert("", "end",iid=str(l["id"]),text=l["name"],values=("✓" if l["visible"] else "×",l["color"]))
        self.map.draw();self.dashboard()
    def layer(self,name):
        return self.db.c.execute("SELECT * FROM layers WHERE name=?",(name,)).fetchone()
    def sel(self):
        s=self.tree.selection();return int(s[0]) if s else None
    def toggle(self):
        i=self.sel()
        if i:self.db.execute("UPDATE layers SET visible=1-visible WHERE id=?",(i,));self.db.commit();self.refresh()
    def color(self):
        i=self.sel()
        if not i:return
        l=self.db.c.execute("SELECT * FROM layers WHERE id=?",(i,)).fetchone()
        c=colorchooser.askcolor(color=l["color"],parent=self.root)[1]
        if c:self.db.execute("UPDATE layers SET color=? WHERE id=?",(c,i));self.db.commit();self.refresh()
    def new_layer(self):
        n=simpledialog.askstring("图层名称","例如：魔力潮汐、瘟疫区、神国边界",parent=self.root)
        if n:
            self.db.execute("INSERT INTO layers(name,color,z) VALUES(?,?,?)",(n,"#805AD5",100));self.db.commit();self.refresh()
    def poly_mode(self):
        if not self.sel():messagebox.showinfo("提示","先选择一个图层");return
        self.map.mode="poly";self.map.poly=[]
    def save_shape(self,pts):
        n=simpledialog.askstring("区域名称","名称：",parent=self.root)
        if n:self.db.execute("INSERT INTO shapes(name,layer,points) VALUES(?,?,?)",(n,self.sel(),json.dumps(pts)));self.db.commit();self.refresh()
    def update_map_mode(self):
        self.map.draw()
        if hasattr(self,"map_hint"):
            self.map_hint.config(text="")

    def begin_place(self,kind):
        if not self.sel():
            messagebox.showinfo("提示","先在左侧选择对应图层。")
            return
        self.map.mode=f"place:{kind}"
        self.map.poly=[]
        self.map.draw()

    def place_at(self,kind,pos):
        x,y=pos
        # Keep the internal coordinates for simulation, but the user never needs to enter them.
        if kind=="character":
            n=simpledialog.askstring("创建人物","姓名：",parent=self.root)
            if not n: return
            st=simpledialog.askstring("境界",", ".join(STAGES),initialvalue="凡人",parent=self.root) or "凡人"
            if st not in STAGES: st="凡人"
            goal=simpledialog.askstring("人物目标","例如：修炼、寻找遗迹、游历世界、征战、保护家族、寻找某人",
                initialvalue="游历世界",parent=self.root) or "游历世界"
            lid=self.layer("人物")["id"]; si=STAGES.index(st)
            self.db.execute("""INSERT INTO characters(name,x,y,stage,po,hun,jing,ling,integrity,potential,goal,layer)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (n,x,y,st,10+si*10,10+si*10,10+si*10,20 if si>=6 else 0,
                 20 if si>=9 else 0,50,goal,lid))
        elif kind=="faction":
            n=simpledialog.askstring("创建势力","名称：",parent=self.root)
            if not n:return
            lid=self.layer("国家边界")["id"]
            self.db.execute("INSERT INTO factions(name,x,y,layer) VALUES(?,?,?,?)",(n,x,y,lid))
        elif kind=="resource":
            n=simpledialog.askstring("创建资源","名称：",parent=self.root)
            if not n:return
            lid=self.layer("资源")["id"]
            self.db.execute("INSERT INTO resources(name,x,y,layer) VALUES(?,?,?,?)",(n,x,y,lid))
        elif kind=="location":
            n=simpledialog.askstring("创建地点","名称：",parent=self.root)
            if not n:return
            kind2=simpledialog.askstring("类型","城市 / 村镇 / 遗迹 / 关隘 / 港口",
                initialvalue="城市",parent=self.root) or "城市"
            terrain=simpledialog.askstring("地形","平原 / 森林 / 山脉 / 荒漠 / 高原 / 雪山 / 河流",
                initialvalue="平原",parent=self.root) or "平原"
            # locations have no layer in the original schema; retain simulation compatibility.
            self.db.execute("INSERT INTO locations(name,kind,terrain,x,y) VALUES(?,?,?,?,?)",
                             (n,kind2,terrain,x,y))
        else:
            return
        self.db.commit()
        self.map.mode=""
        self.map.draw()
        self.refresh()

    def character(self):
        self.begin_place("character")

    def faction(self):
        self.begin_place("faction")

    def resource(self):
        self.begin_place("resource")

    def terrain_modifier(self,terrain,action):
        mods={
          "平原":{"游历":1.0,"征战":1.0,"探索":1.0},
          "森林":{"游历":0.65,"征战":0.8,"探索":1.25},
          "山脉":{"游历":0.45,"征战":0.7,"探索":1.35},
          "荒漠":{"游历":0.55,"征战":0.75,"探索":1.15},
          "高原":{"游历":0.6,"征战":0.8,"探索":1.1},
          "雪山":{"游历":0.3,"征战":0.5,"探索":1.4},
          "河流":{"游历":0.7,"征战":0.65,"探索":1.1}
        }
        return mods.get(terrain,{}).get(action,1.0)

    def update_locations_and_trade(self):
        # City growth depends on wealth and nearby trade routes.
        for loc in self.db.execute("SELECT * FROM locations"):
            routes=self.db.execute(
                "SELECT COUNT(*) n FROM trade_routes WHERE active=1 AND (a_location=? OR b_location=?)",
                (loc["id"],loc["id"])).fetchone()["n"]
            growth=0.001+routes*0.0008
            pop=max(0,int(loc["population"]*(1+growth)))
            wealth=max(0,loc["wealth"]+routes*0.5+pop*0.0001)
            self.db.execute("UPDATE locations SET population=?,wealth=? WHERE id=?",
                             (pop,wealth,loc["id"]))
        # Trade routes lose value if inactive or city wealth collapses.
        for tr in self.db.execute("SELECT * FROM trade_routes WHERE active=1"):
            a=self.db.execute("SELECT wealth FROM locations WHERE id=?",(tr["a_location"],)).fetchone()
            b=self.db.execute("SELECT wealth FROM locations WHERE id=?",(tr["b_location"],)).fetchone()
            if not a or not b: continue
            value=max(0,(a["wealth"]+b["wealth"])/(1+tr["distance"])*0.1)
            self.db.execute("UPDATE trade_routes SET value=? WHERE id=?",(value,tr["id"]))

    def update_wars(self,y,m):
        for war in self.db.execute("SELECT * FROM wars WHERE active=1"):
            a=self.db.execute("SELECT * FROM factions WHERE id=?",(war["attacker"],)).fetchone()
            d=self.db.execute("SELECT * FROM factions WHERE id=?",(war["defender"],)).fetchone()
            if not a or not d: continue
            # Strength uses military, stability, wealth.
            ascore=a["military"]*(0.6+a["stability"]/250)+a["wealth"]*0.03
            dscore=d["military"]*(0.6+d["stability"]/250)+d["wealth"]*0.03
            swing=random.uniform(-3,3)+(ascore-dscore)/100
            progress=max(-100,min(100,war["progress"]+swing))
            self.db.execute("UPDATE wars SET progress=? WHERE id=?",(progress,war["id"]))
            if progress>=80 or progress<=-80:
                winner=a if progress>=80 else d
                loser=d if progress>=80 else a
                self.db.execute("UPDATE wars SET active=0 WHERE id=?",(war["id"],))
                self.add_event(y,m,"战争结束",
                    f"{winner['name']}在与{loser['name']}的战争中取得决定性优势，战线结束。",4)

    def location(self):
        n=simpledialog.askstring("城市/地点","名称：",parent=self.root)
        if not n:return
        kind=simpledialog.askstring("类型","城市 / 村镇 / 遗迹 / 关隘 / 港口",initialvalue="城市",parent=self.root) or "城市"
        terrain=simpledialog.askstring("地形","平原 / 森林 / 山脉 / 荒漠 / 高原 / 雪山 / 河流",initialvalue="平原",parent=self.root) or "平原"
        x,y=self.xy()
        self.author.create_location(n,kind,terrain,x,y)
        self.refresh()

    def advance(self):
        self.sim.advance()
        w=self.db.c.execute("SELECT year,month FROM world WHERE id=1").fetchone()
        self.director.analyze_month(w["year"],w["month"])
        self.refresh()
    def rules(self):
        self.panel.delete("1.0","end");self.panel.insert("end","【世界观规则】\n\n")
        for k,v in RULES.items():self.panel.insert("end",f"{k}：{v}\n\n")
    def dashboard(self):
        self.panel.delete("1.0","end")
        self.panel.insert("end","【世界模拟面板】\n\n")
        self.panel.insert("end","世界会随时间推进。\n地图、势力、资源、人物和事件均保存到 SQLite。\n\n")
        pending=self.db.execute("SELECT COUNT(*) n FROM plot_candidates WHERE status='待审核'").fetchone()["n"]
        canon=self.db.execute("SELECT COUNT(*) n FROM canon_events").fetchone()["n"]
        self.panel.insert("end",f"【导演系统】待审核剧情：{pending} | 正史剧情：{canon}\n\n")
        self.panel.insert("end","【人物】\n")
        for c in self.db.execute("SELECT * FROM characters ORDER BY id DESC LIMIT 15"):
            self.panel.insert("end",f"{c['name']} | {c['stage']} | {'存活' if c['alive'] else '死亡/残留'}\n")
            self.panel.insert("end",f"魂 {c['hun']:.1f}  灵 {c['ling']:.1f}  熵散 {c['entropy']:.1f}  连续性 {c['continuity']:.1f}\n\n")
        self.panel.insert("end","【城市 / 地理】\n")
        for loc in self.db.execute("SELECT * FROM locations ORDER BY population DESC LIMIT 8"):
            self.panel.insert("end",f"{loc['name']} | {loc['terrain']} | 人口 {loc['population']} | 财富 {loc['wealth']:.1f}\n")
        self.panel.insert("end","\n【战争】\n")
        for w in self.db.execute("""SELECT w.*,a.name an,d.name dn FROM wars w
            LEFT JOIN factions a ON w.attacker=a.id LEFT JOIN factions d ON w.defender=d.id
            WHERE w.active=1 ORDER BY w.id DESC"""):
            self.panel.insert("end",f"{w['an']} vs {w['dn']} | 战线 {w['progress']:.1f}\n")
        self.panel.insert("end","\n【势力】\n")
        for f in self.db.execute("SELECT * FROM factions ORDER BY id DESC LIMIT 10"):
            self.panel.insert("end",f"{f['name']} | 人口 {f['population']} | 军力 {f['military']} | 稳定 {f['stability']:.1f}\n")
    def plot_candidates(self):
        rows=self.director.get_candidates()
        self.panel.delete("1.0","end")
        self.panel.insert("end","【剧情候选 · 待作者审核】\n\n")
        if not rows:
            self.panel.insert("end","目前没有待审核剧情。推进世界时间后会自动产生候选事件。\n")
            return
        for r in rows:
            self.panel.insert("end",
                f"#{r['id']}  {r['title']}  | {r['category']} | 评分 {r['score']:.0f}\n"
                f"{r['summary']}\n参与者：{r['participants']}\n\n")
        self.panel.insert("end","提示：当前版本可以通过代码/API进一步加入“采纳/否决/改写”按钮；"
                            "剧情候选不会自动进入正史，作者拥有最终决定权。\n")

    def canon(self):
        self.panel.delete("1.0","end")
        self.panel.insert("end","【正史剧情】\n\n")
        for r in self.db.execute("""SELECT c.*,p.year,p.month,p.category,p.summary
            FROM canon_events c LEFT JOIN plot_candidates p ON c.plot_id=p.id
            ORDER BY c.id"""):
            self.panel.insert("end",
                f"{r['year']}-{r['month']:02d}  {r['title']}\n"
                f"类型：{r['category']}\n{r['summary']}\n"
                f"章节提示：{r['chapter_hint']}\n备注：{r['note']}\n\n")

    def actions(self):
        self.panel.delete("1.0","end")
        self.panel.insert("end","【人物行动记录】\n\n")
        for a in self.db.execute("""SELECT a.*,c.name FROM actions a
            JOIN characters c ON a.character_id=c.id
            ORDER BY a.id DESC LIMIT 80"""):
            self.panel.insert("end",
                f"{a['year']}-{a['month']:02d}  {a['name']} → {a['action']}"
                f"{(' ['+a['target']+']') if a['target'] else ''}\n{a['result']}\n\n")

    def relations(self):
        self.panel.delete("1.0","end")
        self.panel.insert("end","【人物关系网】\n\n")
        for r in self.db.execute("""SELECT r.*,a.name an,b.name bn
            FROM relationships r
            JOIN characters a ON r.a=a.id JOIN characters b ON r.b=b.id
            ORDER BY r.value DESC LIMIT 80"""):
            self.panel.insert("end",f"{r['an']} — {r['type']} — {r['bn']}  ({r['value']:.1f})\n\n")

    def save_snapshot(self):
        label=simpledialog.askstring("保存世界节点","例如：帝国大战前、主角突破九阶前",parent=self.root)
        if label:
            self.sim.snapshot(label)
            messagebox.showinfo("已保存",f"世界节点“{label}”已保存。")

    def snapshots(self):
        self.panel.delete("1.0","end")
        self.panel.insert("end","【世界节点】\n\n")
        for s in self.sim.list_snapshots():
            self.panel.insert("end",f"#{s['id']}  {s['label']}  — {s['year']}年{s['month']}月\n\n")

    def timeline(self):
        self.panel.delete("1.0","end");self.panel.insert("end","【历史时间线】\n\n")
        for h in self.db.execute("SELECT * FROM history ORDER BY year,month,id"):
            self.panel.insert("end",f"{h['year']}-{h['month']}  {h['title']}\n{h['body']}\n\n")
        for e in self.db.execute("SELECT * FROM events ORDER BY year,month,id"):
            self.panel.insert("end",f"{e['year']}-{e['month']}  {e['title']}\n{e['description']}\n\n")
    def layer_info(self):
        i=self.sel()
        if not i:return
        l=self.db.c.execute("SELECT * FROM layers WHERE id=?",(i,)).fetchone()
        self.panel.delete("1.0","end");self.panel.insert("end",f"图层：{l['name']}\n颜色：{l['color']}\n显示：{'是' if l['visible'] else '否'}")
if __name__=="__main__":
    root=tk.Tk();App(root);root.mainloop()
