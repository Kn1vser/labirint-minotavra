"""
ТАЙГА — интерфейс для хоррор-игры.
Стиль: минимализм, мягкие цвета, размытие (blur) фона под меню.

Управление:
    WASD / мышь  — ходить и смотреть
    Shift        — бег (тратит дыхание)
    F            — фонарь вкл/выкл (тратит заряд)
    Esc          — пауза
"""
from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random
import math

app = Ursina(title='Тайга', borderless=False, development_mode=False)
window.fps_counter.enabled = False
window.exit_button.enabled = False


# ---------------------------------------------------------------
#  ПАЛИТРА — всё в одном месте, чтобы легко менять настроение
# ---------------------------------------------------------------
NIGHT = color.hex('#0c1013')     # небо и туман
FOG = color.hex('#141b1f')
PINE = color.hex('#16201d')      # хвоя
TRUNK = color.hex('#221c19')
SNOW = color.hex('#232a2e')      # земля в темноте
TEXT = color.hex('#d8dcd6')      # основной текст
MUTED = color.hex('#7d8783')     # второстепенный текст
EMBER = color.hex('#d9a066')     # тёплый акцент: фонарь, выделение
GLASS = color.rgba32(16, 22, 25, 150)   # «стекло» панелей

FONT = 'OpenSans-Regular.ttf'
Text.default_font = FONT
Text.default_resolution = 1080 * Text.size


# ---------------------------------------------------------------
#  ПОСТОБРАБОТКА: размытие + виньетка + зерно
#  Интерфейс (camera.ui) не размывается — только 3D-мир позади.
# ---------------------------------------------------------------
post_shader = Shader(language=Shader.GLSL, fragment='''
#version 430
uniform sampler2D tex;
uniform float blur;       // 0 — резко, 1 — сильно размыто
uniform float vignette;   // сила затемнения по краям
uniform float dread;      // 0..1 — «страх»: пульс и холодный оттенок
uniform float time;
uniform float brightness;
uniform float torch;      // 0..1 — луч фонаря в центре экрана
uniform vec2 window_size;
in vec2 uv;
out vec4 color;

float rand(vec2 co) {
    return fract(sin(dot(co, vec2(12.9898, 78.233))) * 43758.5453);
}

void main() {
    vec4 col = texture(tex, uv);

    if (blur > 0.001) {
        // Размытие по золотой спирали — мягкое и без «ступенек»
        vec2 px = 1.0 / window_size;
        float radius = blur * 14.0;
        vec4 acc = col;
        float total = 1.0;
        const int N = 48;
        for (int i = 1; i <= N; i++) {
            float r = sqrt(float(i) / float(N)) * radius;
            float a = float(i) * 2.39996;
            vec2 o = vec2(cos(a), sin(a)) * r * px;
            float w = 1.0 - float(i) / float(N + 1);
            acc += texture(tex, uv + o) * w;
            total += w;
        }
        col = acc / total;
        // под стеклом всё чуть темнее и спокойнее
        col.rgb = mix(col.rgb, col.rgb * 0.75, blur);
    }

    col.rgb *= brightness;

    // тёплое пятно фонаря
    vec2 c = (uv - vec2(0.5, 0.47)) * vec2(window_size.x / window_size.y, 1.0);
    float beam = smoothstep(0.42, 0.0, length(c)) * torch;
    col.rgb += col.rgb * beam * vec3(1.6, 1.25, 0.9) + vec3(0.035, 0.028, 0.02) * beam;

    // страх: обесцвечивание и холодный сдвиг
    float g = dot(col.rgb, vec3(0.299, 0.587, 0.114));
    col.rgb = mix(col.rgb, vec3(g) * vec3(0.85, 0.95, 1.05), dread * 0.6);

    // виньетка (пульсирует, когда страшно)
    float pulse = 1.0 + dread * 0.25 * sin(time * 6.0);
    float d = distance(uv, vec2(0.5));
    float v = smoothstep(0.85, 0.25, d * (vignette + dread * 0.6) * pulse);
    col.rgb *= mix(0.25, 1.0, v);

    // плёночное зерно
    float n = rand(uv * window_size + fract(time) * 100.0) - 0.5;
    col.rgb += n * 0.035;

    color = vec4(col.rgb, 1.0);
}
''', default_input=dict(blur=1.0, vignette=1.0, dread=0.0, time=0.0, brightness=1.0, torch=0.0, window_size=Vec2(1920, 1080)))


