#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-

"""
监狱智能点名系统一键启动脚本 v3.0
===========================================

功能特性:
- 🚀 一键启动前后端服务
- 🎯 智能环境检测和依赖管理
- 📊 实时服务状态监控
- 🔧 自动故障恢复机制
- 📱 多端访问地址展示
- 🎨 优化的监狱系统UI主题
- 📹 高清摄像头预览支持
- ⚡ GPU硬件加速优化
- 🛡️ 安全性增强
- 📝 详细日志记录

支持Python 3.8+ 和 Node.js 16+
专为监狱智能监控系统设计
"""

import os
import sys
import time
import signal
import subprocess
import threading
import requests
import json
import platform
import psutil
import webbrowser
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List

# 监狱系统专用颜色定义
class PrisonColors:
    # 基础颜色
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    PURPLE = '\033[0;35m'
    CYAN = '\033[0;36m'
    WHITE = '\033[1;37m'
    NC = '\033[0m'  # No Color

    # 监狱系统专用颜色
    PRISON_PRIMARY = '\033[38;5;24m'      # 深蓝色
    PRISON_ACCENT = '\033[38;5;214m'      # 橙色
    PRISON_SUCCESS = '\033[38;5;46m'      # 绿色
    PRISON_WARNING = '\033[38;5;208m'     # 警告橙
    PRISON_DANGER = '\033[38;5;196m'      # 危险红
    PRISON_INFO = '\033[38;5;39m'         # 信息蓝

    # 背景颜色
    BG_SUCCESS = '\033[42m'
    BG_WARNING = '\033[43m'
    BG_ERROR = '\033[41m'
    BG_INFO = '\033[44m'

def print_colored(message, color=PrisonColors.NC):
    """打印带颜色的消息"""
    print(f"{color}{message}{PrisonColors.NC}")

def print_info(message):
    """打印信息消息"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print_colored(f"[{timestamp}] ℹ️  {message}", PrisonColors.PRISON_INFO)

def print_success(message):
    """打印成功消息"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print_colored(f"[{timestamp}] ✅ {message}", PrisonColors.PRISON_SUCCESS)

def print_warning(message):
    """打印警告消息"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print_colored(f"[{timestamp}] ⚠️  {message}", PrisonColors.PRISON_WARNING)

def print_error(message):
    """打印错误消息"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print_colored(f"[{timestamp}] ❌ {message}", PrisonColors.PRISON_DANGER)

def print_header(message):
    """打印标题消息"""
    print_colored(f"🚀 {message}", PrisonColors.PRISON_PRIMARY)

def print_prison_logo():
    """打印监狱系统Logo"""
    logo = f"""
{PrisonColors.PRISON_ACCENT}╔══════════════════════════════════════════════════════════════════════════╗
║                                                                          ║
║    🏛️  监狱智能点名系统 - 一键启动脚本 v3.0                          ║
║                                                                          ║
║    🎯 专业监控  📹 高清预览  ⚡ 性能优化  🛡️ 安全可靠                    ║
║                                                                          ║
╚══════════════════════════════════════════════════════════════════════════╝{PrisonColors.NC}
"""
    print(logo)

def get_system_info() -> Dict:
    """获取系统信息"""
    return {
        'platform': platform.system(),
        'platform_version': platform.version(),
        'python_version': platform.python_version(),
        'cpu_count': psutil.cpu_count(),
        'memory_total': round(psutil.virtual_memory().total / (1024**3), 2),
        'memory_available': round(psutil.virtual_memory().available / (1024**3), 2),
        'disk_usage': round(psutil.disk_usage('/').percent, 1) if platform.system() != 'Windows' else round(psutil.disk_usage('C:').percent, 1)
    }

