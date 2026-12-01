# 监狱人脸识别智能点名系统 — 部署方案

> 适用版本：WebFace v1.0（Django 4.2 + Vue 3 + Channels）
> 适用环境：Windows 10/11 单机演示；Linux 服务器生产部署

---

## 1. 系统架构

```
                         ┌─────────────────────────────┐
   浏览器 (Chrome/Edge)   │  前端：Vue 3 + Element Plus  │
                         └──────────────┬──────────────┘
                                        │ HTTP / WebSocket
                    ┌───────────────────┴───────────────────┐
                    │                                       │
        ┌───────────▼───────────┐               ┌───────────▼───────────┐
        │  Nginx (80)           │               │  开发模式：Vite (5173) │
        │  静态：static/dist    │               │  代理 /api → 8001      │
        │  代理：/api /ws /media│               └───────────────────────┘
        └───────────┬───────────┘
                    │
        ┌───────────▼───────────┐
        │  Daphne ASGI (8001)   │
        │  Django 4.2 + DRF     │
        │  Channels WebSocket   │
        └───────────┬───────────┘
                    │
     ┌──────────────┼───────────────┬────────────────┐
     │              │               │                │
 ┌───▼───┐    ┌─────▼─────┐   ┌─────▼─────┐   ┌──────▼──────┐
 │SQLite │    │ media/    │   │ OpenCV    │   │ DeepFace /  │
 │db     │    │ 人脸图片  │   │ RTSP/USB  │   │ Ollama (可选)│
 └───────┘    └───────────┘   └───────────┘   └─────────────┘
```

- 后端：Django 4.2.7 + Django REST Framework + Channels，ASGI 由 Daphne 承载。
- 前端：Vue 3 + Vite 5 + Element Plus，构建产物输出到 `static/dist`。
- 数据库：SQLite（`db.sqlite3`），适合单机；多用户高并发请换 PostgreSQL/MySQL。
- WebSocket 路径：`/ws/camera/<id>/stream/`、`/ws/smart-attendance/camera/<id>/stream/`。

---

## 2. 环境要求

| 项目 | 最低 | 推荐 |
|---|---|---|
| 操作系统 | Windows 10 64 位 / Ubuntu 20.04 | Windows 11 / Ubuntu 22.04 |
| Python | 3.9 | 3.11（**不要用 3.12+**，Django 4.2 不支持） |
| Node.js（仅构建/开发模式） | 18 | 20 LTS |
| 内存 | 4 GB | 8 GB+（启用人脸识别建议 16 GB） |
| 磁盘 | 2 GB | 10 GB+（人脸图片、日志、模型缓存） |
| 摄像头 | USB 摄像头或 RTSP 网络摄像头 | — |

> Python 依赖**不要**使用根目录的 `requirements.txt`：它的 `langgraph==0.0.69`
> 与 `langchain-core==0.1.52` 冲突，且缺少 `openpyxl`、`langchain-openai`。
> 请使用 `deploy/requirements-deploy.txt`。

---

## 3. 目录说明

```
WebFace/
├── manage.py                  # Django 入口
├── db.sqlite3                 # SQLite 数据库（含测试数据）
├── media/                     # 人脸图片、考勤抓拍
├── static/dist/               # 前端构建产物（含 index.html）
├── deploy/                    # 本部署包
│   ├── DEPLOY.md              # 本文档
│   ├── setup.bat              # Windows 一键安装
│   ├── start-all.bat          # Windows 一键启动（前后端）
│   ├── start-backend.bat      # 只启动后端 8001
│   ├── start-frontend-dev.bat # 只启动前端 5173
│   ├── build-frontend.bat     # 构建前端 + 生成 index.html
│   ├── make_index.py          # 由 Vite manifest 生成 index.html
│   ├── requirements-deploy.txt
│   ├── requirements-ai.txt    # 可选：DeepFace / TensorFlow
│   ├── nginx.conf             # 生产 Nginx 配置
│   └── prisonface.service     # systemd 服务
├── faces/                     # 人员、人脸数据
├── cameras/                   # 摄像头、区域、分组
├── smart_attendance/          # 点名、识别引擎、AI 对话
└── frontend/                  # Vue 源码（node_modules 未打包）
```

---

## 4. 方式 A：Windows 单机部署（演示 / 答辩）

### 4.1 安装基础环境

