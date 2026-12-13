#!/usr/bin/env python3
import math
import random
import threading
import pygame
import rospy
from std_msgs.msg import Int64, String
from robotinfo_msgs.msg import GameUserMsg
from robotinfo_msgs.srv import (
    GetUserScore,
    GetUserScoreResponse,
    SetGameDifficulty,
    SetGameDifficultyResponse,
)


class Bullet(object):
    def __init__(self, x, y, speed, friendly):
        self.x = float(x)
        self.y = float(y)
        self.speed = speed
        self.friendly = friendly
        self.rect = pygame.Rect(0, 0, 8 if friendly else 11, 25 if friendly else 22)
        self.rect.center = (round(self.x), round(self.y))

    def update(self, dt):
        self.y += self.speed * dt
        self.rect.center = (round(self.x), round(self.y))

    def draw(self, surface):
        color = (65, 243, 255) if self.friendly else (255, 48, 165)
        pygame.draw.rect(surface, color, self.rect, border_radius=4)
        glow = pygame.Surface(
            (self.rect.width + 12, self.rect.height + 12), pygame.SRCALPHA
        )
        pygame.draw.rect(glow, (*color, 65), glow.get_rect(), border_radius=8)
        surface.blit(glow, (self.rect.x - 6, self.rect.y - 6))


