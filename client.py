import socket
import threading
import json
import time
import random
import pygame

SERVER_IP = "127.0.0.1"
SERVER_PORT = 5051
ADDR = (SERVER_IP, SERVER_PORT)
JUNCTION_ID = random.randint(101, 999)

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect(ADDR)
print(f"✅ Connected as Junction {JUNCTION_ID}")

# ==== COLORS ====
GREEN = (0, 200, 0)
YELLOW = (255, 200, 0)
RED = (200, 0, 0)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

pygame.init()
FONT = pygame.font.Font(None, 36)
WIDTH, HEIGHT = 400, 400
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(f"Traffic Signal - Junction {JUNCTION_ID}")

phase = "RED"
green_time = 0
timer = 0
running = True

VEHICLE_TYPES = ["car", "bus", "truck", "rickshaw", "bike"]

def simulate_vehicle_data():
    counts = {}
    total = 0
    for vtype in VEHICLE_TYPES:
        if vtype == "car": count = random.randint(5, 15)
        elif vtype == "bus": count = random.randint(0, 3)
        elif vtype == "truck": count = random.randint(0, 2)
        elif vtype == "rickshaw": count = random.randint(1, 6)
        else: count = random.randint(2, 8)
        counts[vtype] = count
        total += count
    return total, counts

def send_data():
    while running:
        total, types = simulate_vehicle_data()
        data = {"junction": JUNCTION_ID, "vehicles": total, "types": types}
        try:
            client.send(json.dumps(data).encode())
        except:
            print("⚠️ Lost connection to server.")
            break
        time.sleep(3)

def receive_updates():
    global phase, green_time, timer
    while running:
        try:
            msg = client.recv(2048).decode()
            if msg:
                data = json.loads(msg)
                if str(JUNCTION_ID) in data:
                    phase = data[str(JUNCTION_ID)]["state"]
                    green_time = data[str(JUNCTION_ID)]["green_time"]
                    timer = green_time if phase == "GREEN" else 0
        except:
            break

threading.Thread(target=send_data, daemon=True).start()
threading.Thread(target=receive_updates, daemon=True).start()

clock = pygame.time.Clock()

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill(BLACK)

    pygame.draw.rect(screen, (50, 50, 50), (150, 60, 100, 220), border_radius=15)
    pygame.draw.circle(screen, RED, (200, 100), 30, 0 if phase == "RED" else 4)
    pygame.draw.circle(screen, YELLOW, (200, 170), 30, 4)
    pygame.draw.circle(screen, GREEN, (200, 240), 30, 0 if phase == "GREEN" else 4)

    color_text = FONT.render(f"Signal: {phase}", True, WHITE)
    timer_text = FONT.render(f"Timer: {int(timer)}s", True, WHITE)
    id_text = FONT.render(f"Junction ID: {JUNCTION_ID}", True, WHITE)
    screen.blit(color_text, (100, 260))
    screen.blit(timer_text, (100, 300))
    screen.blit(id_text, (100, 340))

    pygame.display.flip()
    clock.tick(30)

    if phase == "GREEN":
        timer -= 1 / 30
        if timer <= 0:
            phase = "RED"

pygame.quit()
client.close()
