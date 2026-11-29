import os
import requests
import socket
from flask import Flask, request, jsonify, send_from_directory
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# ==========================================
# 1. أداة فحص توكن ديسكورد
# ==========================================
@app.route('/api/discord', methods=['POST'])
def discord_check():
    token = request.json.get('token')
    if not token:
        return jsonify({"error": "Token required"}), 400
    
    headers = {"Authorization": token}
    r = requests.get("https://discord.com/api/v9/users/@me", headers=headers)
    
    if r.status_code == 200:
        data = r.json()
        return jsonify({
            "status": "Valid",
            "username": f"{data.get('username')}#{data.get('discriminator')}",
            "id": data.get('id'),
            "email": data.get('email', 'Hidden'),
            "phone": data.get('phone', 'Hidden')
        })
    else:
        return jsonify({"status": "Invalid or Locked"}), 400

# ==========================================
# 2. أداة البحث عن اليوزرنيم (OSINT)
# ==========================================
@app.route('/api/osint', methods=['POST'])
def osint_search():
    username = request.json.get('username', '').strip()
    if not username:
        return jsonify({"error": "Username required"}), 400

    sites = {
        "GitHub": f"https://github.com/{username}",
        "Instagram": f"https://instagram.com/{username}",
        "TikTok": f"https://tiktok.com/@{username}",
        "Twitter": f"https://twitter.com/{username}",
        "Pinterest": f"https://pinterest.com/{username}",
        "Reddit": f"https://reddit.com/user/{username}",
        "Snapchat": f"https://snapchat.com/add/{username}"
    }

    results = {}
    def check_site(name, url):
        try:
            r = requests.get(url, timeout=5, headers={'User-Agent': 'Mozilla/5.0'})
            if r.status_code == 200:
                results[name] = f"✅ موجود: {url}"
            else:
                results[name] = "❌ غير موجود"
        except:
            results[name] = "⚠️ خطأ في الفحص"

    with ThreadPoolExecutor(max_workers=7) as executor:
        for name, url in sites.items():
            executor.submit(check_site, name, url)

    return jsonify({"username": username, "results": results})

# ==========================================
# 3. أداة تتبع الـ IP
# ==========================================
@app.route('/api/ip', methods=['POST'])
def ip_track():
    ip = request.json.get('ip', '').strip()
    if not ip:
        return jsonify({"error": "IP required"}), 400
    
    try:
        # استخدام API مجاني لجلب معلومات الـ IP
        r = requests.get(f"http://ip-api.com/json/{ip}").json()
        if r.get('status') == 'success':
            return jsonify({
                "country": r.get('country'),
                "city": r.get('city'),
                "isp": r.get('isp'),
                "lat": r.get('lat'),
                "lon": r.get('lon'),
                "timezone": r.get('timezone')
            })
        else:
            return jsonify({"error": "IP not found or invalid"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ==========================================
# 4. أداة فحص البورتات
# ==========================================
@app.route('/api/ports', methods=['POST'])
def port_scan():
    target = request.json.get('target', '').strip()
    if not target:
        return jsonify({"error": "Target IP/Domain required"}), 400
    
    ports = [21, 22, 23, 80, 443, 8080, 3306, 5432, 25565, 9090]
    open_ports = []

    def check_port(port):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        if s.connect_ex((target, port)) == 0:
            open_ports.append(port)
        s.close()

    with ThreadPoolExecutor(max_workers=10) as executor:
        for port in ports:
            executor.submit(check_port, port)

    return jsonify({"target": target, "open_ports": sorted(open_ports)})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))