# ---------------------------------------------------------------
#  МИР: ночной лес, туман, снег
# ---------------------------------------------------------------
window.color = NIGHT

ground = Entity(model='plane', scale=400, color=SNOW, collider='box')

random.seed(7)
trees = []
for _ in range(420):
    x, z = random.uniform(-90, 90), random.uniform(-90, 90)
    if abs(x) < 3 and abs(z) < 3:      # стартовая поляна
        continue
    h = random.uniform(5, 11)
    tree = Entity(position=(x, 0, z))
    Entity(parent=tree, model='cube', color=TRUNK, scale=(.25, h * .5, .25), y=h * .25)
    for i in range(3):                  # три яруса хвои
        s = (1.0 - i * .28) * h * .32
        Entity(parent=tree, model=Cone(6), color=PINE.tint(random.uniform(-.04, .03)),
               scale=(s, h * .38, s), y=h * (.25 + i * .2), rotation_y=random.uniform(0, 60))
    Entity(parent=tree, model='cube', collider='box', scale=(.6, h, .6), y=h / 2, visible=False)
    trees.append(tree)

from ursina.shaders import unlit_shader
moon = Entity(model='circle', color=color.hex('#aeb8b6'), scale=5, position=(60, 28, 120), billboard=True,
              shader=unlit_shader)       # без тумана — луну видно издалека

snowflakes = []
for _ in range(260):
    f = Entity(model='circle', color=color.rgba32(220, 228, 230, 90), scale=.035, billboard=True,
               position=(random.uniform(-20, 20), random.uniform(0, 14), random.uniform(-20, 20)))
    f.speed = random.uniform(.4, 1.1)
    snowflakes.append(f)

# туман задаём ПОСЛЕ создания мира: он применяется к уже существующим объектам
scene.fog_color = FOG
scene.fog_density = (2, 34)      # начинается в 2 м, полностью скрывает к 34 м


# ---------------------------------------------------------------
#  КОМПОНЕНТЫ ИНТЕРФЕЙСА
# ---------------------------------------------------------------
def approach(a, b, speed):
    """Плавно приблизить a к b. Не «перелетает» цель даже при низком FPS."""
    return lerp(a, b, min(1, time.dt * speed))


def descendants(entity):
    for c in entity.children:
        yield c
        yield from descendants(c)


def fade(entity, to, duration=.4):
    """Плавно показать / скрыть экран: меняет прозрачность у всех его элементов."""
    entity.enabled = True
    entity.interactive = to > 0
    for e in descendants(entity):
        if not hasattr(e, 'base_alpha'):
            e.base_alpha = e.alpha
        if to > 0 and e.alpha >= e.base_alpha * .99:
            e.alpha = 0
        e.animate('alpha', e.base_alpha * to, duration=duration, curve=curve.out_quad)
    if to == 0:
        invoke(lambda: setattr(entity, 'enabled', entity.interactive), delay=duration)


def ui_text(parent, text, y=0, x=0, scale=1, col=TEXT, origin=(0, 0), **kw):
    t = Text(parent=parent, text=text, x=x, y=y, scale=scale, color=col, origin=origin, **kw)
    t.base_alpha = col.a
    return t


class MenuItem(Entity):
    """Текстовая кнопка без фона: при наведении — тёплый цвет и тонкая линия."""
    def __init__(self, label, on_click, **kwargs):
        super().__init__(**kwargs)
        # невидимая зона, которая ловит мышь
        self.hit = Entity(parent=self, model='quad', scale=(.36, .06), collider='box', visible=False)
        self.hit.on_click = self.click
        self.action = on_click
        self.label = Text(parent=self, text=label, origin=(0, 0), color=MUTED, scale=1.15)
        self.line = Entity(parent=self, model='quad', color=EMBER, scale=(0, .0016), y=-.026)

    def click(self):
        if getattr(self.parent, 'interactive', True):
            self.action()

    def update(self):
        on = self.hit.hovered and getattr(self.parent, 'interactive', True)
        target = TEXT if on else MUTED
        a = self.label.alpha
        self.label.color = color.rgba(approach(self.label.color.r, target.r, 12),
                                      approach(self.label.color.g, target.g, 12),
                                      approach(self.label.color.b, target.b, 12), a)
        self.line.scale_x = approach(self.line.scale_x, .07 if on else 0, 12)


