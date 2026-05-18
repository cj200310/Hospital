#!/bin/bash
# 医院系统智能启动脚本 - 自动处理端口占用问题

cd /opt/hospital-system/yiyuan_project/yiyuan/backend

# 清理可能占用的端口
echo "正在清理占用端口的进程..."
sudo pkill -9 python 2>/dev/null
sleep 2

# 激活虚拟环境
source venv/bin/activate

# 启动服务（后台运行）
echo "正在启动后端服务..."
nohup python app.py > nohup.out 2>&1 &

# 等待启动
sleep 3

# 检查服务是否启动成功
if ps aux | grep -v grep | grep "python app.py" > /dev/null; then
    echo "✅ 服务启动成功！"
    echo "TCP服务端: 0.0.0.0:8080"
    echo "Flask API: http://82.157.196.141:5000"
    echo ""
    echo "查看日志: tail -f nohup.out"
else
    echo "❌ 服务启动失败，请查看日志"
    tail -20 nohup.out
fi