class Enemy(object):
    def __init__(self, x, y, kind=0):
        self.rect = pygame.Rect(x, y, 62, 46)
        self.kind = kind
        self.hp = 2 if kind == 2 else 1

    def draw(self, surface, frame):
        palette = (
            (86, 244, 188),
            (255, 75, 165),
            (255, 174, 69),
            (161, 105, 255),
        )
        white = (239, 246, 255)
        color = palette[self.kind]
        x, y, width, height = self.rect
        bob = int(math.sin(frame * 0.08 + x * 0.02) * 3)
        points = [
            (x + 4, y + 9 + bob),
            (x + width // 2, y + 2 + bob),
            (x + width - 4, y + 9 + bob),
            (x + width - 10, y + height - 7 + bob),
            (x + width - 20, y + height - 13 + bob),
            (x + width - 26, y + height - 4 + bob),
            (x + width // 2, y + height - 11 + bob),
            (x + 26, y + height - 4 + bob),
            (x + 20, y + height - 13 + bob),
            (x + 10, y + height - 7 + bob),
        ]
        pygame.draw.polygon(surface, color, points)
        pygame.draw.polygon(surface, (255, 255, 255), points, 2)
        pygame.draw.rect(surface, (15, 19, 49), (x + 17, y + 16 + bob, 28, 10))
        pygame.draw.circle(surface, white, (x + 23, y + 21 + bob), 3)
        pygame.draw.circle(surface, white, (x + 39, y + 21 + bob), 3)
        if self.hp > 1:
            pygame.draw.rect(surface, white, (x + 19, y - 7, 24, 3))


class Player(object):
    COLOR_SCHEMES = {
        1: ((215, 45, 65), (255, 165, 175), (255, 130, 145)),    # Red
        2: ((115, 53, 210), (226, 177, 255), (223, 190, 255)),   # Purple
        3: ((40, 110, 235), (165, 215, 255), (145, 200, 255)),   # Blue
    }

    def __init__(self, width, height):
        self.rect = pygame.Rect(0, 0, 74, 68)
        self.rect.midbottom = (width // 2, height - 42)
        self.speed = 650
        self.shot_cooldown = 0.0
        self.invulnerable = 0.0

    def draw(self, surface, frame, color_code=2):
        if self.invulnerable > 0 and frame % 8 < 4:
            return

        body_color, outline_color, wing_color = self.COLOR_SCHEMES.get(
            color_code, self.COLOR_SCHEMES[2]
        )
        x, y = self.rect.centerx, self.rect.centery
        flame_height = 18 + int(7 * math.sin(frame * 0.35))
        pygame.draw.polygon(
            surface,
            (249, 90, 255),
            (
                (x - 13, self.rect.bottom - 9),
                (x, self.rect.bottom + flame_height),
                (x + 13, self.rect.bottom - 9),
            ),
        )
        pygame.draw.polygon(
            surface,
            (96, 227, 255),
            (
                (x - 7, self.rect.bottom - 5),
                (x, self.rect.bottom + flame_height - 6),
                (x + 7, self.rect.bottom - 5),
            ),
        )
        ship = (
            (x, self.rect.top),
            (self.rect.right - 4, self.rect.bottom - 13),
            (x + 14, self.rect.bottom - 19),
            (x, self.rect.bottom - 8),
            (x - 14, self.rect.bottom - 19),
            (self.rect.left + 4, self.rect.bottom - 13),
        )
        pygame.draw.polygon(surface, body_color, ship)
        pygame.draw.polygon(surface, outline_color, ship, 3)
        pygame.draw.polygon(
            surface,
            (65, 243, 255),
            ((x, self.rect.top + 11), (x - 10, y + 8), (x + 10, y + 8)),
        )
        pygame.draw.line(
            surface, wing_color,
            (x - 27, self.rect.bottom - 15), (x - 38, self.rect.bottom - 8), 4
        )
        pygame.draw.line(
            surface, wing_color,
            (x + 27, self.rect.bottom - 15), (x + 38, self.rect.bottom - 8), 4
        )


class PowerUp(object):
    def __init__(self, x, y):
        self.rect = pygame.Rect(0, 0, 38, 38)
        self.rect.center = (x, y)
        self.y = float(y)
        self.phase = random.random() * math.tau

    def update(self, dt):
        self.y += 150 * dt
        self.rect.centery = round(self.y)

    def draw(self, surface, frame):
        center = self.rect.center
        radius = 17 + int(2 * math.sin(frame * 0.12 + self.phase))
        pygame.draw.circle(surface, (38, 236, 166), center, radius, 3)
        pygame.draw.line(
            surface, (159, 255, 215),
            (center[0], center[1] - 9), (center[0], center[1] + 9), 4
        )
        pygame.draw.line(
            surface, (159, 255, 215),
            (center[0] - 9, center[1]), (center[0] + 9, center[1]), 4
        )


class GameNode(object):
    WIDTH = 1920
    HEIGHT = 1080
    ENEMY_LOSE_LINE = 960
    FPS = 60

    BACKGROUND = (7, 8, 28)
    CYAN = (65, 243, 255)
    PINK = (255, 48, 165)
    PURPLE = (170, 83, 255)
    WHITE = (239, 246, 255)

    DIFFICULTY_SETTINGS = {
        'easy': {'speed_mult': 0.7, 'fire_mult': 0.6, 'lives': 5},
        'medium': {'speed_mult': 1.0, 'fire_mult': 1.0, 'lives': 3},
        'hard': {'speed_mult': 1.5, 'fire_mult': 1.7, 'lives': 2},
    }

    COLOR_NAMES = {1: 'RED', 2: 'PURPLE', 3: 'BLUE'}

    def __init__(self):
        # Initialize the ROS node
        rospy.init_node('game_node')

        # Thread lock for shared ROS callback / Pygame state
        self.__lock = threading.Lock()

        # Player & phase state (all encapsulated inside the class)
        self.__player_name = ''
        self.__player_username = ''
        self.__player_age = 0
        self.__has_user_info = False
        self.__phase = 'phase1'
        self.__difficulty = 'medium'
        self.__scores_by_user = {}
        self.__result_published = False

        # Control command state (from /keyboard_control)
        self.__move_command = ''
        self.__move_timer = 0.0
        self.__shoot_requested = False
        self.__start_requested = False

        # Part II ROS1 Parameters (private to game_node)
        self.__user_name_param = str(rospy.get_param('~user_name', 'player'))
        self.__player_color = int(rospy.get_param('~change_player_color', 2))
        if self.__player_color not in (1, 2, 3):
            self.__player_color = 2
        rospy.set_param('~user_name', self.__user_name_param)
        rospy.set_param('~change_player_color', self.__player_color)
        rospy.set_param('~screen_param', self.__phase)

        # Part I Subscribers and Publisher
        self.__sub_user_info = rospy.Subscriber(
            '/user_information', GameUserMsg, self.user_info_callback, queue_size=10
        )
        self.__sub_control = rospy.Subscriber(
            '/keyboard_control', String, self.control_callback, queue_size=10
        )
        self.__pub_result = rospy.Publisher(
            '/result_information', Int64, queue_size=10
        )

        # Part II Service Servers
        self.__srv_user_score = rospy.Service(
            '/user_score', GetUserScore, self.handle_user_score_request
        )
        self.__srv_difficulty = rospy.Service(
            '/difficulty', SetGameDifficulty, self.handle_difficulty_request
        )

        # Initialize Pygame window & assets
        pygame.init()
        pygame.display.set_caption('NEON FRONTIER // Space Defense (ROS)')
        info = pygame.display.Info()
        monitor_w = info.current_w if info.current_w > 0 else self.WIDTH
        monitor_h = info.current_h if info.current_h > 0 else self.HEIGHT
        win_w = min(self.WIDTH, max(640, monitor_w - 80))
        win_h = min(self.HEIGHT, max(360, monitor_h - 120))
        self.__window = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
        self.__canvas = pygame.Surface((self.WIDTH, self.HEIGHT))
        self.__background = self.__make_background()
        self.__clock = pygame.time.Clock()
        self.__font = pygame.font.Font(None, 38)
        self.__small_font = pygame.font.Font(None, 30)
        self.__title_font = pygame.font.Font(None, 112)
        self.__big_font = pygame.font.Font(None, 72)

        # Gameplay state
        self.__frame = 0
        self.__score = 0
        self.__total_enemies_spawned = 50
        self.__lives = 3
        self.__level = 1
        self.__player = Player(self.WIDTH, self.HEIGHT)
        self.__enemies = []
        self.__player_bullets = []
        self.__enemy_bullets = []
        self.__powerups = []
        self.__formation_direction = 1
        self.__enemy_speed = 36
        self.__enemy_fire_rate = 0.3
        self.__bounce_descent_remaining = 0.0
        self.__descent_fraction = 0.0
        self.__level_banner = 0.0

        self.__reset_game()
        rospy.loginfo('Welcome phase started.')

    # ------------------------------------------------------------------
    # ROS Callbacks & Service Handlers
    # ------------------------------------------------------------------
    def user_info_callback(self, msg):
        with self.__lock:
            self.__player_name = msg.name
            self.__player_username = msg.username
            self.__player_age = msg.age
            self.__has_user_info = True
            self.__user_name_param = msg.name
            self.__scores_by_user.setdefault(msg.username, 0)

        rospy.set_param('~user_name', msg.name)
        rospy.loginfo(
            'Received /user_information -> name: {}, username: {}, age: {}'.format(
                msg.name, msg.username, msg.age
            )
        )

    def control_callback(self, msg):
        cmd = msg.data.strip().upper()
        rospy.loginfo('Received /keyboard_control command: {}'.format(cmd))
        with self.__lock:
            if cmd in ('LEFT', 'RIGHT', 'UP', 'DOWN'):
                self.__move_command = cmd
                self.__move_timer = 0.16
            elif cmd == 'SHOT':
                self.__shoot_requested = True
            elif cmd == 'START':
                self.__start_requested = True

    def handle_user_score_request(self, req):
        with self.__lock:
            username = req.username.strip()
            if username == self.__player_username and self.__has_user_info:
                percentage = self.__compute_score_percentage()
                self.__scores_by_user[username] = percentage
            elif username in self.__scores_by_user:
                percentage = self.__scores_by_user[username]
            else:
                rospy.logwarn(
                    '/user_score requested for unknown username: "{}"'.format(username)
                )
                percentage = 0

        rospy.loginfo(
            '/user_score service response for "{}": {}%'.format(username, percentage)
        )
        return GetUserScoreResponse(score=int(percentage))

    def handle_difficulty_request(self, req):
        requested = req.change_difficulty.strip().lower()
        with self.__lock:
            if self.__phase != 'phase1':
                rospy.logwarn(
                    '/difficulty rejected ("{}"): game is in {}, must be phase1.'.format(
                        requested, self.__phase
                    )
                )
                return SetGameDifficultyResponse(success=False)

            if requested not in self.DIFFICULTY_SETTINGS:
                rospy.logwarn(
                    '/difficulty rejected: invalid level "{}". Use easy/medium/hard.'.format(
                        requested
                    )
                )
                return SetGameDifficultyResponse(success=False)

            self.__difficulty = requested
            rospy.loginfo('Game difficulty changed to: {}'.format(self.__difficulty))
            return SetGameDifficultyResponse(success=True)

    # ------------------------------------------------------------------
    # Phase Transition & Helpers
    # ------------------------------------------------------------------
    def __set_phase(self, new_phase):
        with self.__lock:
            self.__phase = new_phase
        rospy.set_param('~screen_param', new_phase)

        if new_phase == 'phase1':
            rospy.loginfo('Welcome phase started.')
        elif new_phase == 'phase2':
            rospy.loginfo('Game phase started.')
        elif new_phase == 'phase3':
            rospy.loginfo('Final phase reached, calculating score.')

    def __compute_score_percentage(self):
        max_score = max(1, self.__total_enemies_spawned * 100)
        pct = int(round((float(self.__score) / float(max_score)) * 100.0))
        if self.__score > 0 and pct == 0:
            pct = 1
        return min(100, max(0, pct))

    def __refresh_color_param(self):
        try:
            val = int(rospy.get_param('~change_player_color', self.__player_color))
            if val in (1, 2, 3):
                self.__player_color = val
        except (ValueError, TypeError, rospy.ROSException):
            pass

    def __make_background(self):
        background = pygame.Surface((self.WIDTH, self.HEIGHT))
        for y in range(self.HEIGHT):
            blend = y / self.HEIGHT
            color = (
                int(8 + 13 * blend),
                int(9 + 4 * blend),
                int(31 + 27 * blend),
            )
            pygame.draw.line(background, color, (0, y), (self.WIDTH, y))

        for _ in range(150):
            x = random.randrange(self.WIDTH)
            y = random.randrange(self.HEIGHT)
            radius = random.choice((1, 1, 1, 2))
            color = random.choice(
                ((105, 128, 203), (72, 225, 255), (202, 99, 242))
            )
            pygame.draw.circle(background, color, (x, y), radius)

        skyline_y = 790
        for x in range(-20, self.WIDTH + 80, 105):
            building_w = random.randint(55, 92)
            building_h = random.randint(90, 245)
            rect = pygame.Rect(x, skyline_y - building_h, building_w, building_h)
            pygame.draw.rect(background, (12, 15, 43), rect)
            pygame.draw.line(
                background, (49, 37, 107), rect.topleft, (rect.left, rect.bottom), 2
            )
            for wy in range(rect.top + 16, rect.bottom - 8, 25):
                for wx in range(rect.left + 10, rect.right - 8, 20):
                    if random.random() < 0.45:
                        pygame.draw.rect(
                            background,
                            random.choice(
                                ((36, 185, 204), (171, 55, 150), (83, 88, 175))
                            ),
                            (wx, wy, 5, 9),
                        )

        pygame.draw.line(background, (48, 29, 102), (0, 794), (self.WIDTH, 794), 3)
        pygame.draw.line(background, (19, 105, 132), (0, 798), (self.WIDTH, 798), 1)
        for x in range(-self.WIDTH, self.WIDTH * 2, 150):
            pygame.draw.line(
                background, (22, 36, 82), (self.WIDTH // 2, 800), (x, self.HEIGHT), 2
            )
        for y in (840, 890, 960, 1060):
            pygame.draw.line(background, (23, 34, 79), (0, y), (self.WIDTH, y), 2)
        return background

    def __reset_game(self):
        cfg = self.DIFFICULTY_SETTINGS[self.__difficulty]
        self.__score = 0
        self.__total_enemies_spawned = 0
        self.__lives = cfg['lives']
        self.__level = 1
        self.__player = Player(self.WIDTH, self.HEIGHT)
        self.__player_bullets = []
        self.__enemy_bullets = []
        self.__powerups = []
        self.__level_banner = 0.0
        self.__result_published = False
        self.__create_wave()

    def __create_wave(self):
        cfg = self.DIFFICULTY_SETTINGS[self.__difficulty]
        self.__enemies = []
        tier = self.__level // 5
        base_speed = 36 + (self.__level - 1) * 6 + tier * 20
        base_fire = min(1.8, 0.3 + (self.__level - 1) * 0.055 + tier * 0.22)
        self.__enemy_speed = base_speed * cfg['speed_mult']
        self.__enemy_fire_rate = base_fire * cfg['fire_mult']
        self.__formation_direction = 1

        columns, rows = 10, 5
        spacing_x, spacing_y = 86, 72
        start_x = (self.WIDTH - (columns - 1) * spacing_x - 62) // 2
        start_y = 180
        for row in range(rows):
            for col in range(columns):
                kind = 0
                if tier:
                    unlocked = min(tier, 3)
                    if (row + col) % (unlocked + 1) != 0:
                        kind = 1 + (row * columns + col) % unlocked
                self.__enemies.append(
                    Enemy(start_x + col * spacing_x, start_y + row * spacing_y, kind)
                )
        self.__total_enemies_spawned += columns * rows
        self.__bounce_descent_remaining = 0.0
        self.__descent_fraction = 0.0
        self.__level_banner = 2.0

    def __lose_life(self):
        if self.__player.invulnerable > 0 or self.__phase != 'phase2':
            return
        self.__lives -= 1
        self.__player.invulnerable = 1.35
        if self.__lives <= 0:
            self.__set_phase('phase3')

    # ------------------------------------------------------------------
    # Three Separate Phase Methods (Part I Technical Requirement #2)
    # ------------------------------------------------------------------
    def welcome_phase(self, events):
        start_now = False
        with self.__lock:
            if self.__start_requested:
                self.__start_requested = False
                start_now = True
            has_user = self.__has_user_info

        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if has_user:
                    start_now = True

        if start_now and has_user:
            self.__reset_game()
            self.__set_phase('phase2')

        return True

    def game_phase(self, dt, events):
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.__set_phase('phase3')
                return True

        with self.__lock:
            cmd = self.__move_command if self.__move_timer > 0 else ''
            self.__move_timer = max(0.0, self.__move_timer - dt)
            shoot = self.__shoot_requested
            self.__shoot_requested = False

        # Move player according to /keyboard_control commands (LEFT/RIGHT/UP/DOWN)
        dx_player = (1 if cmd == 'RIGHT' else 0) - (1 if cmd == 'LEFT' else 0)
        dy_player = (1 if cmd == 'DOWN' else 0) - (1 if cmd == 'UP' else 0)
        self.__player.rect.x += round(dx_player * self.__player.speed * dt)
        self.__player.rect.y += round(dy_player * self.__player.speed * dt)
        self.__player.rect.left = max(30, self.__player.rect.left)
        self.__player.rect.right = min(self.WIDTH - 30, self.__player.rect.right)
        self.__player.rect.top = max(self.HEIGHT - 280, self.__player.rect.top)
        self.__player.rect.bottom = min(self.HEIGHT - 20, self.__player.rect.bottom)

        self.__player.shot_cooldown = max(0.0, self.__player.shot_cooldown - dt)
        self.__player.invulnerable = max(0.0, self.__player.invulnerable - dt)

        if shoot and self.__player.shot_cooldown <= 0:
            self.__player_bullets.append(
                Bullet(self.__player.rect.centerx, self.__player.rect.top, -850, True)
            )
            self.__player.shot_cooldown = 0.24

        # Enemy formation movement
        dx = self.__formation_direction * self.__enemy_speed * dt
        if self.__enemies and (
            (
                self.__formation_direction < 0
                and min(e.rect.left for e in self.__enemies) + dx < 42
            )
            or (
                self.__formation_direction > 0
                and max(e.rect.right for e in self.__enemies) + dx > self.WIDTH - 42
            )
        ):
            self.__formation_direction *= -1
            self.__bounce_descent_remaining += 26
            dx = self.__formation_direction * self.__enemy_speed * dt

        for enemy in self.__enemies:
            enemy.rect.x += round(dx)

        descent = min(self.__bounce_descent_remaining, 52 * dt)
        self.__bounce_descent_remaining -= descent
        self.__descent_fraction += descent + 4 * dt
        descent_px = int(self.__descent_fraction)
        if descent_px:
            for enemy in self.__enemies:
                enemy.rect.y += descent_px
            self.__descent_fraction -= descent_px

        # Enemy fire
        if self.__enemies and random.random() < self.__enemy_fire_rate * dt:
            shooter = random.choice(self.__enemies)
            bullet_speed = 330 + self.__level * 13 + shooter.kind * 42
            self.__enemy_bullets.append(
                Bullet(shooter.rect.centerx, shooter.rect.bottom, bullet_speed, False)
            )

        # Update bullets
        for b in self.__player_bullets:
            b.update(dt)
        for b in self.__enemy_bullets:
            b.update(dt)
        self.__player_bullets = [b for b in self.__player_bullets if b.rect.bottom > 0]
        self.__enemy_bullets = [
            b for b in self.__enemy_bullets if b.rect.top < self.HEIGHT
        ]

        # Bullet-enemy collisions
        for b in self.__player_bullets[:]:
            for enemy in self.__enemies[:]:
                if b.rect.colliderect(enemy.rect):
                    self.__player_bullets.remove(b)
                    enemy.hp -= 1
                    if enemy.hp <= 0:
                        self.__enemies.remove(enemy)
                        self.__score += 100
                        if random.random() < 0.12:
                            self.__powerups.append(
                                PowerUp(enemy.rect.centerx, enemy.rect.centery)
                            )
                    break

        # Enemy bullet-player collisions
        for b in self.__enemy_bullets[:]:
            if b.rect.colliderect(self.__player.rect):
                self.__enemy_bullets.remove(b)
                self.__lose_life()
                if self.__phase != 'phase2':
                    return True

        # Powerups
        max_lives = self.DIFFICULTY_SETTINGS[self.__difficulty]['lives']
        for pu in self.__powerups[:]:
            pu.update(dt)
            if pu.rect.colliderect(self.__player.rect):
                self.__lives = min(max_lives, self.__lives + 1)
                self.__powerups.remove(pu)
            elif pu.rect.top >= self.HEIGHT:
                self.__powerups.remove(pu)

        # Lose condition (enemies crossed line)
        if self.__enemies and max(e.rect.bottom for e in self.__enemies) >= self.ENEMY_LOSE_LINE:
            self.__set_phase('phase3')
            return True

        # Next wave
        if not self.__enemies:
            self.__level += 1
            self.__create_wave()

        self.__level_banner = max(0.0, self.__level_banner - dt)
        return True

    def final_phase(self, events):
        if not self.__result_published:
            with self.__lock:
                pct = self.__compute_score_percentage()
                if self.__player_username:
                    self.__scores_by_user[self.__player_username] = pct

            score_msg = Int64()
            score_msg.data = int(self.__score)
            self.__pub_result.publish(score_msg)
            rospy.loginfo(
                'Published final score {} ({}%) to /result_information'.format(
                    self.__score, pct
                )
            )
            self.__result_published = True

        restart = False
        with self.__lock:
            if self.__start_requested:
                self.__start_requested = False
                restart = True

        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                    restart = True
                elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                    return False

        if restart:
            self.__reset_game()
            self.__set_phase('phase1')

        return True

    # ------------------------------------------------------------------
    # Drawing Methods
    # ------------------------------------------------------------------
    def __draw_text(self, text, font, color, position, center=True):
        image = font.render(text, True, color)
        rect = image.get_rect()
        if center:
            rect.center = position
        else:
            rect.topleft = position
        self.__canvas.blit(image, rect)

    def __draw_hud(self):
        pygame.draw.rect(self.__canvas, (7, 8, 29), (0, 0, self.WIDTH, 100))
        pygame.draw.line(self.__canvas, (67, 48, 139), (0, 98), (self.WIDTH, 98), 2)
        self.__draw_text(
            'NEON FRONTIER // PLAYER: {}'.format(self.__player_name or 'UNKNOWN'),
            self.__small_font, self.CYAN, (45, 22), center=False
        )
        self.__draw_text(
            'LEVEL {:02d}   DIFFICULTY: {}'.format(
                self.__level, self.__difficulty.upper()
            ),
            self.__font, self.WHITE, (48, 51), center=False
        )
        self.__draw_text(
            'SCORE  {:06d}'.format(self.__score),
            self.__font, self.WHITE, (self.WIDTH - 350, 29), center=False
        )
        self.__draw_text(
            'LIVES', self.__small_font, (170, 180, 216),
            (self.WIDTH - 350, 66), center=False
        )
        for idx in range(self.__lives):
            x = self.WIDTH - 250 + idx * 37
            pygame.draw.polygon(
                self.__canvas, self.PURPLE,
                ((x, 61), (x + 13, 83), (x, 78), (x - 13, 83)),
            )

    def __draw_welcome(self):
        self.__draw_text('NEON FRONTIER', self.__title_font, self.CYAN, (self.WIDTH // 2, 260))
        self.__draw_text('SPACE DEFENSE', self.__big_font, self.PINK, (self.WIDTH // 2, 340))

        with self.__lock:
            has_user = self.__has_user_info
            name = self.__player_name
            username = self.__player_username
            diff = self.__difficulty.upper()

        if has_user:
            self.__draw_text(
                'WELCOME, {} ({})!'.format(name, username),
                self.__big_font, self.WHITE, (self.WIDTH // 2, 445)
            )
            prompt = 'PRESS ENTER IN CONTROL_NODE OR ANY KEY HERE TO DEPLOY'
        else:
            self.__draw_text(
                'WAITING FOR PLAYER INFO FROM info_user_node...',
                self.__font, (255, 210, 120), (self.WIDTH // 2, 445)
            )
            prompt = 'ENTER YOUR DETAILS IN info_user_node TERMINAL FIRST'

        color_name = self.COLOR_NAMES.get(self.__player_color, 'PURPLE')
        self.__draw_text(
            'DIFFICULTY: {}   |   SHIP COLOR: {}'.format(diff, color_name),
            self.__font, self.CYAN, (self.WIDTH // 2, 515)
        )
        pygame.draw.rect(
            self.__canvas, (20, 17, 54), (self.WIDTH // 2 - 430, 570, 860, 112), border_radius=12
        )
        pygame.draw.rect(
            self.__canvas, (84, 61, 171), (self.WIDTH // 2 - 430, 570, 860, 112), 2, border_radius=12
        )
        self.__draw_text(prompt, self.__small_font, (197, 255, 245), (self.WIDTH // 2, 626))
        self.__draw_text(
            'CONTROL_NODE: W/A/S/D or ARROWS TO MOVE   |   SPACE TO FIRE',
            self.__small_font, (177, 187, 222), (self.WIDTH // 2, 720)
        )
        self.__draw_text(
            'ESC TO EXIT', self.__small_font, (111, 121, 162), (self.WIDTH // 2, 770)
        )

    def __draw_playing(self):
        self.__draw_hud()
        pygame.draw.line(
            self.__canvas, self.PINK,
            (0, self.ENEMY_LOSE_LINE), (self.WIDTH, self.ENEMY_LOSE_LINE), 3
        )
        self.__draw_text(
            'ENEMY LIMIT', self.__small_font, self.PINK,
            (30, self.ENEMY_LOSE_LINE - 28), center=False
        )
        for enemy in self.__enemies:
            enemy.draw(self.__canvas, self.__frame)
        for b in self.__player_bullets + self.__enemy_bullets:
            b.draw(self.__canvas)
        for pu in self.__powerups:
            pu.draw(self.__canvas, self.__frame)
        self.__player.draw(self.__canvas, self.__frame, self.__player_color)
        if self.__level_banner > 0:
            self.__draw_text(
                'WAVE  {:02d}'.format(self.__level),
                self.__big_font, self.WHITE, (self.WIDTH // 2, 145)
            )
        self.__draw_text(
            'CONTROL_NODE: W/A/S/D or ARROWS  //  SPACE TO FIRE  //  ESC TO FINISH',
            self.__small_font, (112, 125, 171), (self.WIDTH // 2, self.HEIGHT - 24)
        )

    def __draw_game_over(self):
        pct = self.__compute_score_percentage()
        self.__draw_text('GAME OVER', self.__title_font, self.PINK, (self.WIDTH // 2, 320))
        self.__draw_text(
            'FINAL SCORE  {:06d}  ({}%)'.format(self.__score, pct),
            self.__big_font, self.WHITE, (self.WIDTH // 2, 435)
        )
        pygame.draw.rect(
            self.__canvas, (20, 17, 54), (self.WIDTH // 2 - 390, 530, 780, 140), border_radius=12
        )
        pygame.draw.rect(
            self.__canvas, (84, 61, 171), (self.WIDTH // 2 - 390, 530, 780, 140), 2, border_radius=12
        )
        self.__draw_text(
            'ENTER / SPACE / R   RETURN TO WELCOME (PHASE 1)',
            self.__font, (197, 255, 245), (self.WIDTH // 2, 575)
        )
        self.__draw_text(
            'ESC / Q   EXIT', self.__font, (255, 123, 187), (self.WIDTH // 2, 630)
        )

    def __draw(self):
        self.__canvas.blit(self.__background, (0, 0))
        if self.__phase == 'phase1':
            self.__draw_welcome()
        elif self.__phase == 'phase2':
            self.__draw_playing()
        else:
            self.__draw_game_over()

        self.__window.fill(self.BACKGROUND)
        scale = min(
            self.__window.get_width() / self.WIDTH,
            self.__window.get_height() / self.HEIGHT,
        )
        scaled_size = (round(self.WIDTH * scale), round(self.HEIGHT * scale))
        scaled = pygame.transform.smoothscale(self.__canvas, scaled_size)
        self.__window.blit(
            scaled,
            (
                (self.__window.get_width() - scaled_size[0]) // 2,
                (self.__window.get_height() - scaled_size[1]) // 2,
            ),
        )
        pygame.display.flip()

    # ------------------------------------------------------------------
    # Main Loop
    # ------------------------------------------------------------------
    def main(self):
        running = True
        while running and not rospy.is_shutdown():
            dt = min(self.__clock.tick(self.FPS) / 1000.0, 0.05)
            self.__frame += 1

            # Poll ~change_player_color parameter 4 times/sec for live updates
            if self.__frame % 15 == 0:
                self.__refresh_color_param()

            events = pygame.event.get()
            for event in events:
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.VIDEORESIZE:
                    w = max(640, event.w)
                    h = max(360, event.h)
                    self.__window = pygame.display.set_mode((w, h), pygame.RESIZABLE)

            if not running:
                break

            if self.__phase == 'phase1':
                running = self.welcome_phase(events)
            elif self.__phase == 'phase2':
                running = self.game_phase(dt, events)
            else:
                running = self.final_phase(events)

            self.__draw()

        pygame.quit()


if __name__ == '__main__':
    try:
        game_node = GameNode()
        game_node.main()
    except rospy.ROSInterruptException:
        pass