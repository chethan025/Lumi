"""Lumi's face: a small lamp that lights up, with eyes that show her mood."""
import math
import random
import time

import cairo
from gi.repository import GLib, Gtk

# Colour, then the eyes: open (0 to 1), smile (0 to 1), tilt (-1 worried to 1 angry), size, and where they
# look (x, y). Then blushing cheeks (0 to 1), mouth (-1 frown to 1 smile), and what floats around her.
MOODS = {
    "off": ("#5b5046", 0.05, 0, 0, 1, 0, 0.3, 0, 0, None),
    "bored": ("#d9a441", 0.5, 0, 0, 1.1, 0, 0, 0.25, 0.15, None),
    "awake": ("#ffd36b", 1, 0, 0, 1.3, 0, -0.1, 0.6, 0.6, None),
    "thinking": ("#f2bd55", 0.85, 0, 0, 1.1, 0.5, -0.8, 0.3, 0, None),
    "angry": ("#ff5d47", 0.8, 0, 1, 1.1, 0, 0, 0.7, -0.8, "puff"),
    "contemplative": ("#6cc7b0", 0.8, 0, -0.2, 1.15, -0.5, -0.6, 0.4, 0.2, None),
    "excited": ("#ff9447", 1, 0.25, 0, 1.4, 0, 0, 0.9, 1, "sparkle"),
    "joyful": ("#ffcf4a", 1, 0.85, 0, 1.25, 0, 0, 1, 1, "sparkle"),
    "mundane": ("#c4b79f", 0.42, 0, 0, 1.1, 0.5, 0, 0.2, -0.2, None),
    "nervous": ("#b9d65c", 1, 0, -0.7, 0.95, -0.3, 0.1, 0.5, -0.5, "drop"),
    "sad": ("#6f9fe0", 0.75, 0, -1, 1.2, 0, 0.4, 0.5, -0.9, "drop"),
    "stern": ("#e08a3c", 0.6, 0, 0.6, 1.1, 0, 0, 0.3, -0.4, None),
    "surprised": ("#ffe27a", 1, 0, -0.2, 1.5, 0, -0.1, 0.7, 0, None),
    "tender": ("#ff9d94", 0.85, 0.7, -0.3, 1.15, 0, 0.1, 1, 0.8, "heart"),
}
INK = (0.13, 0.09, 0.06)
BLUSH = (1, 0.32, 0.36)
FRAME_SECONDS = 1 / 30
WIDTH, HEIGHT = 300, 270  # the least room she needs, and she grows to fit more

CHANGE_SPEED = 5.5  # how fast she melts from one mood to the next: about half a second
BLINK_SECONDS = 0.2
CHANGE_BLINK_SECONDS = 0.4  # a slower one, which hides her eyes changing
BOUNCE, SPRING, DAMPING = 2.6, 170, 11

def look(mood):
    colour, *rest = MOODS.get(mood, MOODS["bored"])
    return [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)] + rest[:-1]


