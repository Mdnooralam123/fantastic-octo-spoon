"""MIDxCYBERZONE — standalone BR RANK frontend with Premium Web UI."""
import asyncio
from asyncio import create_task as _create_task, gather as _gather, shield as _shield
import json
import os
import random
import signal
import subprocess
import sys
import shutil
import textwrap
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
# 🌐 WEB UI BACKEND GLOBALS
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
    <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700&family=Rajdhani:wght@500;600&display=swap" rel="stylesheet">
    <style>
        body { background-color: #050810; color: #e2e8f0; font-family: 'Rajdhani', sans-serif; overflow: hidden; }
        h1, h2, h3, .btn-text { font-family: 'Orbitron', sans-serif; }
        .glass-panel {
            background: rgba(15, 23, 42, 0.85);
            backdrop-filter: blur(16px);
            border: 1px solid rgba(56, 189, 248, 0.2);
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.6);
        }
        .console-box {
            background: #000;
            border: 1px solid #1e293b;
            font-family: 'Courier New', monospace;
            color: #10b981;
            height: calc(100vh - 200px);
            overflow-y: auto;
            padding: 20px;
            font-size: 14px;
            white-space: pre-wrap;
            scroll-behavior: smooth;
            box-shadow: inset 0 0 20px rgba(0,0,0,0.9);
            border-radius: 8px;
        }
        .console-box::-webkit-scrollbar { width: 8px; }
        .console-box::-webkit-scrollbar-track { background: #000; }
        .console-box::-webkit-scrollbar-thumb { background: #334155; border-radius: 4px; }
        .glow-text { text-shadow: 0 0 10px rgba(34,211,238,0.6); }
        .btn-neon {
            background: linear-gradient(135deg, #0ea5e9, #2563eb);
            transition: all 0.3s ease;
            box-shadow: 0 0 10px rgba(14,165,233,0.4);
            position: relative;
            overflow: hidden;
        }
        .btn-neon:hover { box-shadow: 0 0 25px rgba(14,165,233,0.8); transform: scale(1.02); }
        .btn-purple {
            background: linear-gradient(135deg, #8b5cf6, #6d28d9);
            box-shadow: 0 0 10px rgba(139,92,246,0.4);
        }
        .btn-purple:hover { box-shadow: 0 0 25px rgba(139,92,246,0.8); transform: scale(1.02); }
        .input-panel { transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1); transform: translateY(20px); opacity: 0; }
        .input-panel.active { transform: translateY(0); opacity: 1; }
        .fade-in { animation: fadeIn 0.3s ease-in-out; }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(-5px); } to { opacity: 1; transform: translateY(0); } }
        .pulse-dot { animation: pulse 2s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
    </style>
</head>
<body class="h-screen flex flex-col p-4 md:p-6 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-slate-900 via-[#050810] to-black">
    <header class="flex justify-between items-center mb-4 glass-panel p-4 rounded-xl shadow-lg border-cyan-500/30">
        <div>
            <h1 class="text-2xl md:text-3xl font-bold text-cyan-400 glow-text tracking-wider">💀 YASH × PRO 💀</h1>
            <p class="text-xs md:text-sm text-cyan-200/70 mt-1 uppercase tracking-widest">Premium BR Rank Squad Control</p>
        </div>
        <div class="text-right flex flex-col items-end">
            <div class="flex items-center gap-2 bg-green-900/30 px-3 py-1 rounded-full border border-green-500/50">
                <span class="w-2 h-2 bg-green-400 rounded-full pulse-dot"></span>
                <span class="text-green-400 text-xs font-bold">ONLINE</span>
            </div>
            <p class="text-[10px] text-slate-400 mt-1">Dev: @YASHBHAIx</p>
        </div>
    </header>
    <div class="flex-1 grid grid-cols-1 md:grid-cols-4 gap-4 overflow-hidden">
        <div class="md:col-span-1 glass-panel p-4 rounded-xl flex flex-col gap-3 border-slate-700/50">
            <h2 class="text-cyan-300 font-bold mb-2 border-b border-cyan-500/30 pb-2">Quick Actions</h2>
            <button onclick="sendDirectInput('1')" class="btn-neon text-white py-3 rounded-lg font-bold btn-text tracking-wide">1. Generate</button>
            <button onclick="sendDirectInput('2')" class="btn-neon text-white py-3 rounded-lg font-bold btn-text tracking-wide">2. Join Guild</button>
            <button onclick="sendDirectInput('3')" class="btn-purple text-white py-3 rounded-lg font-bold btn-text tracking-wide">3. Start Matches</button>
            <button onclick="sendDirectInput('4')" class="btn-neon text-white py-3 rounded-lg font-bold btn-text tracking-wide">4. Show Accounts</button>
            <button onclick="sendDirectInput('0')" class="bg-red-900/80 hover:bg-red-700 border border-red-500/50 text-white py-3 rounded-lg font-bold btn-text mt-auto tracking-wide transition-all">0. Exit / Stop</button>
        </div>
        <div class="md:col-span-3 flex flex-col h-full">
            <div id="console-output" class="console-box flex-1"></div>
            <div id="input-panel" class="mt-4 glass-panel p-4 rounded-xl input-panel hidden border-cyan-500/50">
                <p id="prompt-text" class="text-cyan-300 font-semibold mb-2 text-sm"></p>
                <div class="flex gap-2">
                    <input type="text" id="dynamic-input" class="w-full bg-[#0f172a] border border-slate-600 rounded-lg p-3 text-white focus:outline-none focus:border-cyan-400 focus:ring-2 focus:ring-cyan-400/20 transition-all" placeholder="Type your response here..." onkeypress="handleEnter(event)">
                    <button onclick="submitInput()" class="btn-neon px-6 py-3 rounded-lg text-white font-bold">Send</button>
                </div>
            </div>
        </div>
    </div>
    <script>
        const wsProtocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        const ws = new WebSocket(wsProtocol + window.location.host + '/ws');
        const consoleBox = document.getElementById('console-output');
        const inputPanel = document.getElementById('input-panel');
        const promptText = document.getElementById('prompt-text');
        const dynamicInput = document.getElementById('dynamic-input');
        ws.onmessage = function(event) {
            const data = JSON.parse(event.data);
            if (data.type === 'output') {
                const span = document.createElement('span');
                span.className = 'fade-in';
                span.innerText = data.message;
                consoleBox.appendChild(span);
                consoleBox.scrollTop = consoleBox.scrollHeight;
            } else if (data.type === 'prompt') {
                promptText.innerText = data.message;
                inputPanel.classList.remove('hidden');
                setTimeout(() => inputPanel.classList.add('active'), 10);
                dynamicInput.value = '';
                dynamicInput.focus();
                if(data.message.includes("Account numbers")) {
                    dynamicInput.placeholder = "e.g., 1,2,3 or 'all'";
                } else if (data.message.includes("Guild ID")) {
                    dynamicInput.placeholder = "e.g., 123456789";
                } else if (data.message.includes("Matches per squad")) {
                    dynamicInput.type = "number";
                    dynamicInput.placeholder = "e.g., 10";
                } else {
                    dynamicInput.type = "text";
                    dynamicInput.placeholder = "Type here...";
                }
            } else if (data.type === 'clear_input') {
                inputPanel.classList.remove('active');
                setTimeout(() => inputPanel.classList.add('hidden'), 300);
            }
        };
        function sendDirectInput(val) {
            if (ws.readyState === WebSocket.OPEN) {
                ws.send(val + "\\n");
                inputPanel.classList.remove('active');
                setTimeout(() => inputPanel.classList.add('hidden'), 300);
            }
        }
        function submitInput() {
            const val = dynamicInput.value;
            if (val.trim() !== '') {
                ws.send(val + "\\n");
                dynamicInput.value = '';
            }
        }
        function handleEnter(e) { if (e.key === 'Enter') submitInput(); }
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


# ==========================================
# 💻 STDOUT / INPUT HOOKS
# ==========================================
class WebStdout:
    def write(self, text):
        if not text.strip():
            return
        original_stdout.write(text)
        if active_websocket and web_loop:
            try:
                asyncio.run_coroutine_threadsafe(
                    active_websocket.send_text(json.dumps({"type": "output", "message": text})),
                    web_loop
                )
            except Exception:
                pass
    def flush(self):
        original_stdout.flush()
    def isatty(self):
        return False


def custom_input(prompt=""):
    # If no web client and we are in a real terminal -> use stdin
    if active_websocket is None:
        if sys.stdin.isatty():
            try:
                return builtins.input(prompt)
            except EOFError:
                pass
        # Non-interactive (Render/cloud) OR EOF: wait for web client
        while active_websocket is None:
            time.sleep(0.2)

    # Send prompt to web UI
    try:
        asyncio.run_coroutine_threadsafe(
            active_websocket.send_text(json.dumps({"type": "prompt", "message": prompt})),
            web_loop
        )
    except Exception:
        pass

    result = input_queue.get()

    try:
        asyncio.run_coroutine_threadsafe(
            active_websocket.send_text(json.dumps({"type": "clear_input"})),
            web_loop
        )
    except Exception:
        pass

    return result


original_input = builtins.input
builtins.input = custom_input


# ==========================================
# 🔧 REQUIREMENT CHECK
# ==========================================
_REQUIREMENT_MODULES = {
    'httpx': 'httpx',
    'google-play-scraper': 'google_play_scraper',
    'pycryptodome': 'Crypto',
    'protobuf-decoder': 'protobuf_decoder',
    'protobuf': 'google.protobuf',
    'requests': 'requests',
    'aiohttp': 'aiohttp',
    'urllib3': 'urllib3',
    'fastapi': 'fastapi',
    'uvicorn': 'uvicorn',
    'jinja2': 'jinja2',
    'python-multipart': 'multipart',
}

def _missing_requirements(requirements_file):
    missing = []
    for raw in requirements_file.read_text(encoding='utf-8').splitlines():
        name = raw.strip()
        if not name or name.startswith('#'):
            continue
        # Strip extras like [standard] and version pins
        base_name = name.split('[')[0].split('=')[0].split('>')[0].split('<')[0].split('~')[0].strip()
        if base_name not in _REQUIREMENT_MODULES:
            # Unknown package (not tracked here) — skip; pip handles it in build step
            continue
        try:
            importlib.metadata.version(base_name)
            spec = importlib.util.find_spec(_REQUIREMENT_MODULES[base_name])
        except (importlib.metadata.PackageNotFoundError, ImportError, ModuleNotFoundError, ValueError):
            spec = None
        if spec is None:
            missing.append(base_name)
    return missing


def ensure_requirements():
    requirements_file = ROOT / 'requirements.txt'
    if not requirements_file.exists():
        return
    missing = _missing_requirements(requirements_file)
    if not missing:
        return
    print('  Missing requirements: ' + ', '.join(missing), flush=True)
    print('  Installing requirements for this Python interpreter...', flush=True)
    pip_bootstrap = ("import google_dns, runpy; google_dns.install(); "
                     "runpy.run_module('pip', run_name='__main__')")
    subprocess.run([sys.executable, '-c', pip_bootstrap, 'install', '--proxy=',
                    '-r', str(requirements_file)], cwd=str(ROOT), check=True)
    importlib.invalidate_caches()
    remaining = _missing_requirements(requirements_file)
    if remaining:
        raise RuntimeError('Requirements still unavailable after installation: ' + ', '.join(remaining))
    print('  Requirements installed. Starting MIDxCYBERZONE...', flush=True)


# ==========================================
# 🔧 GOOGLE DNS INSTALL (only when run directly)
# ==========================================
if __name__ == '__main__':
    from google_dns import install as _install_google_dns
    _install_google_dns()
    try:
        ensure_requirements()
        _install_google_dns()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'  Could not install/check requirements: {exc}', file=sys.stderr)
        print('  Install pip and check your internet connection, then retry.', file=sys.stderr)
        sys.exit(1)


# ==========================================
# 💻 ORIGINAL BOT CODE (UNTOUCHED)
# ==========================================
from shared_accounts import load_accounts
import nggl_core as nggl
from rank_config import MATCH_MODE, MODE_LABEL, WORKER_FILE, require_mode
from br_lifecycle import next_br_requeue_delay
from br_match_deadline import BR_MATCH_FALLBACK_EXIT_CODE

BANNER_DEVELOPERS = ("@def_rusherexe", "@LONECODEX_OFFICIAL", "@Mid2n")
_BANNER_GLYPHS = {
    'Y': ('*   *', ' * * ', '  *  ', '  *  ', '  *  '),
    'A': (' *** ', '*   *', '*****', '*   *', '*   *'),
    'S': (' ****', '*    ', ' *** ', '    *', '**** '),
    'H': ('*   *', '*   *', '*****', '*   *', '*   *'),
    'I': ('*****', '  *  ', '  *  ', '  *  ', '*****'),
    'D': ('**** ', '*   *', '*   *', '*   *', '**** '),
    'x': ('*   *', ' * * ', '  *  ', ' * * ', '*   *'),
    'C': (' ****', '*    ', '*    ', '*    ', ' ****'),
    'B': ('**** ', '*   *', '**** ', '*   *', '**** '),
    'E': ('*****', '*    ', '**** ', '*    ', '*****'),
    'R': ('**** ', '*   *', '**** ', '*  * ', '*   *'),
    'Z': ('*****', '   * ', '  *  ', ' *   ', '*****'),
    'O': (' *** ', '*   *', '*   *', '*   *', ' *** '),
    'N': ('*   *', '**  *', '* * *', '*  **', '*   *'),
}


def banner():
    width = max(58, min(78, shutil.get_terminal_size(fallback=(70, 24)).columns))
    rule = "✦ " + "─" * (width - 6) + " ✦"
    def centered(value):
        print(value.center(width))
    print()
    print(rule)
    art = (
        "██╗   ██╗ █████╗ ███████╗██╗  ██╗",
        "╚██╗ ██╔╝██╔══██╗██╔════╝██║  ██║",
        " ╚████╔╝ ███████║███████╗███████║",
        "  ╚██╔╝  ██╔══██║╚════██║██╔══██║",
        "   ██║   ██║  ██║███████║██║  ██║",
        "   ╚═╝   ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝",
    )
    for line in art:
        centered(line)
    centered("💀  𝒀𝑨𝑺𝑯  ×  𝑷𝑹𝑶  💀")
    centered("👑  PREMIUM EDITION  👑")
    print()
    centered("♥️  BR RANK SQUAD CONTROL PANEL  ♥️")
    centered("💫  𝑺𝑸𝑼𝑨𝑫  𝑪𝑶𝑵𝑻𝑹𝑶𝑳  💫")
    print(rule)
    print()
    centered("👨‍💻 Developer : @YASHBHAIx")
    centered("📢 Channel : @YASHBHAIx1")
    centered("🟢 Status : ONLINE  |  💎 Version : PREMIUM")
    print()
    print(rule)
    print()
    for item in (
        "💀  [ 1 ]  Generate Guest Accounts",
        "♥️  [ 2 ]  Join Guild Manually",
        "💫  [ 3 ]  Start BR RANK Matches",
        "👑  [ 4 ]  Show Saved Accounts",
        "❌  [ 0 ]  Exit",
    ):
        centered(item)
    print()
    print(rule)
    print()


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
    if not identity:
        raise ValueError('Account has no stable identity for device rotation')
    return hashlib.sha256(identity.encode()).hexdigest()

def _load_rotation():
    if not DEVICE_ROTATION_FILE.exists(): return {}
    data = json.loads(DEVICE_ROTATION_FILE.read_text(encoding='utf-8'))
    if not isinstance(data, dict): raise ValueError('Invalid device rotation file')
    return data

def _save_rotation(data):
    tmp = DEVICE_ROTATION_FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2), encoding='utf-8')
    os.replace(tmp, DEVICE_ROTATION_FILE)

