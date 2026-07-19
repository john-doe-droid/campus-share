#!/bin/bash
set -e

# 校园共享平台一键部署脚本（Ubuntu）
# 使用方法：以 root 身份在服务器上执行 bash /root/campus-share/deploy/deploy.sh

PROJECT_DIR="/root/campus-share"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"

# 1. 更新系统并安装依赖
echo "==> 安装系统依赖..."
apt update
apt install -y python3-pip python3-venv python3-full nginx certbot python3-certbot-nginx nodejs npm

# 2. 创建 Python 虚拟环境并安装后端依赖
echo "==> 安装后端依赖..."
cd "$BACKEND_DIR"
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 3. 构建前端
echo "==> 构建前端..."
cd "$FRONTEND_DIR"
npm install
npm run build

# 4. 配置 systemd 服务
echo "==> 配置 systemd 服务..."
cp "$PROJECT_DIR/deploy/campus-share.service" /etc/systemd/system/campus-share.service
systemctl daemon-reload
systemctl enable campus-share
systemctl restart campus-share

# 5. 配置 Nginx
echo "==> 配置 Nginx..."
cp "$PROJECT_DIR/deploy/nginx.conf" /etc/nginx/sites-available/campus-share
ln -sf /etc/nginx/sites-available/campus-share /etc/nginx/sites-enabled/campus-share
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl restart nginx

# 6. 提示后续操作
echo ""
echo "========================================"
echo "基础部署完成！"
echo "请手动修改以下配置后再申请证书："
echo "  1. /etc/systemd/system/campus-share.service 中的 SECRET_KEY 和 CORS_ORIGINS"
echo "  2. /etc/nginx/sites-available/campus-share 中的 server_name"
echo ""
echo "然后执行："
echo "  systemctl restart campus-share"
echo "  certbot --nginx -d your-domain.com -d www.your-domain.com"
echo "========================================"