class ThinSlider(Entity):
    """Минималистичный слайдер: линия + точка."""
    def __init__(self, label, value=.5, on_change=None, parent=camera.ui, **kwargs):
        super().__init__(parent=parent, **kwargs)
        self.value = value
        self.on_change = on_change
        self.title = ui_text(self, label, x=-.25, origin=(-.5, 0), col=MUTED, scale=.9)
        self.number = ui_text(self, '', x=.25, origin=(.5, 0), col=MUTED, scale=.9)
        self.track = Entity(parent=self, model='quad', color=color.rgba32(255, 255, 255, 40),
                            scale=(.5, .002), y=-.035, collider='box')
        self.fill = Entity(parent=self, model='quad', color=EMBER, origin=(-.5, 0),
                           scale=(.5 * value, .002), x=-.25, y=-.035)
        self.knob = Entity(parent=self, model='circle', color=TEXT, scale=.014, y=-.035, z=-.01)
        self.track.collider = BoxCollider(self.track, size=(1, 14, 1))
        self.dragging = False
        self.refresh()

    def refresh(self):
        self.knob.x = -.25 + .5 * self.value
        self.fill.scale_x = .5 * self.value
        self.number.text = f'{int(self.value * 100)}'

    def update(self):
        if mouse.left and (self.track.hovered or self.dragging):
            self.dragging = True
            local_x = (mouse.x - self.world_x) / self.world_scale_x
            self.value = clamp((local_x + .25) / .5, 0, 1)
            self.refresh()
            if self.on_change:
                self.on_change(self.value)
        if not mouse.left:
            self.dragging = False
        hovered = self.track.hovered or self.dragging
        self.knob.scale = approach(self.knob.scale_x, .02 if hovered else .014, 14)


def glass_panel(width, height, parent=camera.ui, **kw):
    p = Entity(parent=parent, model=Quad(radius=.02, aspect=width / height), color=GLASS,
               scale=(width, height), **kw)
    p.base_alpha = GLASS.a
    return p


# ---------------------------------------------------------------
#  ЭКРАН: ГЛАВНОЕ МЕНЮ
# ---------------------------------------------------------------
main_menu = Entity(parent=camera.ui)
title = ui_text(main_menu, 'Т А Й Г А', y=.2, scale=4, col=TEXT)
subtitle = ui_text(main_menu, 'не уходи с тропы', y=.12, scale=.95, col=MUTED)
footer = ui_text(main_menu, 'версия 0.1   ·   лучше играть в наушниках', y=-.44, scale=.75,
                 col=color.rgba(MUTED.r, MUTED.g, MUTED.b, .6))


# ---------------------------------------------------------------
#  ЭКРАН: ПАУЗА
# ---------------------------------------------------------------
pause_menu = Entity(parent=camera.ui, enabled=False)
pause_panel = glass_panel(.5, .52, parent=pause_menu)
ui_text(pause_menu, 'пауза', y=.19, scale=1.6)
ui_text(pause_menu, 'лес подождёт', y=.135, scale=.8, col=MUTED)


# ---------------------------------------------------------------
#  ЭКРАН: НАСТРОЙКИ
# ---------------------------------------------------------------
settings_menu = Entity(parent=camera.ui, enabled=False)
settings_panel = glass_panel(.7, .62, parent=settings_menu)
ui_text(settings_menu, 'настройки', y=.24, scale=1.6)

settings = dict(sensitivity=.5, volume=.7, brightness=.5)


def set_sens(v):
    settings['sensitivity'] = v
    player.mouse_sensitivity = Vec2(20 + v * 120, 20 + v * 120)


def set_brightness(v):
    settings['brightness'] = v
    camera.set_shader_input('brightness', .7 + v * .6)


def set_volume(v):
    settings['volume'] = v
    for manager in app.sfxManagerList:
        manager.setVolume(v)


sliders = [
    ThinSlider('чувствительность мыши', settings['sensitivity'], set_sens, parent=settings_menu, y=.12),
    ThinSlider('громкость', settings['volume'], set_volume, parent=settings_menu, y=.02),
    ThinSlider('яркость', settings['brightness'], set_brightness, parent=settings_menu, y=-.08),
]


# ---------------------------------------------------------------
#  HUD — во время игры, почти невидимый
# ---------------------------------------------------------------
hud = Entity(parent=camera.ui, enabled=False)

crosshair = Entity(parent=hud, model='circle', color=color.rgba32(216, 220, 214, 120), scale=.004)