1. 安装 **Python 3.9 / 3.10 / 3.11**（勾选 *Add Python to PATH*）。
2. 安装 **Node.js 18+**（仅首次构建前端或使用开发模式时需要）。
3. 安装 **Google Chrome / Microsoft Edge**（建议 Chrome）。

### 4.2 一键安装后端

在项目根目录双击或在命令行执行：

```bat
deploy\setup.bat
```

脚本会：

1. 自动寻找 Python 3.9–3.11；
2. 创建 `.venv` 虚拟环境；
3. 从 `deploy/requirements-deploy.txt` 安装依赖；
4. 执行 `manage.py migrate`；
5. 执行 `collectstatic`。

### 4.3 配置 AI 服务（可选）

压缩包**已自带一份默认 `.env`**，指向本机 Ollama；若 `.env` 丢失，
`setup.bat` / `start-backend.bat` 会自动从 `deploy\env.default` 复制一份。

需要修改时：

```bat
notepad .env
```

默认指向本机 Ollama：

```ini
base_url = 'http://127.0.0.1:11434/v1'
api_key = 'ollama'
model_name = 'qwen2.5-7b:latest'
```

若使用云端 OpenAI 兼容服务，改成对应的 `base_url` / `api_key` / `model_name`。

> 注意：`.env` 中 `api_key` 不能为空，否则 LangChain 会在启动时抛
> `Did not find openai_api_key`。用本机 Ollama 时填任意非空字符串（如 `ollama`）即可。
> 不启动 Ollama 也能进入系统，只是“AI 对话”不可用（会返回兜底话术）。

### 4.4 启动

```bat
deploy\start-all.bat
```

脚本会打开两个窗口：

| 窗口 | 地址 | 说明 |
|---|---|---|
| Backend (Daphne) | http://127.0.0.1:8001 | Django API + WebSocket |
| Frontend (Vite) | http://localhost:5173 | 页面入口，`/api` 已代理到 8001 |

浏览器访问：**http://localhost:5173**

停止：关闭两个命令行窗口即可。

### 4.5 生产构建（可选，不依赖 Node 运行）

```bat
deploy\build-frontend.bat
```

产物：`static\dist\index.html` + `static\dist\assets\*`。
之后可用 Nginx（Windows 版）托管，见方式 B。

---

## 5. 方式 B：Linux 服务器部署（生产）

以 `/opt/WebFace` 为例。

### 5.1 部署代码

```bash
sudo mkdir -p /opt/WebFace
sudo chown -R $USER:$USER /opt/WebFace
# 将压缩包解压到 /opt/WebFace（保证 manage.py 在 /opt/WebFace/manage.py）
cd /opt/WebFace
```

### 5.2 安装 Python 依赖

```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3.11-dev \
                    nginx libgl1 libglib2.0-0

python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r deploy/requirements-deploy.txt
```

> `libgl1`、`libglib2.0-0` 是 OpenCV 的运行时依赖，服务器最小化安装时经常缺失。
> 摄像头/视频流还需要 `ffmpeg`（`sudo apt install -y ffmpeg`）。

### 5.3 初始化数据

```bash
python manage.py migrate
python manage.py collectstatic --noinput
# 如包含 db.sqlite3 与 media/，可跳过 migrate；两者需同时保留
```

### 5.4 构建前端

在任意装有 Node 18+ 的机器上：

```bash
cd frontend
npm install
npm run build          # 输出到 ../static/dist
cd ..
python deploy/make_index.py
```

或直接把压缩包里已构建好的 `static/dist/` 一并部署（本包已包含）。

### 5.5 启动后端（systemd）

```bash
sudo cp deploy/prisonface.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now prisonface
sudo systemctl status prisonface
```

默认监听 `127.0.0.1:8001`，由 Nginx 反代，不直接对外暴露。

### 5.6 配置 Nginx

```bash
sudo cp deploy/nginx.conf /etc/nginx/conf.d/webface.conf
sudo nginx -t
sudo systemctl reload nginx
```

访问：**http://服务器IP/**

Nginx 负责：

- 托管 `static/dist`（前端）；
- 代理 `/api/`、`/admin/`、`/ws/` 到 Daphne；
- 直接返回 `/media/`、`/static/`、`/assets/`；
- SPA 路由回退到 `index.html`。

