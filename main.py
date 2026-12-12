"""MIDxCYBERZONE — standalone BR RANK frontend with Premium Web Dashboard."""
import asyncio
from asyncio import create_task as _create_task, gather as _gather, shield as _shield
import json
import os
import random
import signal
import subprocess
import sys
import shutil
import importlib
import importlib.metadata
import importlib.util
import hashlib
import uuid
import threading
import queue
import time
import builtins
from pathlib import Path

# --- WEB UI IMPORTS ---
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import uvicorn

# --- ORIGINAL IMPORTS ---
from device_profiles import PROFILES, DEFAULT_REPORTED_IP

os.environ.setdefault('PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION','python')
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

# ==========================================
# 🌐 WEB UI DASHBOARD (PREMIUM FULL UI)
# ==========================================
app = FastAPI()
input_queue = queue.Queue()
active_websocket = None
web_loop = None
original_stdout = sys.stdout

HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>YASH x PRO | Premium Panel</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
    <script src="https://unpkg.com/lucide@latest"></script>
    <style>
        body { background-color: #030712; color: #f8fafc; font-family: 'Inter', sans-serif; overflow-x: hidden; }
        h1, h2, h3, .brand-font { font-family: 'Orbitron', sans-serif; }
        
        /* Cyberpunk Background */
        .bg-grid {
            background-image: linear-gradient(rgba(16, 185, 129, 0.05) 1px, transparent 1px),
                              linear-gradient(90deg, rgba(16, 185, 129, 0.05) 1px, transparent 1px);
            background-size: 30px 30px;
        }
        
        /* Glassmorphism */
        .glass {
            background: rgba(17, 24, 39, 0.7);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.08);
            box-shadow: 0 10px 40px -10px rgba(0,0,0,0.8);
        }
        
        /* Glowing effects */
        .glow-border { position: relative; }
        .glow-border::before {
            content: ''; position: absolute; inset: -2px;
            background: linear-gradient(45deg, #06b6d4, #8b5cf6, #ec4899, #06b6d4);
            background-size: 400%; z-index: -1; filter: blur(10px); opacity: 0.3; border-radius: inherit;
            animation: glowing 20s linear infinite; transition: opacity 0.3s ease;
        }
        .glow-border:hover::before { opacity: 0.8; }
        @keyframes glowing { 0% { background-position: 0 0; } 50% { background-position: 400% 0; } 100% { background-position: 0 0; } }
        
        /* Console */
        .console-text { font-family: 'Courier New', monospace; font-size: 13px; line-height: 1.5; }
        .console-text::-webkit-scrollbar { width: 6px; }
        .console-text::-webkit-scrollbar-thumb { background: #334155; border-radius: 10px; }
        
        /* Animations */
        .fade-in { animation: fadeIn 0.4s ease-out; }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
        
        /* Modal */
        .modal-overlay { background: rgba(0, 0, 0, 0.8); backdrop-filter: blur(5px); }
        .modal-content { animation: zoomIn 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275); }
        @keyframes zoomIn { from { transform: scale(0.9); opacity: 0; } to { transform: scale(1); opacity: 1; } }
    </style>
</head>
<body class="bg-grid h-screen flex overflow-hidden selection:bg-cyan-500 selection:text-white">

    <!-- SIDEBAR -->
    <aside class="w-20 lg:w-64 glass border-r border-slate-800 flex flex-col items-center lg:items-start py-6 px-4 z-20 transition-all duration-300">
        <div class="flex items-center gap-3 mb-10 w-full pl-2">
            <div class="w-10 h-10 rounded-lg bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center shadow-[0_0_15px_rgba(6,182,212,0.5)]">
                <i data-lucide="skull" class="text-white w-6 h-6"></i>
            </div>
            <div class="hidden lg:block">
                <h1 class="brand-font font-bold text-xl text-white tracking-widest">YASH <span class="text-cyan-400">×</span> PRO</h1>
                <p class="text-[10px] text-slate-400 tracking-widest">PREMIUM EDITION</p>
            </div>
        </div>
        
        <nav class="flex flex-col gap-2 w-full">
            <button onclick="switchTab('dashboard')" class="nav-btn active flex items-center gap-4 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/50 transition-all w-full">
                <i data-lucide="layout-dashboard" class="w-5 h-5"></i>
                <span class="hidden lg:block font-medium">Dashboard</span>
            </button>
            <button onclick="switchTab('generate')" class="nav-btn flex items-center gap-4 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/50 transition-all w-full">
                <i data-lucide="users" class="w-5 h-5"></i>
                <span class="hidden lg:block font-medium">Generator</span>
            </button>
            <button onclick="switchTab('guild')" class="nav-btn flex items-center gap-4 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/50 transition-all w-full">
                <i data-lucide="shield" class="w-5 h-5"></i>
                <span class="hidden lg:block font-medium">Join Guild</span>
            </button>
            <button onclick="switchTab('matches')" class="nav-btn flex items-center gap-4 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/50 transition-all w-full">
                <i data-lucide="crosshair" class="w-5 h-5"></i>
                <span class="hidden lg:block font-medium">BR Matches</span>
            </button>
            <button onclick="switchTab('accounts')" class="nav-btn flex items-center gap-4 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/50 transition-all w-full">
                <i data-lucide="database" class="w-5 h-5"></i>
                <span class="hidden lg:block font-medium">Accounts</span>
            </button>
        </nav>

        <div class="mt-auto w-full">
            <button onclick="triggerAction('0')" class="flex items-center gap-4 px-4 py-3 rounded-xl text-red-400 hover:bg-red-500/10 transition-all w-full border border-red-500/20">
                <i data-lucide="power" class="w-5 h-5"></i>
                <span class="hidden lg:block font-medium">Stop Bot</span>
            </button>
        </div>
    </aside>

    <!-- MAIN CONTENT -->
    <main class="flex-1 flex flex-col relative z-10 overflow-hidden">
        
        <!-- Top Navbar -->
        <header class="h-20 glass border-b border-slate-800 flex items-center justify-between px-6 lg:px-10">
            <div>
                <h2 id="page-title" class="brand-font text-2xl font-bold text-white">Dashboard</h2>
                <p class="text-xs text-slate-400 mt-1">Welcome to the ultimate BR Rank control panel.</p>
            </div>
            <div class="flex items-center gap-4">
                <div class="flex items-center gap-2 bg-slate-800/50 border border-slate-700 px-3 py-1.5 rounded-full">
                    <span class="relative flex h-3 w-3">
                      <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                      <span class="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
                    </span>
                    <span id="status-text" class="text-xs font-semibold text-green-400 tracking-wider">SYSTEM OFFLINE</span>
                </div>
                <div class="h-10 w-10 rounded-full bg-gradient-to-tr from-cyan-500 to-purple-600 flex items-center justify-center border-2 border-slate-800 cursor-pointer">
                    <span class="font-bold text-white">Y</span>
                </div>
            </div>
        </header>

        <!-- Scrollable Content Area -->
        <div class="flex-1 overflow-y-auto p-6 lg:p-10 pb-32">
            
            <!-- DASHBOARD TAB -->
            <div id="tab-dashboard" class="tab-content fade-in block">
                <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                    <div class="glass p-6 rounded-2xl border-l-4 border-l-cyan-500">
                        <p class="text-slate-400 text-sm mb-1">System Status</p>
                        <h3 class="text-2xl font-bold text-white">Active</h3>
                    </div>
                    <div class="glass p-6 rounded-2xl border-l-4 border-l-purple-500">
                        <p class="text-slate-400 text-sm mb-1">Total Squads</p>
                        <h3 class="text-2xl font-bold text-white">Auto-Detect</h3>
                    </div>
                    <div class="glass p-6 rounded-2xl border-l-4 border-l-green-500">
                        <p class="text-slate-400 text-sm mb-1">Developer</p>
                        <h3 class="text-xl font-bold text-white">@YASHBHAIx</h3>
                    </div>
                </div>

                <!-- Console -->
                <div class="glass rounded-2xl overflow-hidden flex flex-col h-[400px]">
                    <div class="bg-slate-900/80 px-4 py-2 border-b border-slate-800 flex justify-between items-center">
                        <div class="flex items-center gap-2">
                            <div class="w-3 h-3 rounded-full bg-red-500"></div>
                            <div class="w-3 h-3 rounded-full bg-yellow-500"></div>
                            <div class="w-3 h-3 rounded-full bg-green-500"></div>
                            <span class="ml-2 text-xs text-slate-400 font-mono">system_logs.sh</span>
                        </div>
                        <button onclick="document.getElementById('console').innerHTML=''" class="text-xs text-slate-500 hover:text-white flex items-center gap-1">
                            <i data-lucide="trash-2" class="w-3 h-3"></i> Clear
                        </button>
                    </div>
                    <div id="console" class="p-4 flex-1 overflow-y-auto console-text text-green-400 bg-[#0a0f18]"></div>
                </div>
            </div>

            <!-- GENERATE TAB -->
            <div id="tab-generate" class="tab-content fade-in hidden">
                <div class="max-w-2xl mx-auto mt-10 text-center">
                    <div class="w-24 h-24 mx-auto bg-cyan-500/10 rounded-full flex items-center justify-center mb-6 border border-cyan-500/30">
                        <i data-lucide="users" class="w-12 h-12 text-cyan-400"></i>
                    </div>
                    <h2 class="text-3xl font-bold text-white mb-4">Generate Guest Accounts</h2>
                    <p class="text-slate-400 mb-8">Auto-generate new Free Fire guest accounts and save them securely to your database.</p>
                    <button onclick="triggerAction('1')" class="glow-border bg-gradient-to-r from-cyan-600 to-blue-700 text-white font-bold py-4 px-10 rounded-xl text-lg hover:scale-105 transition-transform flex items-center justify-center gap-3 w-full md:w-auto mx-auto">
                        <i data-lucide="cpu"></i> Start Generation
                    </button>
                </div>
            </div>

            <!-- GUILD TAB -->
            <div id="tab-guild" class="tab-content fade-in hidden">
                <div class="max-w-2xl mx-auto mt-10">
                    <div class="glass p-8 rounded-3xl text-center">
                        <div class="w-20 h-20 mx-auto bg-purple-500/10 rounded-full flex items-center justify-center mb-6 border border-purple-500/30">
                            <i data-lucide="shield" class="w-10 h-10 text-purple-400"></i>
                        </div>
                        <h2 class="text-3xl font-bold text-white mb-4">Join Guild</h2>
                        <p class="text-slate-400 mb-8">Send join requests to a specific guild using all available accounts.</p>
                        
                        <div class="relative max-w-md mx-auto">
                            <i data-lucide="hash" class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500"></i>
                            <input type="text" id="guild-id-input" class="w-full bg-slate-900/50 border border-slate-700 rounded-xl py-4 pl-12 pr-4 text-white focus:outline-none focus:border-purple-500 focus:ring-1 focus:ring-purple-500 transition-all placeholder-slate-600" placeholder="Enter Guild ID">
                        </div>
                        <button onclick="startGuildJoin()" class="mt-6 bg-gradient-to-r from-purple-600 to-pink-600 text-white font-bold py-4 px-10 rounded-xl text-lg w-full md:w-auto hover:scale-105 transition-transform">
                            Send Join Requests
                        </button>
                    </div>
                </div>
            </div>

            <!-- MATCHES TAB -->
            <div id="tab-matches" class="tab-content fade-in hidden">
                <div class="max-w-2xl mx-auto mt-10">
                    <div class="glass p-8 rounded-3xl text-center">
                        <div class="w-20 h-20 mx-auto bg-green-500/10 rounded-full flex items-center justify-center mb-6 border border-green-500/30">
                            <i data-lucide="crosshair" class="w-10 h-10 text-green-400"></i>
                        </div>
                        <h2 class="text-3xl font-bold text-white mb-4">Start BR Matches</h2>
                        <p class="text-slate-400 mb-8">Start automatic BR Ranked matchmaking in parallel squads.</p>
                        
                        <div class="relative max-w-md mx-auto">
                            <i data-lucide="repeat" class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500"></i>
                            <input type="number" id="rounds-input" class="w-full bg-slate-900/50 border border-slate-700 rounded-xl py-4 pl-12 pr-4 text-white focus:outline-none focus:border-green-500 focus:ring-1 focus:ring-green-500 transition-all placeholder-slate-600" placeholder="Matches per squad (e.g. 10)" min="1" max="10000">
                        </div>
                        <button onclick="startMatchmaking()" class="mt-6 bg-gradient-to-r from-green-600 to-emerald-600 text-white font-bold py-4 px-10 rounded-xl text-lg w-full md:w-auto hover:scale-105 transition-transform">
                            Start Matchmaking
                        </button>
                    </div>
                </div>
            </div>

            <!-- ACCOUNTS TAB -->
            <div id="tab-accounts" class="tab-content fade-in hidden">
                <div class="glass rounded-2xl overflow-hidden">
                    <div class="p-6 border-b border-slate-800 flex justify-between items-center">
                        <h2 class="text-xl font-bold text-white flex items-center gap-2"><i data-lucide="database" class="text-cyan-400"></i> Saved Accounts</h2>
                        <button onclick="triggerAction('4')" class="text-sm bg-slate-800 hover:bg-slate-700 text-white py-2 px-4 rounded-lg transition-colors">Refresh List</button>
                    </div>
                    <div id="accounts-table" class="p-6 text-slate-400 text-center">
                        Click 'Refresh List' to load accounts.
                    </div>
                </div>
            </div>

        </div>
    </main>

    <!-- MODAL FOR INPUT (GUILD ID / ROUNDS) -->
    <div id="custom-modal" class="fixed inset-0 modal-overlay z-50 hidden flex items-center justify-center">
        <div class="glass p-8 rounded-3xl max-w-sm w-full mx-4 modal-content border border-cyan-500/30">
            <h3 id="modal-title" class="text-xl font-bold text-white mb-2">Input Required</h3>
            <p id="modal-desc" class="text-sm text-slate-400 mb-4">Please provide the required information.</p>
            <input type="text" id="modal-input" class="w-full bg-slate-900/80 border border-slate-600 rounded-xl p-3 text-white focus:outline-none focus:border-cyan-400 mb-4">
            <div class="flex gap-3">
                <button onclick="closeModal()" class="flex-1 py-2 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700 transition-colors">Cancel</button>
                <button onclick="submitModal()" class="flex-1 py-2 rounded-lg bg-cyan-600 text-white hover:bg-cyan-500 transition-colors font-bold">Submit</button>
            </div>
        </div>
    </div>

    <script>
        lucide.createIcons();
        
        // Navigation Logic
        function switchTab(tabId) {
            document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
            document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('block'));
            
            document.getElementById(`tab-${tabId}`).classList.remove('hidden');
            document.getElementById(`tab-${tabId}`).classList.add('block');
            
            document.querySelectorAll('.nav-btn').forEach(el => el.classList.remove('active', 'bg-slate-800', 'text-white'));
            event.currentTarget.classList.add('active', 'bg-slate-800', 'text-white');

            // Update Title
            const titles = { dashboard: "Dashboard", generate: "Generator", guild: "Join Guild", matches: "BR Matches", accounts: "Accounts" };
            document.getElementById('page-title').innerText = titles[tabId];
        }

        // WebSocket
        const wsProtocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        const ws = new WebSocket(wsProtocol + window.location.host + '/ws');
        const consoleBox = document.getElementById('console');
        const statusText = document.getElementById('status-text');
        
        let currentAction = '';

        ws.onopen = () => { 
            statusText.innerText = "SYSTEM ONLINE"; 
            statusText.classList.remove('text-red-400');
            statusText.classList.add('text-green-400');
        };
        ws.onclose = () => { 
            statusText.innerText = "SYSTEM OFFLINE"; 
            statusText.classList.remove('text-green-400');
            statusText.classList.add('text-red-400');
        };

        ws.onmessage = function(event) {
            const data = JSON.parse(event.data);
            
            if (data.type === 'output') {
                // Filter out ugly ASCII banner and prompt text
                if(data.message.includes("██╗") || data.message.includes("PREMIUM EDITION") || data.message.includes("SQUAD CONTROL") || data.message.includes("Select Option") || data.message.includes("Developer :") || data.message.includes("Channel :")) return;
                
                const div = document.createElement('div');
                div.className = 'mb-1 fade-in';
                div.innerHTML = `<span class="text-cyan-500 mr-2">➜</span> ${data.message.trim()}`;
                consoleBox.appendChild(div);
                consoleBox.scrollTop = consoleBox.scrollHeight;
            } 
            else if (data.type === 'prompt') {
                const msg = data.message;
                if (msg.includes("Account numbers")) {
                    // Auto-fill 'all' for smooth experience
                    ws.send("all\\n");
                } 
                else if (msg.includes("Guild ID")) {
                    openModal("Guild ID Required", "Enter the Guild ID to send requests to.", "number");
                } 
                else if (msg.includes("Matches per squad")) {
                    openModal("Match Count", "How many matches should each squad play?", "number");
                }
            }
        };

        function triggerAction(choice) {
            if (ws.readyState === WebSocket.OPEN) {
                ws.send(choice + "\\n");
                if(choice === '4') {
                    document.getElementById('accounts-table').innerHTML = `<div class="animate-pulse text-cyan-400">Loading accounts...</div>`;
                }
            } else {
                alert("System is offline. Please wait...");
            }
        }

        // Modal Logic
        function openModal(title, desc, inputType) {
            document.getElementById('modal-title').innerText = title;
            document.getElementById('modal-desc').innerText = desc;
            const input = document.getElementById('modal-input');
            input.type = inputType;
            input.value = '';
            document.getElementById('custom-modal').classList.remove('hidden');
            input.focus();
        }

        function closeModal() {
            document.getElementById('custom-modal').classList.add('hidden');
        }

        function submitModal() {
            const val = document.getElementById('modal-input').value;
            if(val.trim() !== '') {
                ws.send(val + "\\n");
                closeModal();
                switchTab('dashboard'); // Go to console to see logs
            }
        }

        // Direct Actions
        function startGuildJoin() {
            const val = document.getElementById('guild-id-input').value;
            if(!val) return alert("Enter Guild ID");
            triggerAction('2'); // Select Option 2
            setTimeout(() => ws.send(val + "\\n"), 500); // Send Guild ID after 500ms
            switchTab('dashboard');
        }

        function startMatchmaking() {
            const val = document.getElementById('rounds-input').value;
            if(!val) return alert("Enter Rounds");
            triggerAction('3'); // Select Option 3
            setTimeout(() => ws.send(val + "\\n"), 500); // Send Rounds after 500ms
            switchTab('dashboard');
        }
    </script>