def match_device(rec):
    state = _load_rotation(); key = _rotation_key(rec)
    entry = state.get(key)
    changed = False
    if not entry or not entry.get('device_id'):
        entry = {'device_id': 'Google|' + str(uuid.uuid4())}
        state[key] = entry
        changed = True
    if not entry.get('profile_id'):
        entry['profile_id'] = random.choice(tuple(PROFILES))
        changed = True
    if not entry.get('reported_ip'):
        entry['reported_ip'] = DEFAULT_REPORTED_IP
        changed = True
    if entry['profile_id'] not in PROFILES:
        raise ValueError('Unknown stored device profile; restore device_rotation.json or check profiles')
    if changed: _save_rotation(state)
    return entry['device_id']

def match_profile(rec):
    state = _load_rotation()
    return PROFILES[state[_rotation_key(rec)]['profile_id']]

def match_reported_ip(rec):
    return _load_rotation()[_rotation_key(rec)]['reported_ip']


class LoginFailure(RuntimeError):
    pass


async def login(rec, device_id=None, device_profile=None, reported_ip=None, force_fresh=False):
    region=(rec.get('region') or 'IND').upper()
    if rec.get('uid') and (rec.get('pass') or rec.get('password')):
        if device_id is None and device_profile is None and reported_ip is None and not force_fresh:
            ad=await nggl.process_account_uid_pass(str(rec['uid']),rec.get('pass') or rec.get('password'),region)
        else:
            ad=await nggl.process_account_uid_pass(str(rec['uid']),rec.get('pass') or rec.get('password'),region,device_id=device_id,device_profile=device_profile,reported_ip=reported_ip,force_fresh=force_fresh)
    elif rec.get('access_token'):
        if device_id is None and device_profile is None and reported_ip is None and not force_fresh:
            ad=await nggl.process_account_token(rec['access_token'],region)
        else:
            ad=await nggl.process_account_token(rec['access_token'],region,device_id=device_id,device_profile=device_profile,reported_ip=reported_ip,force_fresh=force_fresh)
    else:
        raise ValueError('Account needs guest UID and password or access token')
    if not ad:
        raise LoginFailure('NGGL login failed; check the stage and HTTP status above')
    return ad


