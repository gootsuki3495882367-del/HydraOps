import os
import time
import sys
import subprocess
import signal
import re
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from hydra_ops.ops.loop import OpsLoop
from datetime import datetime

class SentinelMonitor:
    def __init__(self, log_paths, config_path, headless=False):
        # Support both single path and list/glob
        if isinstance(log_paths, str):
            import glob
            self.log_paths = [os.path.abspath(p) for p in glob.glob(log_paths)]
        else:
            self.log_paths = [os.path.abspath(p) for p in log_paths]
            
        self.config_path = config_path
        self.headless = headless
        
        # Use a unified lock file for the sentinel instance
        primary_log = self.log_paths[0] if self.log_paths else "sentinel"
        self.lock_file = f"{primary_log}.lock"
        
        self._last_positions = {p: 0 for p in self.log_paths}
        self._error_buffer = []
        self._capturing_error = False
        self._last_event_time = 0
        
        # 错误特征库 (增强正则匹配)
        self.error_patterns = [
            re.compile(r"error", re.IGNORECASE),
            re.compile(r"exception", re.IGNORECASE),
            re.compile(r"traceback", re.IGNORECASE),
            re.compile(r"failed", re.IGNORECASE),
            re.compile(r"critical", re.IGNORECASE),
            re.compile(r"line \d+, in", re.IGNORECASE)
        ]

    def check_stale_lock(self):
        """检查并清除过期的锁定文件"""
        if os.path.exists(self.lock_file):
            try:
                with open(self.lock_file, "r") as f:
                    old_pid = int(f.read().strip())
                # 检查 PID 是否真的在运行 (Windows)
                output = subprocess.check_output(f'tasklist /FI "PID eq {old_pid}"', shell=True).decode()
                if str(old_pid) not in output:
                    print(f"[Sentinel] Found stale lock for PID {old_pid}. Cleaning up...")
                    os.remove(self.lock_file)
                    return True
                return False # 进程确实还在运行
            except:
                os.remove(self.lock_file) # 格式错误，直接删掉
                return True
        return True

    def create_lock(self):
        if not self.check_stale_lock():
            return False
        with open(self.lock_file, "w") as f:
            f.write(str(os.getpid()))
        return True

    def process_log(self, target_path=None):
        """解析日志并触发修复"""
        paths_to_check = [target_path] if target_path else self.log_paths
        
        for path in paths_to_check:
            if not os.path.exists(path): continue

            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                f.seek(self._last_positions.get(path, 0))
                new_lines = f.readlines()
                if new_lines:
                    self._last_event_time = time.time()
                self._last_positions[path] = f.tell()

                for line in new_lines:
                    is_error_start = any(p.search(line) for p in self.error_patterns)
                    
                    if is_error_start:
                        if self._capturing_error:
                            self.trigger_repair()
                        self._capturing_error = True
                        self._error_buffer = [line]
                    elif self._capturing_error:
                        self._error_buffer.append(line)
            
            # 持续 2 秒没有新内容，自动切断 buffer 触发修复
            if self._capturing_error and (time.time() - self._last_event_time > 2):
                self.trigger_repair()

    def get_context_neighborhood(self, file_path, line_num, context_lines=20):
        """
        Adaptive Context Harvesting: 
        1. Attempts to find the boundaries of the function where the error occurred.
        2. Falls back to a wider sliding window if function detection fails.
        """
        if not os.path.exists(file_path): return ""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            
            # 1. Try to find the function start upwards
            start = max(0, line_num - 1)
            found_def = False
            for i in range(start, max(0, start - 100), -1):
                if lines[i].strip().startswith(("def ", "class ")):
                    start = i
                    found_def = True
                    break
            
            # 2. If no function start found, use sliding window
            if not found_def:
                start = max(0, line_num - context_lines - 1)
            
            # 3. Find structural end (dedent logic)
            end = min(len(lines), line_num + context_lines)
            if found_def:
                base_indent = len(lines[start]) - len(lines[start].lstrip())
                for i in range(line_num, min(len(lines), line_num + 50)):
                    curr_indent = len(lines[i]) - len(lines[i].lstrip())
                    if curr_indent <= base_indent and lines[i].strip():
                        end = i
                        break
            
            result = ""
            if start > 0: result += f"[... {start} lines before ...]\n"
            for i in range(start, end):
                result += lines[i]
            if end < len(lines): result += f"[... {len(lines)-end} lines after ...]\n"
            return result
        except:
            return ""

    def trigger_repair(self):
        if not self._error_buffer: return
        error_context = "".join(self._error_buffer)
        
        # 尝试从错误日志中提取文件名和行号
        file_match = re.search(r'File "(.*?)", line (\d+)', error_context)
        code_snippet = ""
        if file_match:
            fpath, lnum = file_match.group(1), int(file_match.group(2))
            code_snippet = self.get_context_neighborhood(fpath, lnum)

        print(f"\n[Sentinel] !!! ERROR DETECTED at {datetime.now()} !!!")
        print("-" * 50)
        print(error_context.strip())
        print("-" * 50)
        
        try:
            loop = OpsLoop(config_path=self.config_path)
            # 将错误日志和代码上下文一起传给 AI
            full_context = f"Error Log:\n{error_context}\n\nRelevant Code:\n{code_snippet}"
            loop.run_cycle(full_context)
        except Exception as e:
            print(f"[Sentinel] Repair Loop Error: {e}")
            
        self._error_buffer = []
        self._capturing_error = False

    def watch(self, polling=False):
        """
        支持 Watchdog 和 Polling 双模运行。
        polling 为 True 时，专门应对 Windows 某些驱动下文件事件不触发的问题。
        """
        if not self.create_lock():
            print(f"Error: Another Sentinel is already monitoring {self.log_paths[0] if self.log_paths else 'target'}")
            return

        print(f"[Sentinel] Mode: {'POLLING' if polling else 'EVENT-DRIVEN'}", flush=True)
        print(f"[Sentinel] Monitoring {len(self.log_paths)} streams: {self.log_paths}", flush=True)
        
        # Initialize positions
        for path in self.log_paths:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(0, os.SEEK_END)
                    self._last_positions[path] = f.tell()

        if polling:
            try:
                while True:
                    self.process_log()
                    time.sleep(1) # 1秒轮询一次
            except KeyboardInterrupt: pass
        else:
            class LogHandler(FileSystemEventHandler):
                def __init__(self, monitor): self.monitor = monitor
                def on_modified(self, event):
                    if not event.is_directory and os.path.abspath(event.src_path) in self.monitor.log_paths:
                        self.monitor._last_event_time = time.time()
                        self.monitor.process_log(os.path.abspath(event.src_path))

            observer = Observer()
            # Use the directory of the first log file as a base for observation
            watch_path = os.path.dirname(self.log_paths[0]) if self.log_paths else "."
            observer.schedule(LogHandler(self), path=watch_path or ".", recursive=False)
            observer.start()
            try:
                while True: time.sleep(1)
            except KeyboardInterrupt: observer.stop()
            observer.join()
        
        if os.path.exists(self.lock_file): os.remove(self.lock_file)

def start_sentinel(log_path, config_path, headless=False):
    monitor = SentinelMonitor(log_path, config_path, headless)
    # 在 Windows 上默认启用轮询模式以确保绝对可靠性
    use_polling = (os.name == 'nt')
    monitor.watch(polling=use_polling)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    start_sentinel(args.log, args.config, args.headless)
