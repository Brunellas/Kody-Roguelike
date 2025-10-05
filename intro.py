import pgzrun
from math import sqrt, cos, sin
from random import random
from pygame import Rect

# CONFIG
WIDTH, HEIGHT = 800, 600

# HERO (KODY)
HERO_IDLE_FRAMES = 4
HERO_WALK_FRAMES = 4
HERO_SPEED = 200.0
HERO_MAX_HP = 5
HERO_CONTACT_COOLDOWN = 0.7

# SLIME
SLIME_FRAMES = 4
SLIME_SPEED = 120.0
SLIME_HP = 3

# AIM
POINTER_RADIUS_SCALE = 0.9
POINTER_OUT = 16
POINTER_IN = 6
TIP_RADIUS = 3
POINTER_COLOR = "#ffffff"

# INFINITE GRID
GRID_SIZE = 64
GRID_COLOR_A = "#2e425c"
GRID_COLOR_B = "#5c7596"

# PROJECTILE
THROW_RATE = 6.0
PROJECTILE_SPEED = 480.0
PROJECTILE_LIFETIME = 1.4
PROJECTILE_DAMAGE = 1
PROJECTILE_HIT_RADIUS = 8

# SPAWNER
SPAWN_INTERVAL = 1.2
SPAWN_MARGIN = 120
MAX_ENEMIES = 20

# GAME STATES
STATE_MENU = "menu"
STATE_PLAYING = "playing"
game_state = STATE_MENU
music_enabled = True

# SFX STATE
sfx_enabled = True
SFX_VOL_SHOOT = 0.10

# MENU AND SONG
BTN_W, BTN_H, BTN_GAP = 280, 64, 16
menu_buttons = []
menu_t = 0.0  # SCANLINE TIMER FOR MENU

class Button:
    def __init__(self, text, rect, on_click):
        self.text = text
        self.rect = rect
        self.on_click = on_click
        self.hover = False

    def draw(self):
        
        shadow = Rect(self.rect.x + 3, self.rect.y + 3, self.rect.w, self.rect.h)
        screen.draw.filled_rect(shadow, "#0d0f1a")
        
        out_col = "#1f2a44" if not self.hover else "#2b3b63"
        screen.draw.filled_rect(self.rect, out_col)
        screen.draw.rect(self.rect, "#0b0f1f")
        
        inner = Rect(self.rect.x + 4, self.rect.y + 4, self.rect.w - 8, self.rect.h - 8)
        in_col = "#3b4f76" if not self.hover else "#4e6aa3"
        screen.draw.filled_rect(inner, in_col)
        screen.draw.rect(inner, "#0b0f1f")
        
        screen.draw.text(self.text, center=self.rect.center, fontsize=28, color="white")

    def hit(self, pos):
        x, y = pos
        return self.rect.left <= x <= self.rect.right and self.rect.top <= y <= self.rect.bottom

def music_label():
    return f"Music: {'ON' if music_enabled else 'OFF'}"

def make_menu():
    global menu_buttons
    bx = (WIDTH - BTN_W) // 2
    by = HEIGHT // 2 - (BTN_H * 1.5 + BTN_GAP)
    def r(y): return Rect(bx, y, BTN_W, BTN_H)
    menu_buttons = [
        Button("Play", r(by), start_game),
        Button(music_label(), r(by + BTN_H + BTN_GAP), toggle_music),
        Button("Exit", r(by + 2*(BTN_H + BTN_GAP)), exit_game),
    ]

def refresh_music():
    try:
        if music_enabled:
            music.set_volume(0.6)
            music.play("bgm")
        else:
            music.stop()
    except Exception:
        pass

# SFX HELPER
def play_sfx(name):
    if not sfx_enabled:
        return
    try:
        s = getattr(sounds, name)
        if name == "shoot":
            s.set_volume(SFX_VOL_SHOOT)
        else:
            s.set_volume(1.0)
        s.play()
    except Exception:
        pass

def start_game():
    global game_state, hero, camera, enemies, projectiles, spawn_timer
    game_state = STATE_PLAYING
    hero = Hero()
    camera = Camera(hero)
    enemies = []
    projectiles = []
    spawn_timer = 0.0
    enemies.append(spawn_enemy_outside_view(hero))
    refresh_music()

