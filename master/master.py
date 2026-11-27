import os
import time
import threading
import requests
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, request, Response, jsonify, render_template_string

app = Flask(__name__)

# Daftar Data Node dari environment variable
DATANODES = os.environ.get("DATANODES", "http://datanode1:5000,http://datanode2:5000,http://datanode3:5000").split(",")
REPLICATION_FACTOR = 2

# Metadata & Status Node
node_status = {node: {"alive": True, "health_score": 100, "latency_ms": 0.0, "files": 0} for node in DATANODES}
file_registry = {}  # {filename: [node_url1, node_url2]}
healing_logs = []
lock = threading.Lock()

def check_health_and_heal():
    """Background thread untuk menghitung Health-Score & Self-Healing otomatis"""
    while True:
        for node in DATANODES:
            start = time.time()
            try:
                res = requests.get(f"{node}/health", timeout=1.5)
                latency = (time.time() - start) * 1000
                if res.status_code == 200:
                    data = res.json()
                    # Health score 100 dikurangi penalti latensi
                    score = max(10, min(100, int(100 - (latency * 0.5))))
                    with lock:
                        node_status[node] = {
                            "alive": True,
                            "health_score": score,
                            "latency_ms": round(latency, 2),
                            "files": data.get("file_count", 0)
                        }
                else:
                    raise Exception("Unhealthy status")
            except Exception:
                with lock:
                    was_alive = node_status[node]["alive"]
                    node_status[node]["alive"] = False
                    node_status[node]["health_score"] = 0
                    node_status[node]["latency_ms"] = -1
                    if was_alive:
                        healing_logs.append(f"[{time.strftime('%H:%M:%S')}] ALERT: {node} OFFLINE! Memulai Self-Healing...")

        # Proses Self-Healing: pastikan setiap file punya minimal 2 replika di node yang hidup
        with lock:
            alive_nodes = [n for n, st in node_status.items() if st["alive"]]
            if len(alive_nodes) >= REPLICATION_FACTOR:
                for fname, nodes in list(file_registry.items()):
                    valid_nodes = [n for n in nodes if n in alive_nodes]
                    if 0 < len(valid_nodes) < REPLICATION_FACTOR:
                        source_node = valid_nodes[0]
                        target_candidates = [n for n in alive_nodes if n not in valid_nodes]
                        if target_candidates:
                            target_node = target_candidates[0]
                            try:
                                file_data = requests.get(f"{source_node}/retrieve/{fname}", timeout=3).content
                                requests.post(f"{target_node}/store/{fname}", data=file_data, timeout=3)
                                valid_nodes.append(target_node)
                                file_registry[fname] = valid_nodes
                                healing_logs.append(f"[{time.strftime('%H:%M:%S')}] HEALED: '{fname}' direplikasi ulang ke {target_node}")
                            except Exception as e:
                                pass
        time.sleep(3)

@app.route("/")
def dashboard():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>AeroDFS Real-Time Monitor</title>
        <meta http-equiv="refresh" content="3">
        <style>
            body { font-family: Arial, sans-serif; margin: 30px; background: #0f172a; color: #f8fafc; }
            h1 { color: #38bdf8; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; background: #1e293b; }
            th, td { padding: 12px; border: 1px solid #334155; text-align: left; }
            th { background: #0284c7; }
            .online { color: #4ade80; font-weight: bold; }
            .offline { color: #f87171; font-weight: bold; }
            .log-box { background: #020617; padding: 15px; border-radius: 8px; margin-top: 20px; font-family: monospace; color: #fbbf24; }
        </style>
    </head>
    <body>
        <h1>🚀 AeroDFS - Distributed Storage Telemetry Dashboard</h1>
        <p>Total File Terdaftar: <b>{{ total_files }}</b> | Auto-refresh setiap 3 detik</p>
        <table>
            <tr><th>Data Node URL</th><th>Status</th><th>Health-Score (0-100)</th><th>Latency (ms)</th><th>Jumlah Chunk Tersimpan</th></tr>
            {% for node, info in nodes.items() %}
            <tr>
                <td>{{ node }}</td>
                <td class="{{ 'online' if info.alive else 'offline' }}">{{ 'ONLINE' if info.alive else 'OFFLINE' }}</td>
                <td>{{ info.health_score }} / 100</td>
                <td>{{ info.latency_ms if info.alive else 'TIMEOUT' }}</td>
                <td>{{ info.files }}</td>
            </tr>
            {% endfor %}
        </table>
        <h3>Log Self-Healing & Fault Recovery:</h3>
        <div class="log-box">
            {% for log in logs[-8:] %}<div>{{ log }}</div>{% else %}<div>Sistem stabil. Belum ada kegagalan node terdeteksi.</div>{% endfor %}
        </div>
    </body>
    </html>
    """
    with lock:
        return render_template_string(html, nodes=node_status, total_files=len(file_registry), logs=healing_logs)

@app.route("/upload/<filename>", methods=["POST"])
def upload(filename):
    data = request.get_data()
    with lock:
        # Urutkan node hidup berdasarkan Health-Score tertinggi
        alive_nodes = sorted(
            [n for n, st in node_status.items() if st["alive"]],
            key=lambda x: node_status[x]["health_score"],
            reverse=True
        )
    if len(alive_nodes) < REPLICATION_FACTOR:
        return jsonify({"error": "Not enough healthy datanodes"}), 503

    selected_nodes = alive_nodes[:REPLICATION_FACTOR]

    def send_to_node(node_url):
        r = requests.post(f"{node_url}/store/{filename}", data=data, timeout=5)
        return node_url if r.status_code == 201 else None

    # Upload paralel ke beberapa node sekaligus
    with ThreadPoolExecutor(max_workers=REPLICATION_FACTOR) as executor:
        results = list(executor.map(send_to_node, selected_nodes))

    stored_nodes = [r for r in results if r is not None]
    with lock:
        file_registry[filename] = stored_nodes

    return jsonify({"filename": filename, "replicated_to": stored_nodes}), 201

@app.route("/download/<filename>", methods=["GET"])
def download(filename):
    with lock:
        nodes = file_registry.get(filename, [])
        alive_nodes = [n for n in nodes if node_status.get(n, {}).get("alive")]

    if not alive_nodes:
        return jsonify({"error": "File unavailable or all replica nodes down"}), 404

    # Ambil dari node sehat pertama
    for node in alive_nodes:
        try:
            r = requests.get(f"{node}/retrieve/{filename}", timeout=5)
            if r.status_code == 200:
                return Response(r.content, mimetype="application/octet-stream")
        except Exception:
            continue
    return jsonify({"error": "Failed retrieving file"}), 500

if __name__ == "__main__":
    t = threading.Thread(target=check_health_and_heal, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=8000)