from flask import Flask, render_template, request, jsonify
import serial
import serial.tools.list_ports
import time

app = Flask(__name__)

# micro:bitのUSBシリアルポートを自動検出して接続
ser = None
def connect_microbit():
    global ser
    ports = serial.tools.list_ports.comports()
    for p in ports:
        # micro:bit は通常 ACM0 などで認識される
        if "ACM" in p.device or "USB" in p.device or "micro:bit" in p.description:
            try:
                ser = serial.Serial(p.device, 115200, timeout=1)
                print(f"? micro:bit 接続成功: {p.device}")
                return True
            except Exception as e:
                print(f"接続エラー: {e}")
    print("?? micro:bit が見つかりません（デモモードで動作します）")
    return False

connect_microbit()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/send", methods=["POST"])
def send_command():
    global ser
    data = request.get_json()
    cmd_type = data.get("type")   # "ICON" または "TEXT"
    value = str(data.get("value", "")).strip()

    if not value:
        return jsonify({"status": "error", "message": "表示する内容を指定してください。"}), 400

    # micro:bitに送るフォーマット（例: "ICON:HEART\n"）
    message = f"{cmd_type}:{value}\n"

    if ser and ser.is_open:
        try:
            ser.write(message.encode("utf-8"))
            return jsonify({"status": "ok", "sent": message.strip()})
        except Exception as e:
            return jsonify({"status": "error", "message": f"USB送信エラー: {e}"}), 500
    else:
        # 未接続時は再接続を試みる
        connect_microbit()
        return jsonify({"status": "error", "message": "親機micro:bitがUSB接続されていません。"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