def toggle_music():
    global music_enabled
    music_enabled = not music_enabled
    for b in menu_buttons:
        if b.text.startswith("Music:"):
            b.text = music_label()
            break
    refresh_music()

def back_to_menu():
    global game_state, hero, camera, enemies, projectiles, spawn_timer
    game_state = STATE_MENU
    hero = None
    camera = None
    enemies = []
    projectiles = []
    spawn_timer = 0.0
    make_menu()
    refresh_music()

def exit_game():
    raise SystemExit

make_menu()

# SPRITE ANIMATIONS
class AnimatedSprite:
    def __init__(self, actor, animations, frame_time=0.1):
        self.actor = actor
        self.animations = animations
        self.frame_time = frame_time
        self.current = "idle"
        self.index = 0
        self.timer = 0.0
        self.actor.image = self.animations[self.current][self.index]
    def set(self, name):
        if self.current != name:
            self.current = name
            self.index = 0
            self.timer = 0.0
            self.actor.image = self.animations[self.current][self.index]
    def update(self, dt):
        frames = self.animations[self.current]
        self.timer += dt
        if self.timer >= self.frame_time:
            self.timer -= self.frame_time
            self.index = (self.index + 1) % len(frames)
            self.actor.image = frames[self.index]

# CAMERA
class Camera:
    def __init__(self, follow_target):
        self.tx = 0.0
        self.ty = 0.0
        self.follow_target = follow_target
    def update(self):
        self.tx = self.follow_target.wx - WIDTH * 0.5
        self.ty = self.follow_target.wy - HEIGHT * 0.5
    def world_to_screen(self, wx, wy):
        return (wx - self.tx, wy - self.ty)
    def screen_to_world(self, sx, sy):
        return (sx + self.tx, sy + self.ty)

# ENTITIES
def bar_under(cx, cy, actor, hp, max_hp, color="#3cff6e"):
    w = max(48, min(84, int(actor.width * 0.8)))
    h = 6
    x = cx - w // 2
    y = cy + actor.height // 2 + 8
    pct = max(0.0, min(1.0, hp / max_hp))
    screen.draw.filled_rect(Rect(x, y, w, h), "#3a3a3a")
    screen.draw.filled_rect(Rect(x, y, int(w * pct), h), color)
    screen.draw.rect(Rect(x, y, w, h), "black")

def circle_hit(ax, ay, ar, bx, by, br):
    dx = ax - bx
    dy = ay - by
    rr = ar + br
    return dx*dx + dy*dy <= rr*rr

class Hero:
    def __init__(self):
        self.actor = Actor("kody_idle_0")
        try:
            self.actor.anchor = ("center", "center")
        except Exception:
            pass
        self.wx = 0.0
        self.wy = 0.0
        self.hp = HERO_MAX_HP
        self.contact_cd = 0.0
        self.throw_cd = 0.0
        self.anim = AnimatedSprite(
            self.actor,
            animations={
                "idle": [f"kody_idle_{i}" for i in range(HERO_IDLE_FRAMES)],
                "walk": [f"kody_walk_{i}" for i in range(HERO_WALK_FRAMES)],
            },
            frame_time=0.09
        )
    def update(self, dt):
        dx = int(keyboard.d) - int(keyboard.a)
        dy = int(keyboard.s) - int(keyboard.w)
        moving = (dx != 0 or dy != 0)
        if moving:
            l = sqrt(dx*dx + dy*dy)
            nx, ny = dx / l, dy / l
            self.wx += nx * HERO_SPEED * dt
            self.wy += ny * HERO_SPEED * dt
            self.anim.set("walk")
        else:
            self.anim.set("idle")
        if self.contact_cd > 0:
            self.contact_cd -= dt
        if self.throw_cd > 0:
            self.throw_cd -= dt
        self.anim.update(dt)
    def can_throw(self):
        return self.throw_cd <= 0.0
    def reset_throw(self):
        self.throw_cd = 1.0 / THROW_RATE
    def hit_radius(self):
        return max(self.actor.width, self.actor.height) * 0.28
    def take_contact_damage(self, amount=1):
        if self.contact_cd <= 0.0:
            self.hp -= amount
            self.contact_cd = HERO_CONTACT_COOLDOWN
            play_sfx("hero_hurt")
    def draw(self, camera):
        sx, sy = camera.world_to_screen(self.wx, self.wy)
        self.actor.pos = (sx, sy)
        self.actor.draw()
        bar_under(sx, sy, self.actor, self.hp, HERO_MAX_HP, "#3cff6e")