</body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(HTML_CONTENT)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    global active_websocket
    await websocket.accept()
    active_websocket = websocket
    try:
        while True:
            data = await websocket.receive_text()
            input_queue.put(data)
    except WebSocketDisconnect:
        active_websocket = None

class WebStdout:
    def write(self, text):
        if not text.strip(): return
        original_stdout.write(text)
        if active_websocket and web_loop:
            try:
                asyncio.run_coroutine_threadsafe(
                    active_websocket.send_text(json.dumps({"type": "output", "message": text})),
                    web_loop
                )
            except Exception:
                pass
    def flush(self): original_stdout.flush()
    def isatty(self): return False

def custom_input(prompt=""):
    if active_websocket is None:
        if sys.stdin.isatty():
            try: return builtins.input(prompt)
            except EOFError: pass
        while active_websocket is None: time.sleep(0.2)

    try:
        asyncio.run_coroutine_threadsafe(
            active_websocket.send_text(json.dumps({"type": "prompt", "message": prompt})),
            web_loop
        )
    except Exception: pass

    result = input_queue.get()

    try:
        asyncio.run_coroutine_threadsafe(
            active_websocket.send_text(json.dumps({"type": "clear_input"})),
            web_loop
        )
    except Exception: pass

    return result

original_input = builtins.input
builtins.input = custom_input

