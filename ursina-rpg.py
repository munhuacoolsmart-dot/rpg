from ursina import *
import random, json, os

app = Ursina()
SAVE_FILE = "full_open_world_rpg_final.json"

# -------------------------
# PLAYER
# -------------------------
class Player(Entity):
    def __init__(self):
        super().__init__(model='cube', color=color.azure, scale=(1,2,1), collider='box')
        self.speed = 6
        self.health = 150
        self.max_health = 150
        self.attack = 20
        self.level = 1
        self.xp = 0
        self.gold = 100
        self.potions = 3
        self.inventory = {"weapons":["Basic Sword"], "armor":[], "items":[]}
        self.equipped_weapon = "Basic Sword"
        self.active_quests = {}
        self.completed_quests = []

    def save(self):
        data = {
            "health":self.health, "max_health":self.max_health, "attack":self.attack,
            "level":self.level, "xp":self.xp, "gold":self.gold, "potions":self.potions,
            "inventory":self.inventory, "equipped_weapon":self.equipped_weapon,
            "position":[self.x,self.y,self.z], "active_quests":self.active_quests,
            "completed_quests":self.completed_quests
        }
        with open(SAVE_FILE,"w") as f:
            json.dump(data,f)
        print("Game saved!")

    def load(self):
        if os.path.exists(SAVE_FILE):
            with open(SAVE_FILE,"r") as f:
                data=json.load(f)
                self.health=data["health"]; self.max_health=data["max_health"]
                self.attack=data["attack"]; self.level=data["level"]
                self.xp=data["xp"]; self.gold=data["gold"]; self.potions=data["potions"]
                self.inventory=data["inventory"]; self.equipped_weapon=data["equipped_weapon"]
                self.x,self.y,self.z=data["position"]
                self.active_quests=data.get("active_quests",{})
                self.completed_quests=data.get("completed_quests",[])
                print("Game loaded!")

player = Player()
player.load()

# -------------------------
# CAMERA
# -------------------------
third_person = True
def set_third_person(): camera.parent=player; camera.position=(0,8,-16); camera.rotation_x=25
def set_first_person(): camera.parent=player; camera.position=(0,2,0); camera.rotation=(0,0,0)
set_third_person()

# -------------------------
# TERRAIN
# -------------------------
ground = Entity(model='plane', scale=500, color=color.green, texture='white_cube', texture_scale=(100,100), collider='box')
Sky()
for _ in range(300):
    x=random.randint(-250,250)
    z=random.randint(-250,250)
    Entity(model='cube',color=color.brown,scale=(0.5,3,0.5),position=(x,1.5,z))
    Entity(model='sphere',color=color.green,scale=2,position=(x,4,z))

# -------------------------
# QUEST CHAINS
# -------------------------
quest_chains = {
    "Greenfield": [
        {"name":"Kill Goblins","type":"kill","target":"Goblin","goal":5,"reward":{"xp":50,"gold":20}},
        {"name":"Collect Herbs","type":"collect","target":"Herb","goal":3,"reward":{"xp":30,"items":["Herb"]}},
        {"name":"Return to Quest Giver","type":"talk","target":"Quest Giver GF","goal":1,"reward":{"xp":50,"gold":50}}
    ],
    "Stonebridge": [
        {"name":"Collect Wolf Pelts","type":"collect","target":"Wolf Pelt","goal":3,"reward":{"xp":70,"items":["Wolf Pelt"]}},
        {"name":"Defeat Ogres","type":"kill","target":"Ogre","goal":2,"reward":{"xp":100,"gold":100}}
    ],
    "Dragon's Keep": [
        {"name":"Defeat Dragon Bosses","type":"kill","target":"Dragon","goal":3,"reward":{"xp":300,"gold":300,"items":["Dragon Scale"]}}
    ]
}

def assign_quest(region):
    if region in quest_chains and region not in player.active_quests:
        player.active_quests[region] = {"chain":quest_chains[region], "current":0, "progress":0}
        quest_text.text = f"New Quest: {quest_chains[region][0]['name']}"

def update_quest_progress(enemy_name=None, item_name=None, npc_name=None):
    for region, qdata in player.active_quests.items():
        current_q = qdata["chain"][qdata["current"]]
        if current_q["type"]=="kill" and enemy_name==current_q["target"]:
            qdata["progress"] += 1
        if current_q["type"]=="collect" and item_name==current_q["target"]:
            qdata["progress"] += 1
        if current_q["type"]=="talk" and npc_name==current_q["target"]:
            qdata["progress"] += 1
        if qdata["progress"] >= current_q["goal"]:
            reward = current_q.get("reward",{})
            player.xp += reward.get("xp",0)
            player.gold += reward.get("gold",0)
            if "items" in reward: player.inventory["items"] = player.inventory.get("items",[])+reward["items"]
            qdata["progress"]=0
            qdata["current"] += 1
            if qdata["current"] >= len(qdata["chain"]):
                player.completed_quests.append(region)
                del player.active_quests[region]
                quest_text.text = f"Quest Chain Completed: {region}"
            else:
                next_q = qdata["chain"][qdata["current"]]["name"]
                quest_text.text = f"Next Quest: {next_q}"
            break

