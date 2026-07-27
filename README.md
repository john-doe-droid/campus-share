# 校园共享平台

校园闲置物品租赁与二手交易平台，前端使用 Vue 3 + Vite + Element Plus，后端使用 FastAPI + SQLAlchemy + SQLite。

---

## 环境要求

- Python 3.10 及以上
- Node.js 18 及以上
- （可选）Git

---

## 项目结构

```
campus-share/
├── backend/              # 后端项目
│   ├── app/              # 应用代码
│   ├── venv/             # Python 虚拟环境
│   ├── static/uploads/   # 上传的图片文件
│   ├── .env              # 环境变量（敏感信息，勿提交）
│   ├── requirements.txt  # Python 依赖
│   └── campus_share.db   # SQLite 数据库（自动生成）
├── frontend/             # 前端项目
│   ├── src/              # 源码
│   ├── dist/             # 生产构建产物（自动生成，勿提交）
│   └── package.json      # Node 依赖
└── README.md
```

---

## 第一次运行前

### 1. 安装后端依赖

如果 `backend/venv` 目录已存在，可跳过此步骤。若不存在或依赖缺失，执行：

```powershell
cd campus-share/backend
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
```

### 2. 安装前端依赖

如果 `frontend/node_modules` 已存在，可跳过此步骤。若不存在，执行：

```powershell
cd campus-share/frontend
npm install
```

### 3. 配置环境变量

后端已包含 `backend/.env` 文件，其中包含 `SECRET_KEY` 和 `CORS_ORIGINS`。如需修改，直接编辑该文件即可。

> 注意：`.env` 文件包含敏感信息，请勿提交到 Git。

---

## 启动项目

### 启动后端

使用项目自带的虚拟环境启动，无需手动激活：

```powershell
cd campus-share/backend
.\venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端启动后访问：http://127.0.0.1:8000

若已执行过生产构建，将自动显示前端页面；开发阶段未构建时访问根路径可能返回 404，不影响 API 使用。

### 启动前端（开发模式）

在另一个终端窗口中执行：

```powershell
cd campus-share/frontend
npm run dev -- --host
```

前端启动后访问：

- 本机访问：http://localhost:5173
- 局域网访问：控制台输出的 Network 地址，例如 http://10.6.9.92:5173

> `--host` 参数用于允许局域网内其他设备访问。仅本机调试时可省略。

---

## 日常使用流程

1. 先启动后端（保持运行）。
2. 再启动前端（保持运行）。
3. 浏览器打开 http://localhost:5173 使用。
4. 停止时，在两个终端中分别按 `Ctrl + C`。

---

## 常见问题

### 1. 提示 `uvicorn` 不是可识别命令

说明虚拟环境未激活或全局未安装。请使用下面的命令启动：

```powershell
.\venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. 修改数据库模型后页面报错

项目已集成 Alembic 数据库迁移。在 `backend/` 目录下执行：

```powershell
cd campus-share/backend
.\venv\Scripts\python -m alembic revision --autogenerate -m "描述本次变更"
.\venv\Scripts\python -m alembic upgrade head
```

首次初始化或在新环境部署时，执行 `alembic upgrade head` 即可创建所有表。

> 注意：如果在没有迁移历史的数据库上运行迁移，请确保数据库为空或已手动对齐表结构。

### 3. 局域网内其他同学无法访问

- 确认后端启动时使用了 `--host 0.0.0.0`。
- 确认前端启动时使用了 `--host`。
- 检查 Windows 防火墙是否允许对应端口（8000 和 5173）。
- 使用同一局域网，并访问控制台输出的 Network 地址。

### 4. 登录时提示 token 失效

如果后端 `SECRET_KEY` 被修改，之前生成的 JWT token 会失效，需要重新登录。

---

## 生产环境部署

### 1. 前端构建

```powershell
cd campus-share/frontend
npm run build
```

构建成功后生成 `frontend/dist/` 目录。该目录已加入 `.gitignore`，无需提交。

### 2. 后端挂载前端

后端已配置为同时提供 API 与前端静态资源：

- `/api/*`：API 接口
- `/static/*`：上传的图片文件
- `/assets/*`：前端构建产物中的 JS/CSS
- 其他路径：返回 `frontend/dist/index.html`，支持前端路由刷新

### 3. 生产环境配置

修改 `backend/.env`：

```env
SECRET_KEY=你的强随机密钥（与开发环境不同）
CORS_ORIGINS=https://你的域名.com
```

> 注意：`SECRET_KEY` 必须强随机，泄露后他人可伪造 JWT token。

### 4. 部署到学校服务器示例

```powershell
cd campus-share/backend
pip install -r requirements.txt
.\venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

或使用 nohup 后台运行：

```powershell
cd campus-share/backend
nohup .\venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > logs/server.log 2>&1 &
```

### 5. 部署到 Render（推荐免费方案）

项目根目录已包含 `render.yaml`，支持一键部署。

#### 步骤

1. **创建 GitHub 仓库并推送代码**

   在 [GitHub](https://github.com) 新建一个仓库，把 `campus-share/` 目录推上去：

   ```powershell
   cd campus-share
   git init
   git add .
   git commit -m "init campus-share"
   git branch -M main
   git remote add origin https://github.com/你的用户名/你的仓库名.git
   git push -u origin main
   ```

2. **在 Render 创建服务**

   - 登录 [Render](https://render.com)
   - 点击 **New +** → **Web Service**
   - 选择刚才推送的 GitHub 仓库
   - Render 会自动识别 `render.yaml` 并填写构建和启动命令

3. **设置环境变量**

   部署完成后，进入服务的 **Environment** 标签页，添加：

   | Key | Value |
   | --- | --- |
   | `SECRET_KEY` | 随机长字符串（可以用 [random.org](https://www.random.org/strings/) 生成 32 位以上） |
   | `CORS_ORIGINS` | 你的 Render 域名，例如 `https://campus-share-xxxx.onrender.com` |