# ==========================================
# 🔧 REQUIREMENTS & DNS SETUP
# ==========================================
_REQUIREMENT_MODULES = {
    'httpx': 'httpx', 'google-play-scraper': 'google_play_scraper', 'pycryptodome': 'Crypto',
    'protobuf-decoder': 'protobuf_decoder', 'protobuf': 'google.protobuf', 'requests': 'requests',
    'aiohttp': 'aiohttp', 'urllib3': 'urllib3', 'fastapi': 'fastapi', 'uvicorn': 'uvicorn',
    'jinja2': 'jinja2', 'python-multipart': 'multipart',
}

def _missing_requirements(requirements_file):
    missing = []
    for raw in requirements_file.read_text(encoding='utf-8').splitlines():
        name = raw.strip()
        if not name or name.startswith('#'): continue
        base_name = name.split('[')[0].split('=')[0].split('>')[0].split('<')[0].split('~')[0].strip()
        if base_name not in _REQUIREMENT_MODULES: continue
        try:
            importlib.metadata.version(base_name)
            spec = importlib.util.find_spec(_REQUIREMENT_MODULES[base_name])
        except Exception: spec = None
        if spec is None: missing.append(base_name)
    return missing

def ensure_requirements():
    requirements_file = ROOT / 'requirements.txt'
    if not requirements_file.exists(): return
    missing = _missing_requirements(requirements_file)
    if not missing: return
    print('  Installing requirements...', flush=True)
    pip_bootstrap = ("import google_dns, runpy; google_dns.install(); runpy.run_module('pip', run_name='__main__')")
    subprocess.run([sys.executable, '-c', pip_bootstrap, 'install', '--proxy=', '-r', str(requirements_file)], cwd=str(ROOT), check=True)
    importlib.invalidate_caches()

