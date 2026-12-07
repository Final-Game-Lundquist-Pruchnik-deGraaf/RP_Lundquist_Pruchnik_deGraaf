#game logic node, devided into three seperate phases:
#  phase 1: Welcome 
#  -- receive player info published by info_user_node, store inside class
#  -- display welcome message with player's name
#  phase 2: Game
# -- run game, updating pplayer object according to commands received from control_node
#   ----> control node published RIGHT, LEFT, UP, DOWN 
# -- user must be able to move up, down, left, right using arrow keys
#  phase 3: Final
# -- detect end of game, calculate final score and publish that value to result_game_node through /result_information using std_msgs/Int64


import rospy
from game_msgs.msg import GameUserMsg
from std_msgs.msg import String
from std_msgs.msg import Int64

class Game_node(object):
    def __init__(self):
        rospy.init_node('welcome_node')
        rospy.loginfo('Game node started up succesfully')

        self.__sub_UserInfo = rospy.Subscriber('/user_information', GameUserMsg, self.user_info_msg_callback, queue_size = 10)
        self.__sub_Control = rospy.Subscriber('/control', Int64, self.control_msg_callback, queue_size = 10)
        #self.__rate = rospy.Rate(10)
        self.input = "0"

        self.__pub = rospy.Publisher('result_information', Int64, queue_size = 10)
        self.ready = False
        
        #self.__rate = rospy.Rate(100)



    def user_info_msg_callback(self, msg):
        rospy.loginfo('Received User_information message: Full Name: {}, Username: {}, Age: {}'.format(msg.full_name, msg.user_name, msg.age))

        print("Welcome! Please check your information: full name: {}, username: {}, age: {}. If anything is incorrect, please restart... otherwise, have fun!".format(msg.full_name, msg.user_name, msg.age))
        self.ready = True

    def control_msg_callback(self, msg):
        rospy.loginfo('Received control messsage: input = "%s" ' %msg.data)
        self.input = msg.data

    def send_final_message(self, score):
        final_message = score
        self.__pub.publish(final_message)       

    def main(self):
        rospy.loginfo("Game node main called")
        #while not rospy.is_shutdown():
        #    self.__rate.sleep()
       # rospy.loginfo('Main called')





# class Game(object):
#     def __init__(self):
#         rospy.init_node('game_node')
#         rospy.loginfo('Game node started up succesfully')
#         self.__sub_Control = rospy.Subscriber('/control', ControlMsg, self.control_msg_callback, queue_size = 10)
#         self.__rate = rospy.Rate(10)
#         self.input = "0"

#     def control_msg_callback(self, msg):
#         rospy.loginfo('Received control messsage: input = "%s" ' %msg.data)
#         self.input = msg.data

#     def main(self):
#         while not rospy.is_shutdown():
#             rospy.__rate.sleep()


class FinalScore(object):
    def __init__(self, Score = 0):
        rospy.init_node('final_score_node')
        rospy.loginfo('publisher node started up correctly')
        self.__pub = rospy.Publisher('result_information', Int64, queue_size = 10)
        self.score = Score

    def main(self):
        while not rospy.is_shutdown():
            final_message = self.score
            self.__pub.publish(final_message)


#-----------------------------------------------------------------------------------------
#GAME CODE


import math
import random

import pygame


WIDTH = 1920
HEIGHT = 1080
ENEMY_LOSE_LINE = HEIGHT - 120
FPS = 60

BACKGROUND = (7, 8, 28)
CYAN = (65, 243, 255)
PINK = (255, 48, 165)
PURPLE = (170, 83, 255)
WHITE = (239, 246, 255)