def bridge_data(ad):
    def keyhex(name):
        k=ad.get(name)
        if isinstance(k,(bytes,bytearray)): return bytes(k).hex()
        if isinstance(k,str): return k
        raise ValueError(f'NGGL login did not return {name}')
    data = {'uid':str(ad.get('uid','')), 'account_id':ad['account_id'],
            'open_id':ad.get('open_id',''), 'access_token':ad.get('access_token',''),
            'token':ad['token'], 'server_time':ad['server_time'],
            'aes_key_hex':keyhex('aes_ak'), 'aes_iv_hex':keyhex('iv_i'),
            'functional_addrs':ad['functional_addrs'],
            'informational_addrs':ad.get('informational_addrs',''),
            'region':ad.get('region','IND'), 'nickname':ad.get('nickname','?'),
            'clan_id':ad.get('clan_id',0), 'clan_compiled_data':ad.get('clan_compiled_data',''),
            'client_version':ad.get('client_version',''),
            'release_version':ad.get('release_version',''), 'server_url':ad.get('server_url','')}
    if ad.get('br_rank_loading') is not None:
        data['br_rank_loading'] = ad['br_rank_loading']
    return data


async def join_guild():
    selected=select_accounts()
    if not selected: return
    guild=input('  Guild ID: ').strip()
    if not guild.isdigit():
        print('  Invalid guild ID.')
        return
    print('  Sending manual join requests; a successful HTTP response is not proof of membership.')
    for rec in selected:
        try:
            ad=await login(rec)
            ok=await nggl.join_clan(ad['token'],guild)
            print(f"  {rec.get('name') or rec['uid']}: {'request accepted' if ok else 'not confirmed'}")
        except Exception as exc:
            print(f"  {rec.get('name') or rec['uid']}: {type(exc).__name__}")


