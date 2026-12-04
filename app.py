import os
import sys
import io
import socket
import base64
import time
import json
import threading
from datetime import datetime
from threading import Lock
from queue import Queue, Empty

# Garante saída UTF-8 no Windows
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
from flask import Flask, render_template, request, jsonify, send_from_directory, Response
import pyautogui
import qrcode
import pyperclip
from PIL import Image

# Configuração de segurança do PyAutoGUI
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05

app = Flask(__name__)

# Diretório base para salvamento de evidências Shopee
BASE_EVIDENCE_DIR = os.path.join(os.getcwd(), 'evidencias_shopee')
os.makedirs(BASE_EVIDENCE_DIR, exist_ok=True)

# Históricos em memória para acompanhamento no PC
scan_history = []
media_history = []
history_lock = Lock()
typing_lock = Lock()

# Gerenciamento de Estações / Computadores Conectados
connected_clients = {}
client_queues = {}
clients_lock = Lock()

# Configuração da URL Pública / HTTPS (ex: Ngrok)
PUBLIC_URL = os.environ.get('PUBLIC_URL', 'https://alive-husky-moderately.ngrok-free.app').rstrip('/')

def get_local_ip():
    """Obtém o IP local da máquina na rede Wi-Fi/Ethernet."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        ip = s.getsockname()[0]
    except Exception:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            ip = '127.0.0.1'
    finally:
        s.close()
    return ip

def generate_qr_code_base64(url):
    """Gera um QR Code estilizado em formato Data URI Base64 a partir de uma URL."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=3,
    )
    qr.add_data(url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF")
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{img_str}"

def broadcast_event(event_data):
    """Transmite um evento em tempo real para todos os computadores/estações conectados."""
    now = time.time()
    with clients_lock:
        # Limpar clientes inativos há mais de 90 segundos
        expired_cids = [cid for cid, info in connected_clients.items() if now - info.get('last_seen', 0) > 90]
        for cid in expired_cids:
            connected_clients.pop(cid, None)
            client_queues.pop(cid, None)

        # Enfileirar para todos os clientes ativos
        for cid, q in list(client_queues.items()):
            try:
                q.put_nowait(event_data)
            except Exception:
                pass

def start_udp_discovery_service():
    """Inicia serviço UDP na porta 5005 para responder à auto-descoberta dos outros PCs na rede local."""
    def listener():
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('', 5005))
            while True:
                data, addr = sock.recvfrom(1024)
                if b"SCAN_HUB_DISCOVER" in data:
                    local_ip = get_local_ip()
                    resp = json.dumps({
                        "server": "Shopee Hub",
                        "ip": local_ip,
                        "port": 5000,
                        "url": f"http://{local_ip}:5000"
                    }).encode('utf-8')
                    sock.sendto(resp, addr)
        except Exception as e:
            # Ignora se porta estiver em uso ou bloqueada por firewall
            pass

    t = threading.Thread(target=listener, daemon=True)
    t.start()

# Inicia thread UDP em segundo plano
start_udp_discovery_service()

@app.route('/')
def index():
    local_ip = get_local_ip()
    port = 5000
    local_url = f"http://{local_ip}:{port}"
    station_url = f"http://{local_ip}:{port}/estacao"
    
    custom_url = request.args.get('url', '').strip()
    if custom_url:
        mobile_url = custom_url
    elif request.headers.get('X-Forwarded-Host'):
        proto = request.headers.get('X-Forwarded-Proto', 'https')
        host = request.headers.get('X-Forwarded-Host')
        mobile_url = f"{proto}://{host}"
    elif PUBLIC_URL:
        mobile_url = PUBLIC_URL
    else:
        mobile_url = local_url

    qr_code_b64 = generate_qr_code_base64(mobile_url)
    
    return render_template(
        'index.html',
        local_ip=local_ip,
        port=port,
        local_url=local_url,
        station_url=station_url,
        mobile_url=mobile_url,
        public_url=PUBLIC_URL,
        qr_code_b64=qr_code_b64
    )

@app.route('/estacao')
def estacao():
    """Página de Estação de Trabalho para qualquer PC secundário abrir no navegador."""
    local_ip = get_local_ip()
    port = 5000
    return render_template('estacao.html', local_ip=local_ip, port=port)

@app.route('/api/scan', methods=['POST'])
def handle_scan():
    """Endpoint para receber o código escaneado pelo celular e transmitir para todos os PCs."""
    data = request.get_json() or {}
    code = data.get('code', '').strip()
    
    if not code:
        return jsonify({'status': 'error', 'message': 'Código não fornecido'}), 400

    timestamp = datetime.now().strftime("%H:%M:%S")
    client_ip = request.remote_addr

    # 1. Digitar no PC Local onde o servidor está rodando
    try:
        with typing_lock:
            pyautogui.write(code, interval=0.01)
            pyautogui.press('enter')
    except Exception as e:
        print(f"Aviso digitação local: {e}")

    # 2. Transmitir em tempo real (Broadcast simultâneo) para TODOS os outros computadores conectados
    event_payload = {
        'type': 'scan',
        'code': code,
        'timestamp': timestamp,
        'origin': client_ip
    }
    broadcast_event(event_payload)

    # 3. Registrar no histórico geral
    with history_lock:
        scan_history.insert(0, {
            'code': code,
            'timestamp': timestamp,
            'client_ip': client_ip
        })
        if len(scan_history) > 50:
            scan_history.pop()

    return jsonify({
        'status': 'success',
        'message': f'Código "{code}" transmitido para todos os computadores!',
        'code': code,
        'timestamp': timestamp
    })