def make_background():
    background = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        blend = y / HEIGHT
        color = (
            int(8 + 13 * blend),
            int(9 + 4 * blend),
            int(31 + 27 * blend),
        )
        pygame.draw.line(background, color, (0, y), (WIDTH, y))

    for _ in range(150):
        x = random.randrange(WIDTH)
        y = random.randrange(HEIGHT)
        radius = random.choice((1, 1, 1, 2))
        color = random.choice(((105, 128, 203), (72, 225, 255), (202, 99, 242)))
        pygame.draw.circle(background, color, (x, y), radius)

    skyline_y = 790
    for x in range(-20, WIDTH + 80, 105):
        building_width = random.randint(55, 92)
        building_height = random.randint(90, 245)
        rect = pygame.Rect(x, skyline_y - building_height, building_width, building_height)
        pygame.draw.rect(background, (12, 15, 43), rect)
        pygame.draw.line(background, (49, 37, 107), rect.topleft, (rect.left, rect.bottom), 2)
        for window_y in range(rect.top + 16, rect.bottom - 8, 25):
            for window_x in range(rect.left + 10, rect.right - 8, 20):
                if random.random() < 0.45:
                    pygame.draw.rect(
                        background,
                        random.choice(((36, 185, 204), (171, 55, 150), (83, 88, 175))),
                        (window_x, window_y, 5, 9),
                    )

    pygame.draw.line(background, (48, 29, 102), (0, 794), (WIDTH, 794), 3)
    pygame.draw.line(background, (19, 105, 132), (0, 798), (WIDTH, 798), 1)
    for x in range(-WIDTH, WIDTH * 2, 150):
        pygame.draw.line(background, (22, 36, 82), (WIDTH // 2, 800), (x, HEIGHT), 2)
    for y in (840, 890, 960, 1060):
        pygame.draw.line(background, (23, 34, 79), (0, y), (WIDTH, y), 2)
    return background


class Bullet:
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
        color = CYAN if self.friendly else PINK
        pygame.draw.rect(surface, color, self.rect, border_radius=4)
        glow = pygame.Surface((self.rect.width + 12, self.rect.height + 12), pygame.SRCALPHA)
        pygame.draw.rect(
            glow,
            (*color, 65),
            glow.get_rect(),
            border_radius=8,
        )
        surface.blit(glow, (self.rect.x - 6, self.rect.y - 6))


class Enemy:
    def __init__(self, x, y, kind=0):
        self.rect = pygame.Rect(x, y, 62, 46)
        self.kind = kind
        self.hp = 2 if kind == 2 else 1

    def draw(self, surface, frame):
        color = ((86, 244, 188), (255, 75, 165), (255, 174, 69), (161, 105, 255))[self.kind]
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
        pygame.draw.circle(surface, WHITE, (x + 23, y + 21 + bob), 3)
        pygame.draw.circle(surface, WHITE, (x + 39, y + 21 + bob), 3)
        if self.hp > 1:
            pygame.draw.rect(surface, WHITE, (x + 19, y - 7, 24, 3))


class Player:
    def __init__(self):
        self.rect = pygame.Rect(0, 0, 74, 68)
        self.rect.midbottom = (WIDTH // 2, HEIGHT - 42)
        self.speed = 650
        self.shot_cooldown = 0.0
        self.invulnerable = 0.0

    def draw(self, surface, frame):
        if self.invulnerable > 0 and frame % 8 < 4:
            return

        x, y = self.rect.centerx, self.rect.centery
        flame_height = 18 + int(7 * math.sin(frame * 0.35))
        pygame.draw.polygon(
            surface,
            (249, 90, 255),
            ((x - 13, self.rect.bottom - 9), (x, self.rect.bottom + flame_height), (x + 13, self.rect.bottom - 9)),
        )
        pygame.draw.polygon(
            surface,
            (96, 227, 255),
            ((x - 7, self.rect.bottom - 5), (x, self.rect.bottom + flame_height - 6), (x + 7, self.rect.bottom - 5)),
        )
        ship = (
            (x, self.rect.top),
            (self.rect.right - 4, self.rect.bottom - 13),
            (x + 14, self.rect.bottom - 19),
            (x, self.rect.bottom - 8),
            (x - 14, self.rect.bottom - 19),
            (self.rect.left + 4, self.rect.bottom - 13),
        )
        pygame.draw.polygon(surface, (115, 53, 210), ship)
        pygame.draw.polygon(surface, (226, 177, 255), ship, 3)
        pygame.draw.polygon(
            surface,
            CYAN,
            ((x, self.rect.top + 11), (x - 10, y + 8), (x + 10, y + 8)),
        )
        pygame.draw.line(surface, (223, 190, 255), (x - 27, self.rect.bottom - 15), (x - 38, self.rect.bottom - 8), 4)
        pygame.draw.line(surface, (223, 190, 255), (x + 27, self.rect.bottom - 15), (x + 38, self.rect.bottom - 8), 4)


class PowerUp:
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
        pygame.draw.line(surface, (159, 255, 215), (center[0], center[1] - 9), (center[0], center[1] + 9), 4)
        pygame.draw.line(surface, (159, 255, 215), (center[0] - 9, center[1]), (center[0] + 9, center[1]), 4)


class SpaceInvadersGame:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("NEON FRONTIER // Space Defense")
        info = pygame.display.Info()
        monitor_width = info.current_w if info.current_w > 0 else WIDTH
        monitor_height = info.current_h if info.current_h > 0 else HEIGHT
        window_width = min(WIDTH, max(640, monitor_width - 80))
        window_height = min(HEIGHT, max(360, monitor_height - 120))
        self.window = pygame.display.set_mode(
            (window_width, window_height),
            pygame.RESIZABLE,
        )
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.background = make_background()
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 38)
        self.small_font = pygame.font.Font(None, 30)
        self.title_font = pygame.font.Font(None, 112)
        self.big_font = pygame.font.Font(None, 72)
        self.frame = 0
        self.state = "welcome"
        self.score = 0
        self.lives = 3
        self.level = 1
        self.player = Player()
        self.enemies = []
        self.player_bullets = []
        self.enemy_bullets = []
        self.powerups = []
        self.formation_direction = 1
        self.enemy_speed = 36
        self.enemy_fire_rate = 0.3
        self.bounce_descent_remaining = 0.0
        self.descent_fraction = 0.0
        self.level_banner = 0.0
        self.reset_game()
        self.state = "welcome"
        self.ros = Game_node()

    def reset_game(self):
        self.score = 0
        self.lives = 3
        self.level = 1
        self.player = Player()
        self.player_bullets = []
        self.enemy_bullets = []
        self.powerups = []
        self.level_banner = 0.0
        self.create_wave()

    def create_wave(self):
        self.enemies = []
        tier = self.level // 5
        self.enemy_speed = 36 + (self.level - 1) * 6 + tier * 20
        self.enemy_fire_rate = min(1.8, 0.3 + (self.level - 1) * 0.055 + tier * 0.22)
        self.formation_direction = 1
        columns, rows = 10, 5
        spacing_x, spacing_y = 86, 72
        start_x = (WIDTH - (columns - 1) * spacing_x - 62) // 2
        start_y = 180
        for row in range(rows):
            for column in range(columns):
                kind = 0
                if tier:
                    unlocked_kinds = min(tier, 3)
                    if (row + column) % (unlocked_kinds + 1) != 0:
                        kind = 1 + (row * columns + column) % unlocked_kinds
                self.enemies.append(
                    Enemy(start_x + column * spacing_x, start_y + row * spacing_y, kind)
                )
        self.bounce_descent_remaining = 0.0
        self.descent_fraction = 0.0
        self.level_banner = 2.0

    def start_game(self):
        self.reset_game()
        self.state = "playing"

    def lose_life(self):
        if self.player.invulnerable > 0 or self.state != "playing":
            return
        self.lives -= 1
        self.player.invulnerable = 1.35
        if self.lives <= 0:
            self.state = "game_over"

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.VIDEORESIZE:
                width = max(640, event.w)
                height = max(360, event.h)
                self.window = pygame.display.set_mode((width, height), pygame.RESIZABLE)
            if event.type != pygame.KEYDOWN:
                continue
            if self.state == "welcome":
                if event.key == pygame.K_ESCAPE:
                    return False
                self.start_game()
            elif self.state == "game_over":
                if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                    self.start_game()
                elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                    return False
        return True

    def update(self, dt):
        self.frame += 1
        if self.state != "playing":
            return

        input = self.ros.input
        if input == "RIGHT":
            Right = 1
        else:
            Right = 0

        if input == "LEFT":
            Left = 1
        else:
            Left = 0

        #keys = pygame.key.get_pressed()
        direction = int(Right) - int(Left)
        self.player.rect.x += round(direction * self.player.speed * dt)
        self.player.rect.left = max(30, self.player.rect.left)
        self.player.rect.right = min(WIDTH - 30, self.player.rect.right)
        self.player.shot_cooldown = max(0.0, self.player.shot_cooldown - dt)
        self.player.invulnerable = max(0.0, self.player.invulnerable - dt)
        if input == "SHOT" and self.player.shot_cooldown <= 0:
            self.player_bullets.append(
                Bullet(self.player.rect.centerx, self.player.rect.top, -850, True)
            )
            self.player.shot_cooldown = 0.24

        dx = self.formation_direction * self.enemy_speed * dt
        if self.enemies and (
            (
                self.formation_direction < 0
                and min(enemy.rect.left for enemy in self.enemies) + dx < 42
            )
            or (
                self.formation_direction > 0
                and max(enemy.rect.right for enemy in self.enemies) + dx > WIDTH - 42
            )
        ):
            self.formation_direction *= -1
            self.bounce_descent_remaining += 26
            dx = self.formation_direction * self.enemy_speed * dt
        for enemy in self.enemies:
            enemy.rect.x += round(dx)

        descent = min(self.bounce_descent_remaining, 52 * dt)
        self.bounce_descent_remaining -= descent
        self.descent_fraction += descent + 4 * dt
        descent_pixels = int(self.descent_fraction)
        if descent_pixels:
            for enemy in self.enemies:
                enemy.rect.y += descent_pixels
            self.descent_fraction -= descent_pixels

        if self.enemies and random.random() < self.enemy_fire_rate * dt:
            shooter = random.choice(self.enemies)
            bullet_speed = 330 + self.level * 13 + shooter.kind * 42
            self.enemy_bullets.append(
                Bullet(shooter.rect.centerx, shooter.rect.bottom, bullet_speed, False)
            )

        for bullet in self.player_bullets:
            bullet.update(dt)
        for bullet in self.enemy_bullets:
            bullet.update(dt)
        self.player_bullets = [
            bullet for bullet in self.player_bullets if bullet.rect.bottom > 0
        ]
        self.enemy_bullets = [
            bullet for bullet in self.enemy_bullets if bullet.rect.top < HEIGHT
        ]

        for bullet in self.player_bullets[:]:
            for enemy in self.enemies[:]:
                if bullet.rect.colliderect(enemy.rect):
                    self.player_bullets.remove(bullet)
                    enemy.hp -= 1
                    if enemy.hp <= 0:
                        self.enemies.remove(enemy)
                        self.score += 100
                        if random.random() < 0.12:
                            self.powerups.append(
                                PowerUp(enemy.rect.centerx, enemy.rect.centery)
                            )
                    break

        for bullet in self.enemy_bullets[:]:
            if bullet.rect.colliderect(self.player.rect):
                self.enemy_bullets.remove(bullet)
                self.lose_life()
                if self.state != "playing":
                    return

        for powerup in self.powerups[:]:
            powerup.update(dt)
            if powerup.rect.colliderect(self.player.rect):
                self.lives = min(3, self.lives + 1)
                self.powerups.remove(powerup)
            elif powerup.rect.top >= HEIGHT:
                self.powerups.remove(powerup)

        if self.enemies and max(
            enemy.rect.bottom for enemy in self.enemies
        ) >= ENEMY_LOSE_LINE:
            self.state = "game_over"
            return
        if not self.enemies:
            self.level += 1
            self.create_wave()
        self.level_banner = max(0.0, self.level_banner - dt)

    def draw_text(self, text, font, color, position, center=True):
        image = font.render(text, True, color)
        rect = image.get_rect()
        if center:
            rect.center = position
        else:
            rect.topleft = position
        self.canvas.blit(image, rect)

    def draw_hud(self):
        pygame.draw.rect(self.canvas, (7, 8, 29), (0, 0, WIDTH, 100))
        pygame.draw.line(self.canvas, (67, 48, 139), (0, 98), (WIDTH, 98), 2)
        self.draw_text("NEON FRONTIER", self.small_font, CYAN, (45, 22), center=False)
        self.draw_text("LEVEL  {:02d}".format(self.level), self.font, WHITE, (48, 51), center=False)
        self.draw_text("SCORE  {:06d}".format(self.score), self.font, WHITE, (WIDTH - 350, 29), center=False)
        self.draw_text("LIVES", self.small_font, (170, 180, 216), (WIDTH - 350, 66), center=False)
        for index in range(self.lives):
            x = WIDTH - 250 + index * 37
            pygame.draw.polygon(
                self.canvas,
                PURPLE,
                ((x, 61), (x + 13, 83), (x, 78), (x - 13, 83)),
            )

    def draw_welcome(self):
        self.draw_text("NEON FRONTIER", self.title_font, CYAN, (WIDTH // 2, 340))
        self.draw_text("SPACE DEFENSE", self.big_font, PINK, (WIDTH // 2, 415))
        self.draw_text("THE LAST OUTPOST IS UNDER ATTACK", self.font, WHITE, (WIDTH // 2, 505))
        pygame.draw.rect(self.canvas, (20, 17, 54), (WIDTH // 2 - 310, 570, 620, 112), border_radius=12)
        pygame.draw.rect(self.canvas, (84, 61, 171), (WIDTH // 2 - 310, 570, 620, 112), 2, border_radius=12)
        self.draw_text("PRESS ANY KEY TO DEPLOY", self.font, (197, 255, 245), (WIDTH // 2, 626))
        self.draw_text("MOVE  <  >       FIRE  SPACE", self.small_font, (177, 187, 222), (WIDTH // 2, 715))
        self.draw_text("ESC TO EXIT", self.small_font, (111, 121, 162), (WIDTH // 2, 765))

    def draw_playing(self):
        self.draw_hud()
        pygame.draw.line(
            self.canvas,
            PINK,
            (0, ENEMY_LOSE_LINE),
            (WIDTH, ENEMY_LOSE_LINE),
            3,
        )
        self.draw_text(
            "ENEMY LIMIT",
            self.small_font,
            PINK,
            (30, ENEMY_LOSE_LINE - 28),
            center=False,
        )
        for enemy in self.enemies:
            enemy.draw(self.canvas, self.frame)
        for bullet in self.player_bullets + self.enemy_bullets:
            bullet.draw(self.canvas)
        for powerup in self.powerups:
            powerup.draw(self.canvas, self.frame)
        self.player.draw(self.canvas, self.frame)
        if self.level_banner > 0:
            self.draw_text("WAVE  {:02d}".format(self.level), self.big_font, WHITE, (WIDTH // 2, 145))
            if self.level >= 5 and self.level % 5 == 0:
                self.draw_text("NEW ENEMY SIGNATURES DETECTED", self.small_font, PINK, (WIDTH // 2, 190))
        self.draw_text("SPACE  //  DEFEND THE OUTPOST", self.small_font, (112, 125, 171), (WIDTH // 2, HEIGHT - 24))

    def draw_game_over(self):
        self.draw_text("Game lost", self.title_font, PINK, (WIDTH // 2, 350))
        self.draw_text("FINAL SCORE  {:06d}".format(self.score), self.big_font, WHITE, (WIDTH // 2, 455))
        pygame.draw.rect(self.canvas, (20, 17, 54), (WIDTH // 2 - 340, 540, 680, 130), border_radius=12)
        pygame.draw.rect(self.canvas, (84, 61, 171), (WIDTH // 2 - 340, 540, 680, 130), 2, border_radius=12)
        self.draw_text("ENTER / SPACE / R   PLAY AGAIN", self.font, (197, 255, 245), (WIDTH // 2, 583))
        self.draw_text("ESC / Q   EXIT", self.font, (255, 123, 187), (WIDTH // 2, 629))

    def draw(self):
        self.canvas.blit(self.background, (0, 0))
        if self.state == "welcome":
            self.draw_welcome()
        elif self.state == "playing":
            self.draw_playing()
        else:
            self.draw_game_over()

        self.window.fill(BACKGROUND)
        scale = min(
            self.window.get_width() / WIDTH,
            self.window.get_height() / HEIGHT,
        )
        scaled_size = (round(WIDTH * scale), round(HEIGHT * scale))
        scaled = pygame.transform.smoothscale(self.canvas, scaled_size)
        self.window.blit(
            scaled,
            ((self.window.get_width() - scaled_size[0]) // 2,
             (self.window.get_height() - scaled_size[1]) // 2),
        )
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            running = self.handle_events()
            self.update(dt)
            self.draw()

        #triggering publishing of final message using the final score from the spaceinvadergame object
        self.ros.send_final_message(self.score)

        pygame.quit()

    def main(self):
        #making object of game node as class variable
        
        #making game node object sleep
        self.ros.main()

        while self.ros.ready != True:
            i = 0
        
        SpaceInvadersGame().run()



#-------------------------------------------------------------------------------------------------




if __name__ == '__main__':
    # UserInfo = Welcome()
    # UserInfo.main()
    


    Game_class = SpaceInvadersGame()
    Game_class.main()


