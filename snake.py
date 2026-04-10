import curses
import random
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional, Tuple


# ---------------------------------------------------------------------------
# Direction enum and related mappings
# ---------------------------------------------------------------------------

class Direction(Enum):
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()


OPPOSITE_DIRECTIONS = {
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
    Direction.LEFT: Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
}

KEY_DIRECTION_MAP = {
    curses.KEY_UP: Direction.UP,
    curses.KEY_DOWN: Direction.DOWN,
    curses.KEY_LEFT: Direction.LEFT,
    curses.KEY_RIGHT: Direction.RIGHT,
}

# (dy, dx)
DIRECTION_DELTA = {
    Direction.UP: (-1, 0),
    Direction.DOWN: (1, 0),
    Direction.LEFT: (0, -1),
    Direction.RIGHT: (0, 1),
}


# ---------------------------------------------------------------------------
# Point – coordinate on the field
# ---------------------------------------------------------------------------

@dataclass
class Point:
    y: int
    x: int

    def moved(self, direction: Direction) -> 'Point':
        dy, dx = DIRECTION_DELTA[direction]
        return Point(self.y + dy, self.x + dx)

    def as_tuple(self) -> Tuple[int, int]:
        return (self.y, self.x)


# ---------------------------------------------------------------------------
# GameConfig – all tunable parameters in one place
# ---------------------------------------------------------------------------

@dataclass
class GameConfig:
    initial_speed: int = 100       # timeout in ms
    min_speed: int = 50
    speed_increment: int = 2
    initial_length: int = 3
    game_over_delay: float = 2.0   # seconds to show "Game Over" before prompt


# ---------------------------------------------------------------------------
# GameState – mutable state that changes every tick
# ---------------------------------------------------------------------------

@dataclass
class GameState:
    snake: List[Point]
    food: Point
    direction: Direction
    score: int = 0
    speed: int = 100


# ---------------------------------------------------------------------------
# GameField – rendering / display responsibility
# ---------------------------------------------------------------------------

class GameField:
    SNAKE_CHAR = curses.ACS_CKBOARD
    FOOD_CHAR = curses.ACS_PI
    EMPTY_CHAR = ord(' ')

    def __init__(self, window: 'curses.window') -> None:
        self._win = window

    def draw_point(self, point: Point, char: int) -> None:
        try:
            self._win.addch(point.y, point.x, char)
        except curses.error:
            pass

    def draw_snake_head(self, head: Point) -> None:
        self.draw_point(head, self.SNAKE_CHAR)

    def erase_tail(self, tail: Point) -> None:
        self.draw_point(tail, self.EMPTY_CHAR)

    def draw_food(self, food: Point) -> None:
        self.draw_point(food, self.FOOD_CHAR)

    def show_centered(self, row: int, width: int, text: str) -> None:
        col = max(0, width // 2 - len(text) // 2)
        try:
            self._win.addstr(row, col, text)
        except curses.error:
            pass

    def clear(self) -> None:
        self._win.clear()

    def refresh(self) -> None:
        self._win.refresh()

    def getch(self) -> int:
        return self._win.getch()

    def set_timeout(self, ms: int) -> None:
        self._win.timeout(ms)


# ---------------------------------------------------------------------------
# SnakeGame – main game logic
# ---------------------------------------------------------------------------

class SnakeGame:
    def __init__(self, stdscr: 'curses.window') -> None:
        self._stdscr = stdscr
        self._config = GameConfig()
        self.height, self.width = stdscr.getmaxyx()

        win = curses.newwin(self.height, self.width, 0, 0)
        win.keypad(True)
        win.timeout(self._config.initial_speed)

        self._field = GameField(win)
        self._state = self._build_initial_state()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self) -> bool:
        """Run one full game session. Returns True if player wants to replay."""
        self._draw_initial()

        while True:
            self._field.refresh()

            direction_changed = self._handle_input()
            new_head = self._move_snake()

            if self._is_collision(new_head):
                return self._show_game_over()

            self._state.snake.insert(0, new_head)

            if self._eat_food(new_head):
                self._generate_food()
            else:
                tail = self._state.snake.pop()
                self._field.erase_tail(tail)

            self._field.draw_snake_head(self._state.snake[0])

    # ------------------------------------------------------------------
    # Initialisation helpers
    # ------------------------------------------------------------------

    def _build_initial_state(self) -> GameState:
        start_y = self.height // 2
        start_x = self.width // 4
        length = self._config.initial_length

        snake = [Point(start_y, start_x - i) for i in range(length)]
        food = self._random_food_position(snake)

        return GameState(
            snake=snake,
            food=food,
            direction=Direction.RIGHT,
            speed=self._config.initial_speed,
        )

    def _draw_initial(self) -> None:
        self._field.clear()
        self._field.draw_food(self._state.food)
        for segment in self._state.snake:
            self._field.draw_snake_head(segment)
        self._field.refresh()

    # ------------------------------------------------------------------
    # Per-tick methods (extracted from the main loop)
    # ------------------------------------------------------------------

    def _handle_input(self) -> bool:
        """Read keyboard, update direction if valid. Returns True if direction changed."""
        key = self._field.getch()
        new_dir = KEY_DIRECTION_MAP.get(key)
        if new_dir and new_dir != OPPOSITE_DIRECTIONS[self._state.direction]:
            self._state.direction = new_dir
            return True
        return False

    def _move_snake(self) -> Point:
        """Calculate new head position based on current direction."""
        return self._state.snake[0].moved(self._state.direction)

    def _is_collision(self, head: Point) -> bool:
        """Return True if head hits a wall or the snake's own body."""
        if head.y <= 0 or head.y >= self.height - 1:
            return True
        if head.x <= 0 or head.x >= self.width - 1:
            return True
        return any(
            head.as_tuple() == segment.as_tuple()
            for segment in self._state.snake[1:]
        )

    def _eat_food(self, head: Point) -> bool:
        """Return True if head is on the food position."""
        return head.as_tuple() == self._state.food.as_tuple()

    def _generate_food(self) -> None:
        """Increase score, speed up, and place new food on the field."""
        self._state.score += 1
        if self._state.speed > self._config.min_speed:
            self._state.speed -= self._config.speed_increment
            self._field.set_timeout(self._state.speed)

        self._state.food = self._random_food_position(self._state.snake)
        self._field.draw_food(self._state.food)

    def _random_food_position(self, snake: List[Point]) -> Point:
        occupied = {p.as_tuple() for p in snake}
        while True:
            candidate = Point(
                random.randint(1, self.height - 2),
                random.randint(1, self.width - 2),
            )
            if candidate.as_tuple() not in occupied:
                return candidate

    def _show_game_over(self) -> bool:
        """Display game-over screen. Returns True if player chooses to replay."""
        self._field.clear()
        mid_row = self.height // 2

        self._field.show_centered(mid_row, self.width, f"Game Over! Score: {self._state.score}")
        self._field.show_centered(mid_row + 1, self.width, "Play again? (y/n)")
        self._field.refresh()

        time.sleep(self._config.game_over_delay)

        while True:
            ch = self._field.getch()
            if ch in (ord('y'), ord('Y')):
                return True
            if ch in (ord('n'), ord('N')):
                return False


# ---------------------------------------------------------------------------
# Entry point – loop replaces recursion
# ---------------------------------------------------------------------------

def main(stdscr: 'curses.window') -> None:
    curses.curs_set(0)
    stdscr.nodelay(True)

    playing = True
    while playing:
        game = SnakeGame(stdscr)
        playing = game.run()


if __name__ == '__main__':
    curses.wrapper(main)
