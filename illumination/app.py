from flask import Flask, render_template, request, jsonify
from datetime import datetime
import threading
import time
import random
import socket

app = Flask(__name__)

NUM_LIGHTS = 25
OFF_COLOR = "#334155"

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            hostname = socket.gethostname()
            ip = socket.gethostbyname(hostname)
            if not ip.startswith("127."):
                return ip
        except Exception:
            pass
    return "127.0.0.1"

state = {
    "mode": "basic",
    "lights": [OFF_COLOR] * NUM_LIGHTS,
    "logs": [],
    "game_index": 0,
    "game_cleared": False,
    "tirori_count": 0
}

COLOR_MAP = {
    "red": "#ef4444", "blue": "#3b82f6", "green": "#22c55e",
    "yellow": "#eab308", "purple": "#a855f7", "pink": "#ec4899",
    "orange": "#f97316", "cyan": "#06b6d4", "white": "#ffffff",
    "off": OFF_COLOR
}

DEMO_PALETTE = [
    "#ef4444", "#f97316", "#eab308", "#22c55e",
    "#06b6d4", "#3b82f6", "#a855f7", "#ec4899"
]

SPIRAL_ORDER = [
    0, 1, 2, 3, 4,
    9, 14, 19, 24,
    23, 22, 21, 20,
    15, 10, 5,
    6, 7, 8,
    13, 18, 17, 16,
    11, 12
]

GAMES = [
    {
        "clear_message": "ポテトが揚がりました！",
        "title": "第1問：ポテトを揚げよう！（12, 13, 14番を yellow に！）",
        "hint": "真ん中の3つ（12番, 13番, 14番）を黄色（yellow）にしてティロリを鳴らそう！",
        "target": {12: "#eab308", 13: "#eab308", 14: "#eab308"}
    },
    {
        "clear_message": "信号機が完成しました！",
        "title": "第2問：信号機を作ろう！（11番=青, 13番=黄, 15番=赤）",
        "hint": "11番を blue、13番を yellow、15番を red にしよう！",
        "target": {11: "#3b82f6", 13: "#eab308", 15: "#ef4444"}
    },
    {
        "clear_message": "スマイルマークが完成しました！",
        "title": "第3問：黄色いスマイルマークを描こう！",
        "hint": "目（7, 9番）と口（16, 20, 22, 23, 24番）を yellow にしよう！",
        "target": {
            7: "#eab308", 9: "#eab308",
            16: "#eab308", 20: "#eab308",
            22: "#eab308", 23: "#eab308", 24: "#eab308"
        }
    }
]

def demo_worker():
    step = 0
    while True:
        if state["mode"] == "demo":
            pattern = (step // 40) % 3
            if pattern == 0:
                for i in range(NUM_LIGHTS):
                    row, col = divmod(i, 5)
                    state["lights"][i] = DEMO_PALETTE[(row + col + step) % len(DEMO_PALETTE)]
            elif pattern == 1:
                local_step = step % (len(SPIRAL_ORDER) * 2)
                if local_step == 0:
                    state["lights"] = [OFF_COLOR] * NUM_LIGHTS
                idx = SPIRAL_ORDER[local_step % len(SPIRAL_ORDER)]
                if local_step < len(SPIRAL_ORDER):
                    state["lights"][idx] = DEMO_PALETTE[(step // 3) % len(DEMO_PALETTE)]
                else:
                    state["lights"][idx] = OFF_COLOR
            else:
                for _ in range(3):
                    pos = random.randint(0, NUM_LIGHTS - 1)
                    state["lights"][pos] = random.choice(DEMO_PALETTE + [OFF_COLOR])
            step += 1
        time.sleep(0.18)

threading.Thread(target=demo_worker, daemon=True).start()
def check_game_clear():
    if state["mode"] != "game":
        state["game_cleared"] = False
        return
    target = GAMES[state["game_index"]]["target"]
    for pos, expected_color in target.items():
        if state["lights"][pos - 1] != expected_color:
            state["game_cleared"] = False
            return
    if not state["game_cleared"]:
        state["tirori_count"] += 1
    state["game_cleared"] = True

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/monitor")
def monitor():
    join_url = f"http://{get_local_ip()}:5000"
    return render_template("monitor.html", join_url=join_url)

@app.route("/api/state", methods=["GET"])
def get_state():
    current_game = GAMES[state["game_index"]]
    return jsonify({
        "mode": state["mode"],
        "lights": state["lights"],
        "logs": state["logs"][:15],
        "tirori_count": state["tirori_count"],
        "game": {
            "title": current_game["title"],
            "hint": current_game["hint"],
            "clear_message": current_game["clear_message"],
            "target": current_game["target"],
            "cleared": state["game_cleared"]
        }
    })

@app.route("/api/light", methods=["POST"])
def set_light():
    data = request.get_json()
    pos = data.get("pos")
    color_name = str(data.get("color", "")).lower().strip()
    sender_ip = request.remote_addr

    if not isinstance(pos, int) or not (1 <= pos <= NUM_LIGHTS):
        return jsonify({"status": "error", "message": f"番号は 1?{NUM_LIGHTS} で指定してください。"}), 400
    if color_name not in COLOR_MAP:
        return jsonify({"status": "error", "message": f"「{color_name}」は使えません。"}), 400

    if state["mode"] == "demo":
        state["mode"] = "basic"

    state["lights"][pos - 1] = COLOR_MAP[color_name]

    now_str = datetime.now().strftime("%H:%M:%S.%f")[:-4]
    state["logs"].insert(0, {
        "time": now_str,
        "ip": sender_ip,
        "method": "POST /api/light",
        "payload": f'{{"pos": {pos}, "color": "{color_name}"}}'
    })
    state["logs"] = state["logs"][:30]

    check_game_clear()
    return jsonify({"status": "ok"})

@app.route("/api/tirori", methods=["POST"])
def play_tirori():
    sender_ip = request.remote_addr
    state["tirori_count"] += 1

    now_str = datetime.now().strftime("%H:%M:%S.%f")[:-4]
    state["logs"].insert(0, {
        "time": now_str,
        "ip": sender_ip,
        "method": "POST /api/tirori",
        "payload": '{"sound": "tirori"}'
    })
    state["logs"] = state["logs"][:30]
    return jsonify({"status": "ok"})

@app.route("/api/mode", methods=["POST"])
def change_mode():
    data = request.get_json()
    new_mode = data.get("mode")
    if new_mode in ["basic", "analyzer", "game", "demo"]:
        state["mode"] = new_mode
        state["lights"] = [OFF_COLOR] * NUM_LIGHTS
        state["game_cleared"] = False
    return jsonify({"status": "ok"})

@app.route("/api/game/next", methods=["POST"])
def next_game():
    state["game_index"] = (state["game_index"] + 1) % len(GAMES)
    state["lights"] = [OFF_COLOR] * NUM_LIGHTS
    state["game_cleared"] = False
    return jsonify({"status": "ok"})

@app.route("/api/reset", methods=["POST"])
def reset_lights():
    if state["mode"] == "demo":
        state["mode"] = "basic"
    state["lights"] = [OFF_COLOR] * NUM_LIGHTS
    state["game_cleared"] = False
    return jsonify({"status": "ok"})


import io
import qrcode
from flask import send_file

@app.route("/qr.png")
def qr_png():
    join_url = f"http://{get_local_ip()}:5000"
    img = qrcode.make(join_url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
