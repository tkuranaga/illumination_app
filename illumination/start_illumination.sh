#!/bin/bash

# 1. イルミネーションサーバーが未起動なら、専用ターミナルを開いて起動（アクセスログ表示）
if ! pgrep -f "illumination/app.py" > /dev/null; then
    lxterminal --title="Illumination Server (Port 5000)" --geometry=85x20+20+20 -e "bash -c 'cd /home/iot/illumination && python3 -u app.py; echo \"サーバーが停止しました。Enterキーで閉じます...\"; read'" &
    sleep 1
fi

# 2. micro:bitデモサーバーが未起動なら、別ターミナルを開いて起動（アクセスログ表示）
if ! pgrep -f "microbit_demo/app.py" > /dev/null; then
    lxterminal --title="micro:bit Demo Server (Port 5001)" --geometry=85x20+60+380 -e "bash -c 'cd /home/iot/microbit_demo && python3 -u app.py; echo \"サーバーが停止しました。Enterキーで閉じます...\"; read'" &
    sleep 1
fi

# 3. サーバー立ち上げ完了後にChromiumでモニター画面を全画面起動
sleep 1
chromium --kiosk --autoplay-policy=no-user-gesture-required http://localhost:5000/monitor &
