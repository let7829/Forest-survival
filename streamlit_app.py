import streamlit as st


from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random, math, json, os

CFG = {'WORLD': 200, 'TREES': 150, 'ROCKS': 60, 'BUSHES': 80, 'ANIMALS': 15, 'DAY_LEN': 180, 'INTERACT_R': 5}

ITEMS = {
    'wood': {'name': 'Wood', 'icon': '🪵', 'stack': 64}, 'stone': {'name': 'Stone', 'icon': '🪨', 'stack': 64},
    'stick': {'name': 'Stick', 'icon': '🥢', 'stack': 64}, 'berry': {'name': 'Berry', 'icon': '🫐', 'stack': 64},
    'raw_meat': {'name': 'Raw Meat', 'icon': '🥩', 'stack': 32}, 'cooked_meat': {'name': 'Cooked Meat', 'icon': '🍖', 'stack': 32},
    'stone_axe': {'name': 'Stone Axe', 'icon': '🪓', 'stack': 1, 'tool': 'axe'}, 'stone_pick': {'name': 'Stone Pick', 'icon': '⛏️', 'stack': 1, 'tool': 'pick'},
    'wood_sword': {'name': 'Wood Sword', 'icon': '🗡️', 'stack': 1, 'tool': 'sword', 'dmg': 10},
    'iron_sword': {'name': 'Iron Sword', 'icon': '⚔️', 'stack': 1, 'tool': 'sword', 'dmg': 20},
    'iron_ore': {'name': 'Iron Ore', 'icon': '🔶', 'stack': 64}, 'iron': {'name': 'Iron', 'icon': '⬜', 'stack': 64},
    'coal': {'name': 'Coal', 'icon': '⚫', 'stack': 64}, 'campfire': {'name': 'Campfire', 'icon': '🔥', 'stack': 16, 'place': 'fire'},
    'fishing_rod': {'name': 'Fishing Rod', 'icon': '🎣', 'stack': 1, 'tool': 'fish'}, 'raw_fish': {'name': 'Raw Fish', 'icon': '🐟', 'stack': 32},
    'cooked_fish': {'name': 'Cooked Fish', 'icon': '🍣', 'stack': 32}, 'water_bottle': {'name': 'Water', 'icon': '💧', 'stack': 16},
}

RECIPES = {
    'Basic': [
        {'out': 'stick', 'req': {'wood': 1}, 'amt': 4}, {'out': 'stone_axe', 'req': {'wood': 1, 'stone': 2, 'stick': 1}, 'amt': 1},
        {'out': 'stone_pick', 'req': {'wood': 2, 'stone': 3, 'stick': 1}, 'amt': 1}, {'out': 'wood_sword', 'req': {'wood': 3, 'stick': 2}, 'amt': 1},
        {'out': 'campfire', 'req': {'wood': 5, 'stone': 2}, 'amt': 1}, {'out': 'fishing_rod', 'req': {'stick': 3, 'stone': 1}, 'amt': 1},
    ],
    'Advanced': [
        {'out': 'iron', 'req': {'iron_ore': 2, 'coal': 1}, 'amt': 1, 'req_build': 'fire'},
        {'out': 'iron_sword', 'req': {'iron': 3, 'stick': 1, 'wood': 1}, 'amt': 1},
        {'out': 'cooked_meat', 'req': {'raw_meat': 1}, 'amt': 1, 'req_build': 'fire'},
        {'out': 'cooked_fish', 'req': {'raw_fish': 1}, 'amt': 1, 'req_build': 'fire'},
    ]
}