4. **重新部署**

   保存环境变量后，Render 会自动重新部署。等待状态变为 **Live**，点击域名即可访问。

#### ⚠️ 重要提醒

Render 免费版的磁盘不是永久的：

- `campus_share.db`（SQLite 数据库）会在重新部署或一段时间不活动后重置
- `static/uploads/` 里的上传图片也会丢失

**适合演示，不适合长期保存数据。** 如果需要持久化，请选择：

- Render 付费版并挂载 **Persistent Disk**
- 或把数据库迁移到 PostgreSQL

> 上传图片目录 `backend/static/uploads/` 在服务器上需要有写权限。

### 6. 部署到 DigitalOcean + 免费域名（数据持久化）

如果你通过 [GitHub Student Developer Pack](https://education.github.com/pack) 获得了 DigitalOcean $200 额度和 Namecheap 免费 `.me` 域名，推荐此方案。数据会持久保存在服务器磁盘上。

#### 准备工作

1. **申请 DigitalOcean 学生额度**
   - 访问 GitHub Student Developer Pack
   - 领取 DigitalOcean 优惠码，获得 $200 额度

2. **申请 Namecheap 免费域名**
   - 在 GitHub Student Developer Pack 中找到 Namecheap
   - 领取一年免费的 `.me` 域名，例如 `liuchenyang-share.me`

3. **创建服务器（Droplet）**
   - 登录 [DigitalOcean](https://cloud.digitalocean.com)
   - 点击 **Create** → **Droplets**
   - 选择：
     - Region：Singapore 或 San Francisco
     - OS：Ubuntu 24.04 (LTS)
     - Plan：Basic / $6/月（1 GB 内存，够用）
     - Authentication：SSH Key（推荐）
   - 创建完成后，记录服务器的 **Public IPv4 Address**

4. **域名解析**
   - 登录 Namecheap
   - 进入你的域名管理页面
   - 添加一条 **A Record**：
     - Host：`@`
     - Value：你的 DigitalOcean 服务器 IP
     - TTL：Automatic

#### 上传代码并部署

项目根目录已包含 `deploy/` 文件夹，里面有一键部署脚本。

1. **本地打包代码**

   ```powershell
   cd c:\Users\刘晨阳\Desktop\假期实验
   Compress-Archive -Path campus-share -DestinationPath campus-share.zip
   ```

2. **上传到服务器**

   把 `你的服务器IP` 替换为实际的 IP：

   ```powershell
   scp campus-share.zip root@你的服务器IP:/root/
   ```

3. **SSH 登录服务器并解压**

   ```powershell
   ssh root@你的服务器IP
   ```

   ```bash
   cd /root
   apt update && apt install -y unzip
   unzip campus-share.zip
   cd campus-share
   ```

4. **运行一键部署脚本**

   ```bash
   bash deploy/deploy.sh
   ```

   脚本会自动完成：
   - 安装 Python、Node.js、Nginx、Certbot
   - 创建 Python 虚拟环境并安装后端依赖
   - 构建前端
   - 配置 systemd 后台服务
   - 配置 Nginx 反向代理

5. **修改关键配置**

   编辑 systemd 服务文件：

   ```bash
   nano /etc/systemd/system/campus-share.service
   ```

   修改以下两行：

   ```ini
   Environment=SECRET_KEY=你的强随机密钥
   Environment=CORS_ORIGINS=https://你的域名.com
   ```

   编辑 Nginx 配置文件：

   ```bash
   nano /etc/nginx/sites-available/campus-share
   ```

   把 `your-domain.com` 替换成你的实际域名。

6. **重启服务并申请 HTTPS 证书**

   ```bash
   systemctl restart campus-share
   nginx -t
   systemctl restart nginx
   certbot --nginx -d 你的域名.com -d www.你的域名.com
   ```

   按照 Certbot 提示完成证书申请。

7. **访问网站**

   ```text
   https://你的域名.com
   ```

#### 常用维护命令

```bash
# 查看后端运行状态
systemctl status campus-share

# 查看后端日志
journalctl -u campus-share -f

# 重启后端
systemctl restart campus-share

# 重启 Nginx
systemctl restart nginx
```

#### 数据备份

DigitalOcean 服务器默认会持久保存数据，但建议定期备份数据库和上传图片：

```bash
# 备份数据库和图片
 tar -czvf campus-share-backup-$(date +%Y%m%d).tar.gz /root/campus-share/backend/campus_share.db /root/campus-share/backend/static/uploads
```

---

## 运行测试

后端已集成 pytest 单元测试，覆盖用户、物品、租借、评价等核心流程，以及 N+1 查询优化验证。

```powershell
cd campus-share/backend
.\venv\Scripts\python -m pytest tests/ -v
```

预期输出：`18 passed`。

---

## 查看日志

后端运行期间会自动记录请求日志到 `backend/logs/app.log`，格式示例：

```
2026-07-19 13:27:05,734 - app.main - INFO - GET /api/items/ 200 0.030s
```

---

## 技术栈

- 前端：Vue 3、Vite、Element Plus、Vue Router、Axios
- 后端：Python、FastAPI、SQLAlchemy、SQLite、Pydantic
- 认证：JWT（python-jose）+ bcrypt 密码哈希
