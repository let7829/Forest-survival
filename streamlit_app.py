import streamlit as st
import random
import math
import time
import streamlit.components.v1 as components

st.set_page_config(page_title="Forest Survival", layout="wide", page_icon="🌲")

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
    'herb': {'name': 'Herb', 'icon': '🌿', 'stack': 64}, 'medicine': {'name': 'Medicine', 'icon': '💊', 'stack': 16},
}

RECIPES = {
    'Basic': [
        {'out': 'stick', 'req': {'wood': 1}, 'amt': 4}, 
        {'out': 'stone_axe', 'req': {'wood': 1, 'stone': 2, 'stick': 1}, 'amt': 1},
        {'out': 'stone_pick', 'req': {'wood': 2, 'stone': 3, 'stick': 1}, 'amt': 1}, 
        {'out': 'wood_sword', 'req': {'wood': 3, 'stick': 2}, 'amt': 1},
        {'out': 'campfire', 'req': {'wood': 5, 'stone': 2}, 'amt': 1}, 
        {'out': 'fishing_rod', 'req': {'stick': 3, 'stone': 1}, 'amt': 1},
    ],
    'Advanced': [
        {'out': 'iron', 'req': {'iron_ore': 2, 'coal': 1}, 'amt': 1, 'req_build': 'fire'},
        {'out': 'iron_sword', 'req': {'iron': 3, 'stick': 1, 'wood': 1}, 'amt': 1},
        {'out': 'cooked_meat', 'req': {'raw_meat': 1}, 'amt': 1, 'req_build': 'fire'},
        {'out': 'cooked_fish', 'req': {'raw_fish': 1}, 'amt': 1, 'req_build': 'fire'},
        {'out': 'medicine', 'req': {'herb': 2, 'water_bottle': 1}, 'amt': 1},
    ]
}

def init_state():
    if 'init' not in st.session_state:
        st.session_state.init = True
        st.session_state.day = 1
        st.session_state.time = 0.25
        st.session_state.is_night = False
        st.session_state.hp = 100
        st.session_state.max_hp = 100
        st.session_state.sta = 100
        st.session_state.max_sta = 100        st.session_state.hunger = 100
        st.session_state.thirst = 100
        st.session_state.temp = 50
        st.session_state.inv = [{'id': 'wood', 'count': 10}, {'id': 'stone', 'count': 5}, {'id': 'berry', 'count': 5}, {'id': 'water_bottle', 'count': 2}]
        st.session_state.hotbar = [None]*10
        st.session_state.sel_slot = 0
        st.session_state.coins = 0
        st.session_state.kills = 0
        st.session_state.chops = 0
        st.session_state.has_fire = False
        st.session_state.fishing_active = False
        st.session_state.won = False
        st.session_state.dead = False
        st.session_state.log = ["Welcome to the forest. Survive 30 days!"]
        for i in range(min(4, len(st.session_state.inv))): 
            st.session_state.hotbar[i] = st.session_state.inv[i]

def add_item(item_id, count=1):
    for s in st.session_state.inv:
        if s['id'] == item_id and s['count'] < ITEMS[item_id]['stack']:
            s['count'] += count
            return
    st.session_state.inv.append({'id': item_id, 'count': count})
    for i in range(10):
        if st.session_state.hotbar[i] is None: 
            st.session_state.hotbar[i] = st.session_state.inv[-1]
            break

def rem_item(item_id, count=1):
    for s in st.session_state.inv:
        if s['id'] == item_id:
            s['count'] -= count
            if s['count'] <= 0: 
                st.session_state.inv.remove(s)
                for i in range(10):
                    if st.session_state.hotbar[i] and st.session_state.hotbar[i]['id'] == item_id:
                        st.session_state.hotbar[i] = None
                        break
            return True
    return False

def has_items(reqs):
    for k, v in reqs.items():
        if not any(s['id'] == k and s['count'] >= v for s in st.session_state.inv): 
            return False
    return True

def get_held(): 
    return st.session_state.hotbar[st.session_state.sel_slot]
