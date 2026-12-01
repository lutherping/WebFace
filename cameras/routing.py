"""
WebSocket路由配置
"""
from django.urls import re_path
from . import stream_service

websocket_urlpatterns = [
    re_path(r'^ws/camera/(?P<camera_id>\w+)/stream/$', stream_service.CameraStreamConsumer.as_asgi()),
]
