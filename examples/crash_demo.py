import time
import random
import logging

# Configure simple logging to server.log
logging.basicConfig(
    filename='server.log',
    level=logging.ERROR,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def risky_operation():
    """A sample function that might crash."""
    print("Executing risky operation...")
    data = {"users": ["Alice", "Bob"]}
    # BUG: Attempting to access an index that doesn't exist
    index = 5
    print(f"Accessing user at index {index}...")
    return data["users"][index]

if __name__ == "__main__":
    print("--- Hydra Ops: Crash Demo ---")
    print("This script will generate an error in 'server.log'.")
    print("Make sure Hydra Ops is running (hydra-ops .) to see the magic!")
    time.sleep(1)
    
    try:
        risky_operation()
    except Exception as e:
        import traceback
        error_msg = traceback.format_exc()
        logging.error(f"Critical System Failure: {error_msg}")
        print("\n[CRASHED] Error recorded in server.log")
        print("Sentinel should detect this and start the repair process shortly...")