async def _await_cleanup_safely(coro):
    task = _create_task(coro)
    interrupted = False
    while not task.done():
        try:
            await _shield(task)
        except asyncio.CancelledError:
            interrupted = True
    result = task.result()
    if interrupted:
        raise asyncio.CancelledError
    return result


async def _relay_worker_output(reader, squad_no):
    pending = b''
    while True:
        chunk = await reader.read(4096)
        if not chunk:
            break
        pending += chunk
        while b'\n' in pending:
            line, pending = pending.split(b'\n', 1)
            print(f'  [Squad {squad_no}] ' + line.decode('utf-8', errors='replace').rstrip('\r'), flush=True)
        if len(pending) >= 8192:
            print(f'  [Squad {squad_no}] ' + pending.decode('utf-8', errors='replace'), flush=True)
            pending = b''
    if pending:
        print(f'  [Squad {squad_no}] ' + pending.decode('utf-8', errors='replace').rstrip('\r'), flush=True)


async def _stop_worker(proc, relay, isolated_session):
    try:
        if proc.stdin is not None:
            proc.stdin.close()
    except (OSError, RuntimeError):
        pass
    if proc.returncode is None:
        try:
            if isolated_session:
                proc.send_signal(signal.SIGINT)
            else:
                proc.terminate()
        except ProcessLookupError:
            pass
        try:
            await asyncio.wait_for(proc.wait(), 8)
        except asyncio.TimeoutError:
            if proc.returncode is None:
                try:
                    proc.terminate()
                except ProcessLookupError:
                    pass
            try:
                await asyncio.wait_for(proc.wait(), 3)
            except asyncio.TimeoutError:
                if proc.returncode is None:
                    try:
                        proc.kill()
                    except ProcessLookupError:
                        pass
                await proc.wait()
    if relay is not None:
        try:
            await asyncio.wait_for(_gather(relay, return_exceptions=True), 2)
        except asyncio.TimeoutError:
            relay.cancel()
            await _gather(relay, return_exceptions=True)