def add_log(msg):
    st.session_state.log.append(msg)
    if len(st.session_state.log) > 15:
        st.session_state.log.pop(0)

def advance_time(hours):
    st.session_state.time += hours / 24.0
    if st.session_state.time >= 1.0:
        st.session_state.time -= 1.0
        st.session_state.day += 1
        add_log(f"=== Day {st.session_state.day} ===")
    
    st.session_state.is_night = st.session_state.time > 0.75 or st.session_state.time < 0.2
    
    st.session_state.hunger = max(0, st.session_state.hunger - (hours * 2))
    st.session_state.thirst = max(0, st.session_state.thirst - (hours * 3))
    
    if st.session_state.hunger <= 0: 
        st.session_state.hp -= 5
        add_log("Starving! Losing HP.")
    if st.session_state.thirst <= 0: 
        st.session_state.hp -= 8
        add_log("Dehydrated! Losing HP.")
        
    if st.session_state.is_night:
        st.session_state.temp = max(0, st.session_state.temp - (hours * 5))
        if st.session_state.has_fire:
            st.session_state.temp = min(100, st.session_state.temp + (hours * 10))
    else:
        st.session_state.temp = min(100, st.session_state.temp + (hours * 3))
        
    if st.session_state.temp < 20:
        st.session_state.hp -= (hours * 2)
        add_log("Freezing! Losing HP.")
        
    if st.session_state.hp <= 0:
        st.session_state.dead = True
        add_log("YOU DIED.")
        
    if st.session_state.day >= 30 and not st.session_state.won:
        st.session_state.won = True
        add_log("🚁 HELICOPTER ARRIVED! YOU SURVIVED!")

def action_explore():
    if st.session_state.sta < 10:
        add_log("Too tired to explore!")
        return
    
    st.session_state.sta -= 10
    roll = random.random()    
    if roll < 0.4:
        amt = random.randint(2, 5)
        add_item('wood', amt)
        st.session_state.chops += 1
        add_log(f"Chopped trees. +{amt} Wood.")
    elif roll < 0.6:
        if random.random() < 0.7:
            amt = random.randint(1, 3)
            add_item('berry', amt)
            add_log(f"Found a bush. +{amt} Berries.")
        else:
            add_item('herb', 1)
            add_log("Found medicinal herbs!")
    elif roll < 0.8:
        if not st.session_state.is_night:
            add_log("Explored the area. Found nothing special.")
        else:
            enemy = random.choice(['wolf', 'bear'])
            dmg = 15 if enemy == 'wolf' else 30
            held = get_held()
            player_dmg = 5
            if held and ITEMS[held['id']].get('tool') == 'sword': 
                player_dmg = ITEMS[held['id']].get('dmg', 10)
                
            st.session_state.hp -= dmg
            add_log(f"Ambushed by a {enemy}! Took {dmg} damage.")
            
            if random.random() < (player_dmg / 30.0):
                add_item('raw_meat', random.randint(1, 2))
                st.session_state.kills += 1
                st.session_state.coins += 5
                add_log(f"Defeated the {enemy}! +Meat, +5 Coins.")
            else:
                add_log(f"The {enemy} escaped.")
    else:
        add_item('stick', random.randint(1, 3))
        add_log("Gathered some sticks.")
        
    advance_time(2)

def action_mine():
    if st.session_state.sta < 15:
        add_log("Too tired to mine!")
        return
        
    held = get_held()
    if not held or ITEMS[held['id']].get('tool') != 'pick':
        add_log("Need a pickaxe to mine rocks!")
        return        
    st.session_state.sta -= 15
    add_item('stone', random.randint(2, 4))
    if random.random() < 0.3: add_item('coal', 1)
    if random.random() < 0.2: add_item('iron_ore', 1)
    add_log("Mined rocks. +Stone, maybe ores.")
    advance_time(2)