### 5.7 HTTPS（建议）

```nginx
server {
    listen 443 ssl http2;
    server_name your.domain.com;
    ssl_certificate     /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    # 其余内容同 nginx.conf
}
```

同时修改 `prisonFaceSystem/settings.py` 中的
`CSRF_TRUSTED_ORIGINS`、`CORS_ALLOWED_ORIGINS`、`ALLOWED_HOSTS`。

---

## 6. 关键配置

| 配置文件 | 作用 |
|---|---|
| `prisonFaceSystem/settings.py` | 数据库、CORS、CSRF、DRF、Channel Layer、日志 |
| `.env` | AI 服务的 `base_url` / `api_key` / `model_name` |
| `start_config.json` | 一键启动脚本的端口、摄像头质量等（仅 `start.py` 使用） |
| `frontend/vite.config.js` | 开发代理（`/api`、`/media`、`/static` → 8001） |
| `deploy/nginx.conf` | 生产反代与静态托管 |

端口：

| 端口 | 用途 |
|---|---|
| 8001 | Daphne（API + WebSocket） |
| 5173 | Vite 开发服务器 |
| 80 / 443 | Nginx（生产） |

---

## 7. 可选组件

### 7.1 真实人脸识别（DeepFace + TensorFlow）

```bash
pip install -r deploy/requirements-ai.txt
```

- 体积约 500MB–1GB，首次识别会下载模型权重（需联网）。
- 不安装时：系统、摄像头预览、人员管理、考勤记录都正常，**只是识别结果为空**。
- 首次运行 DeepFace 会在用户目录生成 `~/.deepface/weights/`，如需离线部署，
  提前把该目录复制到目标机同一路径。

### 7.2 AI 对话（Ollama）

```bash
# 目标机安装 Ollama 后
ollama pull qwen2.5-7b
ollama serve
```

确认 `http://127.0.0.1:11434/api/tags` 可访问。

---

## 8. 数据与备份

| 数据 | 位置 | 说明 |
|---|---|---|
| 数据库 | `db.sqlite3` | 人员、摄像头、考勤、配置 |
| 人脸图片 | `media/faces_en/` | 按人员 ID 分目录 |
| 考勤抓拍 | `media/attendance/` | 如启用 |
| 日志 | `logs/backend.log` | Daphne 输出（如重定向） |

备份（Linux）：

```bash
tar czf webface-backup-$(date +%F).tar.gz db.sqlite3 media/
```

恢复时同时覆盖 `db.sqlite3` 与 `media/`，否则人像路径会失效。

> 压缩包内自带 `db.sqlite3` 和 `media/`（含测试人员数据）。正式上线前请清空或脱敏：
> `python manage.py flush`（会清空业务数据），或删除 `db.sqlite3` 后重新 `migrate`。

---

## 9. 常见问题

**Q1. `django.db.utils.OperationalError: no such table`**
未执行迁移。运行 `python manage.py migrate`。

**Q2. 启动报 `ModuleNotFoundError: No module named 'openpyxl'`**
使用了旧的 `requirements.txt`。改用 `deploy/requirements-deploy.txt`。

**Q3. pip 报 `ResolutionImpossible: langchain-core ... langgraph`**
同上。旧 `requirements.txt` 版本冲突，不要使用。

**Q4. 前端 5173 打不开 / Vite 报 `Cannot find module @esbuild/win32-x64`**
`node_modules` 是从别的平台拷来的。删除后重新 `npm install`。

**Q5. 页面打开但接口 404 / CORS 报错**
确认后端 8001 已启动；开发模式由 Vite 代理 `/api`，生产模式由 Nginx 代理。

**Q6. 视频流黑屏 / WebSocket 连不上**
- 确认 Daphne 启动（不是 `runserver`，`runserver` 不走 ASGI）。
- 确认摄像头可达：网络摄像头用 `ffplay rtsp://...` 测试。
- 生产环境确认 Nginx 的 `/ws/` 配置包含 `Upgrade` / `Connection` 头。

**Q7. 中文乱码**
Windows 命令行执行 `chcp 65001`；数据库与页面本身使用 UTF-8。

**Q8. 提示缺少 `libGL.so.1`**
`sudo apt install -y libgl1 libglib2.0-0`。

---

## 10. 上线前安全加固清单