@app.route('/api/upload-midia', methods=['POST'])
def upload_midia():
    """Endpoint para receber mídias (fotos/vídeos) de provas e transmitir para todos os PCs."""
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'Nenhum arquivo enviado'}), 400
    
    file = request.files['file']
    media_type = request.form.get('type', 'FOTO').upper() # FOTO ou VIDEO
    
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'Nome de arquivo inválido'}), 400

    try:
        today_str = datetime.now().strftime("%Y-%m-%d")
        day_dir = os.path.join(BASE_EVIDENCE_DIR, today_str)
        os.makedirs(day_dir, exist_ok=True)

        now_time = datetime.now().strftime("%H%M%S")
        original_ext = os.path.splitext(file.filename)[1].lower()
        if not original_ext:
            original_ext = '.jpg' if media_type == 'FOTO' else '.mp4'
            
        filename = f"PROVA_{now_time}_{media_type}{original_ext}"
        filepath = os.path.join(day_dir, filename)
        
        file.save(filepath)
        
        abs_filepath = os.path.abspath(filepath)
        file_size_bytes = os.path.getsize(filepath)
        file_size_mb = round(file_size_bytes / (1024 * 1024), 2)
        media_url = f"/evidencias/{today_str}/{filename}"

        # Copiar para o clipboard local do servidor
        try:
            pyperclip.copy(abs_filepath)
            clipboard_status = True
        except Exception:
            clipboard_status = False

        timestamp = datetime.now().strftime("%H:%M:%S")

        # Transmitir a mídia para todos os outros computadores conectados
        broadcast_event({
            'type': 'media',
            'filename': filename,
            'filepath': abs_filepath,
            'url': media_url,
            'media_type': media_type,
            'size_mb': file_size_mb,
            'timestamp': timestamp
        })

        with history_lock:
            media_history.insert(0, {
                'filename': filename,
                'filepath': abs_filepath,
                'relative_path': f"{today_str}/{filename}",
                'media_type': media_type,
                'size_mb': file_size_mb,
                'timestamp': timestamp,
                'clipboard_copied': clipboard_status
            })
            if len(media_history) > 50:
                media_history.pop()

        return jsonify({
            'status': 'success',
            'message': f'Mídia "{filename}" salva e transmitida com sucesso!',
            'filename': filename,
            'filepath': abs_filepath,
            'size_mb': file_size_mb,
            'media_type': media_type,
            'clipboard_copied': clipboard_status,
            'timestamp': timestamp
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Erro ao processar mídia: {str(e)}'
        }), 500

@app.route('/api/clients/register', methods=['POST'])
def register_client():
    """Registra uma estação ou computador cliente no servidor."""
    data = request.get_json() or {}
    client_name = data.get('name') or request.remote_addr
    client_type = data.get('type', 'agent')
    client_id = f"{client_type}_{int(time.time()*1000)}"
    
    with clients_lock:
        connected_clients[client_id] = {
            'id': client_id,
            'name': client_name,
            'type': client_type,
            'ip': request.remote_addr,
            'last_seen': time.time(),
            'connected_at': datetime.now().strftime("%H:%M:%S")
        }
        if client_id not in client_queues:
            client_queues[client_id] = Queue(maxsize=100)
            
    return jsonify({
        'status': 'success',
        'client_id': client_id,
        'name': client_name
    })

@app.route('/api/clients/ping', methods=['POST'])
def ping_client():
    """Mantém a estação ativa no servidor."""
    data = request.get_json() or {}
    client_id = data.get('client_id')
    with clients_lock:
        if client_id and client_id in connected_clients:
            connected_clients[client_id]['last_seen'] = time.time()
            return jsonify({'status': 'success'})
    return jsonify({'status': 'not_found'}), 404

@app.route('/api/clients', methods=['GET'])
def list_clients():
    """Lista todos os computadores conectados e ativos no servidor."""
    now = time.time()
    with clients_lock:
        expired = [cid for cid, c in connected_clients.items() if now - c.get('last_seen', 0) > 90]
        for cid in expired:
            connected_clients.pop(cid, None)
            client_queues.pop(cid, None)
            
        clients_list = list(connected_clients.values())
        
    return jsonify({
        'count': len(clients_list),
        'clients': clients_list
    })