class State:
    def __init__(self):
        self.day, self.time, self.is_night = 1, 0.25, False
        self.hp, self.max_hp, self.sta, self.max_sta = 100, 100, 100, 100
        self.hunger, self.thirst, self.temp = 100, 100, 50
        self.inv = [{'id': 'wood', 'count': 10}, {'id': 'stone', 'count': 5}, {'id': 'berry', 'count': 5}]
        self.hotbar = [None]*10
        self.sel_slot = 0
        self.coins, self.kills, self.chops = 0, 0, 0
        self.placed_fires = []
        self.fishing_active, self.fish_cursor, self.fish_target = False, 0.0, 0.5
        self.won, self.dead = False, False
        for i in range(min(4, len(self.inv))): self.hotbar[i] = self.inv[i]

    def add(self, item_id, count=1):
        for s in self.inv:
            if s['id'] == item_id and s['count'] < ITEMS[item_id]['stack']:                s['count'] += count; return
        self.inv.append({'id': item_id, 'count': count})
        for i in range(10):
            if self.hotbar[i] is None: self.hotbar[i] = self.inv[-1]; break

    def rem(self, item_id, count=1):
        for s in self.inv:
            if s['id'] == item_id:
                s['count'] -= count
                if s['count'] <= 0: self.inv.remove(s)
                for i in range(10):
                    if self.hotbar[i] and self.hotbar[i]['id'] == item_id:
                        if s['count'] <= 0: self.hotbar[i] = None
                        break
                return True
        return False

    def has(self, reqs):
        for k, v in reqs.items():
            if not any(s['id'] == k and s['count'] >= v for s in self.inv): return False
        return True

    def get_held(self): return self.hotbar[self.sel_slot]

G = State()

class UI:
    def __init__(self):
        self.p = camera.ui
        self.bars = {}
        for i, (name, col) in enumerate([('HP', color.red), ('STA', color.green), ('HUN', color.orange), ('THR', color.blue)]):
            bg = Entity(parent=self.p, model='quad', scale=(0.15, 0.015), position=(-0.35, 0.45 - i*0.025), color=color.dark_gray)
            fill = Entity(parent=bg, model='quad', scale=(1, 1), origin=(-0.5, 0), color=col)
            Text(name, parent=bg, scale=0.6, position=(-0.55, 0), color=color.white)
            self.bars[name] = {'fill': fill, 'bg': bg}
        
        self.day_txt = Text('Day 1', parent=self.p, scale=1.2, position=(0, 0.45), origin=(0,0), color=color.yellow)
        self.time_txt = Text('06:00', parent=self.p, scale=0.9, position=(0, 0.42), origin=(0,0), color=color.white)
        Text('+', parent=self.p, scale=2, color=color.white, origin=(0,0))
        self.notif_txt = Text('', parent=self.p, scale=0.8, position=(-0.4, -0.2), origin=(-1, 0), color=color.white, background=True)
        
        self.slots = []
        for i in range(10):
            bg = Entity(parent=self.p, model='quad', scale=(0.04, 0.04), position=(-0.22 + i*0.045, -0.45), color=color.dark_gray)
            ico = Text('', parent=bg, scale=1.5, origin=(0,0))
            cnt = Text('', parent=bg, scale=0.6, position=(0.015, -0.015), origin=(1,-1), color=color.yellow)
            self.slots.append({'bg': bg, 'ico': ico, 'cnt': cnt})
        self.highlight = Entity(parent=self.p, model='quad', scale=(0.045, 0.045), position=(-0.22, -0.45), color=color.clear)
        Entity(parent=self.highlight, model='quad', scale=(1.1, 1.1), color=color.yellow)
        self.craft_panel = Entity(parent=self.p, model='quad', scale=(0.6, 0.7), color=color.rgba(0,0,0,200), enabled=False)
        self.craft_btns = []
        y_off = 0.25
        for cat, recipes in RECIPES.items():
            Text(cat, parent=self.craft_panel, scale=1, position=(-0.25, y_off), color=color.green)
            y_off -= 0.05
            for r in recipes:
                req_str = " + ".join([f"{ITEMS[k]['icon']}x{v}" for k, v in r['req'].items()])
                btn_text = f"{ITEMS[r['out']]['icon']} {ITEMS[r['out']]['name']} ({req_str})"
                btn = Button(text=btn_text, parent=self.craft_panel, scale=(0.8, 0.04), position=(0, y_off), color=color.dark_gray)
                btn.recipe = r
                btn.on_click = Func(self.craft_item, r)
                self.craft_btns.append(btn)
                y_off -= 0.05

    def craft_item(self, r):
        if not G.has(r['req']): self.notify("Missing materials!"); return
        if r.get('req_build') == 'fire' and not any(distance(player.position, f.position) < 4 for f in G.placed_fires):
            self.notify("Need a campfire nearby!"); return
        for k, v in r['req'].items(): G.rem(k, v)
        G.add(r['out'], r['amt'])
        self.notify(f"Crafted {ITEMS[r['out']]['name']}!")
        self.update_hotbar()

    def update(self):
        self.bars['HP']['fill'].scale_x = G.hp / G.max_hp
        self.bars['STA']['fill'].scale_x = G.sta / G.max_sta
        self.bars['HUN']['fill'].scale_x = G.hunger / 100
        self.bars['THR']['fill'].scale_x = G.thirst / 100
        h, m = int(G.time * 24), int((G.time * 24 - int(G.time * 24)) * 60)
        self.time_txt.text = f"{h:02d}:{m:02d}"
        self.day_txt.text = f"Day {G.day}"
        self.highlight.position = (-0.22 + G.sel_slot*0.045, -0.45)

    def update_hotbar(self):
        for i, s in enumerate(self.slots):
            item = G.hotbar[i]
            if item:
                s['ico'].text = ITEMS[item['id']]['icon']
                s['cnt'].text = str(item['count']) if item['count'] > 1 else ''
            else:
                s['ico'].text = ''; s['cnt'].text = ''

    def notify(self, msg):
        self.notif_txt.text = msg
        invoke(setattr, self.notif_txt, 'text', '', delay=2.0)

