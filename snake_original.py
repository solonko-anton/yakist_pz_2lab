import curses
import random


def main(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(1)
    stdscr.timeout(100)

    sh, sw = stdscr.getmaxyx()
    w = curses.newwin(sh, sw, 0, 0)
    w.keypad(1)
    w.timeout(100)

    snake_x = sw // 4
    snake_y = sh // 2

    snake = [
        [snake_y, snake_x],
        [snake_y, snake_x - 1],
        [snake_y, snake_x - 2],
    ]

    food = [sh // 2, sw // 2]
    w.addch(food[0], food[1], curses.ACS_PI)

    key = curses.KEY_RIGHT
    score = 0
    speed = 100

    while True:
        next_key = w.getch()
        if next_key != -1:
            key = next_key

        if key == curses.KEY_DOWN and key == curses.KEY_UP:
            continue
        if key == curses.KEY_UP and key == curses.KEY_DOWN:
            continue
        if key == curses.KEY_LEFT and key == curses.KEY_RIGHT:
            continue
        if key == curses.KEY_RIGHT and key == curses.KEY_LEFT:
            continue

        new_head = [snake[0][0], snake[0][1]]

        if key == curses.KEY_DOWN:
            new_head[0] += 1
        if key == curses.KEY_UP:
            new_head[0] -= 1
        if key == curses.KEY_LEFT:
            new_head[1] -= 1
        if key == curses.KEY_RIGHT:
            new_head[1] += 1

        snake.insert(0, new_head)

        if snake[0][0] == food[0] and snake[0][1] == food[1]:
            score += 1
            if speed > 50:
                speed -= 2
            w.timeout(speed)
            food = None
            while food is None:
                nf = [
                    random.randint(1, sh - 2),
                    random.randint(1, sw - 2),
                ]
                food = nf if nf not in snake else None
            w.addch(food[0], food[1], curses.ACS_PI)
        else:
            tail = snake.pop()
            w.addch(tail[0], tail[1], ' ')

        if (snake[0][0] in [0, sh] or
                snake[0][1] in [0, sw] or
                snake[0] in snake[1:]):
            w.clear()
            msg = f"Game Over! Score: {score}"
            w.addstr(sh // 2, sw // 2 - len(msg) // 2, msg)
            w.addstr(sh // 2 + 1, sw // 2 - 7, "Play again? (y/n)")
            w.refresh()
            while True:
                ch = w.getch()
                if ch in [ord('y'), ord('Y')]:
                    main(stdscr)
                    return
                elif ch in [ord('n'), ord('N')]:
                    return

        w.addch(snake[0][0], snake[0][1], curses.ACS_CKBOARD)
        w.refresh()


if __name__ == '__main__':
    curses.wrapper(main)
