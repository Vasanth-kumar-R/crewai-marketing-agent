import streamlit as st
import subprocess
import threading
import queue
import sys
import os
import json
import re
from datetime import datetime
from io import StringIO

# ── Windows: switch console to UTF-8 immediately so Streamlit's own prints
#    never hit charmap either.  No-op on Mac/Linux.
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
    except Exception:
        pass
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

def strip_emoji(text: str) -> str:
    """Remove emoji / non-BMP characters that choke Windows charmap codec."""
    return re.sub(
        r"[\U00010000-\U0010ffff"   # supplementary planes (emoji, symbols …)
        r"\u2600-\u27BF"            # misc symbols, dingbats
        r"\uFE00-\uFE0F"            # variation selectors
        r"\u200d"                   # zero-width joiner
        r"\u20d0-\u20ff"            # combining diacritical marks for symbols
        r"]+",
        "",
        text,
        flags=re.UNICODE,
    )

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Marketing Crew AI",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:ital,wght@0,400;0,700;1,400&family=Syne:wght@400;600;700;800&display=swap');

:root {
    --bg: #0a0a0f;
    --surface: #111118;
    --card: #16161f;
    --border: #2a2a3a;
    --accent: #ff4d6d;
    --accent2: #7b5ea7;
    --accent3: #00d4aa;
    --text: #e8e8f0;
    --muted: #6b6b80;
    --mono: 'Space Mono', monospace;
    --display: 'Syne', sans-serif;
}

/* Global */
html, body, [class*="css"] {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: var(--display) !important;
}

/* Hide default Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }

/* App container */
.block-container {
    padding: 2rem 2.5rem !important;
    max-width: 1400px !important;
}

/* ── Hero Banner ── */
.hero {
    display: flex;
    align-items: flex-end;
    gap: 1.5rem;
    padding: 2.5rem 0 1.5rem;
    border-bottom: 1px solid var(--border);
    margin-bottom: 2rem;
}
.hero-badge {
    background: var(--accent);
    color: #fff;
    font-family: var(--mono);
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    padding: 0.25rem 0.6rem;
    border-radius: 2px;
    text-transform: uppercase;
}
.hero h1 {
    font-size: 3rem !important;
    font-weight: 800 !important;
    line-height: 1 !important;
    margin: 0.25rem 0 0 !important;
    background: linear-gradient(135deg, var(--text) 0%, var(--accent) 60%, var(--accent2) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero-sub {
    font-family: var(--mono);
    font-size: 0.78rem;
    color: var(--muted);
    margin-top: 0.4rem;
}

/* ── Agent Cards ── */
.agent-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.75rem;
    margin-bottom: 1.5rem;
}
.agent-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.9rem 1rem;
    position: relative;
    overflow: hidden;
}
.agent-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
}
.agent-card.marketing::before { background: var(--accent); }
.agent-card.social::before   { background: var(--accent2); }
.agent-card.blog::before     { background: var(--accent3); }
.agent-card.seo::before      { background: #f59e0b; }

.agent-role {
    font-family: var(--mono);
    font-size: 0.6rem;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 0.3rem;
}
.agent-name {
    font-size: 0.85rem;
    font-weight: 700;
    color: var(--text);
}
.agent-icon {
    font-size: 1.4rem;
    margin-bottom: 0.4rem;
}

/* ── Task Pipeline ── */
.pipeline-label {
    font-family: var(--mono);
    font-size: 0.65rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 0.75rem;
}
.task-row {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 0.4rem;
}
.task-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: var(--border);
    flex-shrink: 0;
    transition: background 0.3s;
}
.task-dot.active  { background: var(--accent3); box-shadow: 0 0 6px var(--accent3); }
.task-dot.done    { background: var(--accent); }
.task-name {
    font-family: var(--mono);
    font-size: 0.72rem;
    color: var(--muted);
}
.task-name.active { color: var(--text); }

/* ── Inputs ── */
.stTextInput > label, .stTextArea > label, .stNumberInput > label,
.stSelectbox > label {
    font-family: var(--mono) !important;
    font-size: 0.7rem !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    color: var(--muted) !important;
}
.stTextInput input, .stTextArea textarea, .stNumberInput input {
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 4px !important;
    color: var(--text) !important;
    font-family: var(--display) !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(255,77,109,0.15) !important;
}

/* ── Button ── */
.stButton > button {
    background: var(--accent) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 4px !important;
    font-family: var(--mono) !important;
    font-size: 0.78rem !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    padding: 0.65rem 1.8rem !important;
    width: 100% !important;
    transition: opacity 0.2s !important;
}
.stButton > button:hover { opacity: 0.85 !important; }
.stButton > button:disabled { opacity: 0.4 !important; }