def action_fish_start():
    held = get_held()
    if not held or ITEMS[held['id']].get('tool') != 'fish':
        add_log("Need a fishing rod!")
        return
    st.session_state.fishing_active = True
    st.session_state.fish_target = random.uniform(0.2, 0.8)
    add_log("Cast the line! Wait for the right moment...")

def action_fish_catch(timing):
    st.session_state.fishing_active = False
    target = st.session_state.fish_target
    if abs(timing - target) < 0.15:
        add_item('raw_fish', 1)
        add_log("Caught a fish!")
    else:
        add_log("The fish got away...")
    advance_time(1)

def action_craft(recipe):
    if not has_items(recipe['req']):
        add_log("Missing materials!")
        return
    if recipe.get('req_build') == 'fire' and not st.session_state.has_fire:
        add_log("Need a placed campfire!")
        return
        
    for k, v in recipe['req'].items(): 
        rem_item(k, v)
    add_item(recipe['out'], recipe['amt'])
    add_log(f"Crafted {ITEMS[recipe['out']]['name']}!")
    
    if recipe['out'] == 'campfire':
        st.session_state.has_fire = True

def action_eat(item_id):
    if item_id == 'berry':
        st.session_state.hunger = min(100, st.session_state.hunger + 10)
        add_log("Ate berry. +10 Hunger.")
    elif item_id == 'cooked_meat':
        st.session_state.hunger = min(100, st.session_state.hunger + 40)
        st.session_state.hp = min(st.session_state.max_hp, st.session_state.hp + 15)        add_log("Ate cooked meat. +40 Hunger, +15 HP.")
    elif item_id == 'cooked_fish':
        st.session_state.hunger = min(100, st.session_state.hunger + 30)
        st.session_state.hp = min(st.session_state.max_hp, st.session_state.hp + 10)
        add_log("Ate cooked fish. +30 Hunger, +10 HP.")
    elif item_id == 'water_bottle':
        st.session_state.thirst = min(100, st.session_state.thirst + 30)
        add_log("Drank water. +30 Thirst.")
    elif item_id == 'medicine':
        st.session_state.hp = min(st.session_state.max_hp, st.session_state.hp + 50)
        add_log("Used medicine. +50 HP.")
    rem_item(item_id, 1)

def action_rest():
    if not st.session_state.is_night:
        add_log("Can only sleep at night.")
        return
    st.session_state.hp = min(st.session_state.max_hp, st.session_state.hp + 20)
    st.session_state.sta = st.session_state.max_sta
    st.session_state.time = 0.25
    st.session_state.is_night = False
    add_log("Slept through the night. +20 HP, Full Stamina.")

init_state()