class Meter(Entity):
    """Тонкая полоска с подписью. Прячется, когда полная."""
    def __init__(self, label, col, **kw):
        super().__init__(parent=hud, **kw)
        self.value = 1.0
        self.shown = 0.0
        self.caption = Text(parent=self, text=label, origin=(-.5, 0), scale=.7, color=MUTED, y=.018)
        self.bg = Entity(parent=self, model='quad', origin=(-.5, 0), scale=(.22, .003),
                         color=color.rgba32(255, 255, 255, 30))
        self.bar = Entity(parent=self, model='quad', origin=(-.5, 0), scale=(.22, .003), color=col)

    def update(self):
        self.bar.scale_x = approach(self.bar.scale_x, .22 * self.value, 8)
        visible = 1.0 if self.value < .98 else 0.0
        self.shown = approach(self.shown, visible, 3)
        for e in (self.caption, self.bg, self.bar):
            e.alpha = self.shown * (.9 if e is not self.bg else .12)


warmth = Meter('тепло', color.hex('#c9b8a6'), position=(-.82, -.38))
breath = Meter('дыхание', color.hex('#9fb3ad'), position=(-.82, -.43))
battery = Meter('фонарь', EMBER, position=(-.82, -.33))

# компас: полоса сверху с буквами сторон света
compass = Entity(parent=hud, y=.44)
compass_mask_w = .5
compass_marks = []
for i, name in enumerate(['С', 'СВ', 'В', 'ЮВ', 'Ю', 'ЮЗ', 'З', 'СЗ']):
    t = Text(parent=compass, text=name, origin=(0, 0), scale=.8 if len(name) == 1 else .6,
             color=TEXT if len(name) == 1 else MUTED)
    t.angle = i * 45
    compass_marks.append(t)
Entity(parent=compass, model='quad', color=EMBER, scale=(.0015, .012), y=-.025)

# подсказка и «шёпот» — сообщения, которые всплывают и тают
hint = Text(parent=hud, text='', origin=(0, 0), y=-.3, scale=.85, color=color.rgba(1, 1, 1, 0))
whisper = Text(parent=hud, text='', origin=(0, 0), y=.08, scale=1.1, color=color.rgba(1, 1, 1, 0))


def show_message(t, text, hold=2.5, col=TEXT):
    """Сообщение медленно проявляется, висит и тает."""
    if getattr(t, 'sequence', None):
        t.sequence.kill()
    t.text = text
    t.color = color.rgba(col.r, col.g, col.b, 0)
    t.sequence = Sequence(
        Func(t.animate, 'alpha', .9, duration=.8, curve=curve.out_quad),
        Wait(.8 + hold),
        Func(t.animate, 'alpha', 0, duration=1.5),
    )
    t.sequence.start()


# ---------------------------------------------------------------
#  ИГРОК
# ---------------------------------------------------------------
player = FirstPersonController(position=(0, 0, 0), speed=3.2, enabled=False)
player.cursor.color = color.clear        # свой прицел — точка в HUD
flashlight_on = True
set_sens(settings['sensitivity'])


# ---------------------------------------------------------------
#  СОСТОЯНИЯ ИГРЫ
# ---------------------------------------------------------------
state = 'menu'          # menu | game | pause | settings
settings_return = 'menu'
target_blur = 1.0
current_blur = 1.0
torch = 0.0
dread = 0.0
menu_time = 0.0


def start_game():
    global state, target_blur
    state = 'game'
    target_blur = 0
    fade(main_menu, 0, .6)
    hud.enabled = True
    for m in (warmth, breath, battery):
        m.value = 1.0
    player.position = (0, 0, 0)
    player.rotation_y = 0
    player.camera_pivot.rotation_x = 0
    player.enabled = True
    invoke(show_message, hint, 'WASD — идти     Shift — бежать     F — фонарь', 4, MUTED, delay=1)
    invoke(show_message, whisper, 'здесь кто-то есть', 1.5, delay=14)


def pause():
    global state, target_blur
    state = 'pause'
    target_blur = 1
    player.enabled = False
    hud.enabled = False
    fade(pause_menu, 1, .3)


def resume():
    global state, target_blur
    state = 'game'
    target_blur = 0
    fade(pause_menu, 0, .25)
    player.enabled = True
    hud.enabled = True


def open_settings():
    global state, settings_return
    settings_return = state
    state = 'settings'
    fade(main_menu if settings_return == 'menu' else pause_menu, 0, .25)
    fade(settings_menu, 1, .35)