if __name__ == '__main__':
    from google_dns import install as _install_google_dns
    _install_google_dns()
    ensure_requirements()
    _install_google_dns()

# ==========================================
# 💻 ORIGINAL BOT CODE (UNTOUCHED)
# ==========================================
from shared_accounts import load_accounts
import nggl_core as nggl
from rank_config import MATCH_MODE, MODE_LABEL, WORKER_FILE, require_mode
from br_lifecycle import next_br_requeue_delay
from br_match_deadline import BR_MATCH_FALLBACK_EXIT_CODE

def select_accounts():
    accounts=load_accounts(str(ROOT/'account.json'))
    if not accounts:
        print('  No accounts found in account.json. Generate accounts first.')
        return []
    for i,acc in enumerate(accounts,1):
        print(f"  {i}. {acc.get('name') or 'Guest'} | UID {acc.get('uid')} | {acc.get('region') or 'IND'}")
    raw=input('  Account numbers, comma-separated (or all): ').strip().lower()
    if raw=='all': return accounts
    try:
        indices=[int(x.strip()) for x in raw.split(',')]
        if not indices or len(indices)!=len(set(indices)) or any(i<1 or i>len(accounts) for i in indices):
            raise ValueError
        return [accounts[i-1] for i in indices]
    except ValueError:
        print('  Invalid account selection.')
        return []