ui = UI()

class Interactable(Entity):    def __init__(self, obj_type, hp, **kwargs):
        super().__init__(**kwargs)
        self.obj_type, self.hp, self.max_hp, self.orig_col = obj_type, hp, hp, self.color

class Animal(Entity):
    def __init__(self, atype, **kwargs):
        super().__init__(**kwargs)
        self.atype = atype
        self.hp = {'deer': 30, 'wolf': 50, 'bear': 100}.get(atype, 30)
        self.dmg = {'deer': 0, 'wolf': 10, 'bear': 20}.get(atype, 0)
        self.hostile = atype in ['wolf', 'bear']
        self.speed = {'deer': 5, 'wolf': 7, 'bear': 4}.get(atype, 5)
        self.aggro_r = 15 if self.hostile else 8

def gen_world():
    Entity(model='plane', scale=(CFG['WORLD'], 1, CFG['WORLD']), color=color.dark_green, texture='white_cube', texture_scale=(50,50), collider='box')
    for _ in range(CFG['TREES']):
        x, z = random.uniform(-90, 90), random.uniform(-90, 90)
        t = Interactable('tree', 3, model='cube', scale=(0.5, 3, 0.5), position=(x, 1.5, z), color=color.brown, collider='box')
        Entity(model='sphere', scale=2.5, position=(x, 3.5, z), color=color.green, collider='box', parent=t)
    for _ in range(CFG['ROCKS']):
        x, z = random.uniform(-90, 90), random.uniform(-90, 90)
        s = random.uniform(0.8, 1.5)
        Interactable('rock', 4, model='sphere', scale=s, position=(x, s/2, z), color=color.gray, collider='box')
    for _ in range(CFG['BUSHES']):
        x, z = random.uniform(-90, 90), random.uniform(-90, 90)
        Interactable('bush', 1, model='sphere', scale=0.8, position=(x, 0.4, z), color=color.dark_green, collider='box')
    
    for _ in range(5):
        x, z = random.uniform(-70, 70), random.uniform(-70, 70)
        w = Entity(model='circle', scale=12, position=(x, 0.05, z), color=color.blue, rotation_x=-90, collider='box')
        w.obj_type = 'water'

    for _ in range(CFG['ANIMALS']):
        x, z = random.uniform(-80, 80), random.uniform(-80, 80)
        atype = random.choice(['deer', 'deer', 'wolf', 'bear'])
        col = {'deer': color.brown, 'wolf': color.gray, 'bear': color.dark_gray}[atype]
        Animal(atype, model='cube', scale=(1, 0.8, 1.5), position=(x, 0.5, z), color=col, collider='box')

