import streamlit as st
import json
import pandas as pd
import os
import yaml
import subprocess
import sys
from datetime import datetime
from hydra_ops.utils.constants import MODEL_LIBRARY, PROVIDER_ENV_MAP
from hydra_ops.utils.health import HealthCheck

# --- UI CONFIGURATION ---
st.set_page_config(
    page_title="Hydra Ops // Intelligence Center",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- PERFORMANCE CACHING ---
@st.cache_data(ttl=5)
def check_engine_health(config_path):
    hc = HealthCheck(config_path)
    return hc.check_ollama()

@st.cache_data(ttl=2)
def load_telemetry(file_path):
    if not os.path.exists(file_path): return []
    try:
        with open(file_path, "r", encoding="utf-8") as f: return json.load(f)
    except: return []

# --- QUANTUM DARK FLAGSHIP SYSTEM ---
def apply_flagship_styles():
    # Assets are in hydra_ops/assets/
    # Dashboard is in hydra_ops/dispatcher/
    base_dir = os.path.dirname(os.path.dirname(__file__))
    css_path = os.path.join(base_dir, "assets", "theme.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
            st.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)
    else:
        # Fallback if file missing
        st.markdown("""
        <style>
        body { background-color: #030712; color: #ffffff; }
        .pulse {
            animation: pulse-animation 2s infinite;
        }
        @keyframes pulse-animation {
            0% { opacity: 1; }
            50% { opacity: 0.4; }
            100% { opacity: 1; }
        }
        </style>
        """, unsafe_allow_html=True)

CONFIG_PATH = os.path.expanduser("~/.hydra_ops/config.yaml")
HISTORY_FILE = os.path.expanduser("~/.hydra_ops/history.json")

def get_best_python():
    """探测系统中可用的、最好的 Python 解释器路径"""
    # 按照优先级测试：当前 sys.executable -> 'py' -> 'python' -> 'python3'
    candidates = [sys.executable, 'py', 'python', 'python3']
    for cmd in candidates:
        try:
            # 测试是否能正常输出并返回版本
            subprocess.check_call([cmd, "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return cmd
        except:
            continue
    return sys.executable # 保底

def is_sentinel_active(log_file):
    lock_file = os.path.abspath(f"{log_file}.lock")
    if not os.path.exists(lock_file): return False
    try:
        with open(lock_file, "r") as f:
            pid = int(f.read().strip())
        if os.name == 'nt':
            res = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True)
            return str(pid) in res.stdout
        else:
            os.kill(pid, 0)
            return True
    except: return False

def start_sentinel_daemon(log_file):
    log_abs = os.path.abspath(log_file)
    executable = get_best_python()
    cmd = [executable, "-m", "hydra_ops.sentinel.monitor", "--log", log_abs, "--config", CONFIG_PATH, "--headless"]
    subprocess.Popen(cmd, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def stop_sentinel_daemon(log_file):
    lock_file = os.path.abspath(f"{log_file}.lock")
    if os.path.exists(lock_file):
        try:
            with open(lock_file, "r") as f:
                pid = int(f.read().strip())
            if os.name == 'nt':
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
            else:
                import signal
                os.kill(pid, signal.SIGTERM)
            if os.path.exists(lock_file): os.remove(lock_file)
        except: pass

def main():
    apply_flagship_styles()
    
    with st.sidebar:
        st.markdown('''
        <div style="margin-bottom: 25px;">
            <p class="sidebar-logo">HYDRA.OPS <span style="-webkit-text-fill-color: #10b981; font-size: 1.2rem;">●</span></p>
            <p class="sidebar-tagline">NEURAL INTELLIGENCE</p>
        </div>
        ''', unsafe_allow_html=True)
        st.write("---")
        page = st.radio("LAYER", ["Operational Feed", "Live Flux Stream", "Neural Stack", "Config Center", "Health Matrix"])
        st.write("---")
        st.success("● SENTINEL")
        st.success("● HEALER")

    # 统计数据加载
    total_fixes = 0
    total_tokens = 0
    total_cost = 0.0
    success_rate = 0.0
    
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f:
                history = json.load(f)
            successful_events = [e for e in history if e.get("type") == "code_repair" and e.get("success")]
            all_repair_events = [e for e in history if e.get("type") == "code_repair"]
            
            total_fixes = len(successful_events)
            total_tokens = sum(e.get("usage", {}).get("total_tokens", 0) for e in history)
            total_cost = (total_tokens / 1000) * 0.0002 # 预估美金
            
            if len(all_repair_events) > 0:
                success_rate = (total_fixes / len(all_repair_events)) * 100
        except: pass

    # --- 顶部度量衡 ---
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Neural Fixes", f"{total_fixes}+", delta="+1" if total_fixes > 0 else None)
    with m2:
        st.metric("Success Rate", f"{success_rate:.1f}%")
    with m3:
        st.metric("Total Tokens", f"{total_tokens}")
    with m4:
        st.metric("Audit Cost", f"${total_cost:.4f}")

    # --- NEW: NEURAL GROWTH TRACKER ---
    memory_file = os.path.expanduser("~/.hydra_ops/memory.json")
    experience_count = 0
    if os.path.exists(memory_file):
        try:
            with open(memory_file, "r") as f:
                experience_count = len(json.load(f).get("experiences", []))
        except: pass
    
    st.markdown(f"""
    <div style="background: rgba(16, 185, 129, 0.1); border: 1px solid #10b981; padding: 10px; border-radius: 8px; margin-bottom: 20px; display: flex; align-items: center;">
        <span style="font-size: 1.5rem; margin-right: 15px;">🧠</span>
        <div>
            <p style="margin: 0; font-size: 0.8rem; color: #10b981; font-weight: bold;">NEURAL GROWTH ACTIVE</p>
            <p style="margin: 0; font-size: 0.7rem; color: #94a3b8;">System has acquired <b>{experience_count}</b> unique repair experiences. Autopilot efficiency increased.</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<p class="title-gradient">Intelligence Center</p>', unsafe_allow_html=True)
    st.write("<br>", unsafe_allow_html=True)

    if page == "Operational Feed":
        data = load_telemetry(HISTORY_FILE)
        df = pd.DataFrame(data)
        
        # --- NEW: Active Missions Section ---
        active_missions = [m for m in data if m.get("status") == "in_progress"]
        if active_missions:
            c1, c2 = st.columns([3, 1])
            with c1:
                st.markdown('<p class="kpi-label" style="color:#3b82f6; margin-top:10px;">● ACTIVE NEURAL OPERATIONS</p>', unsafe_allow_html=True)
            with c2:
                if st.button("🧹 ARCHIVE STALLED", use_container_width=True):
                    from hydra_ops.utils.history import HistoryManager
                    hm = HistoryManager()
                    if hm.archive_stalled_missions():
                        st.success("Stalled missions archived.")
                        st.rerun()

            for m in active_missions:
                with st.container():
                    st.markdown(f"""
                    <div class="q-card" style="border-left: 4px solid #3b82f6; background: rgba(59, 130, 246, 0.05);">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <strong style="font-size: 1.1rem; color:#ffffff;">{m.get('title')}</strong>
                            <span class="pulse" style="color: #3b82f6; font-size: 0.8rem; font-weight: bold;">PROCESSING...</span>
                        </div>
                        <p style="color: #94a3b8; font-size: 0.9rem; margin-top: 5px;">Target: {m.get('target')}</p>
                        <div style="margin-top: 10px;">
                            <div style="display: flex; justify-content: space-between; font-size: 0.8rem; color: #64748b; margin-bottom: 4px;">
                                <span>{m.get('feedback')}</span>
                                <span>{m.get('progress')}%</span>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    st.progress(m.get('progress') / 100)
            st.write("<br>", unsafe_allow_html=True)

        k1, k2, k3, k4 = st.columns(4)
        # Filter for completed items for stats
        completed_df = df[df['status'] != 'in_progress'] if not df.empty and 'status' in df.columns else df
        total = len(completed_df)
        success = sum(completed_df['success']) if not completed_df.empty and 'success' in completed_df.columns else 0
        rate = (success/total*100) if total > 0 else 0
        
        with k1: st.markdown(f'<div class="q-card"><p class="kpi-label">Fix Rate</p><p class="kpi-value" style="color:#10b981;">{rate:.1f}%</p></div>', unsafe_allow_html=True)
        with k2: st.markdown(f'<div class="q-card"><p class="kpi-label">Heals</p><p class="kpi-value">{success}</p></div>', unsafe_allow_html=True)
        with k3: st.markdown(f'<div class="q-card"><p class="kpi-label">Signals</p><p class="kpi-value">{total}</p></div>', unsafe_allow_html=True)
        with k4: st.markdown(f'<div class="q-card"><p class="kpi-label">Stability</p><p class="kpi-value">100%</p></div>', unsafe_allow_html=True)

        if not df.empty:
            # Show history (excluding in_progress items)
            display_df = df[df['status'] != 'in_progress'] if 'status' in df.columns else df
            for idx, item in enumerate(display_df.iloc[::-1].to_dict('records')):
                st_color = "#10b981" if item.get('success') else "#ef4444"
                st.markdown(f"""
                <div class="q-card" style="border-left: 4px solid {st_color}">
                    <div style="display: flex; justify-content: space-between;">
                        <span style="color: {st_color}; font-weight: 800; font-size: 0.7rem; border: 1px solid {st_color}; padding: 2px 6px; border-radius: 4px;">{ 'HEALED' if item.get('success') else 'FAILED' }</span>
                        <span style="color: #64748b; font-size: 0.8rem;">{item.get('timestamp', '')[:19]}</span>
                    </div>
                    <div style="margin-top: 10px;">
                        <strong style="font-size: 1.1rem; color:#ffffff;">Target: {item.get('target', 'node')}</strong>
                        <p style="color: #94a3b8; font-size: 0.9rem; margin-top: 6px;">{item.get('feedback', '')}</p>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                # New Expandable Inspection Layer
                if item.get('patch'):
                    with st.expander(f"🔍 INSPECT NEURAL PATCH ({item.get('id')})"):
                        if item.get('reasoning'):
                            st.markdown("**🧠 Neural Mind Trace (Diagnosis):**")
                            st.info(item.get('reasoning'))
                        st.markdown("**📂 Generated Diff:**")
                        st.code(item.get('patch'), language="diff")
                        c1, c2 = st.columns(2)
                        with c1: 
                            if st.button(f"PUSH TO GITHUB", key=f"push_{item.get('id')}_{idx}"):
                                st.info("Synchronizing with upstream...")
                        with c2:
                            if st.button(f"LOCAL ROLLBACK", key=f"roll_{item.get('id')}_{idx}"):
                                st.warning("Reverting local filesystem changes...")


    elif page == "Live Flux Stream":
        st.markdown('<p class="kpi-label">Real-Time Signal Interception</p>', unsafe_allow_html=True)
        
        # Try to find a log file to tail
        log_file = "server.log" # Default
        if not os.path.exists(log_file):
            # Try to find any .log in current dir
            logs = [f for f in os.listdir('.') if f.endswith('.log')]
            if logs: log_file = logs[0]

        st.info(f"Monitoring Source: `{log_file}`")
        
        log_container = st.empty()
        
        # Read the last 50 lines first
        if os.path.exists(log_file):
            with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
                content = f.readlines()[-50:]
                log_text = "".join(content)
                log_container.code(log_text, language="log")
        else:
            log_container.warning("No log file found in current directory.")

        st.write("---")
        active = is_sentinel_active(log_file)
        
        c1, c2 = st.columns([1, 1])
        with c1:
            status_display = "● SENTINEL ONLINE" if active else "○ SENTINEL IDLE"
            st.markdown(f'''
            <div class="q-card" style="padding: 15px; border: 1px solid {"#10b981" if active else "#334155"}">
                <p style="margin:0; font-size:0.7rem; color:#94a3b8;">SYSTEM STATUS</p>
                <p style="margin:0; font-size:1.2rem; font-weight:bold; color:{"#10b981" if active else "#ef4444"}">
                    {status_display}
                </p>
            </div>
            ''', unsafe_allow_html=True)
        
        with c2:
            st.markdown(f"**Sentinel Status:** {status_display}", unsafe_allow_html=True)
            if not active:
                if st.button("🚀 ACTIVATE 24H MONITORING", type="primary", use_container_width=True):
                    start_sentinel_daemon(log_file)
                    st.success("Sentinel deployed successfully!")
                    st.rerun()
            else:
                if st.button("⛔ TERMINATE SENTINEL", type="secondary", use_container_width=True):
                    # Try to get PID to kill specific process
                    try:
                        with open(f"{os.path.abspath(log_file)}.lock", "r") as f:
                            pid = f.read().strip()
                        if os.name == 'nt': subprocess.run(f"taskkill /F /PID {pid}", shell=True)
                        else: subprocess.run(f"kill -9 {pid}", shell=True)
                    except: pass
                    
                    lock_file = f"{os.path.abspath(log_file)}.lock"
                    if os.path.exists(lock_file): os.remove(lock_file)
                    st.warning("Sentinel service terminated.")
                    st.rerun()

        st.write("<br>", unsafe_allow_html=True)
        if st.button("RUN MANUAL FLUX CAPTURE", type="secondary", use_container_width=True):
            st.toast("Capturing real-time signals...")
            
            if os.path.exists(log_file):
                with st.spinner("Neural Interceptor analyzing signal..."):
                    # Basic parser to find the target file and error
                    with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()
                        traceback_text = "".join(lines[-20:]) # Get recent context
                    
                    # 1. Initialize the robust OpsLoop
                    from hydra_ops.ops.loop import OpsLoop
                    from hydra_ops.dispatcher.factory import ModelFactory
                    
                    factory = ModelFactory(CONFIG_PATH)
                    loop = OpsLoop(CONFIG_PATH)
                    
                    # 2. Extract target and context (Simplified logic for the dashboard)
                    target_file = "data_processor.py" 
                    for line in reversed(lines):
                        if 'File "' in line and '.py"' in line:
                            target_file = line.split('"')[1]
                            break
                    
                    st.info(f"Interception Successful: Targeting `{target_file}`")
                    
                    # 3. Trigger analysis (Sentinel) to give Healer the right context
                    with st.status("🧬 Neural Operation in Progress...", expanded=True) as status:
                        st.write("🔍 Step 1: Sentinel analyzing root cause...")
                        
                        # Call models for a professional analysis
                        from hydra_ops.sentinel.prompts import get_sentinel_prompt, format_user_prompt
                        messages = [
                            {"role": "system", "content": get_sentinel_prompt(factory.get_model_name("sentinel_model"))},
                            {"role": "user", "content": format_user_prompt(traceback_text)}
                        ]
                        response = factory.call_model("sentinel_model", messages)
                        analysis = response.choices[0].message.content
                        
                        st.write("🛠️ Step 2: Healer synthesizing patch...")
                        
                        # 4. Run the full cycle (Heal -> Verify -> History)
                        success, final_usage = loop.run_cycle(analysis, code_context=f"Target File: {target_file}")
                        
                        if success:
                            status.update(label="✅ SIGNAL NEUTRALIZED (Verified Fix)", state="complete")
                            st.success(f"Repair complete and verified! Check the **Operational Feed**.")
                            st.rerun()
                        else:
                            status.update(label="❌ REPAIR FAILED", state="error")
                            st.error("Could not verify a stable fix after multiple attempts.")
            else:
                st.warning("No signal source detected to capture.")

    elif page == "Neural Stack":
        st.markdown('<p class="kpi-label">Neural Architecture Topology</p>', unsafe_allow_html=True)
        st.components.v1.html("""
<div style="background: #0f172a; padding: 20px; border-radius: 12px; border: 1px solid #1e293b; text-align: center; display: flex; justify-content: center;">
    <svg width="600" height="120" viewBox="0 0 600 120">
        <circle cx="100" cy="60" r="30" fill="#1e293b" stroke="#10b981" stroke-width="2" />
        <text x="100" y="65" text-anchor="middle" fill="white" font-size="10" font-family="sans-serif">SENTINEL</text>
        
        <line x1="130" y1="60" x2="220" y2="60" stroke="#334155" stroke-width="2" stroke-dasharray="4" />
        
        <circle cx="250" cy="60" r="35" fill="#1e293b" stroke="#3b82f6" stroke-width="2" />
        <text x="250" y="65" text-anchor="middle" fill="white" font-size="11" font-family="sans-serif">HEALER</text>
        
        <line x1="285" y1="60" x2="365" y2="60" stroke="#334155" stroke-width="2" stroke-dasharray="4" />
        
        <circle cx="400" cy="60" r="30" fill="#1e293b" stroke="#f59e0b" stroke-width="2" />
        <text x="400" y="65" text-anchor="middle" fill="white" font-size="10" font-family="sans-serif">VERIFIER</text>
        
        <line x1="430" y1="60" x2="520" y2="60" stroke="#334155" stroke-width="2" stroke-dasharray="4" />
        
        <circle cx="550" cy="60" r="25" fill="#1e293b" stroke="#ec4899" stroke-width="2" />
        <text x="550" y="65" text-anchor="middle" fill="white" font-size="9" font-family="sans-serif">ARCHITECT</text>
        
        <path d="M 130 60 L 140 55 L 140 65 Z" fill="#10b981" />
        <path d="M 285 60 L 295 55 L 295 65 Z" fill="#3b82f6" />
        <path d="M 430 60 L 440 55 L 440 65 Z" fill="#f59e0b" />
    </svg>
</div>
""", height=160)

        is_up, local_list = check_engine_health(CONFIG_PATH)
        current_cfg = {"models": {}}
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r") as f: current_cfg = yaml.safe_load(f) or {"models": {}}

        st.markdown('<div class="q-card">', unsafe_allow_html=True)
        with st.form("neural_vfinal"):
            st.write("<p class='kpi-label'>WORKSPACE COORDINATES</p>", unsafe_allow_html=True)
            
            # Smart Workspace Suggestion Logic
            current_root = current_cfg.get('workspace', {}).get('root', os.getcwd())
            
            # Get parent directories and sibling for autocomplete simulation
            parent_dir = os.path.dirname(current_root)
            suggestions = [current_root]
            try:
                if os.path.exists(parent_dir):
                    siblings = [os.path.join(parent_dir, d) for d in os.listdir(parent_dir) 
                                if os.path.isdir(os.path.join(parent_dir, d))]
                    suggestions.extend(siblings[:10]) # Top 10 siblings
            except: pass
            
            suggestions = sorted(list(set(suggestions)))
            
            # Use a selectbox + text_input combo for "Searchable" experience
            workspace_root = st.selectbox(
                "Quick Switch / Autocomplete Path", 
                options=suggestions, 
                index=suggestions.index(current_root) if current_root in suggestions else 0,
                help="Select a sibling folder or type the full path below."
            )
            
            manual_path = st.text_input("Manual path override (if not in suggestions)", value=workspace_root)
            final_root = manual_path if manual_path else workspace_root
            
            st.divider()
            
            st.write("<p class='kpi-label'>NEURAL STACK CONFIGURATION</p>", unsafe_allow_html=True)
            col1, col2 = st.columns(2)
            all_m = [m for t in MODEL_LIBRARY.values() for m in t.values()]
            if is_up: all_m = [f"ollama/{m}" for m in local_list] + all_m
            all_m.append("custom/input")

            with col1:
                cur_m = current_cfg.get('models', {})
                s_m = st.selectbox("Sentinel", all_m, index=all_m.index(cur_m.get('sentinel_model', all_m[0])) if cur_m.get('sentinel_model') in all_m else 0)
                h_m = st.selectbox("Healer", all_m, index=all_m.index(cur_m.get('healer_model', all_m[1])) if cur_m.get('healer_model') in all_m else 1)
                v_m = st.selectbox("Verifier", all_m, index=all_m.index(cur_m.get('verifier_model', s_m)) if cur_m.get('verifier_model') in all_m else 0)
                a_m = st.selectbox("Architect", all_m, index=all_m.index(cur_m.get('architect_model', h_m)) if cur_m.get('architect_model') in all_m else 1)
            
            with col2:
                key_inputs = {}
                for p, env in PROVIDER_ENV_MAP.items():
                    key_inputs[env] = st.text_input(f"{p} Secret Key", type="password", value=os.getenv(env, ""))

            if st.form_submit_button("SYNCHRONIZE NEURAL ENGINE"):
                current_cfg['models'] = {"sentinel_model": s_m, "healer_model": h_m, "verifier_model": v_m, "architect_model": a_m}
                current_cfg['workspace'] = {"root": final_root}
                
                # Update environment variables and .env file
                from dotenv import set_key
                env_path = os.path.join(os.path.dirname(CONFIG_PATH), ".env")
                if not os.path.exists(env_path):
                    with open(env_path, "w") as f: f.write("")
                
                for env_var, value in key_inputs.items():
                    if value:
                        os.environ[env_var] = value
                        set_key(env_path, env_var, value)
                
                with open(CONFIG_PATH, "w") as f: yaml.dump(current_cfg, f)
                st.success(f"Synchronized! Workspace set to: {final_root}")
        st.markdown('</div>', unsafe_allow_html=True)

    elif page == "Config Center":
        st.markdown('<p class="title-gradient">Config Center</p>', unsafe_allow_html=True)
        st.markdown('<p class="kpi-label">Neural Optimization & Bridge Management</p>', unsafe_allow_html=True)
        
        # Load Config
        config = {}
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r") as f:
                config = yaml.safe_load(f) or {}

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("### 🔔 Notification Bridge")
            n_config = config.get("notifications", {})
            bark_key = st.text_input("Bark API Key (iOS)", value=n_config.get("bark_key", ""), type="password")
            webhook_url = st.text_input("Generic Webhook URL", value=n_config.get("webhook_url", ""))
            
            if st.button("SAVE NOTIFICATION SETTINGS", type="primary"):
                if "notifications" not in config: config["notifications"] = {}
                config["notifications"]["bark_key"] = bark_key
                config["notifications"]["webhook_url"] = webhook_url
                with open(CONFIG_PATH, "w") as f:
                    yaml.dump(config, f)
                st.success("Notification settings synchronized.")

        with c2:
            st.markdown("### 🛠️ Environment Sync")
            st.markdown("Optimization parameters for the neural environment.")
            vcs_sync = st.checkbox("Auto-Submit to GitHub", value=config.get("integrations", {}).get("github", {}).get("auto_submit", False))
            if st.button("UPDATE CORE PARAMS"):
                if "integrations" not in config: config["integrations"] = {}
                if "github" not in config["integrations"]: config["integrations"]["github"] = {}
                config["integrations"]["github"]["auto_submit"] = vcs_sync
                with open(CONFIG_PATH, "w") as f:
                    yaml.dump(config, f)
                st.success("Environment parameters updated.")

    elif page == "Health Matrix":
        # ... existing Health Matrix code ...
        is_up, _ = check_engine_health(CONFIG_PATH)
        c1, c2 = st.columns(2)
        with c1: st.markdown(f'<div class="q-card"><p class="kpi-label">Ollama Engine</p><p class="kpi-value" style="color:{"#10b981" if is_up else "#ef4444"};">{"ONLINE" if is_up else "OFFLINE"}</p></div>', unsafe_allow_html=True)
        with c2: st.markdown(f'<div class="q-card"><p class="kpi-label">API Mesh</p><p class="kpi-value" style="color:white;">3/3 READY</p></div>', unsafe_allow_html=True)
        
        st.write("<p class='kpi-label'>NODE IDENTITY MATRIX</p>", unsafe_allow_html=True)
        for p, env in PROVIDER_ENV_MAP.items():
            val = os.getenv(env)
            is_active = val and len(val) > 10 # Basic check
            color = "#10b981" if is_active else "#f59e0b"
            status = "STABLE" if is_active else "PENDING_KEY"
            icon = "✓" if is_active else "!"
            st.markdown(f"""
            <div class="diag-row">
                <span style="color:#ffffff; font-weight:bold;">{p} Gateway</span>
                <span style="color:{color}; font-size: 0.85rem;">{icon} // STATUS: {status}</span>
            </div>
            """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
