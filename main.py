"""
Mini Mario Platformer
=====================

A beginner-friendly 2D platformer built with Python and Pygame.

The player can run left/right, jump (with gravity), collect coins, avoid
patrolling enemies, and reach the finish flag to win.

This single file demonstrates core game-development concepts:
  - A fixed-timestep game loop
  - Keyboard input handling
  - Gravity and jump physics (with no double-jumping)
  - Axis-separated collision detection against platforms
  - Sprite groups (player, platforms, coins, enemies, flag)
  - A score system with on-screen HUD
  - Game-state management (Start / Playing / Game Over / Win)

Run it with:   python main.py
"""

import asyncio

import pygame

# --------------------------------------------------------------------------- #
# Configuration / constants
# --------------------------------------------------------------------------- #
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colours (R, G, B)
SKY_BLUE = (135, 206, 235)
GROUND_GREEN = (76, 153, 0)
PLATFORM_BROWN = (153, 102, 51)
PLAYER_RED = (220, 50, 50)
COIN_GOLD = (255, 215, 0)
ENEMY_PURPLE = (128, 0, 128)
FLAG_GREEN = (0, 180, 0)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
DARK = (30, 30, 30)

# Physics tuning
GRAVITY = 0.8          # downward acceleration applied every frame
PLAYER_SPEED = 5       # horizontal move speed (pixels / frame)
JUMP_STRENGTH = -16     # initial upward velocity when jumping (negative = up)

# Game states
STATE_START = "start"
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"
STATE_WIN = "win"


# --------------------------------------------------------------------------- #
# Sprites
# --------------------------------------------------------------------------- #
class Player(pygame.sprite.Sprite):
    """The controllable character. Handles movement, gravity and jumping."""

    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((32, 48))
        self.image.fill(PLAYER_RED)
        self.rect = self.image.get_rect(topleft=(x, y))

        # Remember the starting position so we can respawn on restart.
        self.start_pos = (x, y)

        # Velocity components.
        self.vel_x = 0
        self.vel_y = 0

        # True only while standing on a platform. Prevents double-jumping.
        self.on_ground = False

    def jump(self):
        """Jump only when standing on solid ground (no mid-air double jump)."""
        if self.on_ground:
            self.vel_y = JUMP_STRENGTH
            self.on_ground = False

    def update(self, platforms):
        """Apply movement + gravity, then resolve collisions one axis at a time."""
        # --- Horizontal movement & collision ---
        self.rect.x += self.vel_x
        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.vel_x > 0:                       # moving right
                    self.rect.right = platform.rect.left
                elif self.vel_x < 0:                     # moving left
                    self.rect.left = platform.rect.right

        # Keep the player inside the level bounds: walking past the left
        # edge used to drop them off the ground strip to an invisible death.
        if self.rect.left < 0:
            self.rect.left = 0
        elif self.rect.right > SCREEN_WIDTH:
            self.rect.right = SCREEN_WIDTH

        # --- Gravity ---
        self.vel_y += GRAVITY
        # Clamp falling speed so we never tunnel through thin platforms.
        if self.vel_y > 18:
            self.vel_y = 18

        # --- Vertical movement & collision ---
        self.rect.y += self.vel_y
        self.on_ground = False
        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.vel_y > 0:                       # falling -> landed
                    self.rect.bottom = platform.rect.top
                    self.vel_y = 0
                    self.on_ground = True
                elif self.vel_y < 0:                     # jumping -> bonk head
                    self.rect.top = platform.rect.bottom
                    self.vel_y = 0

    def reset(self):
        """Return the player to the level start (used when restarting)."""
        self.rect.topleft = self.start_pos
        self.vel_x = 0
        self.vel_y = 0
        self.on_ground = False


class Platform(pygame.sprite.Sprite):
    """A solid block the player can stand on or bump into."""

    def __init__(self, x, y, width, height, color=PLATFORM_BROWN):
        super().__init__()
        self.image = pygame.Surface((width, height))
        self.image.fill(color)
        self.rect = self.image.get_rect(topleft=(x, y))


class Coin(pygame.sprite.Sprite):
    """A collectible that adds to the score when touched."""

    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((20, 20), pygame.SRCALPHA)
        # Draw a simple gold circle so we don't need image assets.
        pygame.draw.circle(self.image, COIN_GOLD, (10, 10), 10)
        pygame.draw.circle(self.image, WHITE, (10, 10), 10, 2)
        self.rect = self.image.get_rect(topleft=(x, y))


