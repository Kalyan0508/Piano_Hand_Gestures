import cv2
import mediapipe as mp
import numpy as np
import pygame
from math import hypot
from random import randint
import os
# Constants
TOUCH_DIST = 30
GAME_WIDTH = 360
TILE_WIDTH = GAME_WIDTH // 2  # 2 columns
TILE_HEIGHT = 100
FONT_SIZE = 30
BASE_TILE_SPEED = 5  # Initial tile speed
FINGER_PAIRS = [  # Updated to map only to 2 columns
    [(0, 0), (0, 1)],  # Left hand
    [(1, 0), (1, 1)]   # Right hand
]

# Define the screen dimensions
VIDEO_WIDTH = 360  # Set this to your desired width
VIDEO_HEIGHT = 720  # Set this to your desired height
background_image = pygame.image.load('bg//img3.jpg')  # Replace with your image file
background_image = pygame.transform.scale(background_image, (VIDEO_WIDTH, VIDEO_HEIGHT))

# Create default instances: hands detector, video capture
handsDetector = mp.solutions.hands.Hands(static_image_mode=False, max_num_hands=2, min_detection_confidence=0.85)
cap = cv2.VideoCapture(0)

# Create the pygame window
pygame.init()
VIDEO_WIDTH, VIDEO_HEIGHT = int(cap.get(3)), int(cap.get(4))
screen = pygame.display.set_mode((VIDEO_WIDTH + GAME_WIDTH, VIDEO_HEIGHT))
pygame.display.set_caption('Piano Tiles')
FONT = pygame.font.SysFont('Arial', FONT_SIZE)
LARGE_FONT = pygame.font.SysFont('Arial', FONT_SIZE * 2)
pygame.display.flip()
song=['Dance Monkey.mp3','Piano.mp3']
randsong = randint(0,1)
# Initialize sound effects
pygame.mixer.init()
tile_click_sound = pygame.mixer.Sound('click.wav')  # Ensure to have a 'click.wav' sound in the working directory
game_over_sound = pygame.mixer.Sound('game_over.wav')
pygame.mixer.music.load('music//'+song[randsong])  # Replace with your MP3 file name
pygame.mixer.music.set_volume(0.5)  # Set the volume to 50%, adjust as needed

class Tile:
    def __init__(self, column: int, tile_speed: int):
        """Create a new tile in the given column with the current speed."""
        self.column = column
        self.x = VIDEO_WIDTH + column * TILE_WIDTH + TILE_WIDTH // 2
        self.y = -TILE_WIDTH // 2
        self.radius = TILE_WIDTH // 3  # Increased radius to 1/3 of TILE_WIDTH
        self.color = (255, 255, 255)
        self.clicked = False
        self.tile_speed = tile_speed
        self.speed_increase_interval = 1000  # Increase speed every 5000 ms (5 seconds)
        self.last_speed_increase_time = pygame.time.get_ticks()  # Get current time in milliseconds

    def draw(self):
        """Draw the circular tile on the screen."""
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, (128, 128, 128), (int(self.x), int(self.y)), self.radius, 5)

    def move(self):
        """Move the tile down with its current speed."""
        self.y += self.tile_speed

