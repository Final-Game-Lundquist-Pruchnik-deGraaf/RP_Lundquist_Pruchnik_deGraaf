#!/usr/bin/env python3
"""
CYBER INVADERS 2099 - A Cyberpunk Space Invaders Arcade Game
============================================================
Features:
- Full 1920x1080 virtual resolution with universal monitor scaling
- Cyberpunk neon synthwave aesthetic with animated city skyline and 3D grid
- 2D foreground hologram art and vector-rendered purple player spaceship
- Multi-row enemy fleet with tiered hostiles (Byte Bugs, Cyber Gliders, Dreadnoughts)
- Progressive difficulty: speed, fire rates, and new Mech Destroyers every 5 levels
- Random enemy shooting, persistent 3-life system, and Nano Repair health powerups
- Instant defeat if hostiles breach the defense perimeter
- Smooth 60 FPS timing driven by system clock with delta-time mechanics
- Procedural synthetic retro sound synthesizer (safe fallback if audio unavailable)
"""

import os
import sys
import math
import random
import io
import wave
import struct

# Ensure pygame can be imported from local virtual environment if present
try:
    import pygame
except ImportError:
    venv_site = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        ".venv",
        "lib",
        f"python{sys.version_info.major}.{sys.version_info.minor}",
        "site-packages"
    )
    if os.path.exists(venv_site) and venv_site not in sys.path:
        sys.path.insert(0, venv_site)
    import pygame

# ---------------------------------------------------------------------------
# CONSTANTS & CONFIGURATION
# ---------------------------------------------------------------------------
VIRTUAL_WIDTH = 1920
VIRTUAL_HEIGHT = 1080
TARGET_FPS = 60

# Cyberpunk Neon Color Palette
COLOR_BG_DARK = (8, 6, 18)
COLOR_GRID = (30, 20, 65)
COLOR_GRID_NEON = (180, 0, 255)
COLOR_HORIZON_GLOW = (255, 0, 128)

COLOR_PURPLE_HULL = (147, 51, 234)
COLOR_PURPLE_DARK = (100, 20, 180)
COLOR_PURPLE_LIGHT = (192, 110, 255)
COLOR_PURPLE_GLOW = (216, 140, 255)

COLOR_NEON_CYAN = (0, 240, 255)
COLOR_CYAN_GLOW = (0, 180, 220)
COLOR_NEON_PINK = (255, 0, 128)
COLOR_HOT_MAGENTA = (255, 30, 180)
COLOR_NEON_YELLOW = (255, 230, 0)
COLOR_NEON_ORANGE = (255, 120, 0)
COLOR_NEON_GREEN = (57, 255, 20)
COLOR_WHITE = (245, 248, 255)
COLOR_OFFWHITE = (200, 215, 240)
COLOR_SHADOW = (15, 10, 25)
COLOR_CRIMSON = (255, 35, 60)

# Gameplay parameters
PLAYER_SPEED = 650.0  # pixels / second
PLAYER_FIRE_COOLDOWN = 0.22  # seconds between shots
BULLET_SPEED = 950.0  # pixels / second
ENEMY_BULLET_SPEED = 450.0

MAX_LIVES = 3
POINTS_PER_KILL = 100
POWERUP_DROP_CHANCE = 0.16  # 16% drop chance per killed enemy
PERIMETER_Y = 960  # If invaders cross this line, defense is breached


# ---------------------------------------------------------------------------
# PROCEDURAL RETRO SOUND SYSTEM
# ---------------------------------------------------------------------------
class SoundManager:
    """Generates and plays retro synth sound effects without external audio files."""
    def __init__(self):
        self.enabled = False
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self.enabled = True
        except Exception:
            self.enabled = False

        self.sounds = {}
        if self.enabled:
            try:
                self._generate_sounds()
            except Exception:
                self.enabled = False

    def _generate_wav(self, duration_s, freq_func, volume=0.5):
        sample_rate = 44100
        num_samples = int(sample_rate * duration_s)
        samples = []
        phase = 0.0

        for i in range(num_samples):
            t = i / sample_rate
            freq = freq_func(t, duration_s)
            phase += 2.0 * math.pi * freq / sample_rate
            # Harmonic richness (synthwave square/triangle tone)
            wave_val = 0.7 * math.sin(phase) + 0.3 * math.sin(phase * 2.0)
            env = 1.0 - (i / num_samples)  # Linear decay
            val = int(32767.0 * volume * wave_val * env)
            val = max(-32767, min(32767, val))
            samples.append(val)

        buf = io.BytesIO()
        with wave.open(buf, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sample_rate)
            w.writeframes(struct.pack('<' + 'h' * len(samples), *samples))
        buf.seek(0)
        return pygame.mixer.Sound(buf)

    def _generate_sounds(self):
        # Laser: downward chirp 900 -> 250 Hz
        self.sounds['laser'] = self._generate_wav(
            0.14, lambda t, d: 900 - 650 * (t / d), volume=0.4
        )
        # Enemy Laser: lower buzz 450 -> 180 Hz
        self.sounds['enemy_laser'] = self._generate_wav(
            0.18, lambda t, d: 450 - 270 * (t / d), volume=0.35
        )
        # Explosion: frequency rumble
        self.sounds['explosion'] = self._generate_wav(
            0.32, lambda t, d: 220 * (1.0 - t / d) + 40, volume=0.6
        )
        # Mech Hit / Shield: metallic clang
        self.sounds['shield'] = self._generate_wav(
            0.15, lambda t, d: 650 + 150 * math.sin(t * 80), volume=0.45
        )
        # Powerup: ascending arpeggio 400 -> 1200 Hz
        self.sounds['powerup'] = self._generate_wav(
            0.30, lambda t, d: 400 + 800 * (t / d), volume=0.5
        )
        # Player Hit: distorted drop
        self.sounds['hit'] = self._generate_wav(
            0.25, lambda t, d: 300 - 200 * (t / d), volume=0.65
        )
        # Game Over: ominous descent
        self.sounds['gameover'] = self._generate_wav(
            0.65, lambda t, d: 250 - 180 * (t / d), volume=0.6
        )

    def play(self, name):
        if self.enabled and name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# GRAPHICS HELPER & SPRITE FACTORY