class Enemy(pygame.sprite.Sprite):
    """A simple enemy that patrols back and forth between two x positions."""

    def __init__(self, x, y, left_bound, right_bound, speed=2):
        super().__init__()
        self.image = pygame.Surface((32, 32))
        self.image.fill(ENEMY_PURPLE)
        self.rect = self.image.get_rect(topleft=(x, y))

        self.left_bound = left_bound
        self.right_bound = right_bound
        self.speed = speed
        self.direction = 1  # 1 = right, -1 = left

    def update(self):
        """Move horizontally and flip direction at the patrol boundaries."""
        self.rect.x += self.speed * self.direction
        if self.rect.left <= self.left_bound:
            self.rect.left = self.left_bound
            self.direction = 1
        elif self.rect.right >= self.right_bound:
            self.rect.right = self.right_bound
            self.direction = -1


class Flag(pygame.sprite.Sprite):
    """The finish flag. Touching it wins the level."""

    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((40, 80), pygame.SRCALPHA)
        # Pole.
        pygame.draw.rect(self.image, DARK, (4, 0, 4, 80))
        # Triangular flag.
        pygame.draw.polygon(self.image, FLAG_GREEN, [(8, 5), (38, 18), (8, 32)])
        self.rect = self.image.get_rect(topleft=(x, y))


# --------------------------------------------------------------------------- #
# Level definition
# --------------------------------------------------------------------------- #
def build_level():
    """Create and return all sprite groups for the level.

    Keeping the layout in one place makes it easy to tweak or add new levels.
    """
    platforms = pygame.sprite.Group()
    coins = pygame.sprite.Group()
    enemies = pygame.sprite.Group()

    # Ground (a long strip along the bottom).
    platforms.add(Platform(0, SCREEN_HEIGHT - 40, SCREEN_WIDTH, 40, GROUND_GREEN))

    # Floating platforms: (x, y, width, height)
    platform_layout = [
        (120, 460, 120, 20),
        (320, 380, 120, 20),
        (520, 300, 120, 20),
        (660, 460, 120, 20),
        (40, 300, 90, 20),
    ]
    for x, y, w, h in platform_layout:
        platforms.add(Platform(x, y, w, h))

    # Coins scattered around the level: (x, y)
    coin_layout = [
        (160, 420), (360, 340), (560, 260), (700, 420),
        (60, 260), (400, 520), (240, 520), (600, 520),
    ]
    for x, y in coin_layout:
        coins.add(Coin(x, y))

    # Enemies: (start_x, y, left_bound, right_bound, speed)
    enemies.add(Enemy(300, SCREEN_HEIGHT - 72, 260, 480, 2))
    enemies.add(Enemy(560, 268, 520, 640, 2))

    # Finish flag near the right edge, sitting on the ground.
    flag = Flag(SCREEN_WIDTH - 60, SCREEN_HEIGHT - 120)

    return platforms, coins, enemies, flag


# --------------------------------------------------------------------------- #
# Text helpers
# --------------------------------------------------------------------------- #
_FONT_CACHE = {}


def get_font(size):
    """Return a cached font: building a SysFont every call is expensive,
    and draw_text runs several times per frame (very noticeable in the
    WebAssembly build)."""
    font = _FONT_CACHE.get(size)
    if font is None:
        font = pygame.font.SysFont("Arial", size, bold=True)
        _FONT_CACHE[size] = font
    return font


def draw_text(surface, text, size, x, y, color=WHITE, center=True):
    """Render a line of text and blit it to the surface."""
    font = get_font(size)
    rendered = font.render(text, True, color)
    rect = rendered.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    surface.blit(rendered, rect)


