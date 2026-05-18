#!/bin/bash
# 医院系统启动脚本
cd /opt/hospital-system/yiyuan_project/yiyuan/backend

# 激活虚拟环境
source venv/bin/activate

# 启动TCP服务端（后台运行）
echo "正在启动TCP服务端..."
nohup python -c "
from app import create_app
from app.services.tcp_server import start_tcp_server
import threading
app = create_app()
t = threading.Thread(target=start_tcp_server, args=(app,))
t.daemon = True
t.start()
import time
time.sleep(3600)  # 保持进程存活
" > tcp_server.log 2>&1 &
TCP_PID=$!
echo "TCP服务端已启动 (PID: $TCP_PID)"

# 启动Flask应用
echo "正在启动Flask应用..."
gunicorn -w 4 -b 127.0.0.1:5000 app:app --timeout 120

echo "启动完成！"
