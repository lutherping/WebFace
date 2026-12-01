#!/usr/bin/env python3
"""
前后端接口一致性验证脚本
检查前端和后端的API接口、WebSocket路由、端口配置等是否一致
"""

import json
import re
from pathlib import Path

def check_port_consistency():
    """检查端口配置一致性"""
    print("🔍 检查端口配置一致性...")
    
    # 检查start_config.json
    config_file = Path("start_config.json")
    if config_file.exists():
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        backend_port = config.get('backend_port', 8000)
        frontend_port = config.get('frontend_port', 5173)
        print(f"  ✅ start_config.json: 后端端口={backend_port}, 前端端口={frontend_port}")
    else:
        print("  ❌ start_config.json 文件不存在")
        return False
    
    # 检查vite.config.js
    vite_config = Path("frontend/vite.config.js")
    if vite_config.exists():
        with open(vite_config, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 提取端口配置
        port_match = re.search(r'port:\s*(\d+)', content)
        target_match = re.search(r'target:\s*[\'"]http://127\.0\.0\.1:(\d+)[\'"]', content)
        
        if port_match and target_match:
            vite_port = int(port_match.group(1))
            vite_target_port = int(target_match.group(1))
            print(f"  ✅ vite.config.js: 前端端口={vite_port}, 代理目标端口={vite_target_port}")
            
            # 验证一致性
            if vite_port == frontend_port and vite_target_port == backend_port:
                print("  ✅ 端口配置一致")
                return True
            else:
                print("  ❌ 端口配置不一致")
                return False
        else:
            print("  ❌ 无法解析vite.config.js中的端口配置")
            return False
    else:
        print("  ❌ frontend/vite.config.js 文件不存在")
        return False

def check_websocket_urls():
    """检查WebSocket URL一致性"""
    print("\n🔍 检查WebSocket URL一致性...")
    
    # 检查前端WebSocket连接
    frontend_files = [
        "frontend/src/views/smart-attendance/SmartAttendanceNew.vue",
        "frontend/src/views/smart-attendance/SmartAttendance.vue",
        "frontend/src/views/monitor/MonitorScreen.vue"
    ]
    
    websocket_urls = []
    for file_path in frontend_files:
        file_obj = Path(file_path)
        if file_obj.exists():
            with open(file_obj, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 查找WebSocket URL
            ws_matches = re.findall(r'ws://localhost:(\d+)(/[^`"\']*)', content)
            for port, path in ws_matches:
                websocket_urls.append((file_path, port, path))
                print(f"  📡 {file_path}: ws://localhost:{port}{path}")
    
    # 检查后端WebSocket路由
    routing_files = [
        "smart_attendance/routing.py",
        "cameras/routing.py"
    ]
    
    backend_routes = []
    for file_path in routing_files:
        file_obj = Path(file_path)
        if file_obj.exists():
            with open(file_obj, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 查找路由模式 - 支持多行匹配
            route_matches = re.findall(r're_path\(r\'^([^\']+)\'', content, re.MULTILINE | re.DOTALL)
            if not route_matches:
                # 尝试另一种匹配方式
                route_matches = re.findall(r'r\'^([^\']+)\'', content)

            for route in route_matches:
                backend_routes.append((file_path, route))
                print(f"  🔗 {file_path}: {route}")

        # 如果没有找到路由，输出调试信息
        if not backend_routes:
            print("  ⚠️ 未找到任何后端WebSocket路由")
    
    # 验证一致性
    print("\n  🔍 验证WebSocket路由一致性:")
    consistent = True
    
    for file_path, port, path in websocket_urls:
        # 检查端口是否为8001
        if port != "8001":
            print(f"    ❌ {file_path}: 端口{port}不是预期的8001")
            consistent = False
        else:
            print(f"    ✅ {file_path}: 端口{port}正确")
        
        # 检查路径是否在后端路由中
        path_found = False
        for route_file, route_pattern in backend_routes:
            # 改进的路由匹配检查
            # 移除前端路径中的变量部分进行匹配
            clean_path = path.replace("${cameraId}", "").replace("${camera.id}", "")
            clean_route = route_pattern.replace("(?P<camera_id>\\w+)", "")

            if "smart-attendance" in path and "smart_attendance" in route_file:
                # 检查智能点名WebSocket路由
                if "ws/smart-attendance/camera/" in clean_path and "ws/smart-attendance/camera/" in clean_route:
                    path_found = True
                    break
            elif "/ws/camera/" in path and "cameras" in route_file and "smart-attendance" not in path:
                # 检查普通摄像头WebSocket路由
                if "ws/camera/" in clean_route and "smart-attendance" not in clean_route:
                    path_found = True
                    break

        if path_found:
            print(f"    ✅ {file_path}: 路径{path}在后端路由中找到")
        else:
            print(f"    ❌ {file_path}: 路径{path}在后端路由中未找到")
            consistent = False
    
    return consistent

def check_api_routes():
    """检查API路由一致性"""
    print("\n🔍 检查API路由一致性...")
    
    # 检查前端API调用
    frontend_files = [
        "frontend/src/views/smart-attendance/SmartAttendanceNew.vue",
        "frontend/src/views/cameras/CameraList.vue",
        "frontend/src/views/faces/PersonList.vue"
    ]
    
    api_calls = []
    for file_path in frontend_files:
        file_obj = Path(file_path)
        if file_obj.exists():
            with open(file_obj, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 查找API调用
            api_matches = re.findall(r'[\'"`](/api/v1/[^\'"`\s]+)', content)
            for api_path in api_matches:
                api_calls.append((file_path, api_path))
                print(f"  📞 {file_path}: {api_path}")
    
    # 检查后端URL配置
    urls_file = Path("prisonFaceSystem/urls.py")
    if urls_file.exists():
        with open(urls_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 查找API路由配置
        api_routes = re.findall(r'path\([\'"]api/v1/([^\'"/]+)/[\'"]', content)
        print(f"\n  🔗 后端API路由模块: {api_routes}")
        
        # 验证一致性
        print("\n  🔍 验证API路由一致性:")
        consistent = True
        
        for file_path, api_path in api_calls:
            # 提取API模块名
            api_module = api_path.split('/')[3] if len(api_path.split('/')) > 3 else None
            if api_module and api_module in api_routes:
                print(f"    ✅ {file_path}: {api_path} -> 模块{api_module}存在")
            else:
                print(f"    ❌ {file_path}: {api_path} -> 模块{api_module}不存在")
                consistent = False
        
        return consistent
    else:
        print("  ❌ prisonFaceSystem/urls.py 文件不存在")
        return False

def main():
    """主函数"""
    print("🔧 前后端接口一致性验证")
    print("=" * 50)
    
    results = []
    
    # 检查端口配置
    results.append(check_port_consistency())
    
    # 检查WebSocket URL
    results.append(check_websocket_urls())
    
    # 检查API路由
    results.append(check_api_routes())
    
    # 总结
    print("\n" + "=" * 50)
    print("📊 验证结果总结:")
    
    if all(results):
        print("✅ 所有检查项目都通过，前后端接口完全一致！")
        print("\n🎉 系统可以正常启动和运行")
        return True
    else:
        print("❌ 发现接口不一致问题，请检查上述错误信息")
        print("\n🔧 建议修复问题后重新验证")
        return False

if __name__ == "__main__":
    import sys
    import os
    
    # 确保在项目根目录运行
    if not Path("manage.py").exists():
        print("❌ 请在项目根目录运行此脚本")
        sys.exit(1)
    
    success = main()
    sys.exit(0 if success else 1)