@app.route('/api/clients/events')
def client_events():
    """Stream SSE em tempo real para os outros computadores receberem os eventos de leitura."""
    client_id = request.args.get('client_id') or f"client_{int(time.time()*1000)}"
    name = request.args.get('name') or request.remote_addr
    client_type = request.args.get('type') or 'web'

    q = Queue(maxsize=100)
    with clients_lock:
        client_queues[client_id] = q
        connected_clients[client_id] = {
            'id': client_id,
            'name': name,
            'type': client_type,
            'ip': request.remote_addr,
            'last_seen': time.time(),
            'connected_at': datetime.now().strftime("%H:%M:%S")
        }

    def event_stream():
        # Evento inicial de confirmação de conexão
        welcome = json.dumps({'type': 'connected', 'client_id': client_id, 'name': name})
        yield f"data: {welcome}\n\n"
        
        try:
            while True:
                try:
                    event_data = q.get(timeout=15)
                    yield f"data: {json.dumps(event_data)}\n\n"
                except Empty:
                    # Enviar ping periódico para manter conexão viva
                    ping_data = json.dumps({'type': 'ping', 'timestamp': time.time()})
                    yield f"data: {ping_data}\n\n"
                    with clients_lock:
                        if client_id in connected_clients:
                            connected_clients[client_id]['last_seen'] = time.time()
        except GeneratorExit:
            with clients_lock:
                client_queues.pop(client_id, None)
                connected_clients.pop(client_id, None)

    response = Response(event_stream(), mimetype='text/event-stream')
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['X-Accel-Buffering'] = 'no'
    return response

@app.route('/api/clients/poll')
def client_poll():
    """Modo alternativo de recepção via polling."""
    client_id = request.args.get('client_id')
    if not client_id:
        return jsonify({'status': 'error', 'message': 'client_id obrigatorio'}), 400
    
    with clients_lock:
        if client_id in connected_clients:
            connected_clients[client_id]['last_seen'] = time.time()
        q = client_queues.get(client_id)
        if not q:
            q = Queue(maxsize=100)
            client_queues[client_id] = q
            connected_clients[client_id] = {
                'id': client_id,
                'name': request.args.get('name', 'Estação'),
                'type': request.args.get('type', 'agent'),
                'ip': request.remote_addr,
                'last_seen': time.time(),
                'connected_at': datetime.now().strftime("%H:%M:%S")
            }

    events = []
    try:
        while not q.empty() and len(events) < 10:
            events.append(q.get_nowait())
    except Exception:
        pass
        
    return jsonify({'events': events})

@app.route('/api/test-broadcast', methods=['POST'])
def test_broadcast():
    """Dispara um código de teste de barras para todos os computadores testarem a recepção."""
    data = request.get_json() or {}
    test_code = data.get('code', '789123456789')
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    event_payload = {
        'type': 'scan',
        'code': test_code,
        'timestamp': timestamp,
        'origin': f"Teste Servidor ({request.remote_addr})"
    }
    broadcast_event(event_payload)
    return jsonify({
        'status': 'success',
        'message': f'Código de teste "{test_code}" enviado a todos os computadores!'
    })

@app.route('/download/cliente-pc')
def download_cliente_pc():
    """Permite que os outros computadores baixem cliente_pc.py direto pelo navegador."""
    return send_from_directory(os.getcwd(), 'cliente_pc.py', as_attachment=True)

@app.route('/download/cliente-bat')
def download_cliente_bat():
    """Permite que os outros computadores baixem iniciar_cliente.bat direto pelo navegador."""
    return send_from_directory(os.getcwd(), 'iniciar_cliente.bat', as_attachment=True)

@app.route('/api/history', methods=['GET'])
def get_history():
    """Retorna o histórico recente de leituras e mídias enviadas."""
    with history_lock:
        return jsonify({
            'history': scan_history,
            'media_history': media_history
        })

@app.route('/api/clear_history', methods=['POST'])
def clear_history():
    """Limpa os históricos de leituras e mídias."""
    with history_lock:
        scan_history.clear()
        media_history.clear()
    return jsonify({'status': 'success', 'message': 'Histórico limpo'})

@app.route('/evidencias/<path:filename>')
def serve_evidence(filename):
    """Serve os arquivos de mídia gravados para visualização/download no PC."""
    return send_from_directory(BASE_EVIDENCE_DIR, filename)

if __name__ == '__main__':
    local_ip = get_local_ip()
    print("=" * 75)
    print("🚀 CENTRAL OPERACIONAL DE E-COMMERCE MULTI-PC (SHOPEE HUB PRO)")
    print(f"📌 Acesse pelo Computador Principal: http://localhost:5000")
    print(f"💻 Estação Web para Outros PCs: http://{local_ip}:5000/estacao")
    print(f"📱 Acesse pelo Celular (HTTPS Ngrok): {PUBLIC_URL}")
    print(f"📱 Acesse pelo Celular (Wi-Fi Local): http://{local_ip}:5000")
    print(f"📂 Diretório de Evidências: {BASE_EVIDENCE_DIR}")
    print("=" * 75)
    
    app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)