def draw_start_screen(surface):
    """Draw the title, instructions and prompt to begin."""
    surface.fill(SKY_BLUE)
    draw_text(surface, "Mini Mario Platformer", 56, SCREEN_WIDTH // 2, 140, DARK)
    draw_text(surface, "How to play", 32, SCREEN_WIDTH // 2, 240, BLACK)
    instructions = [
        "Arrow Keys / A & D  -  Move left and right",
        "Space / Up / W  -  Jump  (no double jump!)",
        "Collect coins to raise your score",
        "Avoid the purple enemies",
        "Reach the green flag to win",
    ]
    y = 290
    for line in instructions:
        draw_text(surface, line, 24, SCREEN_WIDTH // 2, y, BLACK)
        y += 36
    draw_text(surface, "Press SPACE to start", 30, SCREEN_WIDTH // 2, 520, PLAYER_RED)


def draw_end_screen(surface, won, score):
    """Draw the win or game-over screen with the final score."""
    surface.fill(DARK if not won else (20, 60, 20))
    if won:
        draw_text(surface, "You Win!", 64, SCREEN_WIDTH // 2, 200, COIN_GOLD)
    else:
        draw_text(surface, "Game Over", 64, SCREEN_WIDTH // 2, 200, PLAYER_RED)
    draw_text(surface, f"Final Score: {score}", 36, SCREEN_WIDTH // 2, 300, WHITE)
    draw_text(surface, "Press R to play again", 28, SCREEN_WIDTH // 2, 380, WHITE)
    draw_text(surface, "Press Q or Esc to quit", 24, SCREEN_WIDTH // 2, 430, WHITE)


# --------------------------------------------------------------------------- #
# Main game
# --------------------------------------------------------------------------- #
async def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Mini Mario Platformer")
    clock = pygame.time.Clock()

    # Build the initial level and player.
    platforms, coins, enemies, flag = build_level()
    player = Player(40, SCREEN_HEIGHT - 100)

    score = 0
    state = STATE_START

    def restart():
        """Rebuild everything for a fresh playthrough."""
        nonlocal platforms, coins, enemies, flag, score
        platforms, coins, enemies, flag = build_level()
        player.reset()
        score = 0

    running = True
    while running:
        clock.tick(FPS)

        # ----------------------------------------------------------------- #
        # Event handling
        # ----------------------------------------------------------------- #
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_q, pygame.K_ESCAPE):
                    running = False

                if state == STATE_START and event.key == pygame.K_SPACE:
                    restart()
                    state = STATE_PLAYING

                elif state == STATE_PLAYING and event.key in (
                    pygame.K_SPACE, pygame.K_UP, pygame.K_w,
                ):
                    player.jump()

                elif state in (STATE_GAME_OVER, STATE_WIN) and event.key == pygame.K_r:
                    restart()
                    state = STATE_PLAYING

        # ----------------------------------------------------------------- #
        # Update
        # ----------------------------------------------------------------- #
        if state == STATE_PLAYING:
            # Held-key movement (checked every frame for smooth control).
            keys = pygame.key.get_pressed()
            player.vel_x = 0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                player.vel_x = -PLAYER_SPEED
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                player.vel_x = PLAYER_SPEED

            player.update(platforms)
            enemies.update()

            # Coin collection: remove touched coins and bump the score.
            collected = pygame.sprite.spritecollide(player, coins, dokill=True)
            score += len(collected) * 10

            # Enemy collision -> game over.
            if pygame.sprite.spritecollideany(player, enemies):
                state = STATE_GAME_OVER

            # Falling off the bottom of the screen -> game over.
            if player.rect.top > SCREEN_HEIGHT:
                state = STATE_GAME_OVER

            # Reaching the flag -> win.
            if player.rect.colliderect(flag.rect):
                state = STATE_WIN

        # ----------------------------------------------------------------- #
        # Draw
        # ----------------------------------------------------------------- #
        if state == STATE_START:
            draw_start_screen(screen)
        elif state == STATE_PLAYING:
            screen.fill(SKY_BLUE)
            platforms.draw(screen)
            coins.draw(screen)
            enemies.draw(screen)
            screen.blit(flag.image, flag.rect)
            screen.blit(player.image, player.rect)
            # HUD: score in the top-left corner.
            draw_text(screen, f"Score: {score}", 28, 16, 12, BLACK, center=False)
        elif state == STATE_GAME_OVER:
            draw_end_screen(screen, won=False, score=score)
        elif state == STATE_WIN:
            draw_end_screen(screen, won=True, score=score)

        pygame.display.flip()

        # Yield control to the event loop. On desktop this is a no-op pause;
        # in the browser (pygbag/WebAssembly) it hands a frame back to the page.
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