class PrisonSystemStarter:
    """监狱智能点名系统启动器"""

    def __init__(self):
        # 进程管理
        self.backendProcess = None
        self.frontendProcess = None
        self.websocketProcess = None  # WebSocket服务器进程

        # 路径和配置
        self.logsDir = Path("logs")
        self.logsDir.mkdir(exist_ok=True)
        self.configFile = Path("start_config.json")
        self.startTime = datetime.now()

        # 默认配置
        self.config = {
            'backendPort': 8001,  # 用户偏好端口
            'frontendPort': 5173,
            'autoOpenBrowser': True,
            'enableGpuAcceleration': True,
            'logLevel': 'INFO',
            'maxStartupWait': 30,
            'healthCheckInterval': 10,
            'autoRestart': True,
            'autoCleanup': True
        }

        # 加载配置
        self.loadConfig()

        # 设置信号处理
        signal.signal(signal.SIGINT, self.signalHandler)
        signal.signal(signal.SIGTERM, self.signalHandler)

        # 系统信息
        self.systemInfo = get_system_info()
    
    def loadConfig(self):
        """加载配置文件"""
        if self.configFile.exists():
            try:
                with open(self.configFile, 'r', encoding='utf-8') as f:
                    userConfig = json.load(f)
                    self.config.update(userConfig)
                print_info("已加载自定义配置")
            except Exception as e:
                print_warning(f"配置文件加载失败，使用默认配置: {e}")

    def saveConfig(self):
        """保存配置文件"""
        try:
            with open(self.configFile, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            print_info("配置已保存")
        except Exception as e:
            print_warning(f"配置保存失败: {e}")

    def showSystemInfo(self):
        """显示系统信息"""
        print_header("系统环境信息")
        print_colored(f"  🖥️  操作系统: {self.systemInfo['platform']} {self.systemInfo['platform_version']}", PrisonColors.CYAN)
        print_colored(f"  🐍 Python版本: {self.systemInfo['python_version']}", PrisonColors.CYAN)
        print_colored(f"  💾 CPU核心数: {self.systemInfo['cpu_count']}", PrisonColors.CYAN)
        print_colored(f"  🧠 内存总量: {self.systemInfo['memory_total']} GB", PrisonColors.CYAN)
        print_colored(f"  💽 可用内存: {self.systemInfo['memory_available']} GB", PrisonColors.CYAN)
        print_colored(f"  💿 磁盘使用: {self.systemInfo['disk_usage']}%", PrisonColors.CYAN)
        print()

    def signalHandler(self, signum, frame):
        """信号处理函数"""
        print_info("\n正在停止监狱智能监控系统...")
        self.cleanup()
        sys.exit(0)
    
    def cleanup(self):
        """清理进程"""
        if self.backendProcess:
            try:
                self.backendProcess.terminate()
                self.backendProcess.wait(timeout=5)
                print_success("后端服务已停止")
            except subprocess.TimeoutExpired:
                self.backendProcess.kill()
                print_warning("强制停止后端服务")
            except:
                pass

        if self.frontendProcess:
            try:
                self.frontendProcess.terminate()
                self.frontendProcess.wait(timeout=5)
                print_success("前端服务已停止")
            except subprocess.TimeoutExpired:
                self.frontendProcess.kill()
                print_warning("强制停止前端服务")
            except:
                pass

        if self.websocketProcess:
            try:
                self.websocketProcess.terminate()
                self.websocketProcess.wait(timeout=5)
                print_success("WebSocket服务已停止")
            except subprocess.TimeoutExpired:
                self.websocketProcess.kill()
                print_warning("强制停止WebSocket服务")
            except:
                pass

        # 清理PID文件
        for pidFile in ["backend.pid", "frontend.pid", "websocket.pid"]:
            pidPath = self.logsDir / pidFile
            if pidPath.exists():
                pidPath.unlink()
    
    def checkEnvironment(self):
        """检查监狱系统运行环境"""
        print_header("监狱智能监控系统环境检查")

        # 检查是否在正确的目录
        if not Path("manage.py").exists():
            print_error("请在项目根目录运行此脚本")
            print_info("当前目录应包含 manage.py 文件")
            sys.exit(1)

        # 强制检查Python3.11版本
        try:
            # 检查python3.11命令是否可用
            result = subprocess.run(["python3.11", "--version"],
                                  capture_output=True, text=True, check=True)
            pythonVersion = result.stdout.strip()
            print_success(f"找到Python3.11: {pythonVersion}")

            # 检查当前运行的Python版本
            currentVersion = sys.version_info
            if currentVersion.major == 3 and currentVersion.minor == 11:
                print_success("当前正在使用Python 3.11运行")
            else:
                print_error(f"当前运行Python {currentVersion.major}.{currentVersion.minor}.{currentVersion.micro}")
                print_error("请使用Python 3.11启动此脚本:")
                print_info("python3.11 start.py")
                sys.exit(1)

        except (FileNotFoundError, subprocess.CalledProcessError):
            print_error("未找到python3.11命令")
            print_info("请安装Python 3.11:")
            print_info("brew install python@3.11")
            sys.exit(1)
        except Exception as e:
            print_error(f"Python版本检查失败: {e}")
            sys.exit(1)

        # 检查Node.js和npm
        try:
            npm_result = subprocess.run(["npm", "--version"],
                                      capture_output=True, text=True, check=True)
            node_result = subprocess.run(["node", "--version"],
                                       capture_output=True, text=True, check=True)
            print_info(f"Node.js版本: {node_result.stdout.strip()}")
            print_info(f"npm版本: {npm_result.stdout.strip()}")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print_error("需要安装 Node.js 和 npm")
            print_info("下载地址: https://nodejs.org/")
            print_info("建议版本: Node.js 16+ 和 npm 8+")
            sys.exit(1)

        # 检查前端目录
        if not Path("frontend").exists():
            print_error("未找到frontend目录")
            print_info("请确保项目结构完整")
            sys.exit(1)

        # 检查关键文件
        critical_files = [
            "requirements.txt",
            "frontend/package.json",
            "frontend/vite.config.js"
        ]

        for file_path in critical_files:
            if not Path(file_path).exists():
                print_warning(f"缺少关键文件: {file_path}")

        # 检查端口占用
        self.checkPorts()

        print_success("环境检查通过")

        # 自动清理不需要的文件
        if self.config.get('autoCleanup', True):
            self.cleanupUnnecessaryFiles()

    def checkPorts(self):
        """检查端口占用情况"""
        portsToCheck = [
            (self.config['backendPort'], "Django后端 (含WebSocket)"),
            (self.config['frontendPort'], "Vue前端")
        ]

        for port, serviceName in portsToCheck:
            if self.isPortInUse(port):
                print_warning(f"端口 {port} ({serviceName}) 已被占用")
                print_info("自动停止占用端口的进程...")
                self.killProcessOnPort(port)
                # 等待进程完全停止
                time.sleep(2)
                # 再次检查端口
                if self.isPortInUse(port):
                    print_error(f"无法释放端口 {port}，请手动停止相关进程")
                    sys.exit(1)
                else:
                    print_success(f"端口 {port} 已释放")

    def isPortInUse(self, port: int) -> bool:
        """检查端口是否被占用"""
        try:
            for conn in psutil.net_connections():
                if conn.laddr.port == port:
                    return True
            return False
        except:
            return False

    def killProcessOnPort(self, port: int):
        """杀死占用指定端口的进程"""
        try:
            killedPids = []
            for conn in psutil.net_connections():
                if conn.laddr.port == port and conn.pid:
                    try:
                        process = psutil.Process(conn.pid)
                        processName = process.name()
                        print_info(f"停止进程: {processName} (PID: {conn.pid})")

                        # 先尝试优雅停止
                        process.terminate()
                        killedPids.append(conn.pid)

                        # 等待进程停止
                        try:
                            process.wait(timeout=3)
                        except psutil.TimeoutExpired:
                            # 强制杀死
                            process.kill()
                            print_warning(f"强制停止进程 {conn.pid}")

                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass

            if killedPids:
                print_success(f"已停止 {len(killedPids)} 个占用端口 {port} 的进程")
            else:
                print_info(f"未找到占用端口 {port} 的进程")

        except Exception as e:
            print_warning(f"停止进程失败: {e}")

        # 额外清理：查找并停止相关的Django进程
        self.cleanupDjangoProcesses()

    def cleanupDjangoProcesses(self):
        """清理所有相关的Django进程"""
        try:
            django_keywords = ['manage.py', 'runserver', 'daphne', 'prisonFaceSystem']
            killedCount = 0

            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if any(keyword in cmdline for keyword in django_keywords):
                        # 跳过当前进程
                        if proc.pid == os.getpid():
                            continue

                        print_info(f"清理Django进程: {proc.info['name']} (PID: {proc.pid})")
                        proc.terminate()
                        killedCount += 1

                        try:
                            proc.wait(timeout=3)
                        except psutil.TimeoutExpired:
                            proc.kill()

                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass

            if killedCount > 0:
                print_success(f"清理了 {killedCount} 个Django相关进程")

        except Exception as e:
            print_warning(f"清理Django进程失败: {e}")

    def cleanupUnnecessaryFiles(self):
        """清理不需要的文件和目录"""
        print_header("清理不需要的文件")

        # 定义需要删除的文件和目录
        filesToDelete = [
            # 缓存文件
            "*.pyc",
            "*.pyo",
            "*.tmp",
            "*.temp",
            "*.log.old",
        ]

        # 定义需要删除的目录
        dirsToDelete = [
            # 静态文件目录（开发环境不需要）
            "staticfiles",
        ]

        deletedCount = 0

        # 删除文件
        for filePattern in filesToDelete:
            if "*" in filePattern:
                # 处理通配符
                import glob
                for filePath in glob.glob(filePattern, recursive=True):
                    try:
                        if Path(filePath).exists():
                            if Path(filePath).is_file():
                                Path(filePath).unlink()
                                print_info(f"删除文件: {filePath}")
                                deletedCount += 1
                            elif Path(filePath).is_dir():
                                import shutil
                                shutil.rmtree(filePath)
                                print_info(f"删除目录: {filePath}")
                                deletedCount += 1
                    except Exception as e:
                        print_warning(f"删除失败 {filePath}: {e}")
            else:
                # 处理具体文件
                filePath = Path(filePattern)
                try:
                    if filePath.exists():
                        filePath.unlink()
                        print_info(f"删除文件: {filePattern}")
                        deletedCount += 1
                except Exception as e:
                    print_warning(f"删除失败 {filePattern}: {e}")

        # 删除目录
        for dirPattern in dirsToDelete:
            dirPath = Path(dirPattern)
            try:
                if dirPath.exists() and dirPath.is_dir():
                    import shutil
                    shutil.rmtree(dirPath)
                    print_info(f"删除目录: {dirPattern}")
                    deletedCount += 1
            except Exception as e:
                print_warning(f"删除目录失败 {dirPattern}: {e}")

        # 清理Python缓存
        self.cleanupPythonCache()

        if deletedCount > 0:
            print_success(f"清理完成，删除了 {deletedCount} 个文件/目录")
        else:
            print_info("没有发现需要清理的文件")

    def cleanupPythonCache(self):
        """清理Python缓存文件"""
        import glob
        import shutil

        cachePatterns = [
            "**/__pycache__",
            "**/*.pyc",
            "**/*.pyo",
        ]

        for pattern in cachePatterns:
            for cachePath in glob.glob(pattern, recursive=True):
                try:
                    cacheFile = Path(cachePath)
                    if cacheFile.exists():
                        if cacheFile.is_dir():
                            shutil.rmtree(cacheFile)
                        else:
                            cacheFile.unlink()
                        print_info(f"清理缓存: {cachePath}")
                except Exception as e:
                    print_warning(f"清理缓存失败 {cachePath}: {e}")
    
    def checkDependencies(self):
        """检查监狱系统依赖"""
        print_header("监狱智能监控系统依赖检查")

        # 检查Python核心依赖
        print_info("检查Python核心依赖...")
        coreDependencies = [
            ('django', 'Django Web框架'),
            ('rest_framework', 'Django REST Framework'),
            ('PIL', 'Python图像处理库'),
            ('channels', 'Django Channels (WebSocket支持)'),
        ]

        missingDeps = []
        for depName, depDesc in coreDependencies:
            try:
                __import__(depName)
                print_success(f"✓ {depDesc}")
            except ImportError:
                print_error(f"✗ {depDesc} 未安装")
                missingDeps.append(depName)

        # 检查监狱系统专用依赖
        print_info("检查监狱系统专用依赖...")
        prisonDependencies = [
            ('numpy', 'NumPy数值计算库'),
            ('cv2', 'OpenCV计算机视觉库'),
            ('psutil', '系统进程监控库'),
            ('requests', 'HTTP请求库'),
        ]

        for depName, depDesc in prisonDependencies:
            try:
                module = __import__(depName)
                if hasattr(module, '__version__'):
                    version = module.__version__
                    print_success(f"✓ {depDesc} (v{version})")

                    # 特殊版本检查
                    if depName == 'numpy' and version.startswith('2.'):
                        print_warning("  ⚠️ NumPy 2.x可能与某些OpenCV版本不兼容")
                    elif depName == 'cv2':
                        print_info(f"  📹 OpenCV支持监狱摄像头高清预览")
                else:
                    print_success(f"✓ {depDesc}")
            except ImportError:
                if depName == 'cv2':
                    print_warning(f"⚠️ {depDesc} 未安装，将使用模拟模式")
                else:
                    print_error(f"✗ {depDesc} 未安装")
                    missingDeps.append(depName)
            except Exception as e:
                print_warning(f"⚠️ {depDesc} 加载异常: {e}")

        # 自动安装缺失依赖
        if missingDeps:
            print_warning(f"发现 {len(missingDeps)} 个缺失依赖")
            if input("是否自动安装缺失的依赖? (Y/n): ").lower() != 'n':
                self.installPythonDependencies()
            else:
                print_error("请手动安装依赖后重试")
                sys.exit(1)

        # 检查前端依赖
        self.checkFrontendDependencies()

        print_success("依赖检查完成")

    # WebSocket服务器已内置在Daphne ASGI中，无需单独启动

    def installPythonDependencies(self):
        """安装Python依赖"""
        print_info("正在安装Python依赖...")
        try:
            # 强制使用python3.11
            pythonCmd = "python3.11"

            # 验证python3.11可用
            subprocess.run([pythonCmd, "--version"], capture_output=True, check=True)

            pipCmd = [pythonCmd, "-m", "pip", "install", "-r", "requirements.txt"]
            subprocess.run(pipCmd, check=True)
            print_success("Python依赖安装完成")
        except subprocess.CalledProcessError as e:
            print_error(f"Python依赖安装失败: {e}")
            print_info("请手动运行: python3.11 -m pip install -r requirements.txt")
            sys.exit(1)
        except FileNotFoundError:
            print_error("未找到python3.11命令")
            print_info("请安装Python 3.11: brew install python@3.11")
            sys.exit(1)

    def checkFrontendDependencies(self):
        """检查前端依赖"""
        print_info("检查前端依赖...")

        frontendDir = Path("frontend")
        nodeModules = frontendDir / "node_modules"
        packageJson = frontendDir / "package.json"

        if not packageJson.exists():
            print_error("未找到 frontend/package.json")
            sys.exit(1)

        if not nodeModules.exists():
            print_info("前端依赖未安装，正在安装...")
            self.installFrontendDependencies()
        else:
            # 检查package.json是否有更新
            try:
                packageStat = packageJson.stat().st_mtime
                nodeModulesStat = nodeModules.stat().st_mtime

                if packageStat > nodeModulesStat:
                    print_warning("package.json已更新，重新安装依赖...")
                    self.installFrontendDependencies()
                else:
                    print_success("前端依赖已安装")
            except:
                print_info("检查前端依赖状态...")
                self.installFrontendDependencies()

    def installFrontendDependencies(self):
        """安装前端依赖"""
        print_info("正在安装前端依赖...")
        try:
            # 使用npm安装
            subprocess.run(["npm", "install"], cwd="frontend", check=True)
            print_success("前端依赖安装完成")

            # 开发环境跳过构建，直接使用dev模式
            print_info("开发环境模式，跳过前端构建")

        except subprocess.CalledProcessError as e:
            print_error(f"前端依赖安装失败: {e}")
            print_info("请手动运行: cd frontend && npm install")
            sys.exit(1)
    
    def startBackend(self):
        """启动监狱系统Django后端服务 - 使用Daphne ASGI服务器"""
        backendPort = self.config['backendPort']
        print_info(f"启动监狱智能监控系统后端服务 (Daphne ASGI, 端口 {backendPort})...")

        # 强制使用Python3.11
        pythonCmd = "python3.11"

        # 验证python3.11可用
        try:
            subprocess.run([pythonCmd, "--version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print_error("未找到python3.11命令")
            print_info("请确保Python 3.11已安装")
            sys.exit(1)

        # 准备启动命令 - 使用Daphne ASGI服务器支持WebSocket
        backendCmd = [
            pythonCmd, "-m", "daphne",
            "-b", "0.0.0.0",
            "-p", str(backendPort),
            "prisonFaceSystem.asgi:application"
        ]

        # 设置环境变量
        env = os.environ.copy()
        env['DJANGO_SETTINGS_MODULE'] = 'prisonFaceSystem.settings'
        env['PYTHONPATH'] = str(Path.cwd())

        # GPU加速支持
        if self.config.get('enableGpuAcceleration', True):
            env['OPENCV_DNN_BACKEND'] = 'CUDA'
            env['OPENCV_DNN_TARGET'] = 'CUDA'

        backendLog = self.logsDir / "backend.log"
        try:
            with open(backendLog, "w", encoding='utf-8') as logFile:
                logFile.write(f"=== 监狱智能监控系统后端启动日志 (Daphne ASGI) ===\n")
                logFile.write(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                logFile.write(f"启动命令: {' '.join(backendCmd)}\n")
                logFile.write(f"工作目录: {Path.cwd()}\n")
                logFile.write(f"服务器类型: Daphne ASGI (支持WebSocket)\n")
                logFile.write(f"监听地址: 0.0.0.0:{backendPort}\n")
                logFile.write("=" * 50 + "\n\n")
                logFile.flush()

                self.backendProcess = subprocess.Popen(
                    backendCmd,
                    stdout=logFile,
                    stderr=subprocess.STDOUT,
                    env=env,
                    cwd=Path.cwd()
                )
        except Exception as e:
            print_error(f"后端启动失败: {e}")
            return False

        # 保存PID
        try:
            with open(self.logsDir / "backend.pid", "w") as f:
                f.write(str(self.backendProcess.pid))
        except Exception as e:
            print_warning(f"PID保存失败: {e}")

        # 等待后端启动
        print_info("等待监狱系统后端启动...")
        maxWait = self.config.get('maxStartupWait', 30)

        for i in range(maxWait):
            # 检查进程是否还在运行
            if self.backendProcess.poll() is not None:
                print_error("后端进程意外退出")
                return False

            try:
                # 尝试连接API - Daphne ASGI服务器
                response = requests.get(f"http://127.0.0.1:{backendPort}/api/v1/cameras/cameras/",
                                      timeout=2)
                if response.status_code in [200, 404]:  # 404也表示服务已启动
                    break
            except requests.exceptions.RequestException:
                pass

            time.sleep(1)
            if i % 5 == 0:
                print(".", end="", flush=True)
        print()

        # 检查后端是否启动成功
        try:
            response = requests.get(f"http://127.0.0.1:{backendPort}/api/v1/cameras/cameras/",
                                  timeout=5)
            if response.status_code in [200, 404]:
                print_success(f"监狱系统后端启动成功 (Daphne ASGI, PID: {self.backendProcess.pid})")
                print_info(f"后端API地址: http://127.0.0.1:{backendPort}/api/v1/")
                print_info(f"WebSocket地址: ws://127.0.0.1:{backendPort}/ws/")
                return True
        except Exception as e:
            print_warning(f"后端健康检查失败: {e}")

        print_error("后端启动失败，请检查日志: logs/backend.log")
        self.showBackendLogs()
        return False

    def showBackendLogs(self, lines: int = 20):
        """显示后端日志"""
        backendLog = self.logsDir / "backend.log"
        if backendLog.exists():
            print_info(f"最近 {lines} 行后端日志:")
            try:
                with open(backendLog, 'r', encoding='utf-8') as f:
                    logLines = f.readlines()
                    for line in logLines[-lines:]:
                        print(f"  {line.rstrip()}")
            except Exception as e:
                print_warning(f"读取日志失败: {e}")
    
    def startFrontend(self):
        """启动监狱系统Vue前端服务"""
        frontendPort = self.config['frontendPort']
        print_info(f"启动监狱智能监控系统前端服务 (端口 {frontendPort})...")

        # 检查前端配置
        viteConfig = Path("frontend/vite.config.js")
        if not viteConfig.exists():
            print_error("未找到 Vite 配置文件")
            return False

        # 准备启动命令
        frontendCmd = ["npm", "run", "dev"]

        # 设置环境变量
        env = os.environ.copy()
        env['VITE_API_BASE_URL'] = f"http://127.0.0.1:{self.config['backendPort']}"
        env['VITE_WS_BASE_URL'] = f"ws://127.0.0.1:{self.config['backendPort']}"
        env['VITE_PRISON_THEME'] = "true"  # 启用监狱主题

        frontendLog = self.logsDir / "frontend.log"
        try:
            with open(frontendLog, "w", encoding='utf-8') as logFile:
                logFile.write(f"=== 监狱智能监控系统前端启动日志 ===\n")
                logFile.write(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                logFile.write(f"启动命令: {' '.join(frontendCmd)}\n")
                logFile.write(f"工作目录: {Path('frontend').absolute()}\n")
                logFile.write(f"端口: {frontendPort}\n")
                logFile.write("=" * 50 + "\n\n")
                logFile.flush()

                self.frontendProcess = subprocess.Popen(
                    frontendCmd,
                    cwd="frontend",
                    stdout=logFile,
                    stderr=subprocess.STDOUT,
                    env=env
                )
        except Exception as e:
            print_error(f"前端启动失败: {e}")
            return False

        # 保存PID
        try:
            with open(self.logsDir / "frontend.pid", "w") as f:
                f.write(str(self.frontendProcess.pid))
        except Exception as e:
            print_warning(f"PID保存失败: {e}")

        # 等待前端启动
        print_info("等待监狱系统前端启动...")
        maxWait = self.config.get('maxStartupWait', 30)

        for i in range(maxWait):
            # 检查进程是否还在运行
            if self.frontendProcess.poll() is not None:
                print_error("前端进程意外退出")
                self.showFrontendLogs()
                return False

            try:
                response = requests.get(f"http://localhost:{frontendPort}", timeout=2)
                if response.status_code == 200:
                    break
            except requests.exceptions.RequestException:
                pass

            time.sleep(1)
            if i % 5 == 0:
                print(".", end="", flush=True)
        print()

        # 验证前端启动
        try:
            response = requests.get(f"http://localhost:{frontendPort}", timeout=5)
            if response.status_code == 200:
                print_success(f"监狱系统前端启动成功 (PID: {self.frontendProcess.pid})")
                print_info(f"前端地址: http://localhost:{frontendPort}")
                return True
        except Exception as e:
            print_warning(f"前端健康检查失败: {e}")

        print_error("前端启动失败，请检查日志: logs/frontend.log")
        self.showFrontendLogs()
        return False

    def showFrontendLogs(self, lines: int = 20):
        """显示前端日志"""
        frontendLog = self.logsDir / "frontend.log"
        if frontendLog.exists():
            print_info(f"最近 {lines} 行前端日志:")
            try:
                with open(frontendLog, 'r', encoding='utf-8') as f:
                    logLines = f.readlines()
                    for line in logLines[-lines:]:
                        print(f"  {line.rstrip()}")
            except Exception as e:
                print_warning(f"读取日志失败: {e}")
    
    def showInfo(self):
        """显示监狱系统启动信息"""
        runtime = datetime.now() - self.startTime

        print()
        print_colored("╔══════════════════════════════════════════════════════════════════════════╗", PrisonColors.PRISON_SUCCESS)
        print_colored("║                    🎉 监狱智能监控系统启动完成！                    ║", PrisonColors.PRISON_SUCCESS)
        print_colored("╚══════════════════════════════════════════════════════════════════════════╝", PrisonColors.PRISON_SUCCESS)
        print()

        # 系统信息
        print_header("🏛️ 系统信息")
        print_colored(f"  📅 启动时间: {self.startTime.strftime('%Y-%m-%d %H:%M:%S')}", PrisonColors.CYAN)
        print_colored(f"  ⏱️ 启动耗时: {runtime.total_seconds():.2f} 秒", PrisonColors.CYAN)
        print_colored(f"  🖥️ 运行环境: {self.systemInfo['platform']} Python {self.systemInfo['python_version']}", PrisonColors.CYAN)
        print_colored(f"  💾 系统内存: {self.systemInfo['memory_available']:.1f}GB / {self.systemInfo['memory_total']:.1f}GB", PrisonColors.CYAN)
        print()

        # 访问地址
        print_header("🌐 监狱系统访问地址")
        backendPort = self.config['backendPort']
        frontendPort = self.config['frontendPort']

        print_colored(f"  🏠 系统首页:     {PrisonColors.PRISON_ACCENT}http://localhost:{frontendPort}{PrisonColors.NC}", PrisonColors.WHITE)
        print_colored(f"  📺 监控大屏:     {PrisonColors.PRISON_ACCENT}http://localhost:{frontendPort}/monitor{PrisonColors.NC}", PrisonColors.WHITE)
        print_colored(f"  🎯 智能点名:     {PrisonColors.PRISON_ACCENT}http://localhost:{frontendPort}/smart-attendance/main{PrisonColors.NC}", PrisonColors.WHITE)
        print_colored(f"  👥 人员管理:     {PrisonColors.CYAN}http://localhost:{frontendPort}/faces/persons{PrisonColors.NC}", PrisonColors.WHITE)
        print_colored(f"  📹 设备管理:     {PrisonColors.CYAN}http://localhost:{frontendPort}/cameras/list{PrisonColors.NC}", PrisonColors.WHITE)
        print_colored(f"  📊 系统概览:     {PrisonColors.CYAN}http://localhost:{frontendPort}/dashboard{PrisonColors.NC}", PrisonColors.WHITE)
        print()

        # API接口
        print_header("🔧 API接口地址")
        print_colored(f"  🔗 后端API:      {PrisonColors.CYAN}http://localhost:{backendPort}/api/v1/{PrisonColors.NC}", PrisonColors.WHITE)
        print_colored(f"  🤖 AI助手API:    {PrisonColors.CYAN}http://localhost:{backendPort}/api/v1/ai/chat/{PrisonColors.NC}", PrisonColors.WHITE)
        print_colored(f"  📖 API文档:      {PrisonColors.CYAN}http://localhost:{backendPort}/api/schema/swagger-ui/{PrisonColors.NC}", PrisonColors.WHITE)
        print_colored(f"  🔍 摄像头调试:   {PrisonColors.YELLOW}http://localhost:{backendPort}/api/v1/cameras/debug/{PrisonColors.NC}", PrisonColors.WHITE)
        print_colored(f"  📡 摄像头流:     {PrisonColors.PURPLE}ws://localhost:{backendPort}/ws/camera/{{id}}/stream/{PrisonColors.NC}", PrisonColors.WHITE)
        print()

        # 服务状态
        print_header("⚙️ 服务状态")
        print_colored(f"  🔧 后端服务:     PID {self.backendProcess.pid} (Daphne ASGI, 端口 {backendPort})", PrisonColors.PRISON_SUCCESS)
        print_colored(f"  🎨 前端服务:     PID {self.frontendProcess.pid} (Vite Dev, 端口 {frontendPort})", PrisonColors.PRISON_SUCCESS)
        print_colored(f"  📡 WebSocket:    内置于Daphne ASGI服务器", PrisonColors.PRISON_SUCCESS)
        print_colored(f"  📝 日志目录:     {self.logsDir.absolute()}", PrisonColors.CYAN)
        print()

        # 监狱系统特色功能
        print_header("🏛️ 监狱系统专用功能")
        print_colored("  🎨 专业深色主题   - 符合监狱系统严肃性要求", PrisonColors.PRISON_ACCENT)
        print_colored("  📹 高清摄像头流   - OpenCV+WebSocket实时流", PrisonColors.PRISON_SUCCESS)
        print_colored("  🤖 LangGraph AI   - SiliconFlow Qwen/QwQ-32B模型", PrisonColors.PRISON_INFO)
        print_colored("  ⚡ GPU硬件加速    - 提升渲染性能和流畅度", PrisonColors.PRISON_INFO)
        print_colored("  🔄 智能错误恢复   - 自动重连和故障处理", PrisonColors.PRISON_WARNING)
        print_colored("  📊 实时状态监控   - 设备在线状态实时更新", PrisonColors.CYAN)
        print_colored("  🎯 多布局支持     - 1×1、2×2、3×3、4×4监控布局", PrisonColors.PURPLE)
        print_colored("  🧹 自动清理       - 启动时清理不需要的文件", PrisonColors.GREEN)
        print()

        # 性能优化
        print_header("🚀 性能优化特性")
        print_colored("  ⚡ WebSocket流    - 30fps实时视频流推送", PrisonColors.GREEN)
        print_colored("  🎯 智能推理       - LangGraph多步推理架构", PrisonColors.GREEN)
        print_colored("  🚀 OpenCV优化     - 720p高清+85%JPEG质量", PrisonColors.GREEN)
        print_colored("  👁️ 实时监控       - 200-800ms超高频刷新", PrisonColors.GREEN)
        print_colored("  🔧 多线程处理     - 每个摄像头独立线程", PrisonColors.GREEN)
        print_colored("  📊 AI透明化       - 显示推理过程和操作规划", PrisonColors.GREEN)
        print_colored("  🧹 启动优化       - 自动清理+依赖检查", PrisonColors.GREEN)
        print()

        # 操作提示
        print_header("💡 操作提示")
        print_colored(f"  🛑 停止服务:     按 {PrisonColors.PRISON_DANGER}Ctrl+C{PrisonColors.NC} 停止所有服务", PrisonColors.WHITE)
        print_colored(f"  🌐 自动打开:     {'已启用' if self.config.get('auto_open_browser') else '已禁用'} 浏览器自动打开", PrisonColors.WHITE)
        print_colored(f"  📝 查看日志:     tail -f logs/backend.log 或 logs/frontend.log", PrisonColors.WHITE)
        print_colored(f"  ⚙️ 修改配置:     编辑 start_config.json 文件", PrisonColors.WHITE)
        print()

        print_info("🔄 监狱智能监控系统运行中，请保持此窗口打开...")

        # 自动打开浏览器
        if self.config.get('autoOpenBrowser', True):
            self.openBrowser()

    def openBrowser(self):
        """自动打开浏览器"""
        try:
            frontendUrl = f"http://localhost:{self.config['frontendPort']}"
            print_info(f"正在打开浏览器: {frontendUrl}")
            webbrowser.open(frontendUrl)
        except Exception as e:
            print_warning(f"自动打开浏览器失败: {e}")

    def healthCheck(self):
        """健康检查"""
        backendPort = self.config['backendPort']
        frontendPort = self.config['frontendPort']

        # 检查后端健康状态
        try:
            response = requests.get(f"http://127.0.0.1:{backendPort}/api/v1/cameras/cameras/", timeout=5)
            backendStatus = "✅ 正常" if response.status_code in [200, 404] else "❌ 异常"
        except:
            backendStatus = "❌ 离线"

        # 检查前端健康状态
        try:
            response = requests.get(f"http://localhost:{frontendPort}", timeout=5)
            frontendStatus = "✅ 正常" if response.status_code == 200 else "❌ 异常"
        except:
            frontendStatus = "❌ 离线"

        # 检查进程状态
        backendProcessStatus = "✅ 运行中" if self.backendProcess and self.backendProcess.poll() is None else "❌ 已停止"
        frontendProcessStatus = "✅ 运行中" if self.frontendProcess and self.frontendProcess.poll() is None else "❌ 已停止"

        return {
            'backendApi': backendStatus,
            'frontendWeb': frontendStatus,
            'backendProcess': backendProcessStatus,
            'frontendProcess': frontendProcessStatus
        }
    
    def monitorServices(self):
        """监控服务状态"""
        checkInterval = self.config.get('healthCheckInterval', 10)
        lastCheck = 0

        while True:
            try:
                currentTime = time.time()

                # 定期健康检查
                if currentTime - lastCheck >= checkInterval:
                    status = self.healthCheck()

                    # 检查是否需要重启
                    if self.config.get('autoRestart', True):
                        if self.backendProcess and self.backendProcess.poll() is not None:
                            print_warning("后端进程意外退出，尝试重启...")
                            if self.startBackend():
                                print_success("后端服务重启成功")
                            else:
                                print_error("后端服务重启失败")

                        if self.frontendProcess and self.frontendProcess.poll() is not None:
                            print_warning("前端进程意外退出，尝试重启...")
                            if self.startFrontend():
                                print_success("前端服务重启成功")
                            else:
                                print_error("前端服务重启失败")

                    lastCheck = currentTime

                time.sleep(1)

            except KeyboardInterrupt:
                print_info("\n收到退出信号...")
                break
            except Exception as e:
                print_error(f"监控服务异常: {e}")
                time.sleep(5)
    
    def run(self):
        """运行监狱智能监控系统启动流程"""
        # 清屏并显示标题
        os.system('clear' if os.name == 'posix' else 'cls')
        print_prison_logo()

        # 显示系统信息
        self.showSystemInfo()

        try:
            # 检查环境
            self.checkEnvironment()

            # 检查依赖
            self.checkDependencies()

            # 启动服务
            print_header("🚀 启动监狱智能监控系统服务")

            # Daphne ASGI服务器已包含WebSocket支持，无需单独启动
            print_info("使用Daphne ASGI服务器，内置WebSocket支持")

            # 启动后端
            if not self.startBackend():
                print_error("后端启动失败，退出程序")
                sys.exit(1)

            # 启动前端
            if not self.startFrontend():
                print_error("前端启动失败，退出程序")
                self.cleanup()
                sys.exit(1)

            # 显示启动信息
            self.showInfo()

            # 保存配置
            self.saveConfig()

            # 监控服务
            self.monitorServices()

        except KeyboardInterrupt:
            print_info("\n收到停止信号，正在关闭监狱智能监控系统...")
        except Exception as e:
            print_error(f"系统启动失败: {e}")
            import traceback
            print_error(f"详细错误信息: {traceback.format_exc()}")
        finally:
            self.cleanup()

def main():
    """主函数"""
    try:
        # 强制要求Python 3.11
        python_version = sys.version_info
        if python_version.major != 3 or python_version.minor != 11:
            print_error("监狱智能点名系统必须使用Python 3.11")
            print_info(f"当前版本: Python {python_version.major}.{python_version.minor}.{python_version.micro}")
            print_info("请使用以下命令启动:")
            print_info("python3.11 start.py")
            sys.exit(1)

        print_success(f"✅ 使用Python {python_version.major}.{python_version.minor}.{python_version.micro}")

        # 创建启动器实例
        starter = PrisonSystemStarter()

        # 运行系统
        starter.run()

    except Exception as e:
        print_error(f"程序异常退出: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