DEVICE_ROTATION_FILE = ROOT / 'device_rotation.json'
def _rotation_key(rec):
    identity = str(rec.get('uid') or rec.get('access_token') or '')
    return hashlib.sha256(identity.encode()).hexdigest()
def _load_rotation():
    if not DEVICE_ROTATION_FILE.exists(): return {}
    return json.loads(DEVICE_ROTATION_FILE.read_text(encoding='utf-8'))
def _save_rotation(data):
    tmp = DEVICE_ROTATION_FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2), encoding='utf-8')
    os.replace(tmp, DEVICE_ROTATION_FILE)

class LoginFailure(RuntimeError): pass

async def login(rec, device_id=None, device_profile=None, reported_ip=None, force_fresh=False):
    region=(rec.get('region') or 'IND').upper()
    if rec.get('uid') and (rec.get('pass') or rec.get('password')):
        ad=await nggl.process_account_uid_pass(str(rec['uid']),rec.get('pass') or rec.get('password'),region,device_id=device_id,device_profile=device_profile,reported_ip=reported_ip,force_fresh=force_fresh)
    elif rec.get('access_token'):
        ad=await nggl.process_account_token(rec['access_token'],region,device_id=device_id,device_profile=device_profile,reported_ip=reported_ip,force_fresh=force_fresh)
    else:
        raise ValueError('Account needs guest UID and password or access token')
    if not ad: raise LoginFailure('NGGL login failed')
    return ad

