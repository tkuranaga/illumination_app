#!/bin/bash

# 1. Flaskサーバーが未起動なら、ターミナルウィンドウを開いてその中で起動（アクセスログを表示）
if ! pgrep -f "illumination/app.py" > /dev/null; then
    lxterminal --title="Illumination Server Logs" -e "bash -c 'cd /home/iot/illumination && python3 -u app.py; echo \"サーバーが停止しました。Enterキーで閉じます...\"; read'" &
    sleep 2
fi

# 2. その上からChromiumでモニター画面を全画面（キオスクモード）で起動
chromium --kiosk --autoplay-policy=no-user-gesture-required http://localhost:5000/monitor &