class MobileControls:
    def __init__(self):
        self.joy_base = Entity(parent=camera.ui, model='circle', scale=0.15, position=(-0.3, -0.3), color=color.rgba(255,255,255,50), enabled=True)
        self.joy_knob = Entity(parent=self.joy_base, model='circle', scale=0.08, color=color.rgba(255,255,255,150), enabled=True)
        self.joy_vec = Vec2(0,0)
        self.look_start = None
        self.is_left_touch = False
        
        self.btn_jump = Button(text='Jump', parent=camera.ui, scale=(0.12, 0.06), position=(0.35, -0.35), color=color.rgba(0,0,0,150), enabled=True)
        self.btn_atk = Button(text='Atk', parent=camera.ui, scale=(0.12, 0.06), position=(0.35, -0.25), color=color.rgba(255,0,0,150), enabled=True)
        self.btn_int = Button(text='Use', parent=camera.ui, scale=(0.12, 0.06), position=(0.2, -0.35), color=color.rgba(0,255,0,150), enabled=True)        self.btn_cft = Button(text='Craft', parent=camera.ui, scale=(0.12, 0.06), position=(0.2, -0.25), color=color.rgba(0,0,255,150), enabled=True)

        self.btn_jump.on_click = Func(player.jump)
        self.btn_atk.on_click = Func(player.attack)
        self.btn_int.on_click = Func(player.interact)
        self.btn_cft.on_click = Func(self.toggle_craft)

    def toggle_craft(self):
        ui.craft_panel.enabled = not ui.craft_panel.enabled

    def update(self):
        if mouse.left:
            if not self.is_left_touch and mouse.x < 0:
                self.is_left_touch = True
                self.joy_base.position = Vec3(mouse.x, mouse.y, 0)
            if self.is_left_touch:
                dx = mouse.x - self.joy_base.x
                dy = mouse.y - self.joy_base.y
                dist = math.hypot(dx, dy)
                max_r = 0.08
                if dist > max_r:
                    dx = dx/dist*max_r
                    dy = dy/dist*max_r
                self.joy_knob.position = Vec3(dx, dy, 0)
                self.joy_vec = Vec2(dx/max_r, dy/max_r)
            else:
                if self.look_start is None:
                    self.look_start = Vec2(mouse.x, mouse.y)
                else:
                    dx = mouse.x - self.look_start.x
                    dy = mouse.y - self.look_start.y
                    player.camera_pivot.rotation_y -= dx * 150 * time.dt
                    player.camera_pivot.rotation_x -= dy * 150 * time.dt
                    player.camera_pivot.rotation_x = clamp(player.camera_pivot.rotation_x, -80, 80)
                    self.look_start = Vec2(mouse.x, mouse.y)
        else:
            self.is_left_touch = False
            self.look_start = None
            self.joy_vec = Vec2(0,0)
            self.joy_knob.position = Vec3(0,0,0)

mobile = MobileControls()

