#!/usr/bin/env python3
"""
Pacman Game - Complete Implementation
Requires: pygame, numpy
"""

import pygame
import sys
import random
import math
from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple, Optional

# Initialize pygame
pygame.init()
pygame.mixer.init()

# Constants
TILE_SIZE = 24
MAZE_WIDTH = 28
MAZE_HEIGHT = 31
SCREEN_WIDTH = TILE_SIZE * MAZE_WIDTH
SCREEN_HEIGHT = TILE_SIZE * MAZE_HEIGHT + 50  # Extra space for score
FPS = 60

# Colors
BLACK = (0, 0, 0)
BLUE = (33, 33, 222)
YELLOW = (255, 255, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
PINK = (255, 184, 255)
CYAN = (0, 255, 255)
ORANGE = (255, 184, 82)
GREEN = (0, 255, 0)
DARK_BLUE = (0, 0, 128)

# Directions
class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)
    STOP = (0, 0)

# Ghost modes
class GhostMode(Enum):
    CHASE = 1
    SCATTER = 2
    FRIGHTENED = 3
    EATEN = 4
    HOUSE = 5

# Maze layout (28x31)
# 0 = empty, 1 = wall, 2 = dot, 3 = power pellet, 4 = tunnel, 9 = ghost house
MAZE_LAYOUT = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,1,1,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,1,1,2,1,1,1,1,1,2,1,1,2,1,1,1,1,1,2,1,1,1,1,2,1],
    [1,3,1,1,1,1,2,1,1,1,1,1,2,1,1,2,1,1,1,1,1,2,1,1,1,1,3,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,1,1,2,1,1,2,1,1,1,1,1,1,1,1,2,1,1,2,1,1,1,1,2,1],
    [1,2,1,1,1,1,2,1,1,2,1,1,1,1,1,1,1,1,2,1,1,2,1,1,1,1,2,1],
    [1,2,2,2,2,2,2,1,1,2,2,2,2,1,1,2,2,2,2,1,1,2,2,2,2,2,2,1],
    [1,1,1,1,1,1,2,1,1,1,1,1,0,1,1,0,1,1,1,1,1,2,1,1,1,1,1,1],
    [1,1,1,1,1,1,2,1,1,1,1,1,0,1,1,0,1,1,1,1,1,2,1,1,1,1,1,1],
    [1,1,1,1,1,1,2,1,1,0,0,0,0,0,0,0,0,0,0,1,1,2,1,1,1,1,1,1],
    [1,1,1,1,1,1,2,1,1,0,1,1,1,9,9,1,1,1,0,1,1,2,1,1,1,1,1,1],
    [1,1,1,1,1,1,2,1,1,0,1,9,9,9,9,9,9,1,0,1,1,2,1,1,1,1,1,1],
    [4,0,0,0,0,0,2,0,0,0,1,9,9,9,9,9,9,1,0,0,0,2,0,0,0,0,0,4],
    [1,1,1,1,1,1,2,1,1,0,1,9,9,9,9,9,9,1,0,1,1,2,1,1,1,1,1,1],
    [1,1,1,1,1,1,2,1,1,0,1,1,1,1,1,1,1,1,0,1,1,2,1,1,1,1,1,1],
    [1,1,1,1,1,1,2,1,1,0,0,0,0,0,0,0,0,0,0,1,1,2,1,1,1,1,1,1],
    [1,1,1,1,1,1,2,1,1,0,1,1,1,1,1,1,1,1,0,1,1,2,1,1,1,1,1,1],
    [1,1,1,1,1,1,2,1,1,0,1,1,1,1,1,1,1,1,0,1,1,2,1,1,1,1,1,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,1,1,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,1,1,2,1,1,1,1,1,2,1,1,2,1,1,1,1,1,2,1,1,1,1,2,1],
    [1,2,1,1,1,1,2,1,1,1,1,1,2,1,1,2,1,1,1,1,1,2,1,1,1,1,2,1],
    [1,3,2,2,1,1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1,1,2,2,3,1],
    [1,1,1,2,1,1,2,1,1,2,1,1,1,1,1,1,1,1,2,1,1,2,1,1,2,1,1,1],
    [1,1,1,2,1,1,2,1,1,2,1,1,1,1,1,1,1,1,2,1,1,2,1,1,2,1,1,1],
    [1,2,2,2,2,2,2,1,1,2,2,2,2,1,1,2,2,2,2,1,1,2,2,2,2,2,2,1],
    [1,2,1,1,1,1,1,1,1,1,1,1,2,1,1,2,1,1,1,1,1,1,1,1,1,1,2,1],
    [1,2,1,1,1,1,1,1,1,1,1,1,2,1,1,2,1,1,1,1,1,1,1,1,1,1,2,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

@dataclass
class Entity:
    x: float
    y: float
    direction: Direction
    speed: float
    
    @property
    def grid_x(self) -> int:
        return int(self.x / TILE_SIZE)
    
    @property
    def grid_y(self) -> int:
        return int(self.y / TILE_SIZE)
    
    @property
    def center_x(self) -> float:
        return self.x + TILE_SIZE // 2
    
    @property
    def center_y(self) -> float:
        return self.y + TILE_SIZE // 2
    
    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), TILE_SIZE, TILE_SIZE)