class Face(Gtk.DrawingArea):
    def __init__(self):
        super().__init__(content_width=WIDTH, content_height=HEIGHT, vexpand=True)
        self.mood = "off"
        self.now = look("off")
        self.target = look("off")
        self.moving = None  # None, "listening", "thinking" or "speaking"
        self.talking = 0.0  # fades, so her mouth doesn't snap shut
        self.blink, self.blink_seconds = 0.0, BLINK_SECONDS
        self.stretch = self.stretch_speed = 0.0  # a spring, for bouncing
        self.floating, self.floating_shown = None, 0.0
        self.last = self.start = time.monotonic()
        self.set_draw_func(self.draw)
        self.ticking = None
        self.fidgeting = 0
        self.connect("map", self.on_map)
        self.connect("unmap", self.on_unmap)

    def show(self, mood, moving=None):
        if mood != self.mood:
            self.mood = mood
            self.blink, self.blink_seconds = 1, CHANGE_BLINK_SECONDS
            self.stretch_speed -= BOUNCE  # squash down first, then spring up
        self.target = look(mood)
        self.moving = moving
        self.wake()

    # When to draw

    def animated(self):
        return self.get_settings().get_property("gtk-enable-animations")

    def on_map(self, *_):
        self.wake()
        self.fidgeting = self.fidgeting or GLib.timeout_add(3000, self.fidget)

    def on_unmap(self, *_):
        if self.ticking is not None:
            self.remove_tick_callback(self.ticking)
            self.ticking = None
        if self.fidgeting:
            GLib.source_remove(self.fidgeting)
            self.fidgeting = 0

    def fidget(self):
        """Blink now and then, and look around while waiting."""
        if self.animated() and self.mood != "off":
            self.blink, self.blink_seconds = 1, BLINK_SECONDS
            if self.mood == "bored":
                self.target = look("bored")
                if random.random() < 0.5:
                    self.target[7] = random.choice((-0.8, 0.8))
            self.wake()
        self.fidgeting = GLib.timeout_add(random.randint(2200, 5500), self.fidget)
        return False

    def wake(self):
        """Draw every frame until nothing moves. Costs nothing while the window is closed."""
        if self.ticking is None and self.get_mapped():
            self.last = time.monotonic()
            self.ticking = self.add_tick_callback(self.tick)

    def tick(self, *_):
        now = time.monotonic()
        passed = now - self.last
        if passed < FRAME_SECONDS:
            return True
        self.last = now
        self.queue_draw()
        floating = MOODS.get(self.mood, MOODS["bored"])[-1]

        if not self.animated():
            self.now, self.blink, self.stretch, self.talking = list(self.target), 0, 0, 0
            self.floating, self.floating_shown = floating, 1
            self.ticking = None
            return False

        passed = min(passed, 0.1)
        ease = 1 - math.exp(-passed * CHANGE_SPEED)
        self.now = [a + (b - a) * ease for a, b in zip(self.now, self.target)]
        self.blink = max(0, self.blink - passed / self.blink_seconds)
        self.talking += ((self.moving == "speaking") - self.talking) * (1 - math.exp(-passed * 12))
        for _ in range(4):  # small steps keep the spring steady
            self.stretch_speed += (-SPRING * self.stretch - DAMPING * self.stretch_speed) * passed / 4
            self.stretch += self.stretch_speed * passed / 4

        # What floats around her fades out before the next thing fades in
        if self.floating != floating:
            self.floating_shown -= passed * 4
            if self.floating is None or self.floating_shown <= 0:
                self.floating, self.floating_shown = floating, 0
        else:
            self.floating_shown = min(1, self.floating_shown + passed * 2.5)

        if (self.moving or self.floating or self.blink or self.talking > 0.02
                or abs(self.stretch) + abs(self.stretch_speed) > 0.01
                or max(abs(a - b) for a, b in zip(self.now, self.target)) > 0.004):
            return True
        self.ticking = None
        return False

    # Drawing

    def draw(self, area, cr, width, height):
        red, green, blue, opened, smile, tilt, size, x, y, blush, mouth = self.now
        t = time.monotonic() - self.start
        animated = self.animated()
        talk = abs(math.sin(t * 9) * math.sin(t * 5.3 + 1)) * self.talking
        breathe = math.sin(t * 3) if animated and self.moving == "listening" else 0
        if animated and self.moving == "thinking":
            x += math.sin(t * 2) * 0.35
        # A happy little sway while she talks
        sway = math.sin(t * 4.5) * 0.045 * self.talking

        cr.translate(width / 2, height / 2)
        scale = min(width / 260, height / HEIGHT)
        cr.scale(scale, scale)

        # The light around her
        reach = 128 + breathe * 5  # stays inside the drawing, or its edge would show
        glow = cairo.RadialGradient(0, 0, 50, 0, 0, reach)
        brightness = min(1, max(0, opened) / 0.4) * 0.3 + 0.05 + talk * 0.16
        glow.add_color_stop_rgba(0, red, green, blue, brightness)
        glow.add_color_stop_rgba(1, red, green, blue, 0)
        cr.set_source(glow)
        cr.paint()

        cr.save()
        # She squashes and stretches from the ground up
        tall = 1 + self.stretch + talk * 0.05 + breathe * 0.012
        cr.translate(0, 78)
        cr.rotate(sway)
        cr.scale(1 - (tall - 1) * 0.7, tall)
        cr.translate(0, -78)
        cr.move_to(0, -80)
        cr.curve_to(58, -80, 88, -40, 88, 8)
        cr.curve_to(88, 56, 58, 78, 0, 78)
        cr.curve_to(-58, 78, -88, 56, -88, 8)
        cr.curve_to(-88, -40, -58, -80, 0, -80)
        cr.close_path()
        body = cairo.LinearGradient(0, -80, 0, 78)
        body.add_color_stop_rgb(0, *(c + (1 - c) * 0.22 for c in (red, green, blue)))
        body.add_color_stop_rgb(1, *(c * 0.9 for c in (red, green, blue)))
        cr.set_source(body)
        cr.fill_preserve()
        cr.clip()

        lids = 1 - math.sin(self.blink * math.pi)
        for side in (-1, 1):
            self.draw_eye(cr, body, side, side * 36 + x * 12, 2 + y * 12, opened * lids, smile, tilt, size)
            self.draw_cheek(cr, side * 58 + x * 7, 33 + y * 6, blush)
        self.draw_mouth(cr, x * 8, 36 + y * 6, mouth, talk)
        cr.restore()

        if self.floating and self.floating_shown > 0:
            self.draw_floating(cr, t if animated else 0.6)

    def draw_eye(self, cr, body, side, x, y, opened, smile, tilt, size):
        wide, tall = 13.5 * size, 19 * size
        cr.save()
        cr.translate(x, y)

        # Eyelids are cut off the top, at an angle for angry or worried
        cr.save()
        top = tall - 2 * tall * max(opened, 0.11)
        lean = -side * tilt * 9
        cr.move_to(-30, top + lean * -1.6)
        cr.line_to(30, top + lean * 1.6)
        cr.line_to(30, 40)
        cr.line_to(-30, 40)
        cr.close_path()
        cr.clip()
        self.oval(cr, 0, 0, wide, tall)
        cr.set_source_rgb(*INK)
        cr.fill()

        # Two highlights make her eyes shine
        if opened > 0.35:
            cr.set_source_rgba(1, 1, 1, 0.95)
            self.oval(cr, wide * 0.3, max(-tall * 0.38, top + 6), 4.4 * size, 4.8 * size)
            cr.fill()
            cr.set_source_rgba(1, 1, 1, 0.55)
            self.oval(cr, -wide * 0.35, tall * 0.4, 2.2 * size, 2.2 * size)
            cr.fill()
        cr.restore()

        # Her cheeks push up when she smiles. The colour is set after going back, so it lines up with the body.
        cr.new_path()
        self.oval(cr, 0, tall * (2.1 - smile * 1.3), wide * 1.5, tall)
        cr.restore()
        if smile > 0.02:
            cr.set_source(body)
            cr.fill()
        cr.new_path()

    def draw_cheek(self, cr, x, y, blush):
        soft = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        soft.add_color_stop_rgba(0, *BLUSH, 0.55 * blush)
        soft.add_color_stop_rgba(0.5, *BLUSH, 0.4 * blush)
        soft.add_color_stop_rgba(1, *BLUSH, 0)
        cr.save()
        cr.translate(x, y)
        cr.scale(18, 12)
        cr.set_source(soft)
        cr.arc(0, 0, 1, 0, 2 * math.pi)
        cr.fill()
        cr.restore()

    def draw_mouth(self, cr, x, y, mouth, talk):
        """A small curve, which opens as she talks."""
        half, curve = 9, mouth * 7
        cr.move_to(x - half, y - curve / 2)
        cr.curve_to(x - half / 2, y + curve - talk * 3, x + half / 2, y + curve - talk * 3, x + half, y - curve / 2)
        cr.curve_to(x + half * 0.7, y + curve + talk * 19, x - half * 0.7, y + curve + talk * 19, x - half, y - curve / 2)
        cr.close_path()
        cr.set_source_rgb(*INK)
        cr.set_line_width(3.6)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.fill_preserve()
        cr.stroke()

    def draw_floating(self, cr, t):
        if self.floating == "drop":  # one drop, sliding down beside her eye
            step = t * 0.45 % 1
            self.shape(cr, "drop", 70, -50 + step * 42, 9, (0.72, 0.9, 1), self.fade(step))
            return
        colour = {"sparkle": (1, 0.95, 0.72), "heart": (1, 0.5, 0.56), "puff": (1, 0.72, 0.64)}[self.floating]
        for i, (x, y) in enumerate(((-86, -30), (84, -46), (-62, -72), (96, 2))):
            step = (t * 0.5 + i * 0.29) % 1
            drift = math.sin(t * 2 + i) * 4
            self.shape(cr, self.floating, x + drift, y - step * 24, 8 + i % 2 * 3, colour, self.fade(step))

    def fade(self, step):
        return math.sin(step * math.pi) * max(0, self.floating_shown)

    def shape(self, cr, kind, x, y, size, colour, alpha):
        cr.save()
        cr.translate(x, y)
        cr.scale(size, size)
        cr.new_path()
        if kind == "sparkle":  # a star with four points
            cr.move_to(0, -1)
            for ex, ey in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                cr.curve_to(0, 0, 0, 0, ex, ey)
        elif kind == "heart":
            cr.move_to(0, 0.9)
            cr.curve_to(-1.5, -0.2, -0.8, -1.2, 0, -0.4)
            cr.curve_to(0.8, -1.2, 1.5, -0.2, 0, 0.9)
        elif kind == "drop":
            cr.move_to(0, -1.2)
            cr.curve_to(0.3, -0.5, 0.8, 0, 0.8, 0.4)
            cr.curve_to(0.8, 1.4, -0.8, 1.4, -0.8, 0.4)
            cr.curve_to(-0.8, 0, -0.3, -0.5, 0, -1.2)
        else:  # a puff of steam
            for px, py, r in ((-0.5, 0.2, 0.5), (0.4, 0.2, 0.6), (0, -0.3, 0.6)):
                cr.new_sub_path()
                cr.arc(px, py, r, 0, 2 * math.pi)
        cr.set_source_rgba(*colour, alpha)
        cr.fill()
        cr.restore()

    def oval(self, cr, x, y, wide, tall):
        cr.save()
        cr.translate(x, y)
        cr.scale(wide, tall)
        cr.arc(0, 0, 1, 0, 2 * math.pi)
        cr.restore()
