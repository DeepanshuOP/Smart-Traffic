import socket
import threading
import json
import time

# ==== SERVER SETTINGS ====
HOST = "127.0.0.1"
PORT = 5050
ADDR = (HOST, PORT)

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind(ADDR)
server.listen()

print("🚦 Adaptive Traffic Control Server started")

clients = {}         # socket -> {"id": junction_id, "vehicles": count}
junction_data = {}   # junction_id -> vehicle_count

TOTAL_CYCLE = 120  # total cycle time for all junctions combined
lock = threading.Lock()

# ==== HANDLE EACH CLIENT ====
def handle_client(conn, addr):
    print(f"✅ Connected to junction {addr}")
    while True:
        try:
            msg = conn.recv(1024).decode()
            if not msg:
                break
            data = json.loads(msg)
            jid = str(data["junction"])
            count = data["vehicles"]

            with lock:
                clients[conn]["vehicles"] = count
                junction_data[jid] = count

        except:
            break

    print(f"❌ Disconnected {addr}")
    with lock:
        if conn in clients:
            jid = clients[conn]["id"]
            del clients[conn]
            if jid in junction_data:
                del junction_data[jid]
    conn.close()

# ==== BROADCAST GREEN TIMES ====
def broadcast_green_times():
    while True:
        time.sleep(5)
        with lock:
            if not junction_data:
                continue

            total = sum(junction_data.values())
            green_times = {}

            for jid, count in junction_data.items():
                ratio = count / total if total > 0 else 0
                green = max(10, min(60, int(ratio * TOTAL_CYCLE)))
                green_times[jid] = green

            msg = json.dumps(green_times).encode()

            for conn in list(clients.keys()):
                try:
                    conn.send(msg)
                except:
                    conn.close()
                    del clients[conn]

            # === Display Table in Server Console ===
            print("\n----------------------------------------")
            print("Junction | Vehicles | Green Time (s)")
            print("----------------------------------------")
            for jid in sorted(green_times.keys()):
                print(f"{jid:^8} | {junction_data[jid]:^8} | {green_times[jid]:^13}")
            print("----------------------------------------")

# ==== ACCEPT CONNECTIONS ====
def start_server():
    threading.Thread(target=broadcast_green_times, daemon=True).start()
    while True:
        conn, addr = server.accept()
        # First data from client not sent yet — store placeholder
        clients[conn] = {"id": None, "vehicles": 0}

        # We’ll wait for first message to get junction ID
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()

start_server()