class TileManager:
    def __init__(self):
        """Create a new tile manager."""
        self.tiles = [[] for _ in range(2)]  # Updated to handle 2 columns
        self.tiles_queue = []
        self.previous_clicks = []
        self.control = [False] * 2  # Updated for 2 columns
        self.current_tile = -1
        self.score = 0
        self.ticks = 0
        self.tile_speed = BASE_TILE_SPEED  # Initial tile speed
        self.game_over = False
        self.tile_interval = randint(30, 60)  # Random time interval for generating tiles
        self.sensor_y_offset = 100  # New variable to control the vertical position of sensor circles
        self.speed_increase_interval = 1000  # Increase speed every 5000 ms (5 seconds)
        self.last_speed_increase_time = pygame.time.get_ticks()  # Get current time in milliseconds
        self.render()

    def add_tile(self):
        """Add a new tile to the game with current speed."""
        new_tile = randint(0, 1)  # Randomly choose between 2 columns
        if self.score>25 and new_tile == self.current_tile:
            self.current_tile=(new_tile+1)%2
        while new_tile == self.current_tile:
            new_tile = randint(0, 1)
        self.current_tile = new_tile
        self.tiles_queue.append(new_tile)
        self.tiles[new_tile].append(Tile(new_tile, self.tile_speed))  # Add with current tile speed

    def render(self):
        """Render the game."""
        # Draw the background
        screen.blit(background_image, (VIDEO_WIDTH, 0))

        # Draw all tiles on the screen
        for column in range(2):  # Updated for 2 columns
            for tile in self.tiles[column]:
                tile.draw()

        # Draw the field: score and control buttons
        score = FONT.render(f'Score: {self.score}', True, (0, 0, 255))
        screen.blit(score, (VIDEO_WIDTH + GAME_WIDTH // 2 - score.get_width() // 2, 50))

        # Control indicators
        for column in range(2):  # Updated for 2 columns
            if self.control[column]:
                control_color = (0, 255, 0)
            else:
                control_color = (255, 0, 0)
            pygame.draw.circle(screen, control_color,
                               (VIDEO_WIDTH + TILE_WIDTH // 2 + TILE_WIDTH * column,
                                VIDEO_HEIGHT - self.sensor_y_offset),  # Adjusted vertical position
                               TILE_WIDTH // 3)  # Increased size to match tile size
            pygame.draw.circle(screen, (128, 128, 128),
                               (VIDEO_WIDTH + TILE_WIDTH // 2 + TILE_WIDTH * column,
                                VIDEO_HEIGHT - self.sensor_y_offset),  # Adjusted vertical position
                               TILE_WIDTH // 3, 5)  # Increased size and border thickness

    def move(self):
        """Move all tiles down."""
        for column in range(2):  # Updated for 2 columns
            new_tiles = []
            for tile in self.tiles[column]:
                if tile.y <= VIDEO_HEIGHT + tile.radius:  # Updated condition to account for larger radius
                    tile.move()
                    new_tiles.append(tile)
                elif not tile.clicked:
                    self.game_over = True
                    tile.color = (255, 0, 0)
                    new_tiles.append(tile)
            self.tiles[column] = new_tiles

    def check_touch(self):
        """Check if the tile is clicked."""
        clicks = []
        for column in range(2):  # Updated for 2 columns
            if not self.control[column]:
                continue
            clicks.append(column)
            if column in self.previous_clicks:
                continue
            if not self.tiles_queue:
                break
            if column != self.tiles_queue[0]:
                self.game_over = True
                break

            for tile in self.tiles[column]:
                if not tile.clicked and tile.y + tile.radius >= VIDEO_HEIGHT - self.sensor_y_offset:  # Updated condition
                    self.score += 1
                    self.tiles_queue.pop(0)
                    tile.clicked = True
                    tile.color = (0, 255, 0)
                    tile_click_sound.play()  # Play tile click sound
                    break
        self.previous_clicks = clicks

    def increase_difficulty(self):
        """Gradually increase the tile speed after the score reaches 30."""
        current_time = pygame.time.get_ticks()
        if current_time - self.last_speed_increase_time >= self.speed_increase_interval:
            self.tile_speed+=0.6  # Increase TILE_SPEED by 1 (or any other value)
            self.last_speed_increase_time = current_time  # Reset the last increase time
    def tick(self):
        """Update the game state and render the screen."""
        self.control = control
        self.move()
        self.ticks += 1

        # Add tile at random intervals
        if self.ticks % self.tile_interval == 0:
            self.add_tile()
            self.tile_interval = randint(30, 60)  # Random interval for next tile generation

        self.render()
        self.check_touch()
        self.increase_difficulty()  # Adjust speed as the score increases


def close_all():
    """Close all windows and release resources."""
    pygame.quit()
    cap.release()
    handsDetector.close()


def check_exit() -> bool:
    """Checks if the user wants to exit."""
    for event in pygame.event.get():
        if (event.type == pygame.KEYDOWN and event.key == pygame.K_q) or event.type == pygame.QUIT:
            return True
    return False


def get_distance(p1: np.ndarray, p2: np.ndarray) -> float:
    """Returns distance between two points."""
    return hypot(p1[0] - p2[0], p1[1] - p2[1])


def calculate(landmarks: np.ndarray) -> list:
    """Returns list of distances between fingers."""
    return [get_distance(landmarks[pair[0]], landmarks[pair[1]]) for pair in FINGER_PAIRS]
def draw_text(text, font, color, x, y):
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect()
    text_rect.center = (x, y)
    screen.blit(text_surface, text_rect)
def status():
    """Display the main menu and return the user's selection."""
    while True:
        if check_exit():  # Check if the user has closed the window
            pygame.quit()
            exit()  # Exit the program

        screen.fill((0, 0, 0))  # Fill the screen with black
        draw_text("Piano Tiles", LARGE_FONT, (255, 255, 255), VIDEO_WIDTH // 2, 100)
        draw_text("Press Enter to Start", LARGE_FONT, (255, 255, 255), VIDEO_WIDTH // 2, 200)
        draw_text("Press Escape to Quit", LARGE_FONT, (255, 255, 255), VIDEO_WIDTH // 2, 300)

        pygame.display.update()  # Update the display

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()  # Exit the program
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:  # Enter key to start
                    return 1
                if event.key == pygame.K_ESCAPE:  # Escape key to quit
                    return 0
game = TileManager()
game_on = False  # Track if the game is on

while cap.isOpened():
    # Read a frame and check if the video is over or user wants to exit
    ret, frame = cap.read()
    if not ret or check_exit():
        break

    # Prepare the image and recognize hands
    frame = np.fliplr(frame)
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = handsDetector.process(frame)

    if status()==0:
        exit()
    else:
        game_on=True
    # Check if the game is on
    if results.multi_handedness is not None and len(results.multi_handedness) == 2:
        game_on = True
        if not pygame.mixer.music.get_busy():  # Start music if not already playing
            pygame.mixer.music.play(-1)

        # If 2 hands are detected, calculate the coordinates of fingertips
        fingers_landmarks = np.zeros((2, 3, 2), dtype=int)
        hand_index = [0, 0]
        for hand_id in range(2):
            hand = 'Right' in str(results.multi_handedness[hand_id])
            hand_index[hand] = hand_id
        for hand_id in range(2):
            for finger in [4, 8, 12]:
                x_tip = int(results.multi_hand_landmarks[hand_id].landmark[finger].x *
                            frame.shape[1])
                y_tip = int(results.multi_hand_landmarks[hand_id].landmark[finger].y *
                            frame.shape[0])
                fingers_landmarks[hand_index[hand_id], int(finger // 4) - 1] = (x_tip, y_tip)
                cv2.circle(frame, (x_tip, y_tip), 10, (0, 0, 255), -1)

        # Calculate distances between fingers and detect touches
        control = [False] * 2  # Updated for 2 columns
        dist = calculate(fingers_landmarks)
        for i in range(2):  # Updated for 2 columns
            pair = FINGER_PAIRS[i]
            if dist[i] < TOUCH_DIST:
                line_color = (0, 255, 0)
                control[i] = True
            else:
                line_color = (255, 0, 0)
            cv2.line(frame, fingers_landmarks[pair[0]], fingers_landmarks[pair[1]], line_color, 3)

    else:
        game_on = False
        if pygame.mixer.music.get_busy():  # Stop the music when the game is not on
            pygame.mixer.music.stop()

    # Place the image on the pygame screen
    frame = np.rot90(np.fliplr(frame))
    frame = pygame.surfarray.make_surface(frame)
    screen.blit(frame, (0, 0))

    # Update the game screen
    if game_on:
        game.tick()
        if game.game_over:
            pygame.mixer.music.stop()  # Stop the music when the game is over
            game_over_sound.play()  # Play game-over sound
            randsong = randint(0,1)
            pygame.mixer.music.load('music//'+song[randsong])
            game_over = FONT.render('Game over', True, (255, 0, 0))
            info = FONT.render('Restarting in 5 seconds', True, (255, 0, 0))
            screen.blit(game_over, (VIDEO_WIDTH // 2 - game_over.get_width() // 2, VIDEO_HEIGHT // 2 - FONT_SIZE // 2))
            screen.blit(info, (VIDEO_WIDTH // 2 - info.get_width() // 2, VIDEO_HEIGHT // 2 + FONT_SIZE))
            pygame.display.update()
            pygame.time.delay(5000)
            game = TileManager()

    pygame.display.update()

close_all()
