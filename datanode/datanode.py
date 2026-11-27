import os
from flask import Flask, request, send_file, jsonify

app = Flask(__name__)
STORAGE_DIR = "/app/storage"
os.makedirs(STORAGE_DIR, exist_ok=True)
NODE_ID = os.environ.get("NODE_ID", "unknown")

@app.route("/health", methods=["GET"])
def health():
    files = os.listdir(STORAGE_DIR)
    return jsonify({"status": "healthy", "node_id": NODE_ID, "file_count": len(files)}), 200

@app.route("/store/<filename>", methods=["POST"])
def store_file(filename):
    data = request.get_data()
    filepath = os.path.join(STORAGE_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(data)
    return jsonify({"message": f"Saved {filename} on {NODE_ID}"}), 201

@app.route("/retrieve/<filename>", methods=["GET"])
def retrieve_file(filename):
    filepath = os.path.join(STORAGE_DIR, filename)
    if not os.path.exists(filepath):
        return jsonify({"error": "File not found"}), 404
    return send_file(filepath, as_attachment=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)