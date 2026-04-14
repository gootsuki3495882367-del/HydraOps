from hydra_ops.ops.loop import OpsLoop
import os
import sys

def main():
    config_path = os.path.expanduser("~/.hydra_ops/config.yaml")
    print(f"Loading config from: {config_path}")
    
    loop = OpsLoop(config_path=config_path)
    
    # 模拟真实报错上下文
    error_msg = """
    File "examples/crash_me.py", line 12, in process_data
        result = data + 100
    TypeError: can only concatenate str (not "int") to str
    """
    
    # 注入代码上下文以便 Healer 看到它
    with open("examples/crash_me.py", "r") as f:
        code_context = f.read()

    print("Starting automated repair loop...")
    loop.run_cycle(error_msg, code_context=code_context)
    print("Loop finished. Check crash_me.py content.")

if __name__ == "__main__":
    main()