# -------------------------
# NPCs & SHOPS
# -------------------------
class NPC(Entity):
    def __init__(self,name,pos,dialogue,shop_items=None,region=None):
        super().__init__(model='cube', color=color.yellow, scale=(1,2,1), position=pos, collider='box')
        self.name=name
        self.dialogue=dialogue
        self.shop_items=shop_items
        self.dialogue_index=0
        self.region=region
    def talk(self):
        if self.dialogue_index<len(self.dialogue):
            dialogue_box.text=f"{self.name}: {self.dialogue[self.dialogue_index]}"
            self.dialogue_index +=1
        else: dialogue_box.text=""; self.dialogue_index=0
        if self.region: assign_quest(self.region)
    def open_shop(self):
        if self.shop_items:
            print(f"Welcome to {self.name}'s shop! Gold: {player.gold}")
            for item in self.shop_items: print(f"{item} - {self.shop_items[item]['price']} Gold")
            choice=input("Enter item to buy: ")
            if choice in self.shop_items:
                if player.gold>=self.shop_items[choice]["price"]:
                    player.gold -= self.shop_items[choice]["price"]
                    if self.shop_items[choice]["type"]=="potion": player.potions+=1
                    else: player.inventory[self.shop_items[choice]["type"]].append(choice)
                    print(f"Purchased {choice}!")
                else: print("Not enough gold!")

npcs=[
    NPC("Quest Giver GF",(50,1,-10),["Help Greenfield!"],region="Greenfield"),
    NPC("Shopkeeper GF",(20,1,20),["Buy potions here!"],shop_items={"Health Potion":{"price":20,"type":"potion"}},region="Greenfield"),
    NPC("Quest Giver SB",(150,1,50),["Help Stonebridge!"],region="Stonebridge"),
    NPC("Shopkeeper SB",(170,1,40),["Buy better weapons!"],shop_items={"Steel Sword":{"price":150,"type":"weapon"},"Health Potion":{"price":25,"type":"potion"}},region="Stonebridge"),
    NPC("Quest Giver DK",(300,1,300),["Defeat the dragons!"],region="Dragon's Keep"),
    NPC("Shopkeeper DK",(320,1,280),["Rare items here!"],shop_items={"Rare Sword":{"price":500,"type":"weapon"},"Mega Potion":{"price":50,"type":"potion"}},region="Dragon's Keep")
]

# -------------------------
# ENEMIES & BOSSES
# -------------------------
class Enemy(Entity):
    def __init__(self,name,hp,attack,pos,loot=None):
        super().__init__(model='cube',color=color.red,scale=2,position=pos,collider='box')
        self.name=name; self.health=hp; self.attack=attack
        self.loot=loot or {"gold":random.randint(10,30),"potions":random.randint(0,1),"items":[]}
    def update(self):
        dist=distance(player,self)
        if dist<12: self.look_at(player); self.position += self.forward*time.dt*3
        if dist<2: player.health -= self.attack*time.dt
        if player.health<=0: print("GAME OVER"); application.quit()

enemies=[Enemy("Goblin",100,10,(random.randint(-50,50),1,random.randint(-50,50))) for _ in range(15)]
enemies+=[Enemy("Wolf",120,12,(random.randint(-50,50),1,random.randint(-50,50))) for _ in range(10)]
enemies+=[Enemy("Ogre",200,18,(random.randint(-50,50),1,random.randint(-50,50))) for _ in range(5)]

class Boss(Entity):
    def __init__(self,name,hp,attack,pos):
        super().__init__(model='sphere',color=color.orange,scale=6,position=pos,collider='box')
        self.name=name; self.health=hp; self.attack=attack
    def update(self):
        dist=distance(player,self)
        if dist<20: self.look_at(player); self.position+=self.forward*time.dt*2

bosses=[Boss(f"Dragon{i+1}",400+i*50,25+i*5,(200+i*20,3,200+i*20)) for i in range(10)]

# -------------------------
# COMBAT
# -------------------------
def attack():
    for target in enemies+bosses:
        if distance(player,target)<3:
            dmg=random.randint(player.attack-5,player.attack+5)
            target.health-=dmg
            print(f"{target.name} hit for {dmg}")
            if target.health<=0:
                if hasattr(target,'loot'):
                    player.gold+=target.loot.get("gold",0)
                    player.potions+=target.loot.get("potions",0)
                    player.inventory["items"]=player.inventory.get("items",[])+target.loot.get("items",[])
                destroy(target)
                update_quest_progress(enemy_name=getattr(target,'name','Unknown'))

def use_potion():
    if player.potions>0: player.potions-=1; player.health=min(player.max_health,player.health+50)

# -------------------------
# UI
# -------------------------
health_bar=Entity(parent=camera.ui,model='quad',color=color.red,scale=(0.2,0.03),position=(-0.8,0.45,0))
xp_bar=Entity(parent=camera.ui,model='quad',color=color.blue,scale=(0.2,0.02),position=(-0.8,0.42,0))
gold_text=Text(text=f"Gold: {player.gold}",position=(-0.8,0.35),scale=1.5,color=color.yellow)
potion_text=Text(text=f"Potions: {player.potions}",position=(-0.8,0.3),scale=1.5,color=color.cyan)
quest_text=Text(text="No active quest",position=(-0.8,0.25),scale=1.2,color=color.orange)
dialogue_box=Text(text="",position=(-0.5,-0.4),scale=1.5,color=color.white)

# -------------------------
# INPUT
# -------------------------
def input(key):
    global third_person
    if key=='space': attack()
    if key=='f': use_potion()
    if key=='v': third_person=not third_person; set_third_person() if third_person else set_first_person()
    if key=='p': player.save()
    if key=='t': npcs[0].talk()
    if key=='o': npcs[1].open_shop()

# -------------------------
# UPDATE LOOP
# -------------------------
def update():
    player.x += (held_keys['d']-held_keys['a'])*time.dt*player.speed
    player.z += (held_keys['w']-held_keys['s'])*time.dt*player.speed
    health_bar.scale_x=0.2*(player.health/player.max_health)
    xp_bar.scale_x=0.2*(player.xp/100)
    gold_text.text=f"Gold: {player.gold}"
    potion_text.text=f"Potions: {player.potions}"

app.run()