def bridge_data(ad):
    def keyhex(name):
        k=ad.get(name)
        if isinstance(k,(bytes,bytearray)): return bytes(k).hex()
        if isinstance(k,str): return k
        raise ValueError(f'NGGL login did not return {name}')
    data = {'uid':str(ad.get('uid','')), 'account_id':ad['account_id'], 'open_id':ad.get('open_id',''), 'access_token':ad.get('access_token',''), 'token':ad['token'], 'server_time':ad['server_time'], 'aes_key_hex':keyhex('aes_ak'), 'aes_iv_hex':keyhex('iv_i'), 'functional_addrs':ad['functional_addrs'], 'informational_addrs':ad.get('informational_addrs',''), 'region':ad.get('region','IND'), 'nickname':ad.get('nickname','?'), 'clan_id':ad.get('clan_id',0), 'clan_compiled_data':ad.get('clan_compiled_data',''), 'client_version':ad.get('client_version',''), 'release_version':ad.get('release_version',''), 'server_url':ad.get('server_url','')}
    if ad.get('br_rank_loading') is not None: data['br_rank_loading'] = ad['br_rank_loading']
    return data

async def join_guild():
    selected=select_accounts()
    if not selected: return
    guild=input('  Guild ID: ').strip()
    if not guild.isdigit():
        print('  Invalid guild ID.')
        return
    print('  Sending manual join requests...')
    for rec in selected:
        try:
            ad=await login(rec)
            ok=await nggl.join_clan(ad['token'],guild)
            print(f"  {rec.get('name') or rec['uid']}: {'request accepted' if ok else 'not confirmed'}")
        except Exception as exc:
            print(f"  {rec.get('name') or rec['uid']}: {type(exc).__name__}")

