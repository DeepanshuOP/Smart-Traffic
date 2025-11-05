import socket
import threading
import json
import time
import random
import pygame

# ==== SETTINGS ====
SERVER_IP = "127.0.0.1"
SERVER_PORT = 5050
JUNCTION_ID = random.randint(101, 999)  # Unique ID for each junction
ADDR = (SERVER_IP, SERVER_PORT)

pygame.init()
FONT = pygame.font.Font(None, 36)
BIG_FONT = pygame.font.Font(None, 60)

# ==== CONNECT TO SERVER ====
client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect(ADDR)
print(f"✅ Connected as Junction {JUNCTION_ID}")

# ==== COLORS ====
GREEN = (0, 200, 0)
YELLOW = (255, 200, 0)
RED = (200, 0, 0)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# ==== DISPLAY WINDOW ====
WIDTH, HEIGHT = 400, 400
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(f"Traffic Signal - Junction {JUNCTION_ID}")

# ==== SIGNAL STATE ====
current_color = RED
green_time = 20
yellow_time = 5
red_time = 10
vehicle_count = 0
timer = green_time
running = True

# ==== SEND VEHICLE COUNT TO SERVER ====
def send_vehicle_data():
    global vehicle_count
    while running:
        vehicle_count = random.randint(5, 40)  # Simulate live detection
        data = {"junction": JUNCTION_ID, "vehicles": vehicle_count}
        try:
            client.send(json.dumps(data).encode())
        except:
            print("⚠️ Connection lost.")
            break
        time.sleep(5)

# ==== RECEIVE UPDATES FROM SERVER ====
def receive_updates():
    global green_time
    while running:
        try:
            msg = client.recv(1024).decode()
            if msg:
                data = json.loads(msg)
                if str(JUNCTION_ID) in data:
                    green_time = int(data[str(JUNCTION_ID)])
                    print(f"🟢 New green time: {green_time}s for {vehicle_count} vehicles")
        except:
            break

# ==== THREADS FOR NETWORK ====
threading.Thread(target=send_vehicle_data, daemon=True).start()
threading.Thread(target=receive_updates, daemon=True).start()

# ==== SIGNAL DISPLAY LOOP ====
clock = pygame.time.Clock()
phase = "GREEN"
timer = green_time

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill(BLACK)

    # === Draw Signal ===
    if phase == "GREEN":
        current_color = GREEN
    elif phase == "YELLOW":
        current_color = YELLOW
    else:
        current_color = RED

    pygame.draw.circle(screen, current_color, (WIDTH // 2, HEIGHT // 2 - 50), 60)

    # === Text Display ===
    color_text = FONT.render(f"Signal: {phase}", True, WHITE)
    timer_text = FONT.render(f"Timer: {timer}s", True, WHITE)
    vehicle_text = FONT.render(f"Vehicles: {vehicle_count}", True, WHITE)
    id_text = FONT.render(f"Junction ID: {JUNCTION_ID}", True, WHITE)

    screen.blit(color_text, (100, 250))
    screen.blit(timer_text, (100, 290))
    screen.blit(vehicle_text, (100, 330))
    screen.blit(id_text, (100, 370))

    pygame.display.flip()
    clock.tick(1)

    # === Timer Logic ===
    timer -= 1
    if timer <= 0:
        if phase == "GREEN":
            phase = "YELLOW"
            timer = yellow_time
        elif phase == "YELLOW":
            phase = "RED"
            timer = red_time
        else:
            phase = "GREEN"
            timer = green_time

pygame.quit()
client.close()
