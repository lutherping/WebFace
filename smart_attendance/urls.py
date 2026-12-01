from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# 创建路由器
router = DefaultRouter()
router.register(r'sessions', views.AttendanceSessionViewSet, basename='attendance-session')
router.register(r'records', views.AttendanceRecordViewSet, basename='attendance-record')
router.register(r'configs', views.FaceRecognitionConfigViewSet, basename='face-recognition-config')
router.register(r'statistics', views.AttendanceStatisticsViewSet, basename='attendance-statistics')
router.register(r'engines', views.RecognitionEngineViewSet, basename='recognition-engine')


app_name = 'smart_attendance'

urlpatterns = [
    # API路由
    path('api/', include(router.urls)),
    # AI智能点名端点
    path('api/process-frame/', views.process_frame_ai, name='process_frame_ai'),
    # AI聊天接口
    path('api/chat/', views.ai_chat, name='ai_chat'),
]