async def launch_worker(data, match_mode=MATCH_MODE, *, squad_no=None):
    match_mode = require_mode(match_mode)
    payload = {'accounts': data, 'match_mode': match_mode, 'squad_no': squad_no}
    isolated_session = os.name == 'posix'
    spawn = {'cwd': str(ROOT), 'stdin': asyncio.subprocess.PIPE, 'stdout': asyncio.subprocess.PIPE, 'stderr': asyncio.subprocess.STDOUT}
    if isolated_session: spawn['start_new_session'] = True
    proc = await asyncio.create_subprocess_exec(sys.executable, '-u', str(ROOT / WORKER_FILE), **spawn)
    
    async def relay():
        while True:
            chunk = await proc.stdout.read(4096)
            if not chunk: break
            print(f'  [Squad {squad_no}] ' + chunk.decode('utf-8', errors='replace').rstrip('\r\n'), flush=True)
    relay_task = asyncio.create_task(relay())
    try:
        proc.stdin.write((json.dumps(payload) + '\n').encode())
        await proc.stdin.drain()
        proc.stdin.close()
        code = await proc.wait()
        await relay_task
        return code
    except BaseException:
        if proc.returncode is None: proc.terminate()
        await proc.wait()
        relay_task.cancel()
        raise

class _SquadReservations:
    def __init__(self): self.owners = {}
    def claim(self, squad_no, rows):
        ids = [int(row['account_id']) for row in rows if str(row.get('account_id', '')).isdigit()]
        if len(ids) != len(set(ids)): return False
        if any(uid in self.owners and self.owners[uid] != squad_no for uid in ids): return False
        for uid in ids: self.owners[uid] = squad_no
        return True
    def release(self, squad_no):
        for uid in [k for k, v in self.owners.items() if v == squad_no]: del self.owners[uid]