class Slime:
    def __init__(self, wx, wy):
        self.actor = Actor("slime_idle_0")
        try:
            self.actor.anchor = ("center", "center")
        except Exception:
            pass
        self.wx = wx
        self.wy = wy
        self.hp = SLIME_HP
        self.anim = AnimatedSprite(
            self.actor,
            animations={
                "idle": [f"slime_idle_{i}" for i in range(SLIME_FRAMES)],
                "walk": [f"slime_idle_{i}" for i in range(SLIME_FRAMES)],
            },
            frame_time=0.10
        )
    def update(self, dt, target_wx, target_wy):
        dx = target_wx - self.wx
        dy = target_wy - self.wy
        d = sqrt(dx*dx + dy*dy) or 1.0
        nx, ny = dx / d, dy / d
        self.wx += nx * SLIME_SPEED * dt
        self.wy += ny * SLIME_SPEED * dt
        self.anim.set("walk")
        self.anim.update(dt)
    def draw(self, camera):
        sx, sy = camera.world_to_screen(self.wx, self.wy)
        self.actor.pos = (sx, sy)
        self.actor.draw()
        bar_under(sx, sy, self.actor, self.hp, SLIME_HP, "#ff5a5a")
    def hit_radius(self):
        return max(self.actor.width, self.actor.height) * 0.28

class Projectile:
    def __init__(self, wx, wy, dir_wx, dir_wy):
        self.actor = Actor("projetil_0")
        try:
            self.actor.anchor = ("center", "center")
        except Exception:
            pass
        self.wx = wx
        self.wy = wy
        dx = dir_wx - wx
        dy = dir_wy - wy
        d = sqrt(dx*dx + dy*dy) or 1.0
        self.dx = dx / d
        self.dy = dy / d
        self.life = PROJECTILE_LIFETIME
    def update(self, dt):
        self.wx += self.dx * PROJECTILE_SPEED * dt
        self.wy += self.dy * PROJECTILE_SPEED * dt
        self.life -= dt
    def draw(self, camera):
        sx, sy = camera.world_to_screen(self.wx, self.wy)
        self.actor.pos = (sx, sy)
        self.actor.draw()
    def radius(self):
        return PROJECTILE_HIT_RADIUS

