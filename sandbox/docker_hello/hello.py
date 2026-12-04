import os

# Read the OS name of wherever this script is running
with open("/etc/os-release") as f:
    for line in f:
        if line.startswith("PRETTY_NAME="):
            print("Running on:", line.split("=", 1)[1].strip().strip('"'))

# /data only exists because compose.yaml mounts it
print("Folders I can see in /data:", os.listdir("/data"))