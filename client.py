import socket
import json
import threading
import time
import random
import pygame
import sys

# ---------- SETTINGS ----------
SERVER_HOST = 'localhost'
SERVER_PORT = 5050
JUNCTION_ID = random.randint(100, 999)

WIDTH, HEIGHT = 400, 400
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(f"Junction {JUNCTION_ID}")

# ---------- COLORS ----------
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)

font = pygame.font.Font(None, 28)
green_time = 20
signal_state = "RED"

def draw_signal(timer):
    color = RED if signal_state == "RED" else YELLOW if signal_state == "YELLOW" else GREEN
    screen.fill(BLACK)
    pygame.draw.circle(screen, color, (WIDTH // 2, HEIGHT // 2 - 40), 50)
    text = font.render(f"{signal_state} ({timer}s)", True, WHITE)
    screen.blit(text, (WIDTH // 2 - 70, HEIGHT // 2 + 40))
    pygame.display.update()

def run_cycle():
    global signal_state
    while True:
        # GREEN
        signal_state = "GREEN"
        for t in range(green_time, 0, -1):
            draw_signal(t)
            time.sleep(1)

        # YELLOW
        signal_state = "YELLOW"
        for t in range(5, 0, -1):
            draw_signal(t)
            time.sleep(1)

        # RED
        signal_state = "RED"
        for t in range(10, 0, -1):
            draw_signal(t)
            time.sleep(1)

def communicate():
    global green_time
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((SERVER_HOST, SERVER_PORT))
    print(f"✅ Connected as Junction {JUNCTION_ID}")

    while True:
        # Send random vehicle count
        count = random.randint(5, 40)
        s.send(json.dumps({"junction": JUNCTION_ID, "vehicles": count}).encode())

        data = s.recv(4096)
        msg = json.loads(data.decode())
        if msg["type"] == "update":
            new_times = msg["data"]
            if str(JUNCTION_ID) in new_times:
                green_time = new_times[str(JUNCTION_ID)]
                print(f"🟢 New green time from server: {green_time}s for {count} vehicles")
        time.sleep(5)

if __name__ == "__main__":
    threading.Thread(target=communicate, daemon=True).start()
    threading.Thread(target=run_cycle, daemon=True).start()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
