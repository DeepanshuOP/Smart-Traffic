import socket
import threading
import json
import time
from rich.console import Console
from rich.table import Table
import signal
import sys
import math

# ==== SERVER SETTINGS ====
HOST = "127.0.0.1"
PORT = 5051
ADDR = (HOST, PORT)

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(ADDR)
server.listen()

console = Console()
console.print("[bold green]🚦 Coordinated Smart Traffic Control Server (v6.0) Started[/bold green]\n")

clients = {}          # conn -> {"id": jid, "vehicles": total, "types": {...}}
junction_data = {}    # jid -> {"vehicles": total, "types": {...}}
lock = threading.Lock()

# ==== SIGNAL PARAMETERS ====
DEFAULT_MIN = 10
DEFAULT_MAX = 60
NO_OF_LANES = 2
vehicle_clear_time = {"car": 2.0, "bus": 2.5, "truck": 2.5, "rickshaw": 2.25, "bike": 1.0}

# ==== HANDLE CLIENT CONNECTION ====
def handle_client(conn, addr):
    console.print(f"[green]✅ Connected: {addr}[/green]")
    while True:
        try:
            msg = conn.recv(2048).decode()
            if not msg:
                break
            data = json.loads(msg)
            jid = str(data.get("junction"))
            total = data.get("vehicles", 0)
            types = data.get("types", {})

            with lock:
                clients[conn] = {"id": jid, "vehicles": total, "types": types}
                junction_data[jid] = {"vehicles": total, "types": types}

        except Exception:
            break

    console.print(f"[red]❌ Disconnected: {addr}[/red]")
    with lock:
        if conn in clients:
            jid = clients[conn]["id"]
            del clients[conn]
            junction_data.pop(jid, None)
    conn.close()

# ==== COMPUTE GREEN TIME (Vehicle-Actuated) ====
def compute_green_time(info):
    total_time = 0
    for vtype, count in info.get("types", {}).items():
        t = vehicle_clear_time.get(vtype, 2.0)
        total_time += count * t
    green_time = math.ceil(total_time / (NO_OF_LANES + 1))
    return max(DEFAULT_MIN, min(DEFAULT_MAX, green_time))

# ==== CENTRAL COORDINATION LOOP ====
def coordinator():
    current_green = None
    last_switch = time.time()

    while True:
        time.sleep(2)

        with lock:
            if not junction_data:
                continue

            # Choose next junction with maximum vehicles (except current green)
            candidates = [(jid, data["vehicles"]) for jid, data in junction_data.items()]
            if not candidates:
                continue

            # Sort by vehicle count descending
            candidates.sort(key=lambda x: x[1], reverse=True)
            next_green = candidates[0][0]

            # If no active green or 30 seconds have passed, switch
            if current_green is None or time.time() - last_switch >= compute_green_time(junction_data[current_green]):
                current_green = next_green
                last_switch = time.time()

                # Compute its green time
                green_time = compute_green_time(junction_data[current_green])

                # Broadcast signal states
                msg = {}
                for jid in junction_data.keys():
                    msg[jid] = {"state": "GREEN" if jid == current_green else "RED",
                                "green_time": green_time if jid == current_green else 0}

                data = json.dumps(msg).encode()

                # Send to all clients
                for conn in list(clients.keys()):
                    try:
                        conn.send(data)
                    except:
                        conn.close()
                        clients.pop(conn, None)

                # Display live dashboard
                console.clear()
                table = Table(title="🚦 Coordinated Traffic Signal Dashboard")
                table.add_column("Junction", justify="center")
                table.add_column("Vehicles", justify="center")
                table.add_column("Signal State", justify="center")
                table.add_column("Green Time (s)", justify="center")

                for jid, info in junction_data.items():
                    color = "green" if jid == current_green else "red"
                    table.add_row(jid, str(info["vehicles"]),
                                  f"[{color}]{'ACTIVE' if jid == current_green else 'WAIT'}[/{color}]",
                                  str(green_time if jid == current_green else "-"))

                console.print(table)

# ==== SERVER START ====
def start_server():
    threading.Thread(target=coordinator, daemon=True).start()
    while True:
        conn, addr = server.accept()
        clients[conn] = {"id": None, "vehicles": 0, "types": {}}
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()

# ==== GRACEFUL SHUTDOWN ====
def graceful_exit(sig, frame):
    console.print("[yellow]\n🛑 Gracefully shutting down the server...[/yellow]")
    with lock:
        for conn in list(clients.keys()):
            try:
                conn.close()
            except:
                pass
        server.close()
    console.print("[green]✅ Server stopped successfully.[/green]")
    sys.exit(0)

signal.signal(signal.SIGINT, graceful_exit)

if __name__ == "__main__":
    start_server()