async def launch_worker(data, match_mode=MATCH_MODE, *, squad_no=None):
    match_mode = require_mode(match_mode)
    if squad_no is not None and (type(squad_no) is not int or not 1 <= squad_no <= 1000000):
        raise ValueError('Invalid squad number')
    payload = {'accounts': data, 'match_mode': match_mode}
    spawn = {'cwd': str(ROOT), 'stdin': asyncio.subprocess.PIPE}
    if squad_no is not None:
        payload['squad_no'] = squad_no
        spawn.update(stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    isolated_session = os.name == 'posix'
    if isolated_session:
        spawn['start_new_session'] = True
    spawn_task = _create_task(asyncio.create_subprocess_exec(
        sys.executable, '-u', str(ROOT / WORKER_FILE), **spawn))
    try:
        proc = await _shield(spawn_task)
    except BaseException:
        async def stop_if_spawned():
            try:
                child = await spawn_task
            except BaseException:
                return
            output = _create_task(_relay_worker_output(child.stdout, squad_no)) if squad_no is not None else None
            await _stop_worker(child, output, isolated_session)
        await _await_cleanup_safely(stop_if_spawned())
        raise
    relay = None
    try:
        if squad_no is not None:
            relay = _create_task(_relay_worker_output(proc.stdout, squad_no))
        proc.stdin.write((json.dumps(payload) + '\n').encode())
        await proc.stdin.drain()
        proc.stdin.close()
        await proc.stdin.wait_closed()
        code = await proc.wait()
        if relay is not None:
            await relay
        return code
    except BaseException:
        await _await_cleanup_safely(_stop_worker(proc, relay, isolated_session))
        raise


REQUEUE_MIN_DELAY = 1.0
REQUEUE_MAX_DELAY = 15.0
FAILED_RETRY_DELAY = 5.0

def next_requeue_delay(rng=random, match_mode=MATCH_MODE):
    require_mode(match_mode)
    return next_br_requeue_delay(rng)

def split_squads(accounts):
    return [accounts[i:i + 4] for i in range(0, len(accounts), 4)]

def _record_identity_keys(record):
    keys = set()
    for field in ('uid', 'open_id', 'ingame_id'):
        value = str(record.get(field) or '').strip()
        if value and value != '0':
            if field in ('uid', 'ingame_id') and value.isascii() and value.isdigit():
                value = value.lstrip('0') or '0'
            keys.add((field, value))
    token = record.get('access_token')
    if isinstance(token, str) and token:
        keys.add(('access_token_sha256', hashlib.sha256(token.encode('utf-8')).digest()))
    return keys

def _plan_parallel_squads(accounts):
    plans, claimed = [], set()
    for number, squad in enumerate(split_squads(accounts), 1):
        if len(squad) < 2:
            print(f'  [Squad {number}] Only one saved account remains; skipping this squad (minimum is two).')
            continue
        if any(not isinstance(rec, dict) for rec in squad):
            print(f'  [Squad {number}] Invalid account record in this fixed group; skipping this squad.')
            continue
        regions = {str(rec.get('region') or 'IND').strip().upper() for rec in squad}
        if len(regions) != 1 or not next(iter(regions)):
            print(f'  [Squad {number}] Saved account regions differ or are missing; skipping this squad.')
            continue
        local = set()
        duplicate = False
        for rec in squad:
            keys = _record_identity_keys(rec)
            if keys & (local | claimed):
                duplicate = True
            local.update(keys)
        if duplicate:
            print(f'  [Squad {number}] Duplicate account identity detected; skipping this squad to avoid concurrent reuse.')
            continue
        claimed.update(local)
        plans.append((number, squad))
    return plans


class _SquadReservations:
    def __init__(self):
        self.owners = {}

    def claim(self, squad_no, rows):
        ids = []
        for row in rows:
            raw = row.get('account_id')
            if isinstance(raw, bool) or not isinstance(raw, (int, str)):
                return False
            text = str(raw)
            if not text.isascii() or not text.isdigit() or len(text) > 20:
                return False
            value = int(text)
            if not 0 < value < (1 << 64):
                return False
            ids.append(value)
        if len(ids) != len(set(ids)):
            return False
        if any(uid in self.owners and self.owners[uid] != squad_no for uid in ids):
            return False
        for uid in ids:
            self.owners[uid] = squad_no
        return True

    def release(self, squad_no):
        for uid, owner in tuple(self.owners.items()):
            if owner == squad_no:
                del self.owners[uid]


async def _run_parallel_squad(number, squad, rounds, match_mode, reservations):
    label = f'[Squad {number}]'
    try:
        for round_no in range(1, rounds + 1):
            refreshed_after_cache_failure = False
            force_fresh_next = False
            attempt_no = 0
            while True:
                attempt_no += 1
                print(f'\n  {label} === Round {round_no}/{rounds}, match attempt {attempt_no} ({len(squad)} accounts) ===')
                used_cache = False
                force_this_attempt = force_fresh_next
                force_fresh_next = False
                authenticated = []
                for member_no, rec in enumerate(squad, 1):
                    print(f'  {label} [LOGIN] Member {member_no}/{len(squad)}: ' +
                          ('refreshing session...' if force_this_attempt else 'checking session cache...'))
                    try:
                        ad = await login(rec, force_fresh=True) if force_this_attempt else await login(rec)
                        used_cache = used_cache or bool(ad.get('_cache_hit'))
                        authenticated.append(bridge_data(ad))
                    except asyncio.CancelledError:
                        raise
                    except Exception as exc:
                        print(f'  {label} Login failed for member {member_no} ({type(exc).__name__}); '
                              'skipping this squad. A login error does not by itself prove a ban.')
                        return 'skipped'
                confirmed_regions = {str(a.get('region') or '').strip().upper() for a in authenticated}
                if len(confirmed_regions) != 1 or not next(iter(confirmed_regions)):
                    print(f'  {label} Logged-in account regions differ or are missing; skipping this squad.')
                    return 'skipped'
                if not reservations.claim(number, authenticated):
                    print(f'  {label} Duplicate or invalid in-game account identity; skipping this squad.')
                    return 'skipped'
                try:
                    code = await launch_worker(authenticated, match_mode=match_mode, squad_no=number)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    print(f'  {label} Worker attempt failed ({type(exc).__name__}).')
                    code = 1
                if code == 0:
                    break
                if code == BR_MATCH_FALLBACK_EXIT_CODE:
                    print(f'  {label} BR fallback: requeueing this same squad now; server end was not confirmed.')
                    continue
                if code == 130:
                    print(f'  {label} Worker stopped; this squad will not retry.')
                    return 'skipped'
                if used_cache and not refreshed_after_cache_failure:
                    force_fresh_next = True
                    refreshed_after_cache_failure = True
                    print(f'  {label} Cached session may have been rejected; retrying once with fresh login.')
                print(f'  {label} Match attempt did not complete; retrying the same squad in 5 seconds. '
                      'Server match end may be unconfirmed.')
                await asyncio.sleep(FAILED_RETRY_DELAY)
            if round_no < rounds:
                delay = next_requeue_delay(match_mode=match_mode)
                print(f'  {label} Next round begins after {delay:.1f} seconds and local cleanup.')
                await asyncio.sleep(delay)
        print(f'  {label} Requested rounds finished.')
        return 'completed'
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        print(f'  {label} Unexpected error ({type(exc).__name__}); stopping only this squad.')
        return 'skipped'
    finally:
        reservations.release(number)


async def start_matches(match_mode=MATCH_MODE):
    match_mode = require_mode(match_mode)
    accounts = load_accounts(str(ROOT / 'account.json'), preserve_slots=True)
    plans = _plan_parallel_squads(accounts)
    if not plans:
        print('  No eligible squads: each fixed group needs at least two unique accounts in the same region.')
        return
    try:
        rounds = int(input('  Matches per squad (1–10000): ').strip())
        if not 1 <= rounds <= 10000:
            raise ValueError
    except ValueError:
        print('  Invalid match count.')
        return
    print(f'  Selected {MODE_LABEL} squad match mode.')
    print('  Requesting game mode 1 / ranked match type 2; classic assignments will not be joined.')
    print(f'  Starting {len(plans)} independent squad(s) in parallel, using {sum(len(s) for _, s in plans)} saved accounts.')
    print('  Groups follow account.json order; each squad checks its first member first. Stop all with Ctrl+C.')
    print('  A failed account login skips only its own squad; a login failure does not prove a ban.')
    print('  Matched self death stops movement; all controlled members must be inactive before local cleanup.')
    print('  BR movement only: no active-skill casts or automatic firing; saved loadout left unchanged.')
    print('  Each squad gets a fresh 11 minutes 30 seconds after all its match assignments; an active match may be interrupted.')
    reservations = _SquadReservations()
    tasks = [_create_task(_run_parallel_squad(number, squad, rounds, match_mode, reservations))
             for number, squad in plans]
    try:
        outcomes = await _gather(*tasks)
    except BaseException:
        for task in tasks:
            if not task.done() and not task.cancelling():
                task.cancel()
        async def drain():
            await _gather(*tasks, return_exceptions=True)
        await _await_cleanup_safely(drain())
        raise
    completed = sum(outcome == 'completed' for outcome in outcomes)
    print(f'  Parallel BR run finished: {completed} squad(s) completed requested rounds; '
          f'{len(plans) - completed} squad(s) skipped or stopped.')


async def main():
    try:
        while True:
            banner()
            try: choice=input('💫 Select Option ♥️  »  ').strip()
            except EOFError: break
            if choice=='0': break
            if choice=='1':
                subprocess.run([sys.executable,str(ROOT/'generate_accounts.py')],cwd=str(ROOT),check=False)
            elif choice=='2': await join_guild()
            elif choice=='3':
                await start_matches()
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

    web_thread = threading.Thread(target=start_web_server, daemon=True)
    web_thread.start()

    port = int(os.environ.get("PORT", 8000))
    print("\n" + "="*50)
    print("🌐 WEB UI STARTED SUCCESSFULLY!")
    print(f"👉 Open in Browser: http://localhost:{port}")
    print("="*50 + "\n")

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('\n  Stopped.')