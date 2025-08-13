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
BASE_TILE_SPEED = 20  # Initial tile speed
FINGER_PAIRS = [  # Updated to map only to 2 columns
    [(0, 0), (0, 1)],  # Left hand
    [(1, 0), (1, 1)]   # Right hand
]

# Define the screen dimensions
VIDEO_WIDTH = 360  # Set this to your desired width
VIDEO_HEIGHT = 720  # Set this to your desired height
background_image = pygame.image.load('bg/img3.jpg')  # Replace 'bg/img3.jpg' with your image file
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

# Initialize sound effects
pygame.mixer.init()
tile_click_sound = pygame.mixer.Sound('click.wav')
game_over_sound = pygame.mixer.Sound('game_over.wav')

# Get list of MP3 files in the 'music' folder
music_folder = 'music'
music_files = [f for f in os.listdir(music_folder) if f.endswith('.mp3')]

def draw_text(text, font, color, x, y):
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect()
    text_rect.center = (x, y)
    screen.blit(text_surface, text_rect)

def draw_button(text, x, y, width, height, inactive_color, active_color):
    mouse = pygame.mouse.get_pos()
    click = pygame.mouse.get_pressed()

    if x < mouse[0] < x + width and y < mouse[1] < y + height:
        pygame.draw.rect(screen, active_color, (x, y, width, height))
        if click[0] == 1:
            return True
    else:
        pygame.draw.rect(screen, inactive_color, (x, y, width, height))

    draw_text(text, FONT, (255, 255, 255), x + width // 2, y + height // 2)
    return False

def main_menu():
    while True:
        screen.fill((0, 0, 0))
        draw_text("Piano Tiles", LARGE_FONT, (255, 255, 255), VIDEO_WIDTH + GAME_WIDTH // 2, 100)

        if draw_button("Start", VIDEO_WIDTH + 50, 300, 260, 50, (0, 200, 0), (0, 255, 0)):
            return "start"
        if draw_button("Quit", VIDEO_WIDTH + 50, 400, 260, 50, (200, 0, 0), (255, 0, 0)):
            return "quit"

        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"

def song_selection():
    selected_song = 0
    while True:
        screen.fill((0, 0, 0))
        draw_text("Select a Song", LARGE_FONT, (255, 255, 255), VIDEO_WIDTH + GAME_WIDTH // 2, 100)

        for i, song in enumerate(music_files):
            y_pos = 200 + i * 60
            if draw_button(song, VIDEO_WIDTH + 50, y_pos, 260, 50, (0, 100, 200), (0, 150, 255)):
                return song

        if draw_button("Back", VIDEO_WIDTH + 50, VIDEO_HEIGHT - 100, 260, 50, (200, 0, 0), (255, 0, 0)):
            return None

        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None

class Tile:
    def __init__(self, column: int, tile_speed: int):
        """Create a new tile in the given column with the current speed"""
        self.column = column
        self.x = VIDEO_WIDTH + column * TILE_WIDTH + TILE_WIDTH // 2
        self.y = -TILE_WIDTH // 2
        self.radius = TILE_WIDTH // 3  # Increased radius to 1/3 of TILE_WIDTH
        self.color = (255, 255, 255)
        self.clicked = False
        self.tile_speed = tile_speed

    def draw(self):
        """Draw the circular tile on the screen"""
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, (128, 128, 128), (int(self.x), int(self.y)), self.radius, 5)

    def move(self):
        """Move the tile down with its current speed"""
        self.y += self.tile_speed

class TileManager:
    def __init__(self):
        """Create a new tile manager"""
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

        self.render()

    def add_tile(self):
        """Add a new tile to the game with current speed"""
        new_tile = randint(0, 1)  # Randomly choose between 2 columns
        while new_tile == self.current_tile:
            new_tile = randint(0, 1)
        self.current_tile = new_tile
        self.tiles_queue.append(new_tile)
        self.tiles[new_tile].append(Tile(new_tile, self.tile_speed))  # Add with current tile speed

    def render(self):
        """Render the game"""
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
            control_color = (0, 255, 0) if self.control[column] else (255, 0, 0)
            pygame.draw.circle(screen, control_color,
                               (VIDEO_WIDTH + TILE_WIDTH // 2 + TILE_WIDTH * column, 
                                VIDEO_HEIGHT - self.sensor_y_offset),  # Adjusted vertical position
                               TILE_WIDTH // 3)  # Increased size to match tile size
            pygame.draw.circle(screen, (128, 128, 128),
                               (VIDEO_WIDTH + TILE_WIDTH // 2 + TILE_WIDTH * column, 
                                VIDEO_HEIGHT - self.sensor_y_offset),  # Adjusted vertical position
                               TILE_WIDTH // 3, 5)  # Increased size and border thickness

    def move(self):
        """Move all tiles down"""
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
        """Check if the tile is clicked"""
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
                if not tile.clicked and tile.y + tile.radius >= VIDEO_HEIGHT - self.sensor_y_offset:
                    tile.clicked = True
                    self.score += 1
                    tile_click_sound.play()  # Play sound on click
                    break

        self.previous_clicks = clicks

    def update_tiles(self):
        """Update the state of the tiles and add new tiles at regular intervals"""
        self.ticks += 1
        if self.ticks % self.tile_interval == 0:  # Update only when interval is reached
            self.add_tile()
        self.move()
        self.check_touch()
        self.render()

def game_over_screen(score):
    """Display the game over screen with the final score"""
    screen.fill((0, 0, 0))
    draw_text("Game Over", LARGE_FONT, (255, 0, 0), VIDEO_WIDTH + GAME_WIDTH // 2, 100)
    draw_text(f"Score: {score}", LARGE_FONT, (255, 255, 255), VIDEO_WIDTH + GAME_WIDTH // 2, 200)

    pygame.mixer.Sound.play(game_over_sound)  # Play game over sound
    pygame.display.update()
    pygame.time.wait(2000)  # Wait for 2 seconds before returning to the menu

def run_game(selected_song):
    """Run the main game loop"""
    pygame.mixer.music.load(os.path.join(music_folder, selected_song))
    pygame.mixer.music.play(-1)  # Play the selected song in a loop
    tile_manager = TileManager()
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Convert the image from BGR to RGB
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = cv2.flip(frame, 1)  # Flip the frame horizontally

        # Get hand landmarks
        results = handsDetector.process(frame)

        # Draw the hand landmarks on the frame
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp.solutions.drawing_utils.draw_landmarks(frame, hand_landmarks, mp.solutions.hands.HAND_CONNECTIONS)

                # Get fingertip positions for the left and right hand
                fingers_landmarks = [(hand_landmarks.landmark[mp.solutions.hands.HandLandmark.INDEX_FINGER_TIP].x,
                                      hand_landmarks.landmark[mp.solutions.hands.HandLandmark.INDEX_FINGER_TIP].y),
                                     (hand_landmarks.landmark[mp.solutions.hands.HandLandmark.MIDDLE_FINGER_TIP].x,
                                      hand_landmarks.landmark[mp.solutions.hands.HandLandmark.MIDDLE_FINGER_TIP].y)]

                # Scale coordinates to the video frame size
                for i in range(len(fingers_landmarks)):
                    x_tip = int(fingers_landmarks[i][0] * VIDEO_WIDTH)
                    y_tip = int(fingers_landmarks[i][1] * VIDEO_HEIGHT)
                    cv2.circle(frame, (x_tip, y_tip), 5, (0, 255, 0), -1)  # Draw fingertip circles

                # Determine which columns are being touched based on fingertip positions
                for i in range(2):  # Two columns
                    column_x = VIDEO_WIDTH + (i * TILE_WIDTH) + (TILE_WIDTH // 2)
                    if abs(fingers_landmarks[i][0] * VIDEO_WIDTH - column_x) < TOUCH_DIST:
                        tile_manager.control[i] = True
                    else:
                        tile_manager.control[i] = False

        # Update game state
        tile_manager.update_tiles()

        # Draw the frame with the hand landmarks for visualization
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)  # Convert back to BGR for OpenCV
        cv2.imshow("Hand Detection", frame)  # Show the hand detection window

        # Check for game over condition
        if tile_manager.game_over:
            game_over_screen(tile_manager.score)
            break

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                break

    cap.release()
    cv2.destroyAllWindows()
    pygame.quit()

def check_exit():
    """Check if the user has closed the window."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return True
    return False

def main():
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
                    return "start"
                if event.key == pygame.K_ESCAPE:  # Escape key to quit
                    return "quit"

def run_game(selected_song):
    """Run the main game loop."""
    pygame.mixer.music.load(os.path.join(music_folder, selected_song))
    pygame.mixer.music.play(-1)  # Play the selected song in a loop
    tile_manager = TileManager()

    while True:
        if check_exit():  # Check if the user has closed the window
            pygame.quit()
            exit()  # Exit the program

        ret, frame = cap.read()
        if not ret:
            break

        # Rest of the game loop...

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()  # Exit the program

    cap.release()
    cv2.destroyAllWindows()
    pygame.quit()

if __name__ == "__main__":
    main()