class Player(FirstPersonController):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.speed = 8; self.jump_height = 2; self.gravity = 1
        self.atk_cd = 0

    def update(self):        if G.dead or G.won: return
        super().update()
        
        if mobile.active if hasattr(mobile, 'active') else False:
            pass
        
        if mobile.is_left_touch:
            move_dir = Vec3(mobile.joy_vec.x, 0, mobile.joy_vec.y)
            if move_dir.length() > 0.1:
                move_dir = move_dir.normalized() * self.speed * time.dt
                yaw = player.camera_pivot.rotation_y
                rad = math.radians(yaw)
                x = move_dir.x * math.cos(rad) - move_dir.z * math.sin(rad)
                z = move_dir.x * math.sin(rad) + move_dir.z * math.cos(rad)
                self.position += Vec3(x, 0, z)

        G.hunger = max(0, G.hunger - time.dt * 0.5)
        G.thirst = max(0, G.thirst - time.dt * 0.7)
        if G.hunger <= 0 or G.thirst <= 0: G.hp -= time.dt * 2
        if G.is_night: G.temp = max(0, G.temp - time.dt * 1)
        else: G.temp = min(100, G.temp + time.dt * 1)
        if G.temp < 20: G.hp -= time.dt * 1
        
        if held_keys['shift'] and self.velocity.magnitude() > 0.1:
            G.sta = max(0, G.sta - time.dt * 10); self.speed = 12
        else:
            G.sta = min(G.max_sta, G.sta + time.dt * 8); self.speed = 8
            
        if self.atk_cd > 0: self.atk_cd -= time.dt
        if G.hp <= 0: self.die()

    def input(self, key):
        super().input(key)
        if key == 'scroll up' or key == 'wheel up': G.sel_slot = (G.sel_slot - 1) % 10; ui.update_hotbar()
        if key == 'scroll down' or key == 'wheel down': G.sel_slot = (G.sel_slot + 1) % 10; ui.update_hotbar()
        if key.isdigit():
            idx = int(key) if int(key) < 10 else 0
            G.sel_slot = idx; ui.update_hotbar()
            
        if key == 'left mouse down': self.attack()
        if key == 'e': self.interact()
        if key == 'c': ui.craft_panel.enabled = not ui.craft_panel.enabled
        if key == 'space' and G.fishing_active: self.fish_catch()

    def attack(self):
        if self.atk_cd > 0 or G.sta < 5: return
        self.atk_cd = 0.5; G.sta -= 5
        hit = raycast(camera.world_position, camera.forward, distance=CFG['INTERACT_R'], ignore=[self])
        if hit.hit:
            e = hit.entity            if isinstance(e, Interactable): self.hit_obj(e)
            elif isinstance(e, Animal): self.hit_animal(e)

    def interact(self):
        hit = raycast(camera.world_position, camera.forward, distance=CFG['INTERACT_R'], ignore=[self])
        if hit.hit:
            e = hit.entity
            if hasattr(e, 'obj_type') and e.obj_type == 'water':
                G.thirst = min(100, G.thirst + 20); ui.notify("Drank water (+20 thirst)")
            elif hasattr(e, 'obj_type') and e.obj_type == 'bush':
                if random.random() < 0.7: G.add('berry', random.randint(1, 3)); ui.notify("Found berries!")
                e.kill()
            elif isinstance(e, Entity) and not hasattr(e, 'obj_type') and not isinstance(e, Animal):
                if G.get_held() and ITEMS[G.get_held()['id']].get('place') == 'fire':
                    G.rem(G.get_held()['id'], 1)
                    fire = Entity(model='cube', scale=(1, 0.2, 1), position=e.position + Vec3(0, -0.5, 0), color=color.orange, collider='box')
                    G.placed_fires.append(fire); ui.notify("Placed Campfire!")

    def hit_obj(self, e):
        e.hp -= 1
        e.color = color.red; invoke(setattr, e, 'color', e.orig_col, delay=0.1)
        if e.hp <= 0:
            if e.obj_type == 'tree': G.add('wood', random.randint(2, 4)); G.chops += 1; ui.notify("+Wood")
            elif e.obj_type == 'rock': 
                G.add('stone', random.randint(1, 3))
                if random.random() < 0.3: G.add('coal', 1)
                if random.random() < 0.2: G.add('iron_ore', 1)
                ui.notify("+Stone")
            e.kill()
            ui.update_hotbar()

    def hit_animal(self, e):
        held = G.get_held()
        dmg = 5
        if held and ITEMS[held['id']].get('tool') == 'sword': dmg = ITEMS[held['id']].get('dmg', 10)
        e.hp -= dmg
        e.color = color.red; invoke(setattr, e, 'color', e.color, delay=0.1)
        if e.hp <= 0:
            G.add('raw_meat', random.randint(1, 3)); G.kills += 1; G.coins += 5
            ui.notify(f"Killed {e.atype}! +Meat")
            e.kill(); ui.update_hotbar()
        else:
            e.hostile = True

    def fish_catch(self):
        if abs(G.fish_cursor - G.fish_target) < 0.15:
            G.add('raw_fish', 1); ui.notify("Caught a fish!")
        else:
            ui.notify("Missed!")
        G.fishing_active = False        ui.update_hotbar()

    def die(self):
        G.dead = True
        ui.notify("YOU DIED! Press R to restart.")
        mouse.locked = False

