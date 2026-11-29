import os
import requests
import socket
import dns.resolver
import hashlib
from flask import Flask, request, jsonify, send_from_directory
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# 1. OSINT
@app.route('/api/osint', methods=['POST'])
def osint():
    username = request.json.get('username', '').strip()
    sites = {
        "GitHub": f"https://github.com/{username}",
        "Instagram": f"https://instagram.com/{username}",
        "TikTok": f"https://tiktok.com/@{username}",
        "Twitter/X": f"https://twitter.com/{username}",
        "Reddit": f"https://reddit.com/user/{username}",
        "Pinterest": f"https://pinterest.com/{username}",
        "Snapchat": f"https://snapchat.com/add/{username}"
    }
    results = {}
    def check(name, url):
        try:
            r = requests.get(url, timeout=5, headers={'User-Agent': 'Mozilla/5.0'})
            results[name] = "✅ موجود" if r.status_code == 200 else "❌ غير موجود"
        except:
            results[name] = "⚠️ خطأ"

    with ThreadPoolExecutor(max_workers=7) as ex:
        for n, u in sites.items():
            ex.submit(check, n, u)
    return jsonify({"username": username, "results": results})

# 2. IP Info
@app.route('/api/ip', methods=['POST'])
def ip_info():
    ip = request.json.get('ip', '').strip()
    try:
        r = requests.get(f"http://ip-api.com/json/{ip}").json()
        if r.get('status') == 'success':
            return jsonify(r)
        return jsonify({"error": "IP غير صالح"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 3. Port Scanner
@app.route('/api/ports', methods=['POST'])
def port_scan():
    target = request.json.get('target', '').strip()
    ports = [21, 22, 23, 80, 443, 8080, 3306, 5432, 25565, 9090]
    open_ports = []
    def check(port):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        if s.connect_ex((target, port)) == 0:
            open_ports.append(port)
        s.close()

    with ThreadPoolExecutor(max_workers=10) as ex:
        for p in ports:
            ex.submit(check, p)
    return jsonify({"target": target, "open_ports": sorted(open_ports)})

# 4. Discord Token
@app.route('/api/discord', methods=['POST'])
def discord():
    token = request.json.get('token')
    r = requests.get("https://discord.com/api/v9/users/@me", headers={"Authorization": token})
    if r.status_code == 200:
        return jsonify(r.json())
    return jsonify({"error": "توكن غير صالح"}), 400

# 5. DNS Lookup
@app.route('/api/dns', methods=['POST'])
def dns_lookup():
    domain = request.json.get('domain', '').strip()
    try:
        records = {}
        for record_type in ['A', 'MX', 'TXT', 'NS']:
            try:
                answers = dns.resolver.resolve(domain, record_type)
                records[record_type] = [str(rdata) for rdata in answers]
            except:
                records[record_type] = []
        return jsonify({"domain": domain, "records": records})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 6. Hash Generator
@app.route('/api/hash', methods=['POST'])
def hash_gen():
    text = request.json.get('text', '').encode('utf-8')
    return jsonify({
        "MD5": hashlib.md5(text).hexdigest(),
        "SHA1": hashlib.sha1(text).hexdigest(),
        "SHA256": hashlib.sha256(text).hexdigest()
    })

# 7. Header Grabber
@app.route('/api/headers', methods=['POST'])
def headers():
    url = request.json.get('url', '').strip()
    if not url.startswith('http'): url = 'http://' + url
    try:
        r = requests.head(url, timeout=5, allow_redirects=True)
        return jsonify(dict(r.headers))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))