/* ── Log Terminal ── */
.terminal-wrap {
    background: #070710;
    border: 1px solid var(--border);
    border-radius: 6px;
    overflow: hidden;
}
.terminal-bar {
    background: var(--surface);
    padding: 0.5rem 0.9rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    border-bottom: 1px solid var(--border);
}
.t-dot { width: 10px; height: 10px; border-radius: 50%; }
.t-red    { background: #ff5f57; }
.t-yellow { background: #ffbd2e; }
.t-green  { background: #28c840; }
.terminal-label {
    font-family: var(--mono);
    font-size: 0.65rem;
    color: var(--muted);
    margin-left: auto;
    letter-spacing: 0.08em;
}
.terminal-body {
    padding: 1rem;
    min-height: 260px;
    max-height: 420px;
    overflow-y: auto;
    font-family: var(--mono);
    font-size: 0.72rem;
    line-height: 1.7;
    color: #7fffcb;
}
.log-line { margin: 0; word-break: break-all; }
.log-line.err { color: #ff4d6d; }
.log-line.warn { color: #f59e0b; }
.log-line.info { color: #60a5fa; }

/* ── Output Cards ── */
.out-section {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 1.25rem 1.4rem;
    margin-bottom: 1rem;
}
.out-title {
    font-size: 0.65rem;
    font-family: var(--mono);
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 0.6rem;
}
.out-body {
    font-size: 0.88rem;
    line-height: 1.7;
    color: var(--text);
}

/* ── Status pill ── */
.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 0.3rem 0.8rem;
    font-family: var(--mono);
    font-size: 0.68rem;
    color: var(--muted);
}
.status-pill .dot-live {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: var(--accent3);
    animation: pulse 1.2s ease-in-out infinite;
}
@keyframes pulse {
    0%,100% { opacity: 1; }
    50%      { opacity: 0.3; }
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] * { color: var(--text) !important; }

/* Divider */
hr { border-color: var(--border) !important; }
</style>
""", unsafe_allow_html=True)

# ── Constants ─────────────────────────────────────────────────────────────────
TASKS = [
    ("market_research",            "Market Research"),
    ("prepare_marketing_strategy", "Marketing Strategy"),
    ("create_content_calendar",    "Content Calendar"),
    ("prepare_post_drafts",        "Post Drafts"),
    ("prepare_scripts_for_reels",  "Reel Scripts"),
    ("content_research_for_blogs", "Blog Research"),
    ("draft_blogs",                "Draft Blogs"),
    ("seo_optimization",           "SEO Optimisation"),
]

AGENTS = [
    ("marketing", "🎯", "Head of Marketing",      "Strategy & Direction"),
    ("social",    "📱", "Social Media Creator",   "Posts & Reels"),
    ("blog",      "✍️", "Content Writer",          "Blog & Long-form"),
    ("seo",       "🔍", "SEO Specialist",          "Ranking & Reach"),
]

# ── Session state defaults ────────────────────────────────────────────────────
for key, val in {
    "running": False,
    "logs": [],
    "done": False,
    "error": None,
    "active_task": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <div>
    <div class="hero-badge">Multi-Agent System</div>
    <h1>Marketing Crew AI</h1>
    <div class="hero-sub">// crewai · ollama/mistral · 4 agents · 8 tasks</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Agent grid ────────────────────────────────────────────────────────────────
cols = st.columns(4)
for col, (cls, icon, name, role) in zip(cols, AGENTS):
    with col:
        st.markdown(f"""
        <div class="agent-card {cls}">
          <div class="agent-icon">{icon}</div>
          <div class="agent-role">{role}</div>
          <div class="agent-name">{name}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Layout: inputs (left) | pipeline + output (right) ─────────────────────────
left, right = st.columns([5, 4], gap="large")

with left:
    st.markdown('<div class="pipeline-label">Campaign Inputs</div>', unsafe_allow_html=True)

    product_name = st.text_input(
        "Product Name",
        value="AI Powered Excel Automation Tool",
        placeholder="e.g. SmartSync Pro"
    )
    target_audience = st.text_input(
        "Target Audience",
        value="Small and Medium Enterprises (SMEs)",
        placeholder="e.g. Freelance designers"
    )
    product_description = st.text_area(
        "Product Description",
        value="A tool that automates repetitive tasks in Excel using AI, saving time and reducing errors.",
        height=100,
        placeholder="What does it do? What problem does it solve?"
    )
    budget = st.text_input(
        "Marketing Budget",
        value="Rs. 50,000",
        placeholder="e.g. $5,000 / Rs. 50,000"
    )

    st.markdown("<br>", unsafe_allow_html=True)

    run_btn = st.button(
        "🚀  Launch Marketing Crew",
        disabled=st.session_state.running,
        key="run_btn"
    )

with right:
    st.markdown('<div class="pipeline-label">Task Pipeline</div>', unsafe_allow_html=True)
    task_html = ""
    for key, label in TASKS:
        is_active = (st.session_state.active_task == key)
        dot_cls = "active" if is_active else ""
        name_cls = "active" if is_active else ""
        task_html += f"""
        <div class="task-row">
          <div class="task-dot {dot_cls}"></div>
          <span class="task-name {name_cls}">{label}</span>
        </div>"""
    st.markdown(task_html, unsafe_allow_html=True)

st.markdown("---")

# ── Log area ──────────────────────────────────────────────────────────────────
st.markdown('<div class="pipeline-label">Live Output Console</div>', unsafe_allow_html=True)

log_placeholder = st.empty()
status_placeholder = st.empty()

def render_terminal(logs: list, running: bool):
    lines_html = ""
    for line in logs[-1020:]:
        cls = "err" if "error" in line.lower() or "traceback" in line.lower() else \
              "warn" if "warning" in line.lower() else \
              "info" if any(k in line.lower() for k in ["task:", "agent:", "crew", "starting"]) else ""
        escaped = line.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        lines_html += f'<p class="log-line {cls}">{escaped}</p>'

    status = '<span class="dot-live"></span> Running…' if running else "● Idle"
    log_placeholder.markdown(f"""
    <div class="terminal-wrap">
      <div class="terminal-bar">
        <div class="t-dot t-red"></div>
        <div class="t-dot t-yellow"></div>
        <div class="t-dot t-green"></div>
        <span class="terminal-label">{status}</span>
      </div>
      <div class="terminal-body" id="terminal-body">{lines_html}</div>
    </div>
    """, unsafe_allow_html=True)

render_terminal(st.session_state.logs, st.session_state.running)

# ── Run crew ──────────────────────────────────────────────────────────────────
def stream_crew(inputs: dict, q: queue.Queue):
    """Run crew.py as subprocess and push stdout/stderr to queue."""
    env = os.environ.copy()
    # ── Windows charmap fix: force Python child process to use UTF-8 ──────────
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"          # PEP 540 – works on Python 3.7+

    runner_code = f"""
import sys, json, io, os, builtins

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Step 1: Reconfigure Python's own stdout/stderr to UTF-8 BEFORE any import.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
for _stream_name in ("stdout", "stderr"):
    _s = getattr(sys, _stream_name)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
    elif hasattr(_s, "buffer"):
        setattr(sys, _stream_name,
                io.TextIOWrapper(_s.buffer, encoding="utf-8", errors="replace"))

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Step 2: Monkey-patch builtins.print so ANY print() call anywhere —
#         including deep inside CrewAI's EventsBus sync handlers —
#         never raises a UnicodeEncodeError.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
_original_print = builtins.print

def _safe_print(*args, **kwargs):
    try:
        _original_print(*args, **kwargs)
    except (UnicodeEncodeError, UnicodeDecodeError):
        safe_args = []
        for a in args:
            try:
                safe_args.append(str(a).encode("utf-8", errors="replace").decode("utf-8"))
            except Exception:
                safe_args.append(repr(a))
        try:
            _original_print(*safe_args, **kwargs)
        except Exception:
            pass   # absolute last resort: silently drop the line

builtins.print = _safe_print

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Step 3: Windows console code page → UTF-8 (65001).
#         Affects the raw Win32 console handle that CrewAI's EventsBus
#         writes to when it calls WriteConsoleW/WriteFile directly.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        ctypes.windll.kernel32.SetConsoleCP(65001)
    except Exception:
        pass

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Step 4: Silence CrewAI EventsBus errors at the logging level too.
#         The bus catches its own exceptions and re-raises via a logger;
#         we suppress that logger to keep the terminal output clean.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
import logging
logging.getLogger("crewai.utilities.events.event_listener").setLevel(logging.CRITICAL)
logging.getLogger("crewai").setLevel(logging.WARNING)

sys.path.insert(0, r"{os.path.dirname(os.path.abspath(__file__))}")
from crew import TheMarketingCrew
from datetime import datetime
inputs = {json.dumps(inputs)}
inputs['current_date'] = datetime.now().strftime('%Y-%m-%d')
crew_instance = TheMarketingCrew()
result = crew_instance.marketingcrew().kickoff(inputs=inputs)
print("==CREW_DONE==")
print(str(result))
"""
    proc = subprocess.Popen(
        [sys.executable, "-c", runner_code],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",       # read subprocess output as UTF-8
        errors="replace",       # still-undecodable bytes → replacement char
        bufsize=1,
        env=env,
    )
    for line in iter(proc.stdout.readline, ""):
        sanitized = strip_emoji(line.rstrip())
        q.put(("log", sanitized))
    proc.stdout.close()
    ret = proc.wait()
    q.put(("done", ret))

if run_btn and not st.session_state.running:
    if not product_name.strip():
        st.error("Product Name is required.")
    else:
        st.session_state.running = True
        st.session_state.logs = ["[CREW] Initialising agents…"]
        st.session_state.done = False
        st.session_state.error = None
        st.session_state.active_task = "market_research"

        inputs_payload = {
            "product_name": product_name,
            "target_audience": target_audience,
            "product_description": product_description,
            "budget": budget,
        }

        q: queue.Queue = queue.Queue()
        t = threading.Thread(target=stream_crew, args=(inputs_payload, q), daemon=True)
        t.start()
        st.session_state["_queue"] = q
        st.session_state["_thread"] = t
        st.rerun()

# ── Poll queue while running ──────────────────────────────────────────────────
if st.session_state.running:
    q: queue.Queue = st.session_state.get("_queue")
    if q:
        # Drain up to 60 messages per rerun cycle
        for _ in range(60):
            try:
                kind, value = q.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                st.session_state.logs.append(value)
                # Detect active task from crew output
                lower = value.lower()
                for task_key, _ in TASKS:
                    if task_key.replace("_", " ") in lower or task_key in lower:
                        st.session_state.active_task = task_key
            elif kind == "done":
                st.session_state.running = False
                st.session_state.active_task = None
                if value != 0:
                    st.session_state.error = f"Process exited with code {value}"
                else:
                    st.session_state.done = True

    render_terminal(st.session_state.logs, st.session_state.running)

    if st.session_state.running:
        import time; time.sleep(0.8)
        st.rerun()

# ── Post-run status ───────────────────────────────────────────────────────────
if st.session_state.done:
    st.success("✅ Marketing Crew completed successfully! Check the `resources/` folder for output files.")

if st.session_state.error:
    st.error(f"❌ {st.session_state.error}")

# ── Sidebar: output file browser ──────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding:1rem 0 0.5rem; font-family:var(--display); font-size:1.1rem; font-weight:700;">
        Output Files
    </div>
    <div style="font-family:var(--mono); font-size:0.65rem; color:var(--muted); letter-spacing:0.08em; margin-bottom:1rem;">
        // resources/drafts
    </div>
    """, unsafe_allow_html=True)

    drafts_dir = os.path.join(os.path.dirname(__file__), "resources", "drafts")
    if os.path.isdir(drafts_dir):
        files = []
        for root, dirs, fnames in os.walk(drafts_dir):
            for f in fnames:
                files.append(os.path.join(root, f))
        if files:
            for fpath in sorted(files):
                rel = os.path.relpath(fpath, drafts_dir)
                with st.expander(f"📄 {rel}"):
                    try:
                        with open(fpath, "r", encoding="utf-8") as fh:
                            content = fh.read()
                        st.code(content[:3000] + ("…" if len(content) > 3000 else ""), language="markdown")
                        with open(fpath, "rb") as fh:
                            st.download_button(
                                label="Download",
                                data=fh,
                                file_name=os.path.basename(fpath),
                                key=f"dl_{fpath}"
                            )
                    except Exception as e:
                        st.error(str(e))
        else:
              st.markdown('<div style="font-family:var(--mono);font-size:0.7rem;color:var(--muted);">No output files yet.</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div style="font-family:var(--mono);font-size:0.7rem;color:var(--muted);">Run the crew to generate output files.</div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div style="font-family:var(--mono);font-size:0.62rem;color:var(--muted);line-height:1.8;">
    <b>Model</b>: ollama/mistral:latest<br>
    <b>Process</b>: Sequential<br>
    <b>Agents</b>: 4<br>
    <b>Tasks</b>: 8<br>
    <b>Max RPM</b>: 3 per agent<br>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.logs:
        st.markdown("<br>", unsafe_allow_html=True)
        log_text = "\n".join(st.session_state.logs)
        st.download_button(
            "⬇ Download Full Log",
            data=log_text,
            file_name=f"crew_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain"
        )