class Pacman(Entity):
    def __init__(self, x: float, y: float):
        super().__init__(x, y, Direction.STOP, 2.0)
        self.next_direction = Direction.STOP
        self.mouth_angle = 45
        self.mouth_speed = 5
        self.mouth_opening = True
        self.powered = False
        self.power_time = 0
        self.dead = False
        self.death_time = 0
        
    def update(self, maze: List[List[int]]):
        if self.dead:
            self.death_time += 1
            return
            
        # Handle power pellet timer
        if self.powered:
            self.power_time -= 1
            if self.power_time <= 0:
                self.powered = False
        
        # Try to change direction if queued
        if self.next_direction != Direction.STOP:
            if self.can_move(self.next_direction, maze):
                self.direction = self.next_direction
                self.next_direction = Direction.STOP
        
        # Stop if can't continue in current direction
        if not self.can_move(self.direction, maze):
            self.direction = Direction.STOP
        
        # Move
        if self.direction != Direction.STOP:
            dx, dy = self.direction.value
            self.x += dx * self.speed
            self.y += dy * self.speed
            
            # Handle tunnel wrapping
            if self.x < -TILE_SIZE:
                self.x = SCREEN_WIDTH
            elif self.x > SCREEN_WIDTH:
                self.x = -TILE_SIZE
        
        # Animate mouth
        if self.mouth_opening:
            self.mouth_angle = max(5, self.mouth_angle - self.mouth_speed)
            if self.mouth_angle <= 5:
                self.mouth_opening = False
        else:
            self.mouth_angle = min(45, self.mouth_angle + self.mouth_speed)
            if self.mouth_angle >= 45:
                self.mouth_opening = True
    
    def can_move(self, direction: Direction, maze: List[List[int]]) -> bool:
        if direction == Direction.STOP:
            return True
        
        dx, dy = direction.value
        test_x = self.x + dx * self.speed + TILE_SIZE // 2
        test_y = self.y + dy * self.speed + TILE_SIZE // 2
        
        # Check at multiple points for better collision
        test_points = [
            (test_x - TILE_SIZE // 3, test_y - TILE_SIZE // 3),
            (test_x + TILE_SIZE // 3, test_y - TILE_SIZE // 3),
            (test_x - TILE_SIZE // 3, test_y + TILE_SIZE // 3),
            (test_x + TILE_SIZE // 3, test_y + TILE_SIZE // 3),
        ]
        
        for px, py in test_points:
            grid_x = int(px / TILE_SIZE)
            grid_y = int(py / TILE_SIZE)
            if 0 <= grid_y < len(maze) and 0 <= grid_x < len(maze[0]):
                if maze[grid_y][grid_x] == 1:
                    return False
        return True
    
    def set_direction(self, direction: Direction):
        self.next_direction = direction
    
    def activate_power(self):
        self.powered = True
        self.power_time = 600  # 10 seconds at 60 FPS
    
    def die(self):
        if not self.dead:
            self.dead = True
            self.death_time = 0
            self.direction = Direction.STOP
    
    def draw(self, screen: pygame.Surface):
        if self.dead:
            # Death animation
            progress = min(1.0, self.death_time / 60)
            angle = 45 + progress * 135
            radius = TILE_SIZE // 2 - 2
            
            points = []
            center = (int(self.center_x), int(self.center_y))
            
            # Draw shrinking circle
            for i in range(int(360 * (1 - progress * 0.8))):
                rad = math.radians(i)
                px = center[0] + int(radius * math.cos(rad))
                py = center[1] + int(radius * math.sin(rad))
                points.append((px, py))
            
            if len(points) > 2:
                pygame.draw.polygon(screen, YELLOW, points)
            return
        
        # Determine mouth orientation based on direction
        start_angle = 0
        if self.direction == Direction.RIGHT or self.direction == Direction.STOP:
            start_angle = self.mouth_angle
        elif self.direction == Direction.LEFT:
            start_angle = 180 + self.mouth_angle
        elif self.direction == Direction.UP:
            start_angle = 90 + self.mouth_angle
        elif self.direction == Direction.DOWN:
            start_angle = 270 + self.mouth_angle
        
        end_angle = start_angle + (360 - 2 * self.mouth_angle)
        
        center = (int(self.center_x), int(self.center_y))
        radius = TILE_SIZE // 2 - 2
        
        pygame.draw.circle(screen, YELLOW, center, radius)
        pygame.draw.pie(screen, BLACK, 
                       (center[0] - radius, center[1] - radius,
                        radius * 2, radius * 2),
                       start_angle, end_angle)

class Ghost(Entity):
    def __init__(self, x: float, y: float, color: Tuple[int, int, int], 
                 ghost_type: str, target_corner: Tuple[int, int]):
        super().__init__(x, y, Direction.STOP, 1.5)
        self.color = color
        self.ghost_type = ghost_type
        self.target_corner = target_corner
        self.mode = GhostMode.HOUSE
        self.mode_timer = 0
        self.frightened_timer = 0
        self.eaten = False
        self.in_house = True
        self.house_exit_timer = 180  # 3 seconds before exiting house
        self.dot_counter = 0
        self.normal_speed = 1.5
        self.frightened_speed = 0.75
        self.eaten_speed = 4.0
        
    def update(self, maze: List[List[int]], pacman: Pacman, 
               blinky: Optional['Ghost'] = None):
        
        # Handle mode timer
        if self.mode_timer > 0:
            self.mode_timer -= 1
            if self.mode_timer <= 0:
                self.switch_mode()
        
        # Handle frightened timer
        if self.frightened_timer > 0:
            self.frightened_timer -= 1
            if self.frightened_timer <= 0 and self.mode == GhostMode.FRIGHTENED:
                self.mode = GhostMode.CHASE
                self.speed = self.normal_speed
        
        # Handle house exit
        if self.in_house:
            self.house_exit_timer -= 1
            if self.house_exit_timer <= 0:
                self.exit_house(maze)
            return
        
        # Update speed based on mode
        if self.mode == GhostMode.FRIGHTENED:
            self.speed = self.frightened_speed
        elif self.mode == GhostMode.EATEN:
            self.speed = self.eaten_speed
        else:
            self.speed = self.normal_speed
        
        # Get target tile
        target = self.get_target(pacman, blinky)
        
        # Choose direction
        self.choose_direction(maze, target)
        
        # Move
        if self.direction != Direction.STOP:
            dx, dy = self.direction.value
            self.x += dx * self.speed
            self.y += dy * self.speed
            
            # Handle tunnel
            if self.x < -TILE_SIZE:
                self.x = SCREEN_WIDTH
            elif self.x > SCREEN_WIDTH:
                self.x = -TILE_SIZE
        
        # Check if returned to house when eaten
        if self.mode == GhostMode.EATEN:
            house_center_x = 13.5 * TILE_SIZE
            house_center_y = 13 * TILE_SIZE
            dist = math.sqrt((self.x - house_center_x) ** 2 + 
                           (self.y - house_center_y) ** 2)
            if dist < TILE_SIZE:
                self.mode = GhostMode.HOUSE
                self.in_house = True
                self.house_exit_timer = 120
                self.eaten = False
    
    def get_target(self, pacman: Pacman, blinky: Optional['Ghost']) -> Tuple[int, int]:
        if self.mode == GhostMode.EATEN:
            # Return to ghost house
            return (13, 13)
        
        if self.mode == GhostMode.SCATTER:
            return self.target_corner
        
        if self.mode == GhostMode.FRIGHTENED:
            # Random wandering - use current position as target
            return (random.randint(0, MAZE_WIDTH - 1), random.randint(0, MAZE_HEIGHT - 1))
        
        # Chase mode - different strategies for each ghost
        px = pacman.grid_x
        py = pacman.grid_y
        
        if self.ghost_type == "blinky":
            # Direct chase
            return (px, py)
        
        elif self.ghost_type == "pinky":
            # Ambush - aim ahead of Pacman
            dx, dy = pacman.direction.value
            return (px + dx * 4, py + dy * 4)
        
        elif self.ghost_type == "inky":
            # Unpredictable - use both Pacman and Blinky position
            if blinky:
                dx, dy = pacman.direction.value
                ahead_x = px + dx * 2
                ahead_y = py + dy * 2
                # Double the vector from Blinky to that point
                target_x = ahead_x + (ahead_x - blinky.grid_x)
                target_y = ahead_y + (ahead_y - blinky.grid_y)
                return (int(target_x), int(target_y))
            return (px, py)
        
        elif self.ghost_type == "clyde":
            # Switch between chase and scatter based on distance
            dist = math.sqrt((self.x - pacman.x) ** 2 + (self.y - pacman.y) ** 2)
            if dist > TILE_SIZE * 8:
                return (px, py)
            else:
                return self.target_corner
        
        return (px, py)
    
    def choose_direction(self, maze: List[List[int]], target: Tuple[int, int]):
        # Get possible directions (can't reverse unless frightened)
        opposite = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        
        possible = []
        for direction in [Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT]:
            # Can't reverse direction normally
            if self.mode != GhostMode.FRIGHTENED and direction == opposite.get(self.direction):
                continue
            if self.can_move(direction, maze):
                possible.append(direction)
        
        if not possible:
            # Dead end - allow reverse
            if self.can_move(opposite.get(self.direction, Direction.STOP), maze):
                possible.append(opposite.get(self.direction))
            else:
                self.direction = Direction.STOP
                return
        
        if self.mode == GhostMode.FRIGHTENED:
            # Random direction when frightened
            self.direction = random.choice(possible)
        else:
            # Choose direction that gets closest to target
            best_dir = possible[0]
            best_dist = float('inf')
            
            for direction in possible:
                dx, dy = direction.value
                next_x = self.x + dx * TILE_SIZE + TILE_SIZE // 2
                next_y = self.y + dy * TILE_SIZE + TILE_SIZE // 2
                
                # Distance to target
                target_x = target[0] * TILE_SIZE + TILE_SIZE // 2
                target_y = target[1] * TILE_SIZE + TILE_SIZE // 2
                dist = (next_x - target_x) ** 2 + (next_y - target_y) ** 2
                
                if dist < best_dist:
                    best_dist = dist
                    best_dir = direction
            
            self.direction = best_dir
    
    def can_move(self, direction: Direction, maze: List[List[int]]) -> bool:
        if direction == Direction.STOP:
            return False
        
        dx, dy = direction.value
        test_x = self.x + dx * self.speed + TILE_SIZE // 2
        test_y = self.y + dy * self.speed + TILE_SIZE // 2
        
        test_points = [
            (test_x - TILE_SIZE // 3, test_y - TILE_SIZE // 3),
            (test_x + TILE_SIZE // 3, test_y - TILE_SIZE // 3),
            (test_x - TILE_SIZE // 3, test_y + TILE_SIZE // 3),
            (test_x + TILE_SIZE // 3, test_y + TILE_SIZE // 3),
        ]
        
        for px, py in test_points:
            grid_x = int(px / TILE_SIZE)
            grid_y = int(py / TILE_SIZE)
            if 0 <= grid_y < len(maze) and 0 <= grid_x < len(maze[0]):
                if maze[grid_y][grid_x] == 1:
                    return False
        return True
    
    def exit_house(self, maze: List[List[int]]):
        # Move to center of house, then up
        house_center_x = 13.5 * TILE_SIZE
        if abs(self.x - house_center_x) > 1:
            if self.x < house_center_x:
                self.x += self.speed
                self.direction = Direction.RIGHT
            else:
                self.x -= self.speed
                self.direction = Direction.LEFT
        else:
            self.x = house_center_x
            if self.y > 11 * TILE_SIZE:
                self.y -= self.speed
                self.direction = Direction.UP
            else:
                self.in_house = False
                self.mode = GhostMode.SCATTER
                self.mode_timer = 420  # 7 seconds scatter
                self.direction = Direction.LEFT
    
    def set_frightened(self, duration: int):
        if self.mode not in [GhostMode.EATEN, GhostMode.HOUSE]:
            self.mode = GhostMode.FRIGHTENED
            self.frightened_timer = duration
            # Reverse direction
            opposite = {
                Direction.UP: Direction.DOWN,
                Direction.DOWN: Direction.UP,
                Direction.LEFT: Direction.RIGHT,
                Direction.RIGHT: Direction.LEFT,
            }
            self.direction = opposite.get(self.direction, self.direction)
    
    def switch_mode(self):
        if self.mode == GhostMode.CHASE:
            self.mode = GhostMode.SCATTER
            self.mode_timer = 420
        elif self.mode == GhostMode.SCATTER:
            self.mode = GhostMode.CHASE
            self.mode_timer = 1200  # 20 seconds chase
        
        # Reverse direction
        opposite = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        if not self.in_house:
            self.direction = opposite.get(self.direction, self.direction)
    
    def get_eaten(self):
        if self.mode == GhostMode.FRIGHTENED:
            self.mode = GhostMode.EATEN
            self.eaten = True
    
    def draw(self, screen: pygame.Surface):
        # Determine color
        if self.mode == GhostMode.FRIGHTENED:
            # Flash when almost over
            if self.frightened_timer < 120 and self.frightened_timer // 10 % 2 == 0:
                color = WHITE
            else:
                color = BLUE
        elif self.mode == GhostMode.EATEN:
            color = BLACK
        else:
            color = self.color
        
        # Ghost body (simple shape)
        x = int(self.x)
        y = int(self.y)
        w = TILE_SIZE
        h = TILE_SIZE
        
        # Main body
        pygame.draw.ellipse(screen, color, (x + 2, y + 2, w - 4, h - 4))
        pygame.draw.rect(screen, color, (x + 2, y + h // 2, w - 4, h // 2 - 2))
        
        # Feet
        pygame.draw.circle(screen, color, (x + 5, y + h - 3), 4)
        pygame.draw.circle(screen, color, (x + w // 2, y + h - 3), 4)
        pygame.draw.circle(screen, color, (x + w - 5, y + h - 3), 4)
        
        # Eyes
        eye_color = WHITE
        pupil_color = BLACK
        
        if self.mode == GhostMode.EATEN:
            # Eyes only when eaten
            pygame.draw.circle(screen, WHITE, (x + 6, y + 8), 3)
            pygame.draw.circle(screen, WHITE, (x + w - 6, y + 8), 3)
            return
        
        # White of eyes
        pygame.draw.circle(screen, eye_color, (x + 6, y + 8), 4)
        pygame.draw.circle(screen, eye_color, (x + w - 6, y + 8), 4)
        
        # Pupils - look in direction of movement
        pupil_offset = {
            Direction.RIGHT: (2, 0),
            Direction.LEFT: (-2, 0),
            Direction.UP: (0, -2),
            Direction.DOWN: (0, 2),
            Direction.STOP: (0, 0),
        }
        dx, dy = pupil_offset.get(self.direction, (0, 0))
        pygame.draw.circle(screen, pupil_color, (x + 6 + dx, y + 8 + dy), 2)
        pygame.draw.circle(screen, pupil_color, (x + w - 6 + dx, y + 8 + dy), 2)

class Fruit:
    def __init__(self, x: int, y: int, fruit_type: int):
        self.x = x
        self.y = y
        self.type = fruit_type
        self.active = True
        self.timer = 600  # 10 seconds
        
        # Fruit types and values
        self.fruits = [
            ("cherry", 100),
            ("strawberry", 300),
            ("orange", 500),
            ("apple", 700),
            ("melon", 1000),
            ("galaxian", 2000),
            ("bell", 3000),
            ("key", 5000),
        ]
        self.name, self.value = self.fruits[min(fruit_type, len(self.fruits) - 1)]
        self.colors = [
            RED, RED, ORANGE, RED, GREEN, BLUE, YELLOW, YELLOW
        ]
        self.color = self.colors[min(fruit_type, len(self.colors) - 1)]
    
    def update(self):
        if self.active:
            self.timer -= 1
            if self.timer <= 0:
                self.active = False
    
    def draw(self, screen: pygame.Surface):
        if not self.active:
            return
        
        cx = self.x * TILE_SIZE + TILE_SIZE // 2
        cy = self.y * TILE_SIZE + TILE_SIZE // 2
        radius = TILE_SIZE // 2 - 2
        
        # Simple fruit representation
        pygame.draw.circle(screen, self.color, (cx, cy), radius)
        # Stem
        pygame.draw.line(screen, GREEN, (cx, cy - radius + 2), (cx + 3, cy - radius - 3), 2)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Pacman")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        self.reset_game()
        
        # Load sounds (synthesized if files don't exist)
        self.sounds = {}
        self.init_sounds()
        
        self.state = "START"  # START, PLAYING, PAUSED, GAME_OVER, LEVEL_COMPLETE
        self.pause_timer = 0
        
    def init_sounds(self):
        # Create simple beep sounds using pygame
        try:
            # Waka sound (eating dot)
            self.sounds['waka'] = self.create_beep(800, 100)
            # Power pellet sound
            self.sounds['power'] = self.create_beep(400, 200)
            # Eat ghost sound
            self.sounds['eat_ghost'] = self.create_beep(1200, 300)
            # Death sound
            self.sounds['die'] = self.create_beep(200, 1000)
            # Fruit sound
            self.sounds['fruit'] = self.create_beep(1500, 200)
            # Start sound
            self.sounds['start'] = self.create_beep(600, 500)
        except:
            pass  # Sounds are optional
    
    def create_beep(self, frequency: int, duration: int) -> pygame.mixer.Sound:
        # Create a simple beep sound
        sample_rate = 44100
        samples = int(sample_rate * duration / 1000)
        
        import numpy as np
        buf = np.zeros((samples, 2), dtype=np.int16)
        max_val = 2**15 - 1
        
        for i in range(samples):
            val = int(max_val * math.sin(2 * math.pi * frequency * i / sample_rate))
            buf[i] = [val, val]
        
        return pygame.mixer.Sound(buffer=buf)
    
    def reset_game(self):
        self.level = 1
        self.score = 0
        self.lives = 3
        self.dots_eaten = 0
        self.total_dots = self.count_dots()
        self.maze = [row[:] for row in MAZE_LAYOUT]
        self.reset_positions()
        self.fruit: Optional[Fruit] = None
        self.fruit_spawned_this_level = False
        
    def reset_positions(self):
        # Find starting positions from maze
        self.pacman = Pacman(13.5 * TILE_SIZE, 23 * TILE_SIZE)
        
        self.blinky = Ghost(13.5 * TILE_SIZE, 11 * TILE_SIZE, RED, "blinky", (25, 0))
        self.pinky = Ghost(13.5 * TILE_SIZE, 14 * TILE_SIZE, PINK, "pinky", (2, 0))
        self.inky = Ghost(12 * TILE_SIZE, 14 * TILE_SIZE, CYAN, "inky", (27, 30))
        self.clyde = Ghost(15 * TILE_SIZE, 14 * TILE_SIZE, ORANGE, "clyde", (0, 30))
        
        self.ghosts = [self.blinky, self.pinky, self.inky, self.clyde]
        
    def count_dots(self) -> int:
        count = 0
        for row in MAZE_LAYOUT:
            for cell in row:
                if cell in [2, 3]:
                    count += 1
        return count
    
    def next_level(self):
        self.level += 1
        self.maze = [row[:] for row in MAZE_LAYOUT]
        self.dots_eaten = 0
        self.total_dots = self.count_dots()
        self.reset_positions()
        self.fruit = None
        self.fruit_spawned_this_level = False
        
        # Increase difficulty
        for ghost in self.ghosts:
            ghost.normal_speed = min(2.5, 1.5 + self.level * 0.1)
            ghost.house_exit_timer = max(60, 180 - self.level * 20)
        
        self.state = "PLAYING"
        self.pause_timer = 60
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                
                if event.key == pygame.K_p:
                    if self.state == "PLAYING":
                        self.state = "PAUSED"
                    elif self.state == "PAUSED":
                        self.state = "PLAYING"
                
                if self.state == "START":
                    if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                        self.state = "PLAYING"
                        self.play_sound('start')
                
                if self.state == "GAME_OVER":
                    if event.key == pygame.K_RETURN:
                        self.reset_game()
                        self.state = "PLAYING"
                        self.play_sound('start')
                
                if self.state == "PLAYING":
                    if event.key == pygame.K_UP:
                        self.pacman.set_direction(Direction.UP)
                    elif event.key == pygame.K_DOWN:
                        self.pacman.set_direction(Direction.DOWN)
                    elif event.key == pygame.K_LEFT:
                        self.pacman.set_direction(Direction.LEFT)
                    elif event.key == pygame.K_RIGHT:
                        self.pacman.set_direction(Direction.RIGHT)
        
        return True
    
    def play_sound(self, sound_name: str):
        if sound_name in self.sounds:
            try:
                self.sounds[sound_name].play()
            except:
                pass
    
    def update(self):
        if self.state == "PAUSED" or self.state == "START" or self.state == "GAME_OVER":
            return
        
        if self.pause_timer > 0:
            self.pause_timer -= 1
            return
        
        # Update Pacman
        self.pacman.update(self.maze)
        
        # Check for death animation complete
        if self.pacman.dead and self.pacman.death_time >= 60:
            self.lives -= 1
            if self.lives <= 0:
                self.state = "GAME_OVER"
            else:
                self.reset_positions()
            return
        
        # Update ghosts
        for ghost in self.ghosts:
            ghost.update(self.maze, self.pacman, self.blinky)
        
        # Check collisions with dots
        self.check_dot_collision()
        
        # Check collisions with ghosts
        self.check_ghost_collisions()
        
        # Update fruit
        if self.fruit:
            self.fruit.update()
            if not self.fruit.active:
                self.fruit = None
        
        # Spawn fruit at half dots
        if not self.fruit and not self.fruit_spawned_this_level:
            if self.dots_eaten >= self.total_dots // 2:
                self.fruit = Fruit(13, 17, min(self.level - 1, 7))
                self.fruit_spawned_this_level = True
        
        # Check fruit collision
        if self.fruit and self.fruit.active:
            if self.pacman.grid_x == self.fruit.x and self.pacman.grid_y == self.fruit.y:
                self.score += self.fruit.value
                self.fruit.active = False
                self.play_sound('fruit')
        
        # Check level complete
        if self.dots_eaten >= self.total_dots:
            self.state = "LEVEL_COMPLETE"
            self.pause_timer = 120
            self.next_level()
    
    def check_dot_collision(self):
        grid_x = self.pacman.grid_x
        grid_y = self.pacman.grid_y
        
        if 0 <= grid_y < len(self.maze) and 0 <= grid_x < len(self.maze[0]):
            cell = self.maze[grid_y][grid_x]
            if cell == 2:  # Dot
                self.maze[grid_y][grid_x] = 0
                self.score += 10
                self.dots_eaten += 1
                self.play_sound('waka')
            elif cell == 3:  # Power pellet
                self.maze[grid_y][grid_x] = 0
                self.score += 50
                self.dots_eaten += 1
                self.pacman.activate_power()
                self.play_sound('power')
                # Frighten all ghosts
                for ghost in self.ghosts:
                    ghost.set_frightened(600)
    
    def check_ghost_collisions(self):
        if self.pacman.dead:
            return
            
        for ghost in self.ghosts:
            dist = math.sqrt((self.pacman.center_x - ghost.center_x) ** 2 + 
                           (self.pacman.center_y - ghost.center_y) ** 2)
            
            if dist < TILE_SIZE * 0.8:  # Collision
                if ghost.mode == GhostMode.FRIGHTENED:
                    # Eat ghost
                    ghost.get_eaten()
                    self.score += 200 * (2 ** self.ghosts_eaten_in_power())
                    self.play_sound('eat_ghost')
                elif ghost.mode not in [GhostMode.EATEN, GhostMode.HOUSE]:
                    # Pacman dies
                    self.pacman.die()
                    self.play_sound('die')
    
    def ghosts_eaten_in_power(self) -> int:
        count = 0
        for ghost in self.ghosts:
            if ghost.eaten:
                count += 1
        return count
    
    def draw(self):
        self.screen.fill(BLACK)
        
        # Draw maze
        self.draw_maze()
        
        # Draw fruit
        if self.fruit:
            self.fruit.draw(self.screen)
        
        # Draw entities
        if not self.pacman.dead or self.pacman.death_time < 30:
            for ghost in self.ghosts:
                ghost.draw(self.screen)
        
        self.pacman.draw(self.screen)
        
        # Draw UI
        self.draw_ui()
        
        # Draw screens
        if self.state == "START":
            self.draw_start_screen()
        elif self.state == "PAUSED":
            self.draw_paused_screen()
        elif self.state == "GAME_OVER":
            self.draw_game_over_screen()
        
        pygame.display.flip()
    
    def draw_maze(self):
        for y, row in enumerate(self.maze):
            for x, cell in enumerate(row):
                px = x * TILE_SIZE
                py = y * TILE_SIZE
                
                if cell == 1:  # Wall
                    pygame.draw.rect(self.screen, BLUE, 
                                   (px + 1, py + 1, TILE_SIZE - 2, TILE_SIZE - 2))
                elif cell == 2:  # Dot
                    pygame.draw.circle(self.screen, WHITE,
                                     (px + TILE_SIZE // 2, py + TILE_SIZE // 2), 2)
                elif cell == 3:  # Power pellet
                    pygame.draw.circle(self.screen, WHITE,
                                     (px + TILE_SIZE // 2, py + TILE_SIZE // 2), 6)
    
    def draw_ui(self):
        # Score
        score_text = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_text, (10, SCREEN_HEIGHT - 45))
        
        # Level
        level_text = self.small_font.render(f"Level: {self.level}", True, WHITE)
        self.screen.blit(level_text, (SCREEN_WIDTH // 2 - 30, SCREEN_HEIGHT - 45))
        
        # Lives
        lives_text = self.font.render(f"Lives: {self.lives}", True, WHITE)
        self.screen.blit(lives_text, (SCREEN_WIDTH - 120, SCREEN_HEIGHT - 45))
    
    def draw_start_screen(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT - 50))
        overlay.set_alpha(200)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        title = self.font.render("PACMAN", True, YELLOW)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 60))
        self.screen.blit(title, title_rect)
        
        prompt = self.small_font.render("Press ENTER or SPACE to start", True, WHITE)
        prompt_rect = prompt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(prompt, prompt_rect)
        
        controls = self.small_font.render("Arrow keys: Move  |  P: Pause  |  ESC: Quit", True, WHITE)
        controls_rect = controls.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 40))
        self.screen.blit(controls, controls_rect)
    
    def draw_paused_screen(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT - 50))
        overlay.set_alpha(150)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        text = self.font.render("PAUSED", True, YELLOW)
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 25))
        self.screen.blit(text, text_rect)
        
        prompt = self.small_font.render("Press P to resume", True, WHITE)
        prompt_rect = prompt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 10))
        self.screen.blit(prompt, prompt_rect)
    
    def draw_game_over_screen(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT - 50))
        overlay.set_alpha(200)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        text = self.font.render("GAME OVER", True, RED)
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40))
        self.screen.blit(text, text_rect)
        
        score = self.font.render(f"Final Score: {self.score}", True, WHITE)
        score_rect = score.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(score, score_rect)
        
        prompt = self.small_font.render("Press ENTER to play again", True, WHITE)
        prompt_rect = prompt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 40))
        self.screen.blit(prompt, prompt_rect)
    
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    try:
        import numpy
    except ImportError:
        print("Installing required package: numpy")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy"])
        import numpy
    
    game = Game()
    game.run()