if st.session_state.dead:
    st.error("💀 YOU DIED")
    st.write(f"Survived {st.session_state.day} days. Kills: {st.session_state.kills}. Chops: {st.session_state.chops}.")
    if st.button("Restart Game"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()
    st.stop()

if st.session_state.won:
    st.success("🚁 RESCUED! YOU SURVIVED 30 DAYS!")
    st.write(f"Final Stats - Kills: {st.session_state.kills}. Coins: {st.session_state.coins}.")
    if st.button("Play Again"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()
    st.stop()

st.title("🌲 Forest Survival: 30 Days")

col_stats, col_main, col_inv = st.columns([1, 2, 1])

with col_stats:
    st.subheader("Status")
    time_str = f"{int(st.session_state.time * 24):02d}:{int((st.session_state.time * 24 % 1) * 60):02d}"    cycle = "🌙 Night" if st.session_state.is_night else "☀️ Day"
    st.metric("Time", f"Day {st.session_state.day} | {time_str} {cycle}")
    
    st.progress(st.session_state.hp / 100, text=f"❤️ HP: {int(st.session_state.hp)}")
    st.progress(st.session_state.sta / 100, text=f"⚡ Stamina: {int(st.session_state.sta)}")
    st.progress(st.session_state.hunger / 100, text=f"🍖 Hunger: {int(st.session_state.hunger)}")
    st.progress(st.session_state.thirst / 100, text=f"💧 Thirst: {int(st.session_state.thirst)}")
    
    temp_label = "Warm"
    if st.session_state.temp < 20: temp_label = "Freezing"
    elif st.session_state.temp < 40: temp_label = "Cold"
    elif st.session_state.temp > 80: temp_label = "Hot"
    st.progress(st.session_state.temp / 100, text=f"🌡️ Temp: {temp_label} ({int(st.session_state.temp)})")
    
    st.write(f"💰 Coins: **{st.session_state.coins}**")
    st.write(f"🔥 Campfire: {'Yes' if st.session_state.has_fire else 'No'}")

with col_main:
    if st.session_state.fishing_active:
        st.subheader("🎣 Fishing Mini-Game")
        st.write("Click the button when the slider is in the green zone!")
        
        target = st.session_state.fish_target
        fish_html = f"""
        <div style="width:100%; height:30px; background:#333; position:relative; border-radius:5px;">
            <div style="position:absolute; left:{target*100 - 7.5}%; width:15%; height:100%; background:rgba(0,255,0,0.4); border:1px solid green;"></div>
        </div>
        """
        components.html(fish_html, height=40)
        
        timing = st.slider("Timing", 0.0, 1.0, 0.5, 0.01, label_visibility="collapsed")
        if st.button("CATCH!", use_container_width=True):
            action_fish_catch(timing)
            st.rerun()
    else:
        st.subheader("Actions")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🌲 Explore / Chop", use_container_width=True):
                action_explore()
                st.rerun()
            if st.button("🪨 Mine Rocks", use_container_width=True):
                action_mine()
                st.rerun()
        with c2:
            if st.button("🎣 Go Fishing", use_container_width=True):
                action_fish_start()
                st.rerun()
            if st.button("🛏️ Sleep (Night)", use_container_width=True):
                action_rest()                st.rerun()
                
        st.subheader("Event Log")
        log_text = "\n\n".join([f"• {msg}" for msg in st.session_state.log[::-1]])
        st.text_area("Log", log_text, height=250, disabled=True)

with col_inv:
    st.subheader("Inventory & Crafting")
    
    st.write("**Hotbar**")
    hb_cols = st.columns(5)
    for i in range(10):
        col_idx = i % 5
        row_idx = i // 5
        with hb_cols[col_idx]:
            item = st.session_state.hotbar[i]
            label = f"{i+1 if i<9 else 0}\n"
            if item:
                label += f"{ITEMS[item['id']]['icon']}\n{item['count']}"
            else:
                label += "Empty"
                
            if st.session_state.sel_slot == i:
                st.button(label, key=f"hb_{i}", use_container_width=True, type="primary")
            else:
                if st.button(label, key=f"hb_{i}", use_container_width=True):
                    st.session_state.sel_slot = i
                    st.rerun()

    st.write("**Consume / Use**")
    held = get_held()
    if held and held['id'] in ['berry', 'cooked_meat', 'cooked_fish', 'water_bottle', 'medicine']:
        if st.button(f"Use {ITEMS[held['id']]['icon']} {ITEMS[held['id']]['name']}", use_container_width=True):
            action_eat(held['id'])
            st.rerun()

    st.write("**Crafting**")
    for cat, recipes in RECIPES.items():
        with st.expander(f"🔨 {cat} Recipes"):
            for r in recipes:
                req_str = ", ".join([f"{ITEMS[k]['icon']}{v}" for k, v in r['req'].items()])
                can_craft = has_items(r['req'])
                if r.get('req_build') == 'fire' and not st.session_state.has_fire:
                    can_craft = False
                    
                st.write(f"**{ITEMS[r['out']]['icon']} {ITEMS[r['out']]['name']}** (x{r['amt']})")
                st.caption(f"Needs: {req_str}")
                if st.button("Craft", key=f"craft_{r['out']}", disabled=not can_craft, use_container_width=True):
                    action_craft(r)
                    st.rerun()
    st.write("**Full Inventory**")
    for item in st.session_state.inv:
        st.text(f"{ITEMS[item['id']]['icon']} {ITEMS[item['id']]['name']}: {item['count']}")
