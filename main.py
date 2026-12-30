import pygame
import cv2
import mediapipe as mp
import math
import random
import os

pygame.init()



WIDTH = 1000
HEIGHT = 700
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("AI ZOMBIE SURVIVAL")

clock = pygame.time.Clock()

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 20, 30)
GREEN = (80, 130, 75)
YELLOW = (255, 220, 0)
BLUE = (30, 150, 255)

font = pygame.font.SysFont("Arial", 28, bold=True)
small_font = pygame.font.SysFont("Arial", 18, bold=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(BASE_DIR, "assets")




def create_background():

    bg = pygame.Surface((WIDTH, HEIGHT))

    for y in range(HEIGHT):

        ratio = y / HEIGHT

        color = (
            int(10 + ratio * 15),
            int(15 + ratio * 15),
            int(25 + ratio * 20)
        )

        pygame.draw.line(bg, color, (0, y), (WIDTH, y))


    pygame.draw.circle(bg, (180, 190, 200), (820, 120), 65)
    pygame.draw.circle(bg, (210, 215, 220), (820, 120), 50)

    
    pygame.draw.circle(bg, (160, 170, 180), (800, 110), 8)
    pygame.draw.circle(bg, (160, 170, 180), (840, 140), 6)
    pygame.draw.circle(bg, (160, 170, 180), (830, 95), 5)

  
    random.seed(10)

    x = 0

    while x < WIDTH:

        w = random.randint(60, 120)
        h = random.randint(100, 250)

        pygame.draw.rect(
            bg,
            (18, 22, 30),
            (x, 400 - h, w, h)
        )

        # Building windows
        for wx in range(x + 10, x + w - 10, 20):

            for wy in range(180, 390, 30):

                if random.random() > 0.7:

                    pygame.draw.rect(
                        bg,
                        (110, 95, 55),
                        (wx, wy, 7, 10)
                    )

        x += w + 10

    # Ground
    pygame.draw.rect(
        bg,
        (30, 32, 35),
        (0, 400, WIDTH, 300)
    )

    # Road
    pygame.draw.polygon(
        bg,
        (45, 45, 43),
        [(350, 400), (650, 400), (1000, 700), (0, 700)]
    )

    # Road markings
    for y in range(450, 700, 80):

        pygame.draw.line(
            bg,
            (90, 85, 75),
            (500, y),
            (500, y + 30),
            3
        )

    # Dead trees
    for tx in [50, 160, 900, 960]:

        pygame.draw.line(
            bg,
            (15, 20, 18),
            (tx, 420),
            (tx, 170),
            9
        )

        for i in range(5):

            pygame.draw.line(
                bg,
                (15, 20, 18),
                (tx, 280 - i * 30),
                (tx - 50, 230 - i * 30),
                5
            )

            pygame.draw.line(
                bg,
                (15, 20, 18),
                (tx, 280 - i * 30),
                (tx + 50, 230 - i * 30),
                5
            )

    # Fog
    fog = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    for i in range(5):

        pygame.draw.ellipse(
            fog,
            (180, 190, 200, 15),
            (i * 180, 400, 300, 100)
        )

    bg.blit(fog, (0, 0))

    return bg


background = create_background()



def load_image(name, size):

    path = os.path.join(ASSET_DIR, name)

    if not os.path.exists(path):

        print("Image not found:", path)

        return None

    try:

        image = pygame.image.load(path).convert_alpha()

        return pygame.transform.smoothscale(image, size)

    except pygame.error as e:

        print("Image error:", e)

        return None


zombie_images = [
    load_image("zombie1.png", (75, 90)),
    load_image("zombie2.png", (75, 90)),
    load_image("zombie3.png", (80, 95))
]

boss_image = load_image("boss_zombie.png", (140, 160))



player_x = WIDTH // 2
player_y = HEIGHT // 2

player_radius = 20

health = 3

ammo = 10
max_ammo = 10

score = 0
level = 1

shield_timer = 0
shoot_cooldown = 0
reload_cooldown = 0
damage_cooldown = 0

bullets = []
zombies = []




mp_hands = mp.solutions.hands

hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

cap = cv2.VideoCapture(0)




def distance(x1, y1, x2, y2):

    return math.hypot(x2 - x1, y2 - y1)


def spawn_zombie():

    side = random.choice(["top", "bottom", "left", "right"])

    if side == "top":

        x = random.randint(30, WIDTH - 30)
        y = -40

    elif side == "bottom":

        x = random.randint(30, WIDTH - 30)
        y = HEIGHT + 40

    elif side == "left":

        x = -40
        y = random.randint(30, HEIGHT - 30)

    else:

        x = WIDTH + 40
        y = random.randint(30, HEIGHT - 30)

    image = random.choice(zombie_images)

    zombies.append({

        "x": float(x),
        "y": float(y),

        "speed": random.uniform(1.2, 2.0) + level * 0.1,

        "health": 2 if level >= 3 else 1,

        "image": image,

        "size": 40,

        "boss": False

    })



def spawn_boss():

    zombies.append({

        "x": float(random.choice([0, WIDTH])),
        "y": float(random.randint(100, HEIGHT - 100)),

        "speed": 1.3,

        "health": 8,

        "image": boss_image,

        "size": 65,

        "boss": True

    })




def get_gesture(hand_landmarks):

    lm = hand_landmarks.landmark

    index_up = lm[8].y < lm[6].y

    middle_up = lm[12].y < lm[10].y

    ring_up = lm[16].y < lm[14].y

    pinky_up = lm[20].y < lm[18].y

    if index_up and middle_up and ring_up and pinky_up:

        return "open"

    if index_up and middle_up and not ring_up and not pinky_up:

        return "two"

    if not index_up and not middle_up and not ring_up and not pinky_up:

        return "fist"

    return "none"


def shoot():

    global ammo, shoot_cooldown

    if ammo <= 0 or shoot_cooldown > 0:

        return

    if not zombies:

        return

    nearest = min(
        zombies,
        key=lambda z: distance(
            player_x,
            player_y,
            z["x"],
            z["y"]
        )
    )

    dx = nearest["x"] - player_x

    dy = nearest["y"] - player_y

    length = max(math.hypot(dx, dy), 1)

    bullets.append({

        "x": float(player_x),
        "y": float(player_y),

        "dx": dx / length * 12,
        "dy": dy / length * 12

    })

    ammo -= 1

    shoot_cooldown = 18




def draw_zombie(zombie):

    x = int(zombie["x"])
    y = int(zombie["y"])

    image = zombie["image"]

    if image is not None:

        rect = image.get_rect(center=(x, y))

        screen.blit(image, rect)

    else:

        # Zombie shadow
        pygame.draw.ellipse(
            screen,
            BLACK,
            (x - 25, y + 25, 50, 15)
        )

        # Body
        body_color = (100, 120, 75)

        if zombie["boss"]:

            body_color = (120, 65, 65)

        pygame.draw.ellipse(
            screen,
            body_color,
            (x - 20, y - 10, 40, 50)
        )

        # Arms
        pygame.draw.line(
            screen,
            body_color,
            (x - 15, y),
            (x - 35, y + 20),
            12
        )

        pygame.draw.line(
            screen,
            body_color,
            (x + 15, y),
            (x + 35, y + 20),
            12
        )

        # Head
        pygame.draw.circle(
            screen,
            body_color,
            (x, y - 22),
            17
        )

        # Red eyes
        pygame.draw.circle(
            screen,
            RED,
            (x - 7, y - 25),
            4
        )

        pygame.draw.circle(
            screen,
            RED,
            (x + 7, y - 25),
            4
        )

        # Mouth
        pygame.draw.line(
            screen,
            BLACK,
            (x - 7, y - 14),
            (x + 7, y - 14),
            3
        )

        # Legs
        pygame.draw.line(
            screen,
            BLACK,
            (x - 10, y + 30),
            (x - 15, y + 45),
            9
        )

        pygame.draw.line(
            screen,
            BLACK,
            (x + 10, y + 30),
            (x + 15, y + 45),
            9
        )




def draw_player():

    color = YELLOW if shield_timer > 0 else BLUE

    pygame.draw.circle(
        screen,
        color,
        (player_x, player_y),
        player_radius
    )

    pygame.draw.circle(
        screen,
        WHITE,
        (player_x, player_y),
        7
    )

    if shield_timer > 0:

        pygame.draw.circle(
            screen,
            YELLOW,
            (player_x, player_y),
            42,
            3
        )




def draw_health():

    for i in range(3):

        color = RED if i < health else (60, 60, 60)

        pygame.draw.rect(
            screen,
            color,
            (25 + i * 42, 75, 32, 18),
            border_radius=5
        )




def game_over_screen():

    screen.fill(BLACK)

    title = pygame.font.SysFont(
        "Arial",
        70,
        bold=True
    )

    text = title.render(
        "GAME OVER",
        True,
        RED
    )

    score_text = font.render(
        f"Final Score: {score}",
        True,
        WHITE
    )

    restart_text = font.render(
        "Press R to Restart | ESC to Exit",
        True,
        YELLOW
    )

    screen.blit(
        text,
        text.get_rect(center=(WIDTH // 2, 270))
    )

    screen.blit(
        score_text,
        score_text.get_rect(center=(WIDTH // 2, 350))
    )

    screen.blit(
        restart_text,
        restart_text.get_rect(center=(WIDTH // 2, 420))
    )

    pygame.display.flip()




for _ in range(5):

    spawn_zombie()




running = True

game_over = False

while running:

    clock.tick(FPS)

    # EVENTS
    for event in pygame.event.get():

        if event.type == pygame.QUIT:

            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:

                running = False

            if game_over and event.key == pygame.K_r:

                player_x = WIDTH // 2
                player_y = HEIGHT // 2

                health = 3
                ammo = max_ammo

                score = 0
                level = 1

                bullets.clear()
                zombies.clear()

                for _ in range(5):

                    spawn_zombie()

                game_over = False

    if game_over:

        game_over_screen()

        continue

    ret, frame = cap.read()

    if ret:

        frame = cv2.flip(frame, 1)

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        result = hands.process(rgb)

        if result.multi_hand_landmarks:

            hand = result.multi_hand_landmarks[0]

            index_tip = hand.landmark[8]

            player_x = int(index_tip.x * WIDTH)

            player_y = int(index_tip.y * HEIGHT)

            player_x = max(20, min(WIDTH - 20, player_x))

            player_y = max(20, min(HEIGHT - 20, player_y))

            gesture = get_gesture(hand)

            if gesture == "fist":

                shoot()

            elif gesture == "open":

                if reload_cooldown <= 0:

                    ammo = max_ammo

                    reload_cooldown = 60

            elif gesture == "two":

                shield_timer = 180

        else:

            gesture = "none"

        cv2.imshow("AI Zombie Camera", frame)

        if cv2.waitKey(1) & 0xFF == 27:

            running = False


    shoot_cooldown = max(0, shoot_cooldown - 1)

    reload_cooldown = max(0, reload_cooldown - 1)

    shield_timer = max(0, shield_timer - 1)

    damage_cooldown = max(0, damage_cooldown - 1)


    for bullet in bullets[:]:

        bullet["x"] += bullet["dx"]

        bullet["y"] += bullet["dy"]

        if (
            bullet["x"] < 0
            or bullet["x"] > WIDTH
            or bullet["y"] < 0
            or bullet["y"] > HEIGHT
        ):

            bullets.remove(bullet)



    for zombie in zombies:

        dx = player_x - zombie["x"]

        dy = player_y - zombie["y"]

        dist = max(math.hypot(dx, dy), 1)

        zombie["x"] += dx / dist * zombie["speed"]

        zombie["y"] += dy / dist * zombie["speed"]


    for bullet in bullets[:]:

        for zombie in zombies[:]:

            hit_distance = distance(
                bullet["x"],
                bullet["y"],
                zombie["x"],
                zombie["y"]
            )

            if hit_distance < zombie["size"] + 8:

                if bullet in bullets:

                    bullets.remove(bullet)

                zombie["health"] -= 1

                if zombie["health"] <= 0:

                    was_boss = zombie["boss"]

                    zombies.remove(zombie)

                    score += 5 if was_boss else 1

                    spawn_zombie()

                    if score >= level * 10:

                        level += 1

                        for _ in range(2):

                            spawn_zombie()

                    if level % 5 == 0:

                        if not any(z["boss"] for z in zombies):

                            spawn_boss()

                break



    if shield_timer <= 0 and damage_cooldown <= 0:

        for zombie in zombies[:]:

            if distance(
                player_x,
                player_y,
                zombie["x"],
                zombie["y"]
            ) < zombie["size"] + player_radius:

                health -= 1

                damage_cooldown = 75

                zombie["x"] += (zombie["x"] - player_x) * 0.7

                zombie["y"] += (zombie["y"] - player_y) * 0.7

                if health <= 0:

                    game_over = True

                break


    screen.blit(background, (0, 0))

  

    for bullet in bullets:

        pygame.draw.circle(
            screen,
            YELLOW,
            (int(bullet["x"]), int(bullet["y"])),
            7
        )

        pygame.draw.circle(
            screen,
            WHITE,
            (int(bullet["x"]), int(bullet["y"])),
            3
        )

      # =================================

    for zombie in zombies:

        draw_zombie(zombie)


    draw_player()


    score_text = font.render(
        f"SCORE: {score}",
        True,
        WHITE
    )

    ammo_text = font.render(
        f"AMMO: {ammo}/{max_ammo}",
        True,
        YELLOW
    )

    level_text = font.render(
        f"LEVEL: {level}",
        True,
        WHITE
    )

    shield_text = font.render(
        f"SHIELD: {'ON' if shield_timer > 0 else 'OFF'}",
        True,
        YELLOW
    )

    zombie_text = font.render(
        f"ZOMBIES: {len(zombies)}",
        True,
        RED
    )

    screen.blit(score_text, (20, 20))

    draw_health()

    screen.blit(ammo_text, (20, 110))

    screen.blit(level_text, (20, 150))

    screen.blit(shield_text, (20, 190))

    screen.blit(
        zombie_text,
        (WIDTH - 200, 20)
    )



    instructions = [
        "FIST - SHOOT",
        "OPEN PALM - RELOAD",
        "TWO FINGERS - SHIELD",
        "INDEX FINGER - MOVE"
    ]

    for i, instruction in enumerate(instructions):

        text = small_font.render(
            instruction,
            True,
            WHITE
        )

        screen.blit(
            text,
            (WIDTH - 220, HEIGHT - 110 + i * 23)
        )

    pygame.display.flip()




cap.release()

hands.close()

cv2.destroyAllWindows()

pygame.quit()