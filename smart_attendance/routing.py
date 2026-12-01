"""
智能点名专用WebSocket路由配置
独立于监控大屏的WebSocket路由，避免冲突
"""
from django.urls import re_path
from . import websocket_consumer

# 智能点名专用WebSocket路由
smart_attendance_websocket_urlpatterns = [
    re_path(r'^ws/smart-attendance/camera/(?P<camera_id>\w+)/stream/$', 
            websocket_consumer.SmartAttendanceStreamConsumer.as_asgi()),
]
