from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'monitor-areas', views.MonitorAreaViewSet)
router.register(r'cameras', views.CameraViewSet)
router.register(r'camera-groups', views.CameraGroupViewSet)
router.register(r'camera-logs', views.CameraLogViewSet)
router.register(r'camera-group-memberships', views.CameraGroupMembershipViewSet)

urlpatterns = [
    path('', include(router.urls)),
    
    # 摄像头操作API
    path('cameras/<int:camera_id>/test-connection/', views.TestCameraConnectionView.as_view(), name='test-camera-connection'),
    path('cameras/<int:camera_id>/start-stream/', views.StartCameraStreamView.as_view(), name='start-camera-stream'),
    path('cameras/<int:camera_id>/stop-stream/', views.StopCameraStreamView.as_view(), name='stop-camera-stream'),
    path('cameras/<int:camera_id>/capture/', views.CaptureCameraImageView.as_view(), name='capture-camera-image'),
    path('cameras/<int:camera_id>/status/', views.CameraStatusView.as_view(), name='camera-status'),
    path('cameras/<int:camera_id>/heartbeat/', views.CameraHeartbeatView.as_view(), name='camera-heartbeat'),
    
    # 批量操作API
    path('cameras/batch-test/', views.BatchTestCamerasView.as_view(), name='batch-test-cameras'),
    path('cameras/batch-start/', views.BatchStartCamerasView.as_view(), name='batch-start-cameras'),
    path('cameras/batch-stop/', views.BatchStopCamerasView.as_view(), name='batch-stop-cameras'),
    path('cameras/batch-update-config/', views.BatchUpdateCameraConfigView.as_view(), name='batch-update-camera-config'),
    
    # 监控区域相关API
    path('monitor-areas/<int:area_id>/cameras/', views.MonitorAreaCamerasView.as_view(), name='monitor-area-cameras'),
    path('monitor-areas/<int:area_id>/statistics/', views.MonitorAreaStatisticsView.as_view(), name='monitor-area-statistics'),
    
    # 摄像头分组相关API
    path('camera-groups/<int:group_id>/members/', views.CameraGroupMembersView.as_view(), name='camera-group-members'),
    path('camera-groups/<int:group_id>/add-camera/', views.AddCameraToGroupView.as_view(), name='add-camera-to-group'),
    path('camera-groups/<int:group_id>/remove-camera/', views.RemoveCameraFromGroupView.as_view(), name='remove-camera-from-group'),
    path('camera-groups/<int:group_id>/batch-operation/', views.CameraGroupBatchOperationView.as_view(), name='camera-group-batch-operation'),
    
    # 统计和监控API
    path('cameras/statistics/', views.CameraStatisticsView.as_view(), name='camera-statistics'),
    path('cameras/health-check/', views.CameraHealthCheckView.as_view(), name='camera-health-check'),
    path('cameras/stream-status/', views.StreamStatusView.as_view(), name='stream-status'),
    
    # RTSP代理和直播流API
    path('cameras/<int:camera_id>/rtsp-proxy/', views.RTSPProxyView.as_view(), name='rtsp-proxy'),
    path('cameras/<int:camera_id>/live-stream/', views.LiveStreamView.as_view(), name='live-stream'),
    
    # 摄像头流和帧获取API
    path('cameras/<int:camera_id>/stream/', views.CameraStreamView.as_view(), name='camera-stream'),
    path('cameras/<int:camera_id>/frame/', views.CameraFrameView.as_view(), name='camera-frame'),
    
    # 摄像头测试API - 新版本
    path('cameras/<int:camera_id>/test/', views.CameraTestView.as_view(), name='camera-test-new'),
    path('cameras/<int:camera_id>/test-old/', views.CameraTestViewOld.as_view(), name='camera-test-old'),
    
    # 网络摄像头和本地摄像头专用测试API
    path('cameras/<int:camera_id>/test-network/', views.NetworkCameraTestView.as_view(), name='test-network-camera'),
    path('cameras/<int:camera_id>/test-local/', views.LocalCameraTestView.as_view(), name='test-local-camera'),
    
    # 新增：调试API
    path('debug/', views.CameraDebugView.as_view(), name='camera-debug'),
    path('debug/<int:camera_id>/', views.CameraDebugView.as_view(), name='camera-debug-specific'),
]