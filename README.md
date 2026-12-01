# 监狱人脸识别智能点名系统（WebFace）

基于 **Django 4.2 + Django REST Framework + Channels + Vue 3 + Element Plus** 的
人脸识别点名与监控系统，支持人员档案、摄像头管理、实时视频流、智能点名、
考勤统计、识别引擎配置和 AI 辅助对话。

## 快速开始（Windows）

```bat
deploy\setup.bat          :: 创建 .venv、安装依赖、初始化数据库
deploy\start-all.bat      :: 启动后端 8001 + 前端 5173
```

包内已带默认 `.env`（指向本机 Ollama）；需要改用云端 AI 时编辑 `.env` 即可。

浏览器打开 <http://localhost:5173>。

## 部署

完整的部署方案（Windows 单机 / Linux 生产、Nginx、systemd、安全加固、
离线安装、已知问题）见 **[deploy/DEPLOY.md](deploy/DEPLOY.md)**。

## 目录

| 目录 | 说明 |
|---|---|
| `faces/` | 人员档案、人脸数据、分组 |
| `cameras/` | 监控区域、摄像头、视频流 |
| `smart_attendance/` | 点名会话、考勤记录、识别引擎、AI 对话 |
| `frontend/` | Vue 3 前端 |
| `deploy/` | 部署脚本与文档 |
| `static/dist/` | 前端构建产物 |

## 运行要求

- Python 3.9–3.11（Django 4.2 不支持 3.12+）
- Node.js 18+（仅开发/构建时需要）
- 人脸识别为可选组件：`deploy\requirements-ai.txt`
