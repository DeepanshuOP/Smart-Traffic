import socket
import json
import threading
import time

HOST = 'localhost'
PORT = 5050
TOTAL_CYCLE = 120

clients = {}
lock = threading.Lock()

def compute_green_times():
    """Compute adaptive green times for all connected junctions."""
    with lock:
        total = sum(clients.values()) or 1
        times = {}
        for junc, count in clients.items():
            ratio = count / total
            green = max(10, min(60, int(ratio * TOTAL_CYCLE)))
            times[junc] = green
        return times

def broadcast_green_times():
    """Send computed green times to all connected clients."""
    while True:
        time.sleep(5)
        green_times = compute_green_times()
        msg = json.dumps({"type": "update", "data": green_times}).encode()

        with lock:
            for conn in list(clients.keys()):
                try:
                    conn.send(msg)
                except:
                    del clients[conn]

def handle_client(conn, addr):
    print(f"✅ Connected to junction {addr}")
    while True:
        try:
            data = conn.recv(1024)
            if not data:
                break
            msg = json.loads(data.decode())
            vehicle_count = msg.get("vehicles", 0)

            with lock:
                clients[conn] = vehicle_count
        except:
            break

    with lock:
        if conn in clients:
            del clients[conn]
    conn.close()
    print(f"❌ Disconnected {addr}")

def start_server():
    print("🚦 Adaptive Traffic Control Server started")
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(4)

    threading.Thread(target=broadcast_green_times, daemon=True).start()

    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()

if __name__ == "__main__":
    start_server()
