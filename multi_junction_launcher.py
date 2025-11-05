import subprocess
import time

# Launch 4 junctions
for i in range(4):
    subprocess.Popen(["python", "client.py"])
    print(f"🚦 Launched Junction {i+1}")
    time.sleep(1)  # slight delay for stable startup

print("✅ All 4 Junctions started successfully.")
