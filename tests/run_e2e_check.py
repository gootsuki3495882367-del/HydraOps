import subprocess
import time
import sys

def main():
    print("=== Starting E2E Test ===")
    start_time = time.time()
    
    # Pre-create log file to avoid Sentinel initialization error
    with open("server.log", "w") as f: f.write("Init\n")
    
    # Start hydra-ops sentinel in the background
    sentinel_proc = subprocess.Popen(
        ["hydra-ops", "sentinel", "server.log", "--headless"], 
        stdout=subprocess.PIPE, 
        stderr=subprocess.STDOUT, 
        text=True,
        shell=True if sys.platform == "win32" else False
    )
    
    print("Waiting for Sentinel to initialize...")
    # Read until we see it watching the file
    for _ in range(50): # Max 50 lines to avoid infinite loop
        line = sentinel_proc.stdout.readline()
        if not line: break
        print("[Sentinel stdout]", line.strip())
        if "Monitoring" in line:
            break
    
    # Wait a tiny bit to ensure it reached the watch loop
    time.sleep(2)
    
    # Run simulate_bug.py to generate log entries
    print("Triggering examples/simulate_bug.py...")
    subprocess.run([sys.executable, "examples/simulate_bug.py"], check=True)
    
    # Wait for the process to finish its loop or error out
    # Since it's a daemon, we'll monitor its output for completion or errors for up to 20s
    print("Waiting for HydraOps to process...")
    time.sleep(15)
    
    # Terminate the process as it runs forever
    sentinel_proc.terminate()
    stdout_data, _ = sentinel_proc.communicate(timeout=5)
    
    end_time = time.time()
    print(f"\nTotal Time: {end_time - start_time:.2f} seconds")
    print("\n=== Sentinel Logs ===")
    print(stdout_data)
    
    if "Traceback" in stdout_data or "Failed to analyze error" in stdout_data or "error" in stdout_data.lower():
        print("\n=== Error Analysis ===")
        print("Failure detected in output. Please review Sentinel logs.")

if __name__ == "__main__":
    main()
