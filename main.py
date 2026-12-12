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
# 🌐 WEB UI DASHBOARD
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
    <title>YASH x PRO | Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
    <script src="https://unpkg.com/lucide@latest"></script>
    <style>
        body { background-color: #050810; color: #f8fafc; font-family: 'Inter', sans-serif; }
        h1, h2, h3, .brand-font { font-family: 'Orbitron', sans-serif; }
        .bg-grid {
            background-image: linear-gradient(rgba(16, 185, 129, 0.03) 1px, transparent 1px),
                              linear-gradient(90deg, rgba(16, 185, 129, 0.03) 1px, transparent 1px);
            background-size: 40px 40px;
        }
        .glass {
            background: rgba(15, 23, 42, 0.7);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            box-shadow: 0 10px 30px -10px rgba(0,0,0,0.8);
        }
        .btn-glow {
            background: linear-gradient(135deg, #06b6d4, #3b82f6);
            box-shadow: 0 0 15px rgba(6, 182, 212, 0.4);
            transition: all 0.3s ease;
        }
        .btn-glow:hover { box-shadow: 0 0 25px rgba(6, 182, 212, 0.8); transform: scale(1.02); }
        .console-text { font-family: 'Courier New', monospace; font-size: 13px; line-height: 1.6; }
        .console-text::-webkit-scrollbar { width: 6px; }
        .console-text::-webkit-scrollbar-thumb { background: #334155; border-radius: 10px; }
        .fade-in { animation: fadeIn 0.4s ease-out; }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
        
        /* Toast Animation */
        .toast-enter { animation: slideInRight 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards; }
        @keyframes slideInRight { from { transform: translateX(100%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
    </style>
</head>
<body class="bg-grid h-screen flex flex-col selection:bg-cyan-500 selection:text-white">

    <!-- Header -->
    <header class="h-20 glass border-b border-slate-800 flex items-center justify-between px-6 lg:px-10 z-20">
        <div class="flex items-center gap-4">
            <div class="w-12 h-12 rounded-xl bg-gradient-to-br from-cyan-400 to-purple-600 flex items-center justify-center shadow-[0_0_20px_rgba(6,182,212,0.5)]">
                <i data-lucide="skull" class="text-white w-7 h-7"></i>
            </div>
            <div>
                <h1 class="brand-font font-bold text-2xl text-white tracking-widest">YASH <span class="text-cyan-400">×</span> PRO</h1>
                <p class="text-[10px] text-slate-400 tracking-widest uppercase">Premium Control Panel</p>
            </div>
        </div>
        <div class="flex items-center gap-2 bg-slate-800/50 border border-slate-700 px-4 py-2 rounded-full">
            <span class="relative flex h-3 w-3">
              <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
              <span class="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
            </span>
            <span id="status-text" class="text-xs font-bold text-green-400 tracking-wider">ONLINE</span>
        </div>
    </header>

    <!-- Toast Container -->
    <div id="toast-container" class="fixed top-24 right-6 z-50 flex flex-col gap-3"></div>

    <!-- Main Content -->
    <main class="flex-1 flex flex-col lg:flex-row overflow-hidden p-4 lg:p-6 gap-6 relative z-10">
        
        <!-- Left Side: Controls -->
        <div class="w-full lg:w-1/3 flex flex-col gap-4 overflow-y-auto pr-2">
            
            <!-- Auto Pipeline -->
            <div class="glass p-6 rounded-2xl border-l-4 border-l-cyan-500 fade-in relative">
                <h2 class="text-xl font-bold text-white mb-2 flex items-center gap-2">
                    <i data-lucide="zap" class="text-cyan-400"></i> Full Auto
                </h2>
                <p class="text-xs text-slate-400 mb-4">Generate -> Join Guild -> Start Matches</p>
                
                <div class="space-y-3 mb-4">
                    <input type="number" id="auto-count" class="w-full bg-slate-900/80 border border-slate-700 rounded-xl py-2 px-3 text-sm text-white focus:outline-none focus:border-cyan-500" placeholder="Accounts to Generate (e.g. 4)" min="1" value="4">
                    <input type="text" id="auto-guild" class="w-full bg-slate-900/80 border border-slate-700 rounded-xl py-2 px-3 text-sm text-white focus:outline-none focus:border-cyan-500" placeholder="Guild ID">
                    <input type="number" id="auto-rounds" class="w-full bg-slate-900/80 border border-slate-700 rounded-xl py-2 px-3 text-sm text-white focus:outline-none focus:border-cyan-500" placeholder="Matches per squad" min="1">
                </div>
                <button onclick="startAuto()" class="btn-glow w-full py-3 rounded-xl text-white font-bold text-sm flex items-center justify-center gap-2">
                    <i data-lucide="play-circle"></i> START FULL AUTO
                </button>
            </div>

            <!-- Manual Controls -->
            <div class="glass p-5 rounded-2xl fade-in">
                <h2 class="text-lg font-bold text-white mb-3">1. Generate Accounts</h2>
                <button onclick="triggerAction('1')" class="w-full bg-slate-800 hover:bg-slate-700 text-white py-2 rounded-lg font-bold transition-colors text-sm">Run Generator</button>
            </div>

            <div class="glass p-5 rounded-2xl fade-in">
                <h2 class="text-lg font-bold text-white mb-3">2. Join Guild</h2>
                <button onclick="triggerAction('2')" class="w-full bg-slate-800 hover:bg-slate-700 text-white py-2 rounded-lg font-bold transition-colors text-sm">Join Guild</button>
            </div>

            <div class="glass p-5 rounded-2xl fade-in">
                <h2 class="text-lg font-bold text-white mb-3">3. Start Matches</h2>
                <button onclick="triggerAction('3')" class="w-full bg-slate-800 hover:bg-slate-700 text-white py-2 rounded-lg font-bold transition-colors text-sm">Start Match</button>
            </div>
            
            <button onclick="triggerAction('0')" class="w-full bg-red-900/50 hover:bg-red-800/80 border border-red-500/50 text-red-200 py-3 rounded-xl font-bold mt-2 transition-colors text-sm">STOP ALL</button>
        </div>

        <!-- Right Side: Logs -->
        <div class="w-full lg:w-2/3 glass rounded-2xl flex flex-col overflow-hidden fade-in">
            <div class="bg-slate-900/80 px-4 py-3 border-b border-slate-800 flex justify-between items-center">
                <div class="flex items-center gap-2">
                    <div class="w-3 h-3 rounded-full bg-red-500"></div>
                    <div class="w-3 h-3 rounded-full bg-yellow-500"></div>
                    <div class="w-3 h-3 rounded-full bg-green-500"></div>
                    <span class="ml-2 text-xs text-slate-400 font-mono">live_logs.sh</span>
                </div>
                <button onclick="document.getElementById('console').innerHTML=''" class="text-xs text-slate-500 hover:text-white">Clear</button>
            </div>
            <div id="console" class="p-4 flex-1 overflow-y-auto console-text text-green-400 bg-[#050810]"></div>
        </div>
    </main>

    <script>
        lucide.createIcons();
        const wsProtocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        const ws = new WebSocket(wsProtocol + window.location.host + '/ws');
        const consoleBox = document.getElementById('console');
        const toastContainer = document.getElementById('toast-container');
        
        let autoState = 0; // 0=off, 1=generate, 2=guild, 3=match
        let autoGuild = "", autoRounds = "", autoCount = 4;

        ws.onmessage = function(event) {
            const data = JSON.parse(event.data);
            
            if (data.type === 'output') {
                // Hide ASCII banner
                if(data.message.includes("██╗") || data.message.includes("PREMIUM EDITION") || data.message.includes("SQUAD CONTROL") || data.message.includes("Select Option") || data.message.includes("Developer :")) return;
                
                const div = document.createElement('div');
                div.className = 'mb-1 fade-in';
                let color = data.message.toLowerCase().includes('error') || data.message.toLowerCase().includes('fail') ? 'text-red-400' : '';
                div.innerHTML = `<span class="text-cyan-500 mr-2">➜</span> <span class="${color}">${data.message.trim()}</span>`;
                consoleBox.appendChild(div);
                consoleBox.scrollTop = consoleBox.scrollHeight;
            } 
            else if (data.type === 'account_generated') {
                showToast("Account Generated!", data.message);
            }
            else if (data.type === 'prompt') {
                const msg = data.message;
                
                // AUTO PIPELINE LOGIC
                if (msg.includes("How many accounts")) {
                    ws.send(autoCount + "\\n");
                }
                else if (msg.includes("Select Option")) {
                    if (autoState === 1) {
                        autoState = 2;
                        ws.send("2\\n");
                    } else if (autoState === 2) {
                        autoState = 3;
                        ws.send("3\\n");
                    }
                }
                else if (msg.includes("Account numbers")) {
                    ws.send("all\\n");
                } 
                else if (msg.includes("Guild ID")) {
                    if (autoState === 2) ws.send(autoGuild + "\\n");
                    else {
                        let g = prompt("Enter Guild ID:");
                        if(g) ws.send(g + "\\n");
                    }
                } 
                else if (msg.includes("Matches per squad")) {
                    if (autoState === 3) {
                        ws.send(autoRounds + "\\n");
                        autoState = 0; // Done
                    } else {
                        let r = prompt("Enter Matches per squad:");
                        if(r) ws.send(r + "\\n");
                    }
                }
            }
        };

        function showToast(title, desc) {
            const toast = document.createElement('div');
            toast.className = 'glass p-4 rounded-xl border-l-4 border-l-green-500 text-white shadow-2xl flex items-center gap-3 toast-enter w-72';
            toast.innerHTML = `
                <div class="bg-green-500/20 p-2 rounded-full"><i data-lucide="check-circle" class="text-green-400 w-6 h-6"></i></div>
                <div>
                    <h4 class="font-bold text-sm text-green-400">${title}</h4>
                    <p class="text-xs text-slate-300 mt-1">${desc}</p>
                </div>
            `;
            toastContainer.appendChild(toast);
            lucide.createIcons();
            
            setTimeout(() => {
                toast.style.opacity = '0';
                toast.style.transition = 'opacity 0.5s';
                setTimeout(() => toast.remove(), 500);
            }, 5000);
        }

        function startAuto() {
            autoCount = document.getElementById('auto-count').value;
            autoGuild = document.getElementById('auto-guild').value;
            autoRounds = document.getElementById('auto-rounds').value;
            
            if(!autoCount || !autoGuild || !autoRounds) return alert("Please fill all fields (Count, Guild, Matches)!");
            
            autoState = 1;
            consoleBox.innerHTML = '';
            ws.send("1\\n"); // Start Generate
        }

        function triggerAction(choice) {
            if (ws.readyState === WebSocket.OPEN) {
                autoState = 0; // Reset auto
                ws.send(choice + "\\n");
            }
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
            except Exception: pass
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
# 💻 ORIGINAL BOT CODE
# ==========================================
from shared_accounts import load_accounts
import nggl_core as nggl
from rank_config import MATCH_MODE, MODE_LABEL, WORKER_FILE, require_mode
from br_lifecycle import next_br_requeue_delay
from br_match_deadline import BR_MATCH_FALLBACK_EXIT_CODE

async def run_generator(limit=None):
    if limit is None:
        try:
            raw = input("  How many accounts to generate? (0 for unlimited): ").strip()
            limit = int(raw)
            if limit <= 0: limit = None
        except (ValueError, EOFError):
            limit = 4 # Default fallback

    print(f"  Starting Account Generator (Target: {limit if limit else 'Unlimited'})...", flush=True)
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-u", str(ROOT/'guest_generator.py'),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=str(ROOT)
    )
    
    count = 0
    while True:
        line = await proc.stdout.readline()
        if not line: break
        text = line.decode('utf-8', errors='replace').strip()
        print("  [GEN] " + text, flush=True)
        
        # Detect success (guest_generator.py prints "Guest {uid} saved")
        if "Guest" in text and "saved" in text:
            count += 1
            try:
                uid = text.split("Guest ")[1].split(" ")[0]
                msg = f"UID: {uid} saved successfully!"
            except:
                msg = "New account saved!"
                
            if active_websocket and web_loop:
                asyncio.run_coroutine_threadsafe(
                    active_websocket.send_text(json.dumps({"type": "account_generated", "message": msg})),
                    web_loop
                )
            
            if limit and count >= limit:
                print(f"  Reached limit of {limit} accounts. Stopping generator.", flush=True)
                proc.terminate()
                break
                
    await proc.wait()
    print("  Account Generator finished.", flush=True)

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
            if choice=='1': 
                await run_generator() # Will prompt for limit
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