# AIM
mouse_pos = (WIDTH // 2, HEIGHT // 2)

def draw_pointer_only(screen_x, screen_y, around_actor):
    base_r = max(around_actor.width, around_actor.height) * 0.5 * POINTER_RADIUS_SCALE
    mx, my = mouse_pos
    dx = mx - screen_x
    dy = my - screen_y
    d = sqrt(dx*dx + dy*dy) or 1.0
    ux, uy = dx / d, dy / d
    base_x = screen_x + ux * (base_r - POINTER_IN)
    base_y = screen_y + uy * (base_r - POINTER_IN)
    tip_x = screen_x + ux * (base_r + POINTER_OUT)
    tip_y = screen_y + uy * (base_r + POINTER_OUT)
    screen.draw.line((base_x, base_y), (tip_x, tip_y), POINTER_COLOR)
    screen.draw.filled_circle((tip_x, tip_y), TIP_RADIUS, POINTER_COLOR)

# INFINITE GRID
def draw_infinite_grid(camera):
    size = GRID_SIZE
    start_x = int(camera.tx // size) - 1
    start_y = int(camera.ty // size) - 1
    cols = WIDTH // size + 3
    rows = HEIGHT // size + 3
    for r in range(rows):
        for c in range(cols):
            gx = start_x + c
            gy = start_y + r
            sx = gx * size - camera.tx
            sy = gy * size - camera.ty
            color = GRID_COLOR_A if ((gx + gy) & 1) == 0 else GRID_COLOR_B
            screen.draw.filled_rect(Rect(sx, sy, size, size), color)

# SPAWNER
def spawn_enemy_outside_view(hero):
    half_diag = 0.5 * sqrt(WIDTH*WIDTH + HEIGHT*HEIGHT)
    radius = half_diag + SPAWN_MARGIN
    ang = random() * 6.28318530718
    wx = hero.wx + cos(ang) * radius
    wy = hero.wy + sin(ang) * radius
    return Slime(wx, wy)

# RETRO MENU BACKGROUND
def draw_retro_menu_bg():
    # DEFAULT BG
    screen.draw.filled_rect(Rect(0, 0, WIDTH, HEIGHT), "#0b0f1f")
    # BIG SQUARES (SUBTLE GRID)
    tile = 64
    for y in range(0, HEIGHT + tile, tile):
        for x in range(0, WIDTH + tile, tile):
            if ((x // tile) + (y // tile)) % 2 == 0:
                screen.draw.filled_rect(Rect(x, y, tile, tile), "#10182b")
    # SCANLINES (4PX EACH) 
    step = 4
    off = int((menu_t * 30) % step)
    for y in range(off, HEIGHT, step):
        screen.draw.line((0, y), (WIDTH, y), "#060913")
    # SCREEN BORDER
    border = Rect(12, 12, WIDTH - 24, HEIGHT - 24)
    screen.draw.rect(border, "#243357")

# INSTANCES
hero = None
camera = None
enemies = []
projectiles = []
spawn_timer = 0.0

# DRAW
def draw():
    screen.clear()
    if game_state == STATE_MENU:
        draw_retro_menu_bg()
        # TÍTULO (KODY ROGUELIKE)
        screen.draw.text(
            "KODY ROGUELIKE",
            center=(WIDTH//2, 150),
            fontsize=64,
            color="#e6f2ff",
            owidth=1.0,
            ocolor="#0b0f1f"
        )
        # SUBTITULO
        screen.draw.text(
            "TOP-DOWN SURVIVE & THROW",
            center=(WIDTH//2, 200),
            fontsize=24,
            color="#9bb3e6"
        )
        for b in menu_buttons:
            b.draw()
        return

    draw_infinite_grid(camera)

    for e in enemies:
        e.draw(camera)
    if hero:
        hero.draw(camera)
        hx, hy = camera.world_to_screen(hero.wx, hero.wy)
        draw_pointer_only(hx, hy, hero.actor)

    for p in projectiles:
        p.draw(camera)

# UPDATE
def update(dt):
    global spawn_timer, menu_t

    # MENU ANIM
    if game_state == STATE_MENU:
        menu_t += dt
        return

    hero.update(dt)
    camera.update()

    for e in enemies[:]:
        e.update(dt, hero.wx, hero.wy)
        if circle_hit(hero.wx, hero.wy, hero.hit_radius(), e.wx, e.wy, e.hit_radius()):
            hero.take_contact_damage(1)

    if hero.can_throw():
        wx, wy = camera.screen_to_world(*mouse_pos)
        projectiles.append(Projectile(hero.wx, hero.wy, wx, wy))
        hero.reset_throw()
        play_sfx("shoot")

    spawn_timer += dt
    if spawn_timer >= SPAWN_INTERVAL and len(enemies) < MAX_ENEMIES:
        spawn_timer = 0.0
        enemies.append(spawn_enemy_outside_view(hero))

    for p in projectiles[:]:
        p.update(dt)
        if p.life <= 0:
            projectiles.remove(p)
            continue
        pr = p.radius()
        hit = False
        for e in enemies[:]:
            if circle_hit(p.wx, p.wy, pr, e.wx, e.wy, e.hit_radius()):
                e.hp -= PROJECTILE_DAMAGE
                hit = True
                play_sfx("enemy_hurt")
                if e.hp <= 0:
                    enemies.remove(e)
        if hit and p in projectiles:
            projectiles.remove(p)

    if hero.hp <= 0:
        back_to_menu()

# INPUT LISTENERS
def on_mouse_move(pos):
    global mouse_pos
    if game_state == STATE_MENU:
        for b in menu_buttons:
            prev = b.hover
            b.hover = b.hit(pos)
            if not prev and b.hover:
                play_sfx("menu_hover")
    mouse_pos = pos

def on_mouse_down(pos, button):
    if game_state == STATE_MENU:
        for b in menu_buttons:
            if b.hit(pos):
                play_sfx("menu_click")
                b.on_click()

refresh_music()
pgzrun.go()