player = Player()

class Systems:
    def __init__(self):
        self.sun = DirectionalLight(shadow_map_resolution=(2048*2, 2048*2))
        self.amb = AmbientLight(color=color.rgba(100, 100, 150, 255))
        self.fish_ui = Text('FISHING! Press SPACE when bar is in green!', parent=camera.ui, scale=1, position=(0, 0.1), enabled=False, color=color.cyan)
        self.fish_bar = Entity(parent=camera.ui, model='quad', scale=(0.3, 0.02), position=(0, 0.05), color=color.dark_gray, enabled=False)
        self.fish_target_ui = Entity(parent=self.fish_bar, model='quad', scale=(0.3, 1), position=(0,0), color=color.green)
        self.fish_cursor_ui = Entity(parent=self.fish_bar, model='quad', scale=(0.02, 1.5), position=(-0.15, 0), color=color.yellow)

    def update(self, dt):
        if G.dead or G.won: 
            if held_keys['r']: application.quit()
            return

        G.time += dt / CFG['DAY_LEN']
        if G.time >= 1.0: G.time = 0.0; G.day += 1
        angle = G.time * math.pi * 2
        self.sun.look_at(Vec3(math.cos(angle)*50, math.sin(angle)*50, 0))
        G.is_night = G.time > 0.75 or G.time < 0.2
        if G.is_night:
            scene.sky_color = lerp(scene.sky_color, color.dark_blue, dt*2)
            self.sun.intensity = lerp(self.sun.intensity, 0.2, dt*2)
        else:
            scene.sky_color = lerp(scene.sky_color, color.light_blue, dt*2)
            self.sun.intensity = lerp(self.sun.intensity, 1.0, dt*2)

        for e in scene.entities:
            if isinstance(e, Animal):
                dist = distance(e.position, player.position)
                if e.hostile and dist < e.aggro_r:
                    dir = (player.position - e.position).normalized()
                    e.position += dir * e.speed * dt
                    e.look_at(player.position)
                    if dist < 2:
                        G.hp -= e.dmg * dt
                        ui.notify(f"{e.atype} attacking!")
                elif not e.hostile and dist < 8:
                    dir = (e.position - player.position).normalized()
                    e.position += dir * e.speed * 0.5 * dt

        if G.fishing_active:            G.fish_cursor += dt * 1.5
            if G.fish_cursor > 1: G.fish_cursor = 0
            self.fish_cursor_ui.x = -0.15 + (G.fish_cursor * 0.3)

        if G.day >= 30 and not G.won:
            ui.notify("HELICOPTER ARRIVED! YOU SURVIVED!")
            G.won = True

app = Ursina()
window.borderless = False
window.exit_button.visible = False
scene.sky_color = color.light_blue

gen_world()
sys = Systems()

def update():
    sys.update(time.dt)
    ui.update()
    mobile.update()

def check_fishing():
    if not G.fishing_active and held_keys['e']:
        held = G.get_held()
        if held and ITEMS[held['id']].get('tool') == 'fish':
            hit = raycast(camera.world_position, camera.forward, distance=5, ignore=[player])
            if hit.hit and hasattr(hit.entity, 'obj_type') and hit.entity.obj_type == 'water':
                G.fishing_active = True
                G.fish_cursor = 0.0
                G.fish_target = random.uniform(0.2, 0.8)
                sys.fish_target_ui.x = -0.15 + (G.fish_target * 0.3)
                sys.fish_ui.enabled = True
                sys.fish_bar.enabled = True

app.step = lambda: (update(), check_fishing())

def hide_fish_ui():
    if not G.fishing_active:
        sys.fish_ui.enabled = False
        sys.fish_bar.enabled = False
invoke(hide_fish_ui, delay=0.1)

app.run()