# ---------------------------------------------------------------------------
class GfxHelper:
    """Procedurally renders vector cyberpunk sprites with glowing accents."""
    @staticmethod
    def draw_glow_polygon(surface, points, color, glow_color, glow_radius=4):
        # Draw outer subtle glow
        glow_surf = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for r in range(glow_radius, 0, -2):
            alpha = int(40 / r)
            c = (glow_color[0], glow_color[1], glow_color[2], alpha)
            pygame.draw.polygon(glow_surf, c, points, width=r * 2)
        surface.blit(glow_surf, (0, 0))
        # Draw main polygon
        pygame.draw.polygon(surface, color, points)
        # Draw neon outline
        pygame.draw.polygon(surface, glow_color, points, width=2)

    @staticmethod
    def create_player_sprite():
        """Creates a sleek, high-tech purple cyberpunk spaceship (approx 76x64 px)."""
        w, h = 80, 68
        surf = pygame.Surface((w, h), pygame.SRCALPHA)

        # Main purple hull facets
        nose = (w // 2, 4)
        left_tip = (4, h - 16)
        right_tip = (w - 4, h - 16)
        left_engine = (26, h - 8)
        right_engine = (w - 26, h - 8)
        center_engine = (w // 2, h - 4)

        # Dark base silhouette
        base_pts = [nose, right_tip, right_engine, center_engine, left_engine, left_tip]
        pygame.draw.polygon(surf, COLOR_PURPLE_DARK, base_pts)

        # Left wing facet
        left_facet = [nose, (w // 2, h - 18), left_engine, left_tip]
        pygame.draw.polygon(surf, COLOR_PURPLE_HULL, left_facet)

        # Right wing facet (lighter for 3D metallic bevel)
        right_facet = [nose, (w // 2, h - 18), right_engine, right_tip]
        pygame.draw.polygon(surf, COLOR_PURPLE_LIGHT, right_facet)

        # Center spine
        spine = [(w // 2, 8), (w // 2 + 6, h - 20), (w // 2, h - 10), (w // 2 - 6, h - 20)]
        pygame.draw.polygon(surf, COLOR_PURPLE_GLOW, spine)

        # Neon Cyan leading edges
        pygame.draw.line(surf, COLOR_NEON_CYAN, nose, left_tip, 2)
        pygame.draw.line(surf, COLOR_NEON_CYAN, nose, right_tip, 2)

        # Wingtip plasma cannon barrels
        pygame.draw.rect(surf, COLOR_NEON_CYAN, (2, h - 30, 4, 16), border_radius=1)
        pygame.draw.rect(surf, COLOR_NEON_CYAN, (w - 6, h - 30, 4, 16), border_radius=1)

        # Cyber Cockpit Canopy (electric glowing cyan glass)
        canopy_pts = [
            (w // 2, 14),
            (w // 2 + 7, 34),
            (w // 2, 42),
            (w // 2 - 7, 34)
        ]
        pygame.draw.polygon(surf, COLOR_NEON_CYAN, canopy_pts)
        pygame.draw.polygon(surf, COLOR_WHITE, [
            (w // 2, 18),
            (w // 2 + 4, 32),
            (w // 2, 36),
            (w // 2 - 4, 32)
        ])

        # Dual Engine exhaust ports
        pygame.draw.ellipse(surf, COLOR_CYAN_GLOW, (24, h - 10, 8, 5))
        pygame.draw.ellipse(surf, COLOR_CYAN_GLOW, (w - 32, h - 10, 8, 5))

        return surf

    @staticmethod
    def create_enemy_tier1():
        """Tier 1: Byte Bug (Agile Neon Cyan Swarm Drone - 56x44 px)."""
        w, h = 56, 44
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        # Prongs / pincers
        pygame.draw.polygon(surf, (0, 160, 200), [(w // 2, 10), (4, 4), (12, 34), (w // 2, 28)])
        pygame.draw.polygon(surf, COLOR_NEON_CYAN, [(w // 2, 10), (w - 4, 4), (w - 12, 34), (w // 2, 28)])
        # Center core
        pygame.draw.polygon(surf, (15, 25, 45), [
            (w // 2 - 12, 16), (w // 2 + 12, 16),
            (w // 2 + 16, 32), (w // 2, 42), (w // 2 - 16, 32)
        ])
        # Glowing ocular sensor
        pygame.draw.circle(surf, COLOR_WHITE, (w // 2, 26), 5)
        pygame.draw.circle(surf, COLOR_NEON_CYAN, (w // 2, 26), 3)
        # Neon antennae
        pygame.draw.line(surf, COLOR_NEON_CYAN, (w // 2 - 10, 14), (w // 2 - 18, 2), 2)
        pygame.draw.line(surf, COLOR_NEON_CYAN, (w // 2 + 10, 14), (w // 2 + 18, 2), 2)
        return surf

    @staticmethod
    def create_enemy_tier2():
        """Tier 2: Cyber Glider (Vibrant Neon Pink/Magenta Interceptor - 62x46 px)."""
        w, h = 62, 46
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        # Swept delta wings
        hull = [
            (w // 2, h - 4),
            (w - 2, 12),
            (w - 14, 4),
            (w // 2, 18),
            (14, 4),
            (2, 12)
        ]
        pygame.draw.polygon(surf, (160, 0, 80), hull)
        # Bevel highlight
        pygame.draw.polygon(surf, COLOR_NEON_PINK, [
            (w // 2, h - 4), (w - 2, 12), (w // 2, 18)
        ])
        pygame.draw.polygon(surf, COLOR_HOT_MAGENTA, hull, width=2)
        # Twin glowing laser optics
        pygame.draw.rect(surf, COLOR_WHITE, (w // 2 - 10, 22, 6, 8), border_radius=2)
        pygame.draw.rect(surf, COLOR_WHITE, (w // 2 + 4, 22, 6, 8), border_radius=2)
        pygame.draw.rect(surf, COLOR_NEON_YELLOW, (w // 2 - 8, 24, 2, 4))
        pygame.draw.rect(surf, COLOR_NEON_YELLOW, (w // 2 + 6, 24, 2, 4))
        return surf

    @staticmethod
    def create_enemy_tier3():
        """Tier 3: Cyber Dreadnought (Amber / Gold Heavy Drone - 68x50 px)."""
        w, h = 68, 50
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        # Heavy hex chassis
        chassis = [
            (w // 2, h - 2),
            (w - 4, 30),
            (w - 8, 10),
            (w // 2 + 16, 4),
            (w // 2 - 16, 4),
            (8, 10),
            (4, 30)
        ]
        pygame.draw.polygon(surf, (120, 60, 0), chassis)
        pygame.draw.polygon(surf, COLOR_NEON_ORANGE, [
            (w // 2, h - 2), (w - 4, 30), (w - 8, 10), (w // 2, 14)
        ])
        pygame.draw.polygon(surf, COLOR_NEON_YELLOW, chassis, width=2)
        # Heavy center plasma core
        pygame.draw.ellipse(surf, (20, 15, 30), (w // 2 - 14, 16, 28, 20))
        pygame.draw.ellipse(surf, COLOR_NEON_YELLOW, (w // 2 - 10, 19, 20, 14))
        pygame.draw.ellipse(surf, COLOR_WHITE, (w // 2 - 5, 23, 10, 6))
        return surf

    @staticmethod
    def create_enemy_tier4_mech():
        """Tier 4: Apex Mech Destroyer (Boss Hostile introduced every 5 levels - 86x64 px)."""
        w, h = 86, 64
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        # Menacing heavy armored war-chassis
        armor = [
            (w // 2, h - 2),
            (w - 6, 38),
            (w - 2, 14),
            (w // 2 + 24, 4),
            (w // 2, 12),
            (w // 2 - 24, 4),
            (2, 14),
            (6, 38)
        ]
        pygame.draw.polygon(surf, (40, 10, 45), armor)
        pygame.draw.polygon(surf, (180, 20, 60), armor, width=3)

        # Heavy shoulder cannons
        pygame.draw.rect(surf, COLOR_CRIMSON, (6, 6, 12, 28), border_radius=2)
        pygame.draw.rect(surf, COLOR_CRIMSON, (w - 18, 6, 12, 28), border_radius=2)
        pygame.draw.circle(surf, COLOR_WHITE, (12, 34), 4)
        pygame.draw.circle(surf, COLOR_WHITE, (w - 12, 34), 4)

        # Central Mech Reactor (pulsing crimson/violet)
        pygame.draw.polygon(surf, COLOR_CRIMSON, [
            (w // 2, 18), (w // 2 + 16, 28), (w // 2, 42), (w // 2 - 16, 28)
        ])
        pygame.draw.circle(surf, COLOR_WHITE, (w // 2, 30), 6)

        # Neon highlights
        pygame.draw.line(surf, COLOR_HOT_MAGENTA, (18, 20), (w // 2, 28), 2)
        pygame.draw.line(surf, COLOR_HOT_MAGENTA, (w - 18, 20), (w // 2, 28), 2)
        return surf

    @staticmethod
    def create_powerup_sprite():
        """Nano Repair Matrix / Cyber Health Core (38x38 px)."""
        w, h = 38, 38
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        # Outer rotating diamond
        diamond = [(w // 2, 2), (w - 2, h // 2), (w // 2, h - 2), (2, h // 2)]
        pygame.draw.polygon(surf, (10, 40, 20), diamond)
        pygame.draw.polygon(surf, COLOR_NEON_GREEN, diamond, width=2)
        # Glowing inner cross / heart symbol
        cross_color = COLOR_WHITE
        # Vertical arm
        pygame.draw.rect(surf, COLOR_NEON_GREEN, (w // 2 - 4, 8, 8, 22), border_radius=2)
        pygame.draw.rect(surf, cross_color, (w // 2 - 2, 10, 4, 18))
        # Horizontal arm
        pygame.draw.rect(surf, COLOR_NEON_GREEN, (8, h // 2 - 4, 22, 8), border_radius=2)
        pygame.draw.rect(surf, cross_color, (10, h // 2 - 2, 18, 4))
        return surf


# ---------------------------------------------------------------------------
# PARTICLES & VISUAL EFFECTS
# ---------------------------------------------------------------------------
class Particle:
    def __init__(self, x, y, vx, vy, color, size, lifetime, decay=True):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.decay = decay

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.lifetime -= dt
        if self.decay:
            self.size = max(0.5, self.size * (1.0 - 0.7 * (dt / self.max_lifetime)))
        return self.lifetime > 0

    def draw(self, surface):
        if self.lifetime <= 0:
            return
        alpha = int(255 * max(0.0, self.lifetime / self.max_lifetime))
        r, g, b = self.color[:3]
        s = pygame.Surface((int(self.size * 2 + 2), int(self.size * 2 + 2)), pygame.SRCALPHA)
        pygame.draw.circle(s, (r, g, b, alpha), (int(self.size + 1), int(self.size + 1)), int(self.size))
        surface.blit(s, (int(self.x - self.size), int(self.y - self.size)))


class FloatingText:
    def __init__(self, text, x, y, color, font, lifetime=1.0):
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.font = font
        self.lifetime = lifetime
        self.max_lifetime = lifetime

    def update(self, dt):
        self.y -= 45.0 * dt
        self.lifetime -= dt
        return self.lifetime > 0

    def draw(self, surface):
        alpha = int(255 * max(0.0, self.lifetime / self.max_lifetime))
        txt_surf = self.font.render(self.text, True, self.color)
        txt_surf.set_alpha(alpha)
        rect = txt_surf.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(txt_surf, rect)


class ParticleManager:
    def __init__(self):
        self.particles = []
        self.floating_texts = []

    def add_explosion(self, x, y, color_palette, count=24):
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(60, 420)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            col = random.choice(color_palette)
            size = random.uniform(2.5, 6.0)
            life = random.uniform(0.35, 0.85)
            self.particles.append(Particle(x, y, vx, vy, col, size, life))

    def add_thruster_particle(self, x, y):
        vx = random.uniform(-20, 20)
        vy = random.uniform(80, 240)
        col = random.choice([COLOR_NEON_CYAN, COLOR_PURPLE_LIGHT, COLOR_WHITE, COLOR_HOT_MAGENTA])
        size = random.uniform(2.0, 4.5)
        life = random.uniform(0.12, 0.28)
        self.particles.append(Particle(x, y, vx, vy, col, size, life))

    def add_floating_text(self, text, x, y, color, font):
        self.floating_texts.append(FloatingText(text, x, y, color, font))

    def update(self, dt):
        self.particles = [p for p in self.particles if p.update(dt)]
        self.floating_texts = [ft for ft in self.floating_texts if ft.update(dt)]

    def draw(self, surface):
        for p in self.particles:
            p.draw(surface)
        for ft in self.floating_texts:
            ft.draw(surface)


# ---------------------------------------------------------------------------
# CYBERPUNK BACKGROUND SYSTEM
# ---------------------------------------------------------------------------
class CyberpunkBackground:
    """Multi-layered animated background: Starfield, Cityline, and 3D Synthwave Grid."""
    def __init__(self):
        # Starfield
        self.stars = []
        for _ in range(130):
            self.stars.append({
                'x': random.uniform(0, VIRTUAL_WIDTH),
                'y': random.uniform(0, VIRTUAL_HEIGHT),
                'speed': random.uniform(25, 95),
                'size': random.uniform(1.2, 3.2),
                'color': random.choice([COLOR_WHITE, COLOR_NEON_CYAN, COLOR_PURPLE_LIGHT, COLOR_HOT_MAGENTA])
            })

        # Procedural City Skyline
        self.buildings = []
        x_pos = -20
        while x_pos < VIRTUAL_WIDTH + 60:
            bw = random.randint(55, 130)
            bh = random.randint(180, 380)
            windows = []
            for wy in range(15, bh - 20, 22):
                for wx in range(10, bw - 10, 18):
                    if random.random() < 0.45:
                        w_col = random.choice([COLOR_NEON_CYAN, COLOR_NEON_PINK, COLOR_NEON_YELLOW, (80, 40, 120)])
                        windows.append((wx, wy, w_col))
            has_antenna = random.random() < 0.55
            self.buildings.append({
                'x': x_pos,
                'w': bw,
                'h': bh,
                'windows': windows,
                'antenna': has_antenna
            })
            x_pos += bw - random.randint(4, 15)

        # 3D Synthwave Grid parameters
        self.horizon_y = 740
        self.grid_offset = 0.0
        self.grid_speed = 130.0  # pixels / second

    def update(self, dt):
        # Update stars
        for s in self.stars:
            s['y'] += s['speed'] * dt
            if s['y'] > VIRTUAL_HEIGHT:
                s['y'] = 0
                s['x'] = random.uniform(0, VIRTUAL_WIDTH)

        # Update synthwave grid scroll
        self.grid_offset = (self.grid_offset + self.grid_speed * dt) % 40.0

    def draw(self, surface, time_val):
        # Sky gradient: dark cosmic navy to neon horizon violet
        surface.fill(COLOR_BG_DARK)

        # Draw deep horizon gradient
        horizon_rect = pygame.Rect(0, self.horizon_y - 280, VIRTUAL_WIDTH, 280)
        grad_surf = pygame.Surface((VIRTUAL_WIDTH, 280), pygame.SRCALPHA)
        for i in range(280):
            ratio = i / 280.0
            alpha = int(140 * (ratio ** 2))
            c = (45, 10, 80, alpha)
            pygame.draw.line(grad_surf, c, (0, i), (VIRTUAL_WIDTH, i))
        surface.blit(grad_surf, (0, self.horizon_y - 280))

        # Synthwave Sun on the horizon
        sun_center = (VIRTUAL_WIDTH // 2, self.horizon_y - 40)
        sun_radius = 160
        sun_surf = pygame.Surface((sun_radius * 2, sun_radius * 2), pygame.SRCALPHA)
        for r in range(sun_radius, 0, -2):
            val = r / sun_radius
            col = (
                int(255),
                int(30 + 190 * (1.0 - val)),
                int(120 * (1.0 - val)),
                240
            )
            pygame.draw.circle(sun_surf, col, (sun_radius, sun_radius), r)
        # Horizontal sun slice stripes
        for sy in range(sun_radius, sun_radius * 2, 14):
            slice_h = int(2 + (sy - sun_radius) * 0.16)
            pygame.draw.rect(sun_surf, (0, 0, 0, 0), (0, sy, sun_radius * 2, slice_h))
        surface.blit(sun_surf, (sun_center[0] - sun_radius, sun_center[1] - sun_radius))

        # Draw Stars
        for s in self.stars:
            # Twinkle modulation
            alpha = int(180 + 75 * math.sin(time_val * 4.0 + s['x']))
            r, g, b = s['color'][:3]
            pygame.draw.circle(surface, (r, g, b), (int(s['x']), int(s['y'])), max(1, int(s['size'])))

        # Draw City Skyline Silhouette
        skyline_base_y = self.horizon_y
        for b in self.buildings:
            bx, bw, bh = b['x'], b['w'], b['h']
            by = skyline_base_y - bh
            # Building body
            pygame.draw.rect(surface, (14, 10, 28), (bx, by, bw, bh))
            # Neon roof rim
            pygame.draw.line(surface, COLOR_NEON_PINK, (bx, by), (bx + bw, by), 2)
            # Antenna
            if b['antenna']:
                ant_x = bx + bw // 2
                ant_top = by - 36
                pygame.draw.line(surface, (80, 50, 120), (ant_x, by), (ant_x, ant_top), 2)
                # Blinking beacon
                if int(time_val * 3) % 2 == 0:
                    pygame.draw.circle(surface, COLOR_CRIMSON, (ant_x, ant_top), 3)
            # Windows
            for wx, wy, wcol in b['windows']:
                pygame.draw.rect(surface, wcol, (bx + wx, by + wy, 5, 8))

        # Horizon Neon Laser Line
        pygame.draw.line(surface, COLOR_HORIZON_GLOW, (0, self.horizon_y), (VIRTUAL_WIDTH, self.horizon_y), 4)

        # 3D Synthwave Perspective Grid
        grid_surf = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT - self.horizon_y), pygame.SRCALPHA)
        grid_h = VIRTUAL_HEIGHT - self.horizon_y

        # Perspective Horizontal Lines
        num_h_lines = 16
        for i in range(num_h_lines):
            t = (i + (self.grid_offset / 40.0)) / num_h_lines
            # Non-linear quadratic perspective spacing
            y_rel = int((t ** 2.2) * grid_h)
            if y_rel >= grid_h:
                continue
            alpha = int(255 * (t ** 1.3))
            c = (COLOR_GRID_NEON[0], COLOR_GRID_NEON[1], COLOR_GRID_NEON[2], alpha)
            pygame.draw.line(grid_surf, c, (0, y_rel), (VIRTUAL_WIDTH, y_rel), 2)

        # Vanishing-point radiating vertical perspective lines
        center_x = VIRTUAL_WIDTH // 2
        for angle_step in range(-14, 15):
            x_bottom = center_x + angle_step * 140
            t_edge = abs(angle_step) / 14.0
            alpha = int(180 * (1.0 - t_edge * 0.4))
            c = (COLOR_NEON_CYAN[0], COLOR_NEON_CYAN[1], COLOR_NEON_CYAN[2], alpha)
            pygame.draw.line(grid_surf, c, (center_x, 0), (x_bottom, grid_h), 2)

        surface.blit(grid_surf, (0, self.horizon_y))

        # Defense Perimeter Warning Line (near bottom)
        pulse = 0.5 + 0.5 * math.sin(time_val * 6.0)
        dash_len = 30
        dash_gap = 20
        line_y = PERIMETER_Y
        for dx in range(40, VIRTUAL_WIDTH - 40, dash_len + dash_gap):
            c_alpha = int(140 + 115 * pulse)
            c = (COLOR_CRIMSON[0], COLOR_CRIMSON[1], COLOR_CRIMSON[2], c_alpha)
            line_surf = pygame.Surface((dash_len, 3), pygame.SRCALPHA)
            line_surf.fill(c)
            surface.blit(line_surf, (dx, line_y))


# ---------------------------------------------------------------------------
# GAME ENTITIES
# ---------------------------------------------------------------------------
class Bullet:
    def __init__(self, x, y, vy, is_player, color, damage=1):
        self.x = x
        self.y = y
        self.vy = vy
        self.is_player = is_player
        self.color = color
        self.damage = damage
        self.width = 6 if is_player else 8
        self.height = 22 if is_player else 18

    def update(self, dt):
        self.y += self.vy * dt

    def get_rect(self):
        return pygame.Rect(
            int(self.x - self.width // 2),
            int(self.y - self.height // 2),
            self.width,
            self.height
        )

    def draw(self, surface):
        rect = self.get_rect()
        # Glowing inner core and outer aura
        aura_rect = rect.inflate(8, 8)
        aura = pygame.Surface(aura_rect.size, pygame.SRCALPHA)
        r, g, b = self.color
        pygame.draw.ellipse(aura, (r, g, b, 90), aura.get_rect())
        surface.blit(aura, aura_rect.topleft)

        # Solid bolt
        pygame.draw.rect(surface, self.color, rect, border_radius=3)
        # Inner white laser beam
        inner = rect.inflate(-2, -6)
        if inner.width > 0 and inner.height > 0:
            pygame.draw.rect(surface, COLOR_WHITE, inner, border_radius=2)


class PowerUp:
    def __init__(self, x, y, sprite):
        self.x = x
        self.y = y
        self.sprite = sprite
        self.vy = 160.0
        self.width = sprite.get_width()
        self.height = sprite.get_height()
        self.angle = 0.0

    def update(self, dt):
        self.y += self.vy * dt
        self.angle += 3.0 * dt
        self.x += math.sin(self.angle * 2.0) * 45.0 * dt

    def get_rect(self):
        return pygame.Rect(
            int(self.x - self.width // 2),
            int(self.y - self.height // 2),
            self.width,
            self.height
        )

    def draw(self, surface):
        rect = self.get_rect()
        # Pulsing green glow halo
        glow = pygame.Surface((self.width + 16, self.height + 16), pygame.SRCALPHA)
        pygame.draw.circle(
            glow, (57, 255, 20, 75),
            ((self.width + 16) // 2, (self.height + 16) // 2),
            (self.width + 12) // 2
        )
        surface.blit(glow, (rect.x - 8, rect.y - 8))
        surface.blit(self.sprite, rect.topleft)


class Player:
    def __init__(self, sprite, snd_mgr, particle_mgr):
        self.sprite = sprite
        self.snd_mgr = snd_mgr
        self.particle_mgr = particle_mgr
        self.width = sprite.get_width()
        self.height = sprite.get_height()
        self.reset_position()

        self.lives = MAX_LIVES
        self.fire_timer = 0.0
        self.invulnerable_timer = 0.0
        self.thruster_timer = 0.0

    def reset_position(self):
        self.x = VIRTUAL_WIDTH // 2
        self.y = 980.0

    def update(self, dt, keys, bullets):
        # Movement
        dx = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += 1.0

        self.x += dx * PLAYER_SPEED * dt
        # Clamp to virtual screen boundaries with safety margin
        margin = self.width // 2 + 30
        self.x = max(margin, min(VIRTUAL_WIDTH - margin, self.x))

        # Animated Thruster Particle Emission
        self.thruster_timer += dt
        if self.thruster_timer >= 0.025:
            self.thruster_timer = 0.0
            # Dual exhausts
            self.particle_mgr.add_thruster_particle(self.x - 14, self.y + 24)
            self.particle_mgr.add_thruster_particle(self.x + 14, self.y + 24)

        # Firing
        self.fire_timer = max(0.0, self.fire_timer - dt)
        if keys[pygame.K_SPACE] and self.fire_timer <= 0.0:
            self.shoot(bullets)

        # Invulnerability timer countdown
        if self.invulnerable_timer > 0.0:
            self.invulnerable_timer = max(0.0, self.invulnerable_timer - dt)

    def shoot(self, bullets):
        self.fire_timer = PLAYER_FIRE_COOLDOWN
        # Dual plasma cannons from left and right wings
        left_cannon_x = self.x - 28
        right_cannon_x = self.x + 28
        cannon_y = self.y - 10
        bullets.append(Bullet(left_cannon_x, cannon_y, -BULLET_SPEED, is_player=True, color=COLOR_NEON_CYAN))
        bullets.append(Bullet(right_cannon_x, cannon_y, -BULLET_SPEED, is_player=True, color=COLOR_NEON_CYAN))
        self.snd_mgr.play('laser')

    def hit(self):
        if self.invulnerable_timer > 0.0:
            return False
        self.lives -= 1
        self.invulnerable_timer = 1.8  # 1.8s shield recovery
        self.snd_mgr.play('hit')
        self.particle_mgr.add_explosion(self.x, self.y, [COLOR_CRIMSON, COLOR_NEON_PINK, COLOR_WHITE], count=30)
        return True

    def heal(self):
        if self.lives < MAX_LIVES:
            self.lives += 1
            return True
        return False

    def get_rect(self):
        # Slightly tighter hitbox than visual sprite for fair arcade feel
        hit_w = self.width * 0.72
        hit_h = self.height * 0.68
        return pygame.Rect(
            int(self.x - hit_w // 2),
            int(self.y - hit_h // 2),
            int(hit_w),
            int(hit_h)
        )

    def draw(self, surface):
        # Invulnerability flicker
        if self.invulnerable_timer > 0.0:
            if int(self.invulnerable_timer * 16) % 2 == 0:
                # Render shield bubble aura
                shield_surf = pygame.Surface((self.width + 24, self.height + 24), pygame.SRCALPHA)
                pygame.draw.ellipse(shield_surf, (0, 240, 255, 120), shield_surf.get_rect(), width=3)
                surface.blit(shield_surf, (int(self.x - (self.width + 24) // 2), int(self.y - (self.height + 24) // 2)))

        rect = self.sprite.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(self.sprite, rect.topleft)


class Enemy:
    def __init__(self, x, y, tier, sprite, health=1):
        self.x = x
        self.y = y
        self.tier = tier
        self.sprite = sprite
        self.max_health = health
        self.health = health
        self.width = sprite.get_width()
        self.height = sprite.get_height()
        self.score_value = POINTS_PER_KILL
        self.hit_flash_timer = 0.0

    def update(self, dt):
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

    def get_rect(self):
        hit_w = self.width * 0.8
        hit_h = self.height * 0.8
        return pygame.Rect(
            int(self.x - hit_w // 2),
            int(self.y - hit_h // 2),
            int(hit_w),
            int(hit_h)
        )

    def hit(self, damage=1):
        self.health -= damage
        self.hit_flash_timer = 0.12
        return self.health <= 0

    def draw(self, surface):
        rect = self.sprite.get_rect(center=(int(self.x), int(self.y)))
        if self.hit_flash_timer > 0.0:
            # White hit flash silhouette
            flash_surf = self.sprite.copy()
            flash_surf.fill((255, 255, 255, 220), special_flags=pygame.BLEND_RGBA_ADD)
            surface.blit(flash_surf, rect.topleft)
        else:
            surface.blit(self.sprite, rect.topleft)

        # Health bar for multi-hit Apex Mechs (Tier 4)
        if self.max_health > 1:
            bar_w = 48
            bar_h = 5
            bx = int(self.x - bar_w // 2)
            by = int(self.y - self.height // 2 - 9)
            pygame.draw.rect(surface, (40, 10, 20), (bx, by, bar_w, bar_h))
            ratio = max(0.0, self.health / self.max_health)
            pygame.draw.rect(surface, COLOR_NEON_GREEN if ratio > 0.4 else COLOR_CRIMSON, (bx, by, int(bar_w * ratio), bar_h))
            pygame.draw.rect(surface, COLOR_WHITE, (bx, by, bar_w, bar_h), width=1)


class EnemyFleet:
    """Manages the enemy formation, rhythmic descent, shooting, and level scaling."""
    def __init__(self, level, sprites, snd_mgr, particle_mgr):
        self.level = level
        self.sprites = sprites
        self.snd_mgr = snd_mgr
        self.particle_mgr = particle_mgr
        self.enemies = []

        # Formation movement physics
        # Base horizontal speed scales with level
        self.base_speed = 90.0 + (level - 1) * 16.0
        self.dir_x = 1.0  # 1 = moving right, -1 = moving left
        self.step_down_amount = 26.0
        self.continuous_down_speed = 3.5 + min(12.0, (level - 1) * 1.2)

        # Shooting interval decreases as level increases (more frequent shots)
        self.shoot_cooldown_min = max(0.35, 1.35 * (0.88 ** (level - 1)))
        self.shoot_cooldown_max = max(0.70, 2.50 * (0.88 ** (level - 1)))
        self.shoot_timer = random.uniform(self.shoot_cooldown_min, self.shoot_cooldown_max)

        self._spawn_fleet()

    def _spawn_fleet(self):
        self.enemies.clear()
        cols = 10
        # Determine number of rows and composition
        # Every 5 levels (Level 5, 10, 15...): significantly harder, introducing Apex Mechs!
        is_boss_milestone = (self.level % 5 == 0)

        rows = 5
        start_x = 280
        spacing_x = 145
        start_y = 140
        spacing_y = 66

        for r in range(rows):
            for c in range(cols):
                ex = start_x + c * spacing_x
                ey = start_y + r * spacing_y

                if is_boss_milestone and r == 0:
                    # Special Apex Mech Destroyer on top row for level 5, 10, 15...
                    # Heavy mech with 3 HP that fires deadly twin laser bursts
                    self.enemies.append(Enemy(ex, ey, tier=4, sprite=self.sprites['tier4'], health=3))
                elif r == 0:
                    # Heavy Amber Carrier (Tier 3)
                    self.enemies.append(Enemy(ex, ey, tier=3, sprite=self.sprites['tier3'], health=1))
                elif r in (1, 2):
                    # Cyber Glider (Tier 2)
                    self.enemies.append(Enemy(ex, ey, tier=2, sprite=self.sprites['tier2'], health=1))
                else:
                    # Byte Bug (Tier 1)
                    self.enemies.append(Enemy(ex, ey, tier=1, sprite=self.sprites['tier1'], health=1))

    def update(self, dt, enemy_bullets):
        if not self.enemies:
            return

        # Acceleration factor as fleet shrinks (classic Space Invaders speedup)
        # 50 enemies at start; as count drops to 1, speed increases up to 2.4x
        remaining_ratio = len(self.enemies) / 50.0
        speed_mult = 1.0 + (1.0 - remaining_ratio) * 1.4
        curr_speed = self.base_speed * speed_mult

        # Check horizontal limits
        min_x = min(e.x - e.width // 2 for e in self.enemies)
        max_x = max(e.x + e.width // 2 for e in self.enemies)

        left_boundary = 70
        right_boundary = VIRTUAL_WIDTH - 70

        step_down = False
        if self.dir_x > 0 and max_x >= right_boundary:
            self.dir_x = -1.0
            step_down = True
        elif self.dir_x < 0 and min_x <= left_boundary:
            self.dir_x = 1.0
            step_down = True

        # Move enemies
        for e in self.enemies:
            e.x += self.dir_x * curr_speed * dt
            # Slow steady downward drift
            e.y += self.continuous_down_speed * dt
            if step_down:
                e.y += self.step_down_amount
            e.update(dt)

        # Enemy Shooting Logic (Random bottom-most or random enemies shoot at random times)
        self.shoot_timer -= dt
        if self.shoot_timer <= 0.0:
            self.shoot_timer = random.uniform(self.shoot_cooldown_min, self.shoot_cooldown_max) / speed_mult
            self._enemy_fire(enemy_bullets)

    def _enemy_fire(self, enemy_bullets):
        if not self.enemies:
            return

        # Group enemies by column to pick shooters with clear line of fire (or shooters overall)
        columns = {}
        for e in self.enemies:
            col_idx = round(e.x / 145.0)
            if col_idx not in columns or e.y > columns[col_idx].y:
                columns[col_idx] = e

        candidate_shooters = list(columns.values())
        if candidate_shooters:
            shooter = random.choice(candidate_shooters)
            bullet_col = COLOR_CRIMSON if shooter.tier >= 3 else COLOR_HOT_MAGENTA
            b_speed = ENEMY_BULLET_SPEED + min(180.0, (self.level - 1) * 20.0)

            if shooter.tier == 4:
                # Apex Mech fires dual beam bursts
                enemy_bullets.append(Bullet(shooter.x - 18, shooter.y + 25, b_speed, is_player=False, color=COLOR_CRIMSON))
                enemy_bullets.append(Bullet(shooter.x + 18, shooter.y + 25, b_speed, is_player=False, color=COLOR_CRIMSON))
            else:
                enemy_bullets.append(Bullet(shooter.x, shooter.y + 20, b_speed, is_player=False, color=bullet_col))

            self.snd_mgr.play('enemy_laser')

    def check_breach(self):
        """Returns True if any enemy has reached or crossed the defense perimeter."""
        for e in self.enemies:
            if (e.y + e.height // 2) >= PERIMETER_Y:
                return True
        return False

    def draw(self, surface):
        for e in self.enemies:
            e.draw(surface)


# ---------------------------------------------------------------------------
# MAIN GAME CONTROLLER & STATE MACHINE
# ---------------------------------------------------------------------------
class CyberInvadersGame:
    def __init__(self):
        pygame.init()
        pygame.font.init()
        pygame.display.set_caption("CYBER INVADERS 2099 // NEON PROTOCOL")

        # Monitor-resilient display setup (Universal Aspect Ratio Scaler)
        # Attempt hardware scaled display mode
        try:
            self.screen = pygame.display.set_mode((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.RESIZABLE | pygame.SCALED)
        except Exception:
            self.screen = pygame.display.set_mode((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.RESIZABLE)

        # Virtual game canvas strictly fixed at 1920x1080
        self.canvas = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))

        # Precision system clock for smooth FPS control
        self.clock = pygame.time.Clock()

        # Audio, Particles, and Graphics
        self.snd_mgr = SoundManager()
        self.particle_mgr = ParticleManager()
        self.bg = CyberpunkBackground()

        # Procedural Sprites
        self.sprites = {
            'player': GfxHelper.create_player_sprite(),
            'tier1': GfxHelper.create_enemy_tier1(),
            'tier2': GfxHelper.create_enemy_tier2(),
            'tier3': GfxHelper.create_enemy_tier3(),
            'tier4': GfxHelper.create_enemy_tier4_mech(),
            'powerup': GfxHelper.create_powerup_sprite(),
        }

        # Fonts (Monospace Cyberpunk aesthetic)
        sys_font_names = "dejavusansmono,ubuntumono,consolas,liberationmono,couriernew"
        self.font_title = pygame.font.SysFont(sys_font_names, 76, bold=True)
        self.font_subtitle = pygame.font.SysFont(sys_font_names, 28, bold=True)
        self.font_hud = pygame.font.SysFont(sys_font_names, 36, bold=True)
        self.font_hud_small = pygame.font.SysFont(sys_font_names, 22, bold=True)
        self.font_popup = pygame.font.SysFont(sys_font_names, 24, bold=True)

        # Game State Machine
        # States: 'WELCOME', 'PLAYING', 'GAME_OVER'
        self.state = 'WELCOME'

        # Global Session Metrics
        self.score = 0
        self.high_score = 0
        self.level = 1
        self.kills = 0
        self.total_time = 0.0

        # Entities
        self.player = Player(self.sprites['player'], self.snd_mgr, self.particle_mgr)
        self.fleet = None
        self.player_bullets = []
        self.enemy_bullets = []
        self.powerups = []

        # Level transition banner timer
        self.level_banner_timer = 0.0

        # Game Over cause: 'LIVES_DEPLETED' or 'PERIMETER_BREACHED'
        self.game_over_reason = ''

    def start_new_game(self):
        self.score = 0
        self.level = 1
        self.kills = 0
        self.player.lives = MAX_LIVES
        self.player.reset_position()
        self.player_bullets.clear()
        self.enemy_bullets.clear()
        self.powerups.clear()
        self.particle_mgr.particles.clear()
        self.particle_mgr.floating_texts.clear()
        self.fleet = EnemyFleet(self.level, self.sprites, self.snd_mgr, self.particle_mgr)
        self.level_banner_timer = 2.5
        self.state = 'PLAYING'

    def advance_next_level(self):
        """Advances to the next level. Note: Player lives DO NOT reset between levels!"""
        self.level += 1
        self.player_bullets.clear()
        self.enemy_bullets.clear()
        self.powerups.clear()
        self.fleet = EnemyFleet(self.level, self.sprites, self.snd_mgr, self.particle_mgr)
        self.level_banner_timer = 3.0
        self.snd_mgr.play('powerup')
        # Visual level announcement
        msg = f"SECTOR {self.level} // INCOMING ENEMY FORMATION"
        if self.level % 5 == 0:
            msg = f"THREAT LEVEL CRITICAL: SECTOR {self.level} APEX MECH DETECTED!"
        self.particle_mgr.add_floating_text(msg, VIRTUAL_WIDTH // 2, 450, COLOR_NEON_YELLOW, self.font_hud)

    def trigger_game_over(self, reason):
        self.state = 'GAME_OVER'
        self.game_over_reason = reason
        self.snd_mgr.play('gameover')
        if self.score > self.high_score:
            self.high_score = self.score

    # -----------------------------------------------------------------------
    # EVENT HANDLING
    # -----------------------------------------------------------------------
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if self.state == 'WELCOME':
                    # Any key press on welcome screen starts the game!
                    self.start_new_game()

                elif self.state == 'PLAYING':
                    if event.key == pygame.K_ESCAPE:
                        # Pause or exit to welcome
                        self.state = 'WELCOME'

                elif self.state == 'GAME_OVER':
                    # Option to play again or exit
                    if event.key in (pygame.K_SPACE, pygame.K_r, pygame.K_RETURN):
                        self.start_new_game()
                    elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                        return False

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Support mouse button clicks on end game screen
                if self.state == 'WELCOME':
                    self.start_new_game()
                elif self.state == 'GAME_OVER':
                    # Check button collision using virtual mouse coords
                    mx, my = self._get_virtual_mouse_pos(event.pos)
                    btn_replay = pygame.Rect(VIRTUAL_WIDTH // 2 - 320, 780, 280, 65)
                    btn_exit = pygame.Rect(VIRTUAL_WIDTH // 2 + 40, 780, 280, 65)
                    if btn_replay.collidepoint(mx, my):
                        self.start_new_game()
                    elif btn_exit.collidepoint(mx, my):
                        return False

        return True

    def _get_virtual_mouse_pos(self, real_pos):
        win_w, win_h = self.screen.get_size()
        scale = min(win_w / VIRTUAL_WIDTH, win_h / VIRTUAL_HEIGHT)
        scaled_w = int(VIRTUAL_WIDTH * scale)
        scaled_h = int(VIRTUAL_HEIGHT * scale)
        offset_x = (win_w - scaled_w) // 2
        offset_y = (win_h - scaled_h) // 2

        vx = (real_pos[0] - offset_x) / scale
        vy = (real_pos[1] - offset_y) / scale
        return vx, vy

    # -----------------------------------------------------------------------
    # GAMEPLAY UPDATE LOOP
    # -----------------------------------------------------------------------
    def update(self, dt):
        self.total_time += dt
        self.bg.update(dt)
        self.particle_mgr.update(dt)

        if self.state != 'PLAYING':
            return

        if self.level_banner_timer > 0.0:
            self.level_banner_timer = max(0.0, self.level_banner_timer - dt)

        keys = pygame.key.get_pressed()
        self.player.update(dt, keys, self.player_bullets)

        # Update Fleet
        self.fleet.update(dt, self.enemy_bullets)

        # Check Perimeter Breach (Requirement 4: If any enemy reaches the bottom, player loses!)
        if self.fleet.check_breach():
            self.particle_mgr.add_explosion(VIRTUAL_WIDTH // 2, PERIMETER_Y, [COLOR_CRIMSON, COLOR_WHITE], count=40)
            self.trigger_game_over('PERIMETER_BREACHED')
            return

        # Update Player Bullets
        for b in self.player_bullets[:]:
            b.update(dt)
            if b.y < -30:
                self.player_bullets.remove(b)
                continue

            # Collision with enemies
            b_rect = b.get_rect()
            hit_enemy = None
            for e in self.fleet.enemies:
                if b_rect.colliderect(e.get_rect()):
                    hit_enemy = e
                    break

            if hit_enemy:
                if b in self.player_bullets:
                    self.player_bullets.remove(b)

                killed = hit_enemy.hit(b.damage)
                if killed:
                    # Score reward: Requirement 5 & 6 (Every kill earns 100 points)
                    self.score += hit_enemy.score_value
                    self.kills += 1
                    self.fleet.enemies.remove(hit_enemy)

                    # Explosion effect
                    col_palette = [COLOR_NEON_CYAN, COLOR_NEON_PINK, COLOR_WHITE]
                    if hit_enemy.tier == 3:
                        col_palette = [COLOR_NEON_YELLOW, COLOR_NEON_ORANGE, COLOR_WHITE]
                    elif hit_enemy.tier == 4:
                        col_palette = [COLOR_CRIMSON, COLOR_PURPLE_LIGHT, COLOR_WHITE]

                    self.particle_mgr.add_explosion(hit_enemy.x, hit_enemy.y, col_palette, count=28)
                    self.particle_mgr.add_floating_text(f"+{hit_enemy.score_value}", hit_enemy.x, hit_enemy.y - 12, COLOR_NEON_YELLOW, self.font_popup)
                    self.snd_mgr.play('explosion')

                    # Chance to drop Health PowerUp (Requirement 3: powerups can be earned which restore health)
                    if random.random() < POWERUP_DROP_CHANCE:
                        self.powerups.append(PowerUp(hit_enemy.x, hit_enemy.y, self.sprites['powerup']))
                else:
                    # Enemy damaged but not destroyed (Apex Mech)
                    self.snd_mgr.play('shield')
                    self.particle_mgr.add_explosion(hit_enemy.x, hit_enemy.y, [COLOR_CRIMSON, COLOR_WHITE], count=8)

        # Update Enemy Bullets
        player_rect = self.player.get_rect()
        for eb in self.enemy_bullets[:]:
            eb.update(dt)
            if eb.y > VIRTUAL_HEIGHT + 30:
                self.enemy_bullets.remove(eb)
                continue

            # Collision with Player
            if eb.get_rect().colliderect(player_rect):
                self.enemy_bullets.remove(eb)
                damaged = self.player.hit()
                if damaged:
                    if self.player.lives <= 0:
                        self.trigger_game_over('LIVES_DEPLETED')
                        return

        # Update PowerUps
        for p in self.powerups[:]:
            p.update(dt)
            if p.y > VIRTUAL_HEIGHT + 40:
                self.powerups.remove(p)
                continue

            # Check collection by player
            if p.get_rect().colliderect(player_rect):
                self.powerups.remove(p)
                healed = self.player.heal()
                self.snd_mgr.play('powerup')
                if healed:
                    self.particle_mgr.add_floating_text("+1 NANO INTEGRITY CORE!", self.player.x, self.player.y - 45, COLOR_NEON_GREEN, self.font_hud_small)
                else:
                    # Already at 3 lives: grant bonus points
                    self.score += 250
                    self.particle_mgr.add_floating_text("OVERCHARGE +250 PTS", self.player.x, self.player.y - 45, COLOR_NEON_CYAN, self.font_hud_small)
                self.particle_mgr.add_explosion(p.x, p.y, [COLOR_NEON_GREEN, COLOR_WHITE], count=20)

        # Check Level Clear
        if len(self.fleet.enemies) == 0:
            self.advance_next_level()

    # -----------------------------------------------------------------------
    # RENDERING METHODS
    # -----------------------------------------------------------------------
    def render_hud(self):
        """Displays cyberpunk telemetry, Lives, Wave, and Top-Right Score Counter."""
        # Top-Right Total Score Box (Requirement 5 & 6)
        score_str = f"{self.score:06d}"
        score_surf = self.font_hud.render(score_str, True, COLOR_NEON_CYAN)
        label_surf = self.font_hud_small.render("SCORE // TELEMETRY", True, COLOR_OFFWHITE)

        box_w = 340
        box_h = 75
        box_x = VIRTUAL_WIDTH - box_w - 40
        box_y = 30

        # Cyber HUD frame
        hud_bg = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        hud_bg.fill((10, 8, 25, 200))
        pygame.draw.rect(hud_bg, COLOR_NEON_CYAN, hud_bg.get_rect(), width=2, border_radius=4)
        # Tech corner accents
        pygame.draw.line(hud_bg, COLOR_WHITE, (0, 0), (14, 0), 3)
        pygame.draw.line(hud_bg, COLOR_WHITE, (0, 0), (0, 14), 3)
        pygame.draw.line(hud_bg, COLOR_WHITE, (box_w - 1, 0), (box_w - 15, 0), 3)
        pygame.draw.line(hud_bg, COLOR_WHITE, (box_w - 1, 0), (box_w - 1, 14), 3)
        self.canvas.blit(hud_bg, (box_x, box_y))

        self.canvas.blit(label_surf, (box_x + 16, box_y + 8))
        self.canvas.blit(score_surf, (box_x + 16, box_y + 30))

        # Top-Left Player Status: LIVES & LEVEL
        left_box_w = 400
        left_box_h = 75
        left_box_x = 40
        left_box_y = 30

        l_hud_bg = pygame.Surface((left_box_w, left_box_h), pygame.SRCALPHA)
        l_hud_bg.fill((10, 8, 25, 200))
        pygame.draw.rect(l_hud_bg, COLOR_PURPLE_HULL, l_hud_bg.get_rect(), width=2, border_radius=4)
        # Tech corner accents
        pygame.draw.line(l_hud_bg, COLOR_WHITE, (0, 0), (14, 0), 3)
        pygame.draw.line(l_hud_bg, COLOR_WHITE, (0, 0), (0, 14), 3)
        self.canvas.blit(l_hud_bg, (left_box_x, left_box_y))

        level_str = f"SECTOR {self.level:02d}"
        if self.level % 5 == 0:
            level_str += " [APEX THREAT]"
        level_surf = self.font_hud_small.render(level_str, True, COLOR_NEON_YELLOW if self.level % 5 == 0 else COLOR_OFFWHITE)
        self.canvas.blit(level_surf, (left_box_x + 16, left_box_y + 8))

        # 3 Lives Indicator: Holographic energy cores / mini purple spaceships
        lives_lbl = self.font_hud_small.render("VESSEL INTEGRITY:", True, COLOR_OFFWHITE)
        self.canvas.blit(lives_lbl, (left_box_x + 16, left_box_y + 40))

        # Render 3 battery / core nodes
        for i in range(MAX_LIVES):
            cx = left_box_x + 220 + i * 54
            cy = left_box_y + 36
            if i < self.player.lives:
                # Active core (Neon Purple & Cyan)
                pygame.draw.rect(self.canvas, COLOR_PURPLE_HULL, (cx, cy, 44, 22), border_radius=3)
                pygame.draw.rect(self.canvas, COLOR_NEON_CYAN, (cx, cy, 44, 22), width=2, border_radius=3)
                pygame.draw.rect(self.canvas, COLOR_WHITE, (cx + 10, cy + 5, 24, 12), border_radius=2)
            else:
                # Depleted core (faded crimson)
                pygame.draw.rect(self.canvas, (40, 10, 18), (cx, cy, 44, 22), border_radius=3)
                pygame.draw.rect(self.canvas, (100, 20, 30), (cx, cy, 44, 22), width=1, border_radius=3)

        # Defense Perimeter Alert Tag (near bottom)
        perim_tag = self.font_hud_small.render("▼ DEFENSE PERIMETER LOCK // SECTOR ZERO LINE ▼", True, (190, 40, 60))
        self.canvas.blit(perim_tag, (VIRTUAL_WIDTH // 2 - perim_tag.get_width() // 2, PERIMETER_Y + 12))

    def render_welcome_screen(self):
        """Requirement 1: Colourful cyberpunk welcome screen with 2D foreground art waiting for key press."""
        # Background
        self.bg.draw(self.canvas, self.total_time)

        # Foreground 2D Cyberpunk Art: Tech Grid HUD & Hologram Schematic Box
        fg_w, fg_h = 1300, 680
        fg_x = (VIRTUAL_WIDTH - fg_w) // 2
        fg_y = 180

        # Glass holographic chassis box
        holo_surf = pygame.Surface((fg_w, fg_h), pygame.SRCALPHA)
        holo_surf.fill((12, 8, 28, 210))
        pygame.draw.rect(holo_surf, COLOR_GRID_NEON, holo_surf.get_rect(), width=2, border_radius=8)

        # High-tech bracket corners
        b_len = 36
        pygame.draw.lines(holo_surf, COLOR_NEON_CYAN, False, [(0, b_len), (0, 0), (b_len, 0)], 4)
        pygame.draw.lines(holo_surf, COLOR_NEON_CYAN, False, [(fg_w - b_len, 0), (fg_w - 1, 0), (fg_w - 1, b_len)], 4)
        pygame.draw.lines(holo_surf, COLOR_NEON_CYAN, False, [(0, fg_h - b_len), (0, fg_h - 1), (b_len, fg_h - 1)], 4)
        pygame.draw.lines(holo_surf, COLOR_NEON_CYAN, False, [(fg_w - b_len, fg_h - 1), (fg_w - 1, fg_h - 1), (fg_w - 1, fg_h - b_len)], 4)

        # Tech header bar inside hologram
        pygame.draw.rect(holo_surf, (35, 15, 65, 180), (0, 0, fg_w, 42), border_top_left_radius=8, border_top_right_radius=8)
        self.canvas.blit(holo_surf, (fg_x, fg_y))

        # Title with Chromatic Aberration Hologram Effect
        title_text = "CYBER INVADERS 2099"
        title_y = 70
        # Cyan shift
        t_cyan = self.font_title.render(title_text, True, COLOR_NEON_CYAN)
        self.canvas.blit(t_cyan, (VIRTUAL_WIDTH // 2 - t_cyan.get_width() // 2 - 4, title_y))
        # Magenta shift
        t_mag = self.font_title.render(title_text, True, COLOR_NEON_PINK)
        self.canvas.blit(t_mag, (VIRTUAL_WIDTH // 2 - t_mag.get_width() // 2 + 4, title_y + 2))
        # Main White Text
        t_main = self.font_title.render(title_text, True, COLOR_WHITE)
        self.canvas.blit(t_main, (VIRTUAL_WIDTH // 2 - t_main.get_width() // 2, title_y))

        # Subtitle
        sub_text = "NEON PROTOCOL // SYNTH DEFENSE INITIATIVE"
        sub_surf = self.font_subtitle.render(sub_text, True, COLOR_NEON_YELLOW)
        self.canvas.blit(sub_surf, (VIRTUAL_WIDTH // 2 - sub_surf.get_width() // 2, title_y + 80))

        # 2D FOREGROUND ARTWORK:
        # Left Panel: Purple Spaceship Blueprint Display
        panel_y = fg_y + 70
        ship_display_x = fg_x + 80
        # Draw tech bracket around ship
        pygame.draw.rect(self.canvas, (25, 15, 50), (ship_display_x, panel_y, 400, 320), border_radius=6)
        pygame.draw.rect(self.canvas, COLOR_PURPLE_HULL, (ship_display_x, panel_y, 400, 320), width=2, border_radius=6)
        lbl_vessel = self.font_hud_small.render("[ PROTOTYPE PURPLE INTERCEPTOR ]", True, COLOR_PURPLE_LIGHT)
        self.canvas.blit(lbl_vessel, (ship_display_x + 20, panel_y + 14))

        # Enlarged Purple Player Spaceship Preview (2D foreground art)
        scaled_player = pygame.transform.scale(self.sprites['player'], (170, 145))
        self.canvas.blit(scaled_player, (ship_display_x + 115, panel_y + 60))

        # Tech callouts
        specs = [
            "- HULL: Purple Nano-Composite",
            "- WEAPONS: Dual Twin Plasma Cannons",
            "- SHIELDS: 3 Non-Resetting Cores",
            "- REPAIRS: Deployable Nano Cells"
        ]
        for idx, spec in enumerate(specs):
            s_surf = self.font_popup.render(spec, True, COLOR_OFFWHITE)
            self.canvas.blit(s_surf, (ship_display_x + 25, panel_y + 215 + idx * 24))

        # Right Panel: Hostile Invader Threat Matrix
        enemy_panel_x = fg_x + 530
        pygame.draw.rect(self.canvas, (25, 15, 50), (enemy_panel_x, panel_y, 690, 320), border_radius=6)
        pygame.draw.rect(self.canvas, COLOR_NEON_PINK, (enemy_panel_x, panel_y, 690, 320), width=2, border_radius=6)
        lbl_threat = self.font_hud_small.render("[ HOSTILE THREAT PROFILES // SECTOR INTEL ]", True, COLOR_NEON_PINK)
        self.canvas.blit(lbl_threat, (enemy_panel_x + 20, panel_y + 14))

        # Display previews of all 4 enemy types + powerup
        hostiles_info = [
            (self.sprites['tier1'], "TIER 1: BYTE BUG", "Fast Scout - 100 PTS"),
            (self.sprites['tier2'], "TIER 2: CYBER GLIDER", "Fighter - 100 PTS"),
            (self.sprites['tier3'], "TIER 3: DREADNOUGHT", "Heavy Carrier - 100 PTS"),
            (self.sprites['tier4'], "TIER 4: APEX MECH (LVL 5+)", "Armored Mech (3 HP, Dual Lasers)"),
            (self.sprites['powerup'], "NANO HEALTH MATRIX", "Restores 1 Integrity Core (Max 3)")
        ]
        for idx, (spr, h_name, h_desc) in enumerate(hostiles_info):
            iy = panel_y + 50 + idx * 52
            # Blit sprite
            self.canvas.blit(spr, (enemy_panel_x + 30, iy))
            # Text
            name_surf = self.font_popup.render(h_name, True, COLOR_NEON_CYAN if idx < 3 else (COLOR_CRIMSON if idx == 3 else COLOR_NEON_GREEN))
            desc_surf = self.font_popup.render(f"- {h_desc}", True, COLOR_OFFWHITE)
            self.canvas.blit(name_surf, (enemy_panel_x + 130, iy - 2))
            self.canvas.blit(desc_surf, (enemy_panel_x + 130, iy + 22))

        # Controls & Mission Rules
        rule_y = fg_y + 420
        rule_box = pygame.Rect(fg_x + 80, rule_y, 1140, 110)
        pygame.draw.rect(self.canvas, (18, 12, 35), rule_box, border_radius=6)
        pygame.draw.rect(self.canvas, COLOR_NEON_CYAN, rule_box, width=2, border_radius=6)

        c_line1 = "[ ← / → ARROWS ] STEER SHIP       [ SPACEBAR ] FIRE PLASMA CANNONS"
        c_line2 = "ALERT: IF ANY INVADER BREACHES THE DEFENSE PERIMETER, SYSTEM FAILS IMMEDIATELY!"
        c_surf1 = self.font_hud_small.render(c_line1, True, COLOR_WHITE)
        c_surf2 = self.font_hud_small.render(c_line2, True, COLOR_CRIMSON)
        self.canvas.blit(c_surf1, (VIRTUAL_WIDTH // 2 - c_surf1.get_width() // 2, rule_y + 22))
        self.canvas.blit(c_surf2, (VIRTUAL_WIDTH // 2 - c_surf2.get_width() // 2, rule_y + 60))

        # Pulsating Prompt: PRESS ANY KEY TO INITIALIZE
        pulse = 0.5 + 0.5 * math.sin(self.total_time * 5.0)
        prompt_alpha = int(120 + 135 * pulse)
        prompt_surf = self.font_hud.render(">> PRESS ANY KEY TO INITIALIZE DEFENSE SYSTEM <<", True, COLOR_NEON_CYAN)
        prompt_surf.set_alpha(prompt_alpha)
        self.canvas.blit(prompt_surf, (VIRTUAL_WIDTH // 2 - prompt_surf.get_width() // 2, fg_y + 570))

    def render_game_over_screen(self):
        """Requirement 7: Displays final score and options to play again or exit."""
        # Dim background
        self.bg.draw(self.canvas, self.total_time)
        overlay = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 4, 18, 215))
        self.canvas.blit(overlay, (0, 0))

        # Dramatic Breach Warning
        alert_text = "CRITICAL FAILURE // PERIMETER BREACHED" if self.game_over_reason == 'PERIMETER_BREACHED' else "SYSTEM INTEGRITY LOST // VESSEL DESTROYED"
        alert_surf = self.font_hud_small.render(alert_text, True, COLOR_CRIMSON)
        self.canvas.blit(alert_surf, (VIRTUAL_WIDTH // 2 - alert_surf.get_width() // 2, 170))

        # Large "GAME OVER" title with neon glow
        go_title = "G A M E   O V E R"
        go_cyan = self.font_title.render(go_title, True, COLOR_CRIMSON)
        self.canvas.blit(go_cyan, (VIRTUAL_WIDTH // 2 - go_cyan.get_width() // 2 - 3, 230))
        go_main = self.font_title.render(go_title, True, COLOR_WHITE)
        self.canvas.blit(go_main, (VIRTUAL_WIDTH // 2 - go_main.get_width() // 2, 230))

        # Score Telemetry Box
        box_w = 680
        box_h = 360
        bx = (VIRTUAL_WIDTH - box_w) // 2
        by = 350

        pygame.draw.rect(self.canvas, (20, 10, 35), (bx, by, box_w, box_h), border_radius=8)
        pygame.draw.rect(self.canvas, COLOR_NEON_PINK, (bx, by, box_w, box_h), width=2, border_radius=8)

        # Stats
        stats = [
            ("FINAL SCORE:", f"{self.score:,} PTS", COLOR_NEON_CYAN),
            ("SECTOR SURVIVED:", f"LEVEL {self.level:02d}", COLOR_NEON_YELLOW),
            ("HOSTILES DESTROYED:", f"{self.kills} UNITS", COLOR_WHITE),
            ("ALL-TIME RECORD:", f"{self.high_score:,} PTS", COLOR_PURPLE_LIGHT),
        ]
        for idx, (label, val, col) in enumerate(stats):
            sy = by + 45 + idx * 68
            lbl_s = self.font_hud_small.render(label, True, COLOR_OFFWHITE)
            val_s = self.font_hud.render(val, True, col)
            self.canvas.blit(lbl_s, (bx + 50, sy))
            self.canvas.blit(val_s, (bx + box_w - val_s.get_width() - 50, sy - 8))
            if idx < len(stats) - 1:
                pygame.draw.line(self.canvas, (50, 30, 75), (bx + 40, sy + 44), (bx + box_w - 40, sy + 44), 1)

        # Interactive Play Again & Exit Buttons (Requirement 7)
        btn_w, btn_h = 280, 65
        btn_y = 780
        btn1_x = VIRTUAL_WIDTH // 2 - 320
        btn2_x = VIRTUAL_WIDTH // 2 + 40

        # Button 1: PLAY AGAIN
        pygame.draw.rect(self.canvas, COLOR_PURPLE_HULL, (btn1_x, btn_y, btn_w, btn_h), border_radius=6)
        pygame.draw.rect(self.canvas, COLOR_NEON_CYAN, (btn1_x, btn_y, btn_w, btn_h), width=2, border_radius=6)
        b1_txt = self.font_hud_small.render("[ SPACE / R ] PLAY AGAIN", True, COLOR_WHITE)
        self.canvas.blit(b1_txt, (btn1_x + (btn_w - b1_txt.get_width()) // 2, btn_y + (btn_h - b1_txt.get_height()) // 2))

        # Button 2: EXIT
        pygame.draw.rect(self.canvas, (40, 15, 25), (btn2_x, btn_y, btn_w, btn_h), border_radius=6)
        pygame.draw.rect(self.canvas, COLOR_CRIMSON, (btn2_x, btn_y, btn_w, btn_h), width=2, border_radius=6)
        b2_txt = self.font_hud_small.render("[ ESC / Q ] EXIT", True, COLOR_WHITE)
        self.canvas.blit(b2_txt, (btn2_x + (btn_w - b2_txt.get_width()) // 2, btn_y + (btn_h - b2_txt.get_height()) // 2))

    def render(self):
        """Draws the active state to the 1920x1080 canvas, then scales to screen."""
        if self.state == 'WELCOME':
            self.render_welcome_screen()

        elif self.state == 'PLAYING':
            # Background
            self.bg.draw(self.canvas, self.total_time)

            # Fleet, Bullets, Player, Powerups
            self.fleet.draw(self.canvas)
            for b in self.player_bullets:
                b.draw(self.canvas)
            for eb in self.enemy_bullets:
                eb.draw(self.canvas)
            for p in self.powerups:
                p.draw(self.canvas)
            self.player.draw(self.canvas)

            # Particles and floating texts
            self.particle_mgr.draw(self.canvas)

            # Level transition announcement
            if self.level_banner_timer > 0.0:
                banner_alpha = int(255 * min(1.0, self.level_banner_timer / 1.0))
                b_surf = self.font_hud.render(f"// INITIATING SECTOR {self.level:02d} //", True, COLOR_NEON_YELLOW)
                b_surf.set_alpha(banner_alpha)
                self.canvas.blit(b_surf, (VIRTUAL_WIDTH // 2 - b_surf.get_width() // 2, 490))

            # HUD
            self.render_hud()

        elif self.state == 'GAME_OVER':
            self.render_game_over_screen()

        # Final Blit: Universal Aspect-Ratio Scaler (Requirement 11)
        # Guarantees identical 1920x1080 resolution consistency across all monitors!
        win_w, win_h = self.screen.get_size()
        if win_w == VIRTUAL_WIDTH and win_h == VIRTUAL_HEIGHT:
            self.screen.blit(self.canvas, (0, 0))
        else:
            scale = min(win_w / VIRTUAL_WIDTH, win_h / VIRTUAL_HEIGHT)
            scaled_w = int(VIRTUAL_WIDTH * scale)
            scaled_h = int(VIRTUAL_HEIGHT * scale)
            scaled_surf = pygame.transform.smoothscale(self.canvas, (scaled_w, scaled_h))
            self.screen.fill((0, 0, 0))
            offset_x = (win_w - scaled_w) // 2
            offset_y = (win_h - scaled_h) // 2
            self.screen.blit(scaled_surf, (offset_x, offset_y))

        pygame.display.flip()

    # -----------------------------------------------------------------------
    # MAIN LOOP DRIVEN BY SYSTEM CLOCK
    # -----------------------------------------------------------------------
    def run(self):
        running = True
        while running:
            # System clock smooth 60 FPS control (Requirement 9)
            raw_dt = self.clock.tick(TARGET_FPS)
            dt = raw_dt / 1000.0
            # Delta-time safety clamp to prevent physics tunneling during window drags
            dt = min(dt, 0.05)

            running = self.handle_events()
            self.update(dt)
            self.render()

        pygame.quit()
        sys.exit(0)


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    game = CyberInvadersGame()
    game.run()

