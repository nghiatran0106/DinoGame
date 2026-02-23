import pygame
import random
import os
import pickle
import time

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Window setup
WIDTH, HEIGHT = 623, 382
window = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Dino Runner")

# Colors
WHITE = (255, 255, 255)
SKY_BLUE = (135, 206, 235)
SAND_YELLOW = (222, 182, 133)
DINO_ORANGE = (255, 165, 0)
CACTUS_GREEN = (34, 139, 34)
TEXT_RED = (255, 69, 0)
OUTLINE_BLACK = (0, 0, 0)
CLOUD_WHITE = (255, 255, 255)
FIRE_RED = (255, 0, 0)
FIRE_YELLOW = (255, 215, 0)
POWERUP_PURPLE = (186, 85, 211)
BIRD_BROWN = (165, 42, 42)

# Load assets
image_folder = os.getcwd()

def load_image(filename, size=None):
    path = os.path.join(image_folder, filename)
    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, size) if size else img
    except pygame.error:
        print(f"WARNING: {filename} NOT FOUND!")
        return None

dino_img1 = load_image("Dino1.png", (40, 40))
dino_img2 = load_image("Dino2.png", (40, 40))
dino_fire_img = load_image("DinoFire.png", (40, 40))
cactus_img = load_image("Cactus.png", (20, 40))
bg_img = load_image("Background.png", (WIDTH, HEIGHT))
powerup_img = load_image("PowerUp.png", (30, 30))
bird_img1 = load_image("Bird1.png", (40, 30))
bird_img2 = load_image("Bird2.png", (40, 30))

cloud_img1 = load_image("cloud1.png", (120, 60))
cloud_img2 = load_image("cloud2.png", (120, 60))
cloud_img3 = load_image("cloud3.png", (120, 60))
cloud_img4 = load_image("cloud4.png", (120, 60))
cloud_images = [cloud_img1, cloud_img2, cloud_img3, cloud_img4]

# Load background music
try:
    pygame.mixer.music.load('background_music.mp3')
    pygame.mixer.music.set_volume(0.5)
    pygame.mixer.music.play(-1)
except pygame.error:
    print("WARNING: Could not load background music!")

# Load sounds
try:
    jump_sound = pygame.mixer.Sound("jump.wav")
    crash_sound = pygame.mixer.Sound("crash.wav")
    powerup_sound = pygame.mixer.Sound("powerup.wav")
    fire_sound = pygame.mixer.Sound("fire.wav")
except (pygame.error, FileNotFoundError) as e:
    print(f"WARNING: Sound files not found! Error: {e}")
    jump_sound = crash_sound = powerup_sound = fire_sound = None

# High score persistence
def load_high_score():
    try:
        with open("high_score.pkl", "rb") as f:
            return pickle.load(f)
    except (FileNotFoundError, pickle.PickleError):
        return 0

def save_high_score(score):
    try:
        with open("high_score.pkl", "wb") as f:
            pickle.dump(score, f)
    except Exception as e:
        print(f"Error saving high score: {e}")

# Dino properties
dino_x, dino_y = 50, HEIGHT - 60
dino_velocity, GRAVITY, JUMP_POWER = 0, 0.8, -15
dino_width, dino_height = 40, 40
dino_frame, frame_switch = 0, 0
is_jumping = False

# Ground properties
ground_x, base_speed, ground_speed = 0, 5, 5
MAX_SPEED = 15  # Tốc độ tối đa đạt được vào giây thứ 100
SPEED_INCREASE_INTERVAL = 20  # Tăng tốc mỗi 20 giây
SPEED_START_TIME = 30  # Bắt đầu tăng tốc từ giây thứ 30

# Obstacle properties
obstacles = []  # Danh sách chung cho cả cactus và bird
spawn_timer = 0
SPAWN_INTERVAL = 60  # Cố định 60 frame = 1 giây ở 60 FPS
BIRD_DELAY = 30  # Thời gian trì hoãn bird xuất hiện (giây)

# Bird properties
bird_animation_timer = 0

# Cloud properties
clouds = []
CLOUD_SPAWN_INTERVAL = 120
cloud_timer = 0