def close_settings():
    global state
    state = settings_return
    fade(settings_menu, 0, .25)
    fade(main_menu if state == 'menu' else pause_menu, 1, .35)


def to_main_menu():
    global state, target_blur
    state = 'menu'
    target_blur = 1
    fade(pause_menu, 0, .25)
    hud.enabled = False
    fade(main_menu, 1, .6)


MenuItem('начать', start_game, parent=main_menu, y=-.02)
MenuItem('настройки', open_settings, parent=main_menu, y=-.1)
MenuItem('выйти', application.quit, parent=main_menu, y=-.18)

MenuItem('продолжить', resume, parent=pause_menu, y=.04)
MenuItem('настройки', open_settings, parent=pause_menu, y=-.04)
MenuItem('в главное меню', to_main_menu, parent=pause_menu, y=-.12)

MenuItem('назад', close_settings, parent=settings_menu, y=-.21)

# ---------------------------------------------------------------
#  ГЛАВНЫЙ ЦИКЛ
# ---------------------------------------------------------------
camera.shader = post_shader
camera.fov = 75


def update():
    global current_blur, dread, menu_time, torch

    # плавное размытие
    current_blur = approach(current_blur, target_blur, 5)
    camera.set_shader_input('blur', current_blur)
    camera.set_shader_input('time', time.time() % 1000)
    camera.set_shader_input('dread', dread)
    torch_target = 1.0 if (state != 'menu' and flashlight_on and battery.value > 0) else 0.0
    if state == 'settings' and settings_return == 'menu':
        torch_target = 0.0
    flicker = 1.0 - (random.random() < .03 and battery.value < .3) * .6   # мигает, когда садится
    torch = approach(torch, torch_target * (.4 + .6 * battery.value) * flicker, 8)
    camera.set_shader_input('torch', torch)
    camera.set_shader_input('window_size', Vec2(*window.size))

    # снег падает всегда
    for f in snowflakes:
        f.y -= f.speed * time.dt
        f.x += math.sin(time.time() + f.z) * .1 * time.dt
        if f.y < 0:
            f.y = 14
            f.x = camera.world_x + random.uniform(-20, 20)
            f.z = camera.world_z + random.uniform(-20, 20)

    if state == 'menu' or (state == 'settings' and settings_return == 'menu'):
        # медленный облёт леса за меню
        menu_time += time.dt * .03
        camera.parent = scene
        camera.position = (math.sin(menu_time) * 6, 2.2, math.cos(menu_time) * 6 - 4)
        camera.look_at(Vec3(math.sin(menu_time + .6) * 12, 2.5, math.cos(menu_time + .6) * 12))
        title.y = .2 + math.sin(time.time() * .6) * .004
        return

    if state != 'game':
        return

    # бег расходует дыхание
    running = held_keys['shift'] and (held_keys['w'] or held_keys['a'] or held_keys['s'] or held_keys['d'])
    player.speed = 5.5 if running and breath.value > .05 else 3.2
    breath.value = clamp(breath.value + (-.18 if running else .1) * time.dt, 0, 1)

    # холод медленно забирает тепло
    warmth.value = clamp(warmth.value - .004 * time.dt, 0, 1)

    # фонарь садится
    if flashlight_on:
        battery.value = clamp(battery.value - .01 * time.dt, 0, 1)

    # чем дальше от поляны и чем меньше тепла — тем страшнее
    distance_from_camp = Vec2(player.x, player.z).length()
    target_dread = clamp(distance_from_camp / 60, 0, 1) * .7 + (1 - warmth.value) * .3
    dread = approach(dread, target_dread, .5)

    # компас
    yaw = player.rotation_y % 360
    for m in compass_marks:
        diff = (m.angle - yaw + 540) % 360 - 180
        m.x = diff / 180 * compass_mask_w
        m.alpha = clamp(1 - abs(diff) / 80, 0, 1) * (1 if len(m.text) == 1 else .7)


def input(key):
    global flashlight_on
    if key == 'escape':
        if state == 'game':
            pause()
        elif state == 'pause':
            resume()
        elif state == 'settings':
            close_settings()
    if state == 'game' and key == 'f':
        flashlight_on = not flashlight_on
        show_message(hint, 'фонарь включён' if flashlight_on else 'фонарь выключен', 1, MUTED)
        battery.value = battery.value - .0001     # чтобы полоска показалась


app.run()
