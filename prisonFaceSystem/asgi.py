"""
ASGI config for prisonFaceSystem project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/asgi/
"""

import os
import asyncio
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

# 设置异步策略
if os.name == 'nt':  # Windows
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prisonFaceSystem.settings')

# 初始化Django ASGI应用
django_asgi_app = get_asgi_application()

# 导入WebSocket路由
from cameras.routing import websocket_urlpatterns
from smart_attendance.routing import smart_attendance_websocket_urlpatterns

# 合并所有WebSocket路由
all_websocket_urlpatterns = websocket_urlpatterns + smart_attendance_websocket_urlpatterns

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            all_websocket_urlpatterns
        )
    ),
})