async def _run_parallel_squad(number, squad, rounds, match_mode, reservations):
    label = f'[Squad {number}]'
    try:
        for round_no in range(1, rounds + 1):
            attempt_no = 0
            while True:
                attempt_no += 1
                print(f'\n  {label} === Round {round_no}/{rounds}, match attempt {attempt_no} ({len(squad)} accounts) ===')
                authenticated = []
                for member_no, rec in enumerate(squad, 1):
                    print(f'  {label} [LOGIN] Member {member_no}/{len(squad)}...')
                    try:
                        ad = await login(rec, force_fresh=True)
                        authenticated.append(bridge_data(ad))
                    except Exception as exc:
                        print(f'  {label} Login failed for member {member_no} ({type(exc).__name__}).')
                        return 'skipped'
                if not reservations.claim(number, authenticated):
                    print(f'  {label} Duplicate account identity; skipping.')
                    return 'skipped'
                try:
                    code = await launch_worker(authenticated, match_mode=match_mode, squad_no=number)
                except Exception:
                    code = 1
                if code == 0: break
                if code == BR_MATCH_FALLBACK_EXIT_CODE: continue
                if code == 130: return 'skipped'
                print(f'  {label} Retrying in 5 seconds...')
                await asyncio.sleep(5)
            if round_no < rounds:
                delay = next_br_requeue_delay(random)
                print(f'  {label} Next round in {delay:.1f} seconds.')
                await asyncio.sleep(delay)
        print(f'  {label} Requested rounds finished.')
        return 'completed'
    except Exception as exc:
        print(f'  {label} Error ({type(exc).__name__}); stopping squad.')
        return 'skipped'
    finally:
        reservations.release(number)

async def start_matches(match_mode=MATCH_MODE):
    match_mode = require_mode(match_mode)
    accounts = load_accounts(str(ROOT / 'account.json'), preserve_slots=True)
    plans = [(i, accounts[i:i+4]) for i in range(0, len(accounts), 4) if len(accounts[i:i+4]) >= 2]
    if not plans:
        print('  No eligible squads (need at least 2 accounts).')
        return
    try:
        rounds = int(input('  Matches per squad (1–10000): ').strip())
        if not 1 <= rounds <= 10000: raise ValueError
    except ValueError:
        print('  Invalid match count.')
        return
    print(f'  Starting {len(plans)} squads in parallel...')
    reservations = _SquadReservations()
    tasks = [_create_task(_run_parallel_squad(num, sq, rounds, match_mode, reservations)) for num, sq in plans]
    try:
        await _gather(*tasks)
    except asyncio.CancelledError:
        for task in tasks: task.cancel()
        await _gather(*tasks, return_exceptions=True)
        raise

async def main():
    try:
        while True:
            if active_websocket:
                await asyncio.sleep(0.5)
            try: 
                choice = input('💫 Select Option ♥️  »  ').strip()
            except EOFError: break
            
            if choice=='0': break
            if choice=='1': subprocess.run([sys.executable,str(ROOT/'generate_accounts.py')],cwd=str(ROOT),check=False)
            elif choice=='2': await join_guild()
            elif choice=='3': await start_matches()
            elif choice=='4':
                accounts=load_accounts(str(ROOT/'account.json'))
                if not accounts: print('  No saved accounts.')
                for i,a in enumerate(accounts,1): print(f"  {i}. {a.get('name') or 'Guest'} | UID {a.get('uid')} | {a.get('region') or 'IND'}")
            else: print('  Invalid option.')
    finally:
        try: await nggl.client.aclose()
        except Exception: pass

# ==========================================
# 🚀 START WEB SERVER & BOT TOGETHER
# ==========================================
def start_web_server():
    global web_loop
    web_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(web_loop)
    port = int(os.environ.get("PORT", 8000))
    config = uvicorn.Config(app, host="0.0.0.0", port=port, loop="asyncio", log_level="warning")
    server = uvicorn.Server(config)
    web_loop.run_until_complete(server.serve())

if __name__ == '__main__':
    sys.stdout = WebStdout()
    threading.Thread(target=start_web_server, daemon=True).start()

    port = int(os.environ.get("PORT", 8000))
    print(f"\n🌐 DASHBOARD LIVE AT: http://localhost:{port}\n")

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('\n  Stopped.')