# Power-up properties
powerups = []
POWERUP_INTERVAL = 600  # 600 frame = 10 giây ở 60 FPS
powerup_timer = 0

# Fire breath properties
has_fire_power = False
fire_start_time = 0
FIRE_DURATION = 10
fire_beam = None
fire_particles = []
pause_start_time = 0
total_paused_time = 0

# Game state
game_over, score, high_score = False, 0, load_high_score()
paused = False
start_time = time.time()
last_speed_update = 0  # Theo dõi thời gian cập nhật tốc độ cuối cùng

# Clock
clock = pygame.time.Clock()

# Text drawing function
def draw_text_with_outline(surface, text, font, color, outline_color, x, y):
    text_surface = font.render(text, True, color)
    outline_surface = font.render(text, True, outline_color)
    for dx in [-1, 1]:
        for dy in [-1, 1]:
            surface.blit(outline_surface, (x + dx, y + dy))
    surface.blit(text_surface, (x, y))

# Initial clouds
for _ in range(3):
    cloud_y = random.randint(20, 150)
    cloud_type = random.randint(0, len(cloud_images) - 1)
    cloud_x = random.randint(0, WIDTH)
    if cloud_images[cloud_type] is not None:
        clouds.append((cloud_x, cloud_y, cloud_type))

# Game loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                if not game_over and not paused and dino_y >= HEIGHT - 60:
                    dino_velocity = JUMP_POWER
                    is_jumping = True
                    if jump_sound:
                        pygame.mixer.Channel(1).play(jump_sound)
            elif event.key == pygame.K_r and game_over:
                dino_y, dino_velocity = HEIGHT - 60, 0
                is_jumping = False
                obstacles.clear()
                clouds.clear()
                powerups.clear()
                fire_particles.clear()
                has_fire_power = False
                fire_beam = None
                pause_start_time = 0
                total_paused_time = 0
                for _ in range(3):
                    cloud_y = random.randint(20, 150)
                    cloud_type = random.randint(0, len(cloud_images) - 1)
                    cloud_x = random.randint(0, WIDTH)
                    if cloud_images[cloud_type] is not None:
                        clouds.append((cloud_x, cloud_y, cloud_type))
                game_over, score = False, 0
                spawn_timer, cloud_timer, powerup_timer = 0, 0, 0
                ground_speed = base_speed
                start_time = time.time()
                last_speed_update = 0
            elif event.key == pygame.K_p:
                paused = not paused
                if paused:
                    pygame.mixer.music.pause()
                    pause_start_time = time.time()
                    if has_fire_power and pygame.mixer.Channel(0).get_busy():
                        pygame.mixer.Channel(0).pause()
                else:
                    pygame.mixer.music.unpause()
                    if pause_start_time > 0:
                        paused_duration = time.time() - pause_start_time
                        total_paused_time += paused_duration
                        if has_fire_power:
                            fire_start_time += paused_duration
                    if has_fire_power and pygame.mixer.Channel(0).get_busy():
                        pygame.mixer.Channel(0).unpause()
            elif event.key == pygame.K_ESCAPE:
                running = False

    if not game_over and not paused:
        score = int(time.time() - start_time - total_paused_time)

        # Tăng tốc độ mỗi 20 giây từ giây thứ 30, tối đa tại 100s
        if score >= SPEED_START_TIME:
            elapsed_since_update = score - last_speed_update
            if elapsed_since_update >= SPEED_INCREASE_INTERVAL:
                intervals_passed = (score - SPEED_START_TIME) // SPEED_INCREASE_INTERVAL
                ground_speed = min(base_speed + intervals_passed * 2, MAX_SPEED)
                last_speed_update = score - (score % SPEED_INCREASE_INTERVAL)
            if score >= 100:
                ground_speed = MAX_SPEED

        if has_fire_power:
            current_time = time.time()
            if current_time - fire_start_time >= FIRE_DURATION:
                has_fire_power = False
                fire_beam = None
            else:
                fire_beam = pygame.Rect(dino_x + dino_width, dino_y + 10, WIDTH - dino_x - dino_width, 20)
                ground_speed_with_fire = ground_speed * 1.5
                for i in range(5):
                    fire_particles.append([
                        dino_x + dino_width,
                        dino_y + 15 + random.randint(-10, 10),
                        random.randint(5, 15),
                        random.uniform(ground_speed_with_fire * 1.5, ground_speed_with_fire * 2),
                        random.choice([FIRE_RED, FIRE_YELLOW])
                    ])
                if fire_sound and not pygame.mixer.Channel(0).get_busy():
                    pygame.mixer.Channel(0).play(fire_sound, loops=-1)

        if not has_fire_power and pygame.mixer.Channel(0).get_busy():
            pygame.mixer.Channel(0).stop()

        new_particles = []
        for particle in fire_particles:
            px, py, psize, pspeed, pcolor = particle
            px += pspeed
            psize -= 0.2
            if psize > 0 and px < WIDTH:
                new_particles.append([px, py, psize, pspeed, pcolor])
        fire_particles = new_particles

        dino_velocity += GRAVITY
        dino_y += dino_velocity
        if dino_y > HEIGHT - 60:
            dino_y = HEIGHT - 60
            dino_velocity = 0
            is_jumping = False
        if not is_jumping:
            frame_switch += 1
            if frame_switch % 10 == 0:
                dino_frame = 1 - dino_frame

        ground_x = (ground_x - ground_speed) % WIDTH

        # Obstacle spawning logic - Spawn liên tục mỗi 1 giây, ngẫu nhiên cactus hoặc bird
        spawn_timer += 1
        current_time = time.time() - start_time - total_paused_time

        if spawn_timer >= SPAWN_INTERVAL:
            if current_time < BIRD_DELAY:
                spawn_type = 'cactus'
            else:
                spawn_type = random.choice(['cactus', 'bird'])

            if spawn_type == 'cactus':
                obstacles.append(['cactus', WIDTH, HEIGHT - 40])
            elif spawn_type == 'bird':
                bird_height = random.randint(HEIGHT - 120, HEIGHT - 60)
                y_speed = random.uniform(1, 2)
                direction = 1
                obstacles.append(['bird', WIDTH, bird_height, 0, y_speed, direction])

            spawn_timer = 0

        # Bird animation
        bird_animation_timer += 1
        if bird_animation_timer >= 8:
            bird_animation_timer = 0
            for obstacle in obstacles:
                if obstacle[0] == 'bird':
                    obstacle[3] = 1 - obstacle[3]

        # Power-up spawning - Spawn mỗi 10 giây với xác suất 50%
        powerup_timer += 1
        if powerup_timer >= POWERUP_INTERVAL:
            if random.random() < 0.5:
                powerups.append([WIDTH, random.randint(HEIGHT - 150, HEIGHT - 70)])
            powerup_timer = 0

        # Cloud spawning
        cloud_timer += 1
        if cloud_timer >= CLOUD_SPAWN_INTERVAL:
            cloud_y = random.randint(20, 180)
            cloud_type = random.randint(0, len(cloud_images) - 1)
            scale_factor = random.uniform(0.8, 1.5)
            if cloud_images[cloud_type] is not None:
                clouds.append((WIDTH, cloud_y, cloud_type, scale_factor))
            cloud_timer = 0
            CLOUD_SPAWN_INTERVAL = random.randint(100, 200)

        # Move obstacles
        new_obstacles = []
        for obstacle in obstacles:
            if obstacle[0] == 'cactus':
                ox, oy = obstacle[1], obstacle[2]
                new_x = ox - ground_speed
                if fire_beam and fire_beam.colliderect(pygame.Rect(ox, oy, 20, 40)):
                    continue
                if new_x > -20:
                    new_obstacles.append(['cactus', new_x, oy])
            elif obstacle[0] == 'bird':
                bx, by, bframe, y_speed, direction = obstacle[1], obstacle[2], obstacle[3], obstacle[4], obstacle[5]
                new_x = bx - ground_speed
                new_y = by + y_speed * direction
                if new_y <= HEIGHT - 120:
                    direction = 1
                elif new_y >= HEIGHT - 60:
                    direction = -1
                if fire_beam and fire_beam.colliderect(pygame.Rect(bx, by, 40, 30)):
                    continue
                if new_x > -40:
                    new_obstacles.append(['bird', new_x, new_y, bframe, y_speed, direction])
        obstacles = new_obstacles

        # Move power-ups
        new_powerups = []
        for powerup in powerups:
            px, py = powerup
            new_px = px - ground_speed
            if pygame.Rect(dino_x, dino_y, dino_width, dino_height).colliderect(pygame.Rect(px, py, 30, 30)):
                has_fire_power = True
                fire_start_time = time.time()
                if powerup_sound:
                    pygame.mixer.Channel(2).play(powerup_sound)
            elif new_px > -30:
                new_powerups.append([new_px, py])
        powerups = new_powerups

        # Move clouds
        new_clouds = []
        for cloud_data in clouds:
            if len(cloud_data) == 3:
                cx, cy, ct = cloud_data
                cloud_speed = ground_speed * random.uniform(0.3, 0.7)
                new_x = cx - cloud_speed
                if new_x > -120:
                    new_clouds.append((new_x, cy, ct))
            else:
                cx, cy, ct, scale = cloud_data
                cloud_speed = ground_speed * random.uniform(0.3, 0.7)
                new_x = cx - cloud_speed
                if new_x > -120:
                    new_clouds.append((new_x, cy, ct, scale))
        clouds = new_clouds

        # Collision detection
        dino_rect = pygame.Rect(dino_x + 5, dino_y + 5, dino_width - 10, dino_height - 5)
        for obstacle in obstacles:
            if obstacle[0] == 'cactus':
                ox, oy = obstacle[1], obstacle[2]
                obstacle_rect = pygame.Rect(ox + 5, oy, 10, 40)
                if dino_rect.colliderect(obstacle_rect):
                    game_over = True
                    if crash_sound:
                        pygame.mixer.Channel(3).play(crash_sound)
                    if score > high_score:
                        high_score = score
                        save_high_score(high_score)
            elif obstacle[0] == 'bird':
                bx, by = obstacle[1], obstacle[2]
                bird_rect = pygame.Rect(bx + 5, by + 5, 30, 20)
                if dino_rect.colliderect(bird_rect):
                    game_over = True
                    if crash_sound:
                        pygame.mixer.Channel(3).play(crash_sound)
                    if score > high_score:
                        high_score = score
                        save_high_score(high_score)

    # Drawing
    if bg_img:
        window.blit(bg_img, (0, 0))
    else:
        window.fill(SKY_BLUE)

    for cloud_data in clouds:
        if len(cloud_data) == 3:
            cx, cy, cloud_type = cloud_data
            scale_factor = 1.0
        else:
            cx, cy, cloud_type, scale_factor = cloud_data
        if 0 <= cloud_type < len(cloud_images) and cloud_images[cloud_type]:
            orig_cloud = cloud_images[cloud_type]
            scaled_size = (int(120 * scale_factor), int(60 * scale_factor))
            scaled_cloud = pygame.transform.scale(orig_cloud, scaled_size)
            window.blit(scaled_cloud, (int(cx), int(cy)))
        else:
            ellipse_width = int(120 * scale_factor)
            ellipse_height = int(60 * scale_factor)
            pygame.draw.ellipse(window, CLOUD_WHITE, (int(cx), int(cy), ellipse_width, ellipse_height))

    for particle in fire_particles:
        px, py, psize, _, pcolor = particle
        pygame.draw.circle(window, pcolor, (int(px), int(py)), int(psize))

    pygame.draw.rect(window, SAND_YELLOW, (int(ground_x), HEIGHT - 20, WIDTH, 20))
    pygame.draw.rect(window, SAND_YELLOW, (int(ground_x) - WIDTH, HEIGHT - 20, WIDTH, 20))

    for obstacle in obstacles:
        if obstacle[0] == 'cactus':
            ox, oy = obstacle[1], obstacle[2]
            if cactus_img:
                window.blit(cactus_img, (int(ox), int(oy)))
            else:
                pygame.draw.rect(window, CACTUS_GREEN, (int(ox), int(oy), 20, 40))
        elif obstacle[0] == 'bird':
            bx, by, bframe = obstacle[1], obstacle[2], obstacle[3]
            if bird_img1 and bird_img2:
                bird_image = bird_img1 if bframe == 0 else bird_img2
                window.blit(bird_image, (int(bx), int(by)))
            else:
                pygame.draw.ellipse(window, BIRD_BROWN, (int(bx), int(by), 40, 20))
                if bframe == 0:
                    pygame.draw.ellipse(window, BIRD_BROWN, (int(bx) + 10, int(by) - 10, 20, 10))
                else:
                    pygame.draw.ellipse(window, BIRD_BROWN, (int(bx) + 10, int(by) + 15, 20, 10))

    if has_fire_power and dino_fire_img:
        window.blit(dino_fire_img, (dino_x, dino_y))
    elif dino_img1 and dino_img2:
        dino_image = dino_img1 if is_jumping or dino_frame == 0 else dino_img2
        window.blit(dino_image, (dino_x, dino_y))
    else:
        dino_color = FIRE_RED if has_fire_power else DINO_ORANGE
        pygame.draw.rect(window, dino_color, (dino_x, dino_y, dino_width, dino_height))

    for px, py in powerups:
        if powerup_img:
            window.blit(powerup_img, (int(px), int(py)))
        else:
            pygame.draw.circle(window, POWERUP_PURPLE, (int(px) + 15, int(py) + 15), 15)
            pulse = abs(pygame.time.get_ticks() % 1000 - 500) / 500
            inner_radius = max(5, 10 * pulse)
            pygame.draw.circle(window, FIRE_RED, (int(px) + 15, int(py) + 15), inner_radius)

    if has_fire_power:
        current_time = time.time()
        remaining_pct = max(0, 1 - (current_time - fire_start_time) / FIRE_DURATION)
        pygame.draw.rect(window, (100, 100, 100), (10, 40, 200, 15))
        pygame.draw.rect(window, FIRE_RED, (10, 40, int(200 * remaining_pct), 15))
        timer_font = pygame.font.SysFont(None, 20)
        timer_text = f"FIRE POWER: {int(FIRE_DURATION - (current_time - fire_start_time))}s"
        draw_text_with_outline(window, timer_text, timer_font, WHITE, OUTLINE_BLACK, 15, 42)

    font = pygame.font.SysFont(None, 30)
    score_text = f"Time: {score}s  High: {high_score}s Speed: {ground_speed:.1f}"
    draw_text_with_outline(window, score_text, font, TEXT_RED, OUTLINE_BLACK, 10, 10)

    pause_status_font = pygame.font.SysFont(None, 24)
    pause_status_text = "PAUSED" if paused else "RUNNING"
    pause_text_width = pause_status_font.size(pause_status_text)[0]
    draw_text_with_outline(window, pause_status_text, pause_status_font, TEXT_RED, OUTLINE_BLACK,
                          WIDTH - pause_text_width - 10, 10)

    if game_over:
        game_over_font = pygame.font.SysFont(None, 50)
        game_over_text = "Game Over! Press R to Restart"
        text_width = game_over_font.size(game_over_text)[0]
        draw_text_with_outline(window, game_over_text, game_over_font, TEXT_RED, OUTLINE_BLACK,
                              WIDTH // 2 - text_width // 2, HEIGHT // 2)

    if paused and not game_over:
        pause_font = pygame.font.SysFont(None, 50)
        pause_text = "Press P to Resume"
        text_width = pause_font.size(pause_text)[0]
        draw_text_with_outline(window, pause_text, pause_font, TEXT_RED, OUTLINE_BLACK,
                              WIDTH // 2 - text_width // 2, HEIGHT // 2)

    controls_font = pygame.font.SysFont(None, 20)
    controls_text = "SPACE: Jump | P: Pause | R: Restart | ESC: Quit"
    draw_text_with_outline(window, controls_text, controls_font, WHITE, OUTLINE_BLACK, 10, HEIGHT - 15)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
save_high_score(high_score)