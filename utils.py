from datetime import datetime

def log_event(junction, message):
    with open("traffic_log.txt", "a") as f:
        f.write(f"[{datetime.now()}] Junction {junction}: {message}\n")
