import os
import json
import shutil

def cleanup_for_release():
    print("Starting Final Scrub for v0.1.0 Release...")
    
    # 1. Clear local history but KEEP memory (it's valuable)
    history_file = os.path.expanduser("~/.hydra_ops/history.json")
    if os.path.exists(history_file):
        with open(history_file, "w", encoding="utf-8") as f:
            json.dump([], f)
        print("OK: History cleared.")

    # 2. Clear project-level logs and locks
    log_files = ["sentinel_output.log", "sentinel_debug.log", "debug_repair.log", "server.log", "slow_query.log"]
    for log in log_files:
        if os.path.exists(log):
            os.remove(log)
            print(f"OK: Removed log: {log}")
        lock = log + ".lock"
        if os.path.exists(lock):
            os.remove(lock)
            print(f"OK: Removed lock: {lock}")

    # 3. Clean up caches and temp files
    cache_dirs = [".pytest_cache", "__pycache__", "hydra_ops.egg-info", "dist", "build"]
    temp_files = ["buggy_math.py", "test_buggy_math.py", "hydra_ops.pid", "hydra_ops.log"]
    for d in cache_dirs:
        if os.path.exists(d):
            shutil.rmtree(d)
            print(f"OK: Cleaned cache: {d}")
    for f in temp_files:
        if os.path.exists(f):
            os.remove(f)
            print(f"OK: Removed temp file: {f}")

    print("\nSCRUB COMPLETE. Hydra Ops is ready for fresh deployment.")

if __name__ == "__main__":
    cleanup_for_release()