当前代码是“开发/演示态”，直接公网部署风险很高。正式使用前至少完成：

- [ ] `settings.py`：`DEBUG = False`
- [ ] `ALLOWED_HOSTS = ['your.domain.com']`（不要用 `'*'`）
- [ ] 关闭 `CORS_ALLOW_ALL_ORIGINS`，只保留可信来源
- [ ] 启用 `CsrfViewMiddleware`
- [ ] DRF `DEFAULT_PERMISSION_CLASSES` 改为 `IsAuthenticated`，并增加登录/Token
- [ ] `SECRET_KEY` 改为环境变量读取，不写入源码
- [ ] 摄像头密码加密存储（当前 `Camera.password` 为明文）
- [ ] 清理 `logs/` 中的 RTSP 明文地址与账号密码
- [ ] 关闭调试接口 `/api/v1/cameras/debug/`
- [ ] 生产环境只暴露 Nginx 80/443，8001 仅监听 127.0.0.1
- [ ] 配置 HTTPS
- [ ] 限制 `media/` 目录访问权限；人脸数据涉及个人信息，需加密/审计
- [ ] 清空或脱敏压缩包自带的测试数据

---

## 11. 已知限制与代码问题

| 问题 | 影响 | 位置 |
|---|---|---|
| WebSocket 地址硬编码 `ws://localhost:8001` | 只能在本机访问；远程客户端连不上 | `frontend/src/views/monitor/MonitorScreen.vue:458` 等 4 处 |
| `CameraGroupMembershipSerializer` 使用不存在的 `created_at`（模型字段为 `added_at`） | `/api/schema/` 500，Swagger 打不开；分组成员序列化异常 | `cameras/serializers.py:160` |
| `FaceRecognitionConfig.to_dict()` 引用已删除的 `recognition_engine` 字段 | 调用即抛 `AttributeError` | `smart_attendance/models.py:172,204` |
| `websocket_consumer.py` 硬编码 `/tmp/debug_recognition_frame.jpg` | Windows 路径异常，且每帧写盘 | `smart_attendance/websocket_consumer.py` |
| 根目录 `requirements.txt` 版本冲突 | pip 无法安装 | 用 `deploy/requirements-deploy.txt` |
| `face-recognition` / `dlib` 已不参与识别 | 无需安装，避免编译失败 | `requirements.txt` |
| `start.py` 仅适配 macOS（`python3.11` + brew） | Windows 无法使用 | 用 `deploy/*.bat` |
| `/api/v1/faces/detect/` 返回模拟检测结果 | 不是真实检测 | `faces/views.py` |

远程访问时若要修复 WebSocket，把 4 处 `ws://localhost:8001` 改为：

```js
const proto = location.protocol === 'https:' ? 'wss' : 'ws'
const wsUrl = `${proto}://${location.host}/ws/smart-attendance/camera/${cameraId}/stream/`
```

并在 Nginx 中启用 `/ws/` 反代（本包已提供）。

---

## 附录 A：离线安装（无外网环境）

在有网机器上，使用与目标机**相同操作系统、相同 Python 版本**执行：

```bash
pip download -r deploy/requirements-deploy.txt -d wheels
# 可选：pip download -r deploy/requirements-ai.txt -d wheels-ai
```

把 `wheels/` 拷到目标机项目根目录，然后：

```bash
# Windows
.venv\Scripts\python.exe -m pip install --no-index --find-links wheels -r deploy\requirements-deploy.txt
# Linux
.venv/bin/pip install --no-index --find-links wheels -r deploy/requirements-deploy.txt
```

前端离线构建：把 `frontend/node_modules` 一并拷贝到目标机（需同平台），
或直接在包里携带已构建的 `static/dist/`，跳过 npm。

---

## 附录 B：Windows 注册为后台服务（NSSM）

```bat
nssm install WebFaceBackend "E:\bysj\WebFace\.venv\Scripts\python.exe"
nssm set WebFaceBackend AppParameters "-m daphne -b 127.0.0.1 -p 8001 prisonFaceSystem.asgi:application"
nssm set WebFaceBackend AppDirectory "E:\bysj\WebFace"
nssm start WebFaceBackend
```

生产环境建议用 Nginx for Windows 托管 `static\dist` 并反代，配置参考 `deploy/nginx.conf`，
把其中的 `/opt/WebFace` 改为实际路径。
