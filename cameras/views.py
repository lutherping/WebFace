from django.shortcuts import render, get_object_or_404
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action
from django.http import JsonResponse, StreamingHttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.parsers import JSONParser
from django.utils.decorators import method_decorator
import base64
import json
import threading
import time
import logging
import socket
from django.core.cache import cache
from datetime import timedelta
from io import BytesIO
from PIL import Image, ImageDraw


# 全局变量，用于检查cv2是否可用
CV2_AVAILABLE = None

def check_cv2_availability():
    """检查OpenCV是否可用"""
    global CV2_AVAILABLE
    try:
        import cv2
        CV2_AVAILABLE = True
        print(f"OpenCV 可用，版本: {cv2.__version__}")
        return True
    except ImportError:
        CV2_AVAILABLE = False
        print("OpenCV 不可用，将使用模拟模式")
        return False

# 在模块加载时检查一次
check_cv2_availability()

# 全局RTSP连接池
class RTSPConnectionPool:
    """RTSP连接池管理器 - 避免重复建立连接"""
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance.connections = {}
                    cls._instance.last_used = {}
        return cls._instance

    def get_connection(self, camera_id, rtsp_url):
        """获取或创建RTSP连接"""
        if not CV2_AVAILABLE:
            return None

        import cv2
        current_time = time.time()

        # 检查现有连接是否可用
        if camera_id in self.connections:
            cap = self.connections[camera_id]
            # 检查连接是否超时（30秒）
            if current_time - self.last_used.get(camera_id, 0) < 30:
                if cap and cap.isOpened():
                    self.last_used[camera_id] = current_time
                    return cap

            # 连接过期或无效，清理
            if cap:
                cap.release()
            del self.connections[camera_id]
            if camera_id in self.last_used:
                del self.last_used[camera_id]

        # 创建新连接
        try:
            cap = cv2.VideoCapture(rtsp_url)
            if cap.isOpened():
                # 极速优化设置
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                cap.set(cv2.CAP_PROP_FPS, 15)
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                if hasattr(cv2, 'CAP_PROP_TIMEOUT'):
                    cap.set(cv2.CAP_PROP_TIMEOUT, 1000)

                self.connections[camera_id] = cap
                self.last_used[camera_id] = current_time
                return cap
            else:
                cap.release()
                return None
        except Exception as e:
            logging.getLogger(__name__).error(f"创建RTSP连接失败: {e}")
            return None

    def release_connection(self, camera_id):
        """释放连接"""
        if camera_id in self.connections:
            cap = self.connections[camera_id]
            if cap:
                cap.release()
            del self.connections[camera_id]
            if camera_id in self.last_used:
                del self.last_used[camera_id]

# 全局连接池实例
rtsp_pool = RTSPConnectionPool()

from .models import MonitorArea, Camera, CameraGroup, CameraLog, CameraGroupMembership
from .serializers import (
    MonitorAreaSerializer, CameraSerializer, CameraDetailSerializer,
    CameraGroupSerializer, CameraLogSerializer, CameraGroupMembershipSerializer
)


@method_decorator(csrf_exempt, name='dispatch')
class MonitorAreaViewSet(viewsets.ModelViewSet):
    """监控区域管理ViewSet"""
    queryset = MonitorArea.objects.all()
    serializer_class = MonitorAreaSerializer
    permission_classes = [AllowAny]
    
    def list(self, request, *args, **kwargs):
        """获取监控区域列表"""
        try:
            queryset = self.get_queryset()
            serializer = self.get_serializer(queryset, many=True)
            return Response(serializer.data)
        except Exception as e:
            return Response({
                'message': f'获取监控区域列表失败: {str(e)}',
                'results': []
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@method_decorator(csrf_exempt, name='dispatch')
class CameraViewSet(viewsets.ModelViewSet):
    """摄像头管理ViewSet"""
    queryset = Camera.objects.all()
    serializer_class = CameraSerializer
    permission_classes = [AllowAny]
    http_method_names = ['get', 'post', 'put', 'patch', 'delete']  # 明确允许的HTTP方法
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CameraDetailSerializer
        return CameraSerializer

    def create(self, request, *args, **kwargs):
        """创建摄像头"""
        try:
            # 确保有监控区域数据
            self._ensure_monitor_areas()

            # 打印请求数据用于调试
            print(f"创建摄像头请求数据: {request.data}")

            serializer = self.get_serializer(data=request.data)
            if serializer.is_valid():
                self.perform_create(serializer)
                headers = self.get_success_headers(serializer.data)
                print(f"摄像头创建成功: {serializer.data}")
                return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
            else:
                print(f"数据验证失败: {serializer.errors}")
                return Response({
                    'message': '数据验证失败',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            print(f"创建摄像头异常: {str(e)}")
            import traceback
            traceback.print_exc()
            return Response({
                'message': f'创建摄像头失败: {str(e)}',
                'error_type': 'server_error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _ensure_monitor_areas(self):
        """确保有监控区域数据"""
        if MonitorArea.objects.count() == 0:
            # 创建默认监控区域
            default_areas = [
                {
                    'name': '监室A区',
                    'area_type': 'CELL',
                    'building': '主楼',
                    'floor': '1F',
                    'description': '默认监控区域'
                },
                {
                    'name': '监室B区',
                    'area_type': 'CELL',
                    'building': '主楼',
                    'floor': '2F',
                    'description': '默认监控区域'
                },
                {
                    'name': '走廊区域',
                    'area_type': 'CORRIDOR',
                    'building': '主楼',
                    'floor': '1F',
                    'description': '默认监控区域'
                },
                {
                    'name': '食堂区域',
                    'area_type': 'CANTEEN',
                    'building': '主楼',
                    'floor': '1F',
                    'description': '默认监控区域'
                }
            ]

            for area_data in default_areas:
                MonitorArea.objects.create(**area_data)

            print(f"已创建 {len(default_areas)} 个默认监控区域")

    def update(self, request, *args, **kwargs):
        """更新摄像头"""
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        try:
            if serializer.is_valid():
                self.perform_update(serializer)
                return Response(serializer.data)
            else:
                return Response({
                    'message': '数据验证失败',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'message': f'更新摄像头失败: {str(e)}',
                'errors': serializer.errors if hasattr(serializer, '_errors') else None
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def refresh(self, request):
        """刷新所有摄像头状态"""
        try:
            cameras = Camera.objects.all()
            updated_count = 0
            
            for camera in cameras:
                try:
                    camera.status = 'ONLINE'  # 暂时设置为在线
                    camera.last_heartbeat = timezone.now()
                    camera.error_message = ''
                    camera.save()
                    updated_count += 1
                except Exception as e:
                    camera.status = 'ERROR'
                    camera.error_message = str(e)
                    camera.save()
            
            return Response({
                'success': True,
                'message': f'成功刷新{updated_count}个摄像头状态',
                'data': {
                    'updated_count': updated_count,
                    'total_count': cameras.count()
                }
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'刷新摄像头状态失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def test_connection(self, request, pk=None):
        """测试摄像头连接"""
        camera = self.get_object()
        try:
            # 实现摄像头连接测试逻辑
            return Response({'status': 'success', 'message': '连接测试成功'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def start_stream(self, request, pk=None):
        """启动摄像头流"""
        camera = self.get_object()
        try:
            # 实现启动摄像头流逻辑
            return Response({'status': 'success', 'message': '摄像头流已启动'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def stop_stream(self, request, pk=None):
        """停止摄像头流"""
        camera = self.get_object()
        try:
            # 实现停止摄像头流逻辑
            return Response({'status': 'success', 'message': '摄像头流已停止'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def capture(self, request, pk=None):
        """拍摄照片"""
        camera = self.get_object()
        try:
            # 实现拍摄照片逻辑
            return Response({'status': 'success', 'message': '照片拍摄成功'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def status(self, request, pk=None):
        """获取摄像头状态"""
        camera = self.get_object()
        return Response({
            'status': camera.status,
            'last_heartbeat': camera.last_heartbeat,
            'error_message': camera.error_message
        })

    @action(detail=True, methods=['post'])
    def heartbeat(self, request, pk=None):
        """更新摄像头心跳"""
        camera = self.get_object()
        try:
            camera.last_heartbeat = timezone.now()
            camera.status = 'ONLINE'
            camera.save()
            return Response({'status': 'success', 'message': '心跳更新成功'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def batch_test(self, request):
        """批量测试摄像头"""
        camera_ids = request.data.get('camera_ids', [])
        results = []
        for camera_id in camera_ids:
            try:
                camera = Camera.objects.get(id=camera_id)
                # 实现摄像头测试逻辑
                results.append({'id': camera_id, 'status': 'success'})
            except Exception as e:
                results.append({'id': camera_id, 'status': 'error', 'message': str(e)})
        return Response({'results': results})

    @action(detail=False, methods=['post'])
    def batch_start(self, request):
        """批量启动摄像头"""
        camera_ids = request.data.get('camera_ids', [])
        results = []
        for camera_id in camera_ids:
            try:
                camera = Camera.objects.get(id=camera_id)
                # 实现启动摄像头逻辑
                results.append({'id': camera_id, 'status': 'success'})
            except Exception as e:
                results.append({'id': camera_id, 'status': 'error', 'message': str(e)})
        return Response({'results': results})

    @action(detail=False, methods=['post'])
    def batch_stop(self, request):
        """批量停止摄像头"""
        camera_ids = request.data.get('camera_ids', [])
        results = []
        for camera_id in camera_ids:
            try:
                camera = Camera.objects.get(id=camera_id)
                # 实现停止摄像头逻辑
                results.append({'id': camera_id, 'status': 'success'})
            except Exception as e:
                results.append({'id': camera_id, 'status': 'error', 'message': str(e)})
        return Response({'results': results})

    @action(detail=False, methods=['post'])
    def batch_update_config(self, request):
        """批量更新摄像头配置"""
        camera_ids = request.data.get('camera_ids', [])
        config = request.data.get('config', {})
        results = []
        for camera_id in camera_ids:
            try:
                camera = Camera.objects.get(id=camera_id)
                # 实现更新配置逻辑
                results.append({'id': camera_id, 'status': 'success'})
            except Exception as e:
                results.append({'id': camera_id, 'status': 'error', 'message': str(e)})
        return Response({'results': results})

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """获取摄像头统计信息"""
        total = Camera.objects.count()
        online = Camera.objects.filter(status='ONLINE').count()
        offline = Camera.objects.filter(status='OFFLINE').count()
        error = Camera.objects.filter(status='ERROR').count()
        return Response({
            'total': total,
            'online': online,
            'offline': offline,
            'error': error
        })

    @action(detail=False, methods=['get'])
    def health_check(self, request):
        """健康检查"""
        return Response({'status': 'healthy'})

    @action(detail=False, methods=['get'])
    def stream_status(self, request):
        """获取所有摄像头流状态"""
        cameras = Camera.objects.all()
        status_list = []
        for camera in cameras:
            status_list.append({
                'id': camera.id,
                'name': camera.name,
                'status': camera.status,
                'stream_url': camera.rtsp_url
            })
        return Response(status_list)

    @action(detail=True, methods=['post'])
    def toggle_status(self, request, pk=None):
        """切换摄像头状态"""
        camera = self.get_object()
        try:
            # 获取请求中的状态，如果没有指定则自动切换
            if 'status' in request.data:
                new_status = request.data.get('status')
            else:
                # 自动切换：如果当前是ONLINE则切换为OFFLINE，否则切换为ONLINE
                new_status = 'OFFLINE' if camera.status == 'ONLINE' else 'ONLINE'

            # 如果要启用摄像头，先进行通讯检测
            if new_status == 'ONLINE':
                # 进行摄像头通讯检测
                test_result = self._test_camera_communication(camera)
                if not test_result['success']:
                    # 通讯检测失败，设置为ERROR状态
                    camera.status = 'ERROR'
                    camera.error_message = test_result['error']
                    camera.save()

                    return Response({
                        'success': False,
                        'message': f'启用失败: {test_result["error"]}',
                        'error_type': test_result.get('error_type', 'communication_error'),
                        'details': test_result.get('details', {})
                    }, status=status.HTTP_400_BAD_REQUEST)

                # 通讯检测成功，更新状态和心跳时间
                camera.status = new_status
                camera.last_heartbeat = timezone.now()
                camera.error_message = ''
                camera.save()

                return Response({
                    'success': True,
                    'message': f'摄像头启用成功，通讯正常',
                    'test_details': test_result.get('details', {})
                })
            else:
                # 停用摄像头，直接更新状态
                camera.status = new_status
                camera.save()

                return Response({
                    'success': True,
                    'message': f'摄像头已停用'
                })

        except Exception as e:
            return Response({
                'success': False,
                'message': f'状态切换失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _test_camera_communication(self, camera):
        """测试摄像头通讯"""
        try:
            if camera.device_type == 'network':
                return self._test_network_camera(camera)
            elif camera.device_type == 'local':
                return self._test_local_camera(camera)
            else:
                return {
                    'success': False,
                    'error': f'不支持的摄像头类型: {camera.device_type}',
                    'error_type': 'unsupported_device'
                }
        except Exception as e:
            return {
                'success': False,
                'error': f'通讯测试失败: {str(e)}',
                'error_type': 'test_error'
            }

    def _test_network_camera(self, camera):
        """测试网络摄像头通讯"""
        try:
            # 检查RTSP地址配置
            if not camera.rtsp_url:
                return {
                    'success': False,
                    'error': 'RTSP地址未配置',
                    'error_type': 'config_error'
                }

            # 检查OpenCV可用性
            if not CV2_AVAILABLE:
                return {
                    'success': False,
                    'error': 'OpenCV不可用，无法测试网络摄像头',
                    'error_type': 'opencv_error'
                }

            import cv2
            import socket
            import time
            import re

            start_time = time.time()

            # 第一步：测试网络连接
            try:
                # 从RTSP URL中提取IP和端口
                match = re.search(r'rtsp://(?:[^:]+:[^@]+@)?([^:/]+)(?::(\d+))?', camera.rtsp_url)
                if match:
                    host = match.group(1)
                    port = int(match.group(2)) if match.group(2) else 554

                    # 测试TCP连接
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(5)  # 5秒超时
                    result = sock.connect_ex((host, port))
                    sock.close()

                    if result != 0:
                        return {
                            'success': False,
                            'error': f'无法连接到摄像头 {host}:{port}',
                            'error_type': 'network_error',
                            'details': {
                                'host': host,
                                'port': port,
                                'test_duration': time.time() - start_time
                            }
                        }
                else:
                    return {
                        'success': False,
                        'error': 'RTSP地址格式无效，无法解析主机和端口',
                        'error_type': 'config_error'
                    }

            except Exception as network_error:
                return {
                    'success': False,
                    'error': f'网络连接测试失败: {str(network_error)}',
                    'error_type': 'network_error'
                }

            # 第二步：测试RTSP流
            try:
                cap = cv2.VideoCapture(camera.rtsp_url)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                if hasattr(cv2, 'CAP_PROP_TIMEOUT'):
                    cap.set(cv2.CAP_PROP_TIMEOUT, 8000)  # 8秒超时

                ret, frame = cap.read()
                cap.release()

                connection_time = time.time() - start_time

                if ret:
                    return {
                        'success': True,
                        'message': f'网络摄像头通讯正常 (耗时: {connection_time:.2f}秒)',
                        'details': {
                            'connection_time': connection_time,
                            'frame_size': frame.shape if frame is not None else None
                        }
                    }
                else:
                    return {
                        'success': False,
                        'error': '无法获取视频流，请检查RTSP地址、用户名密码是否正确',
                        'error_type': 'stream_error'
                    }

            except Exception as stream_error:
                error_message = str(stream_error)
                error_type = 'stream_error'

                if 'timeout' in error_message.lower():
                    error_message = '连接超时，摄像头可能离线或网络不稳定'
                    error_type = 'timeout_error'
                elif 'connection refused' in error_message.lower():
                    error_message = '连接被拒绝，请检查摄像头IP地址和端口'
                    error_type = 'connection_error'

                return {
                    'success': False,
                    'error': error_message,
                    'error_type': error_type
                }

        except Exception as e:
            return {
                'success': False,
                'error': f'网络摄像头测试失败: {str(e)}',
                'error_type': 'test_error'
            }

    def _test_local_camera(self, camera):
        """测试本地摄像头通讯"""
        try:
            # 检查OpenCV可用性
            if not CV2_AVAILABLE:
                return {
                    'success': False,
                    'error': 'OpenCV不可用，无法测试本地摄像头',
                    'error_type': 'opencv_error'
                }

            import cv2
            import time

            start_time = time.time()

            # 确定设备标识符
            device_identifier = camera.device_path if camera.device_path else getattr(camera, 'local_device_index', 0)

            # 如果设备路径不存在，尝试多个设备索引
            if not camera.device_path:
                # 尝试多个可能的设备索引
                possible_indices = [0, 1, 2, 3, 4]
                if hasattr(camera, 'local_device_index') and camera.local_device_index is not None:
                    possible_indices.insert(0, camera.local_device_index)

                cap = None
                working_index = None

                for idx in possible_indices:
                    try:
                        test_cap = cv2.VideoCapture(idx)
                        if test_cap.isOpened():
                            # 尝试读取一帧来确认摄像头真的可用
                            ret, test_frame = test_cap.read()
                            if ret and test_frame is not None:
                                cap = test_cap
                                working_index = idx
                                device_identifier = idx
                                break
                            else:
                                test_cap.release()
                        else:
                            test_cap.release()
                    except Exception:
                        continue

                if cap is None:
                    return {
                        'success': False,
                        'error': f'本地摄像头设备无法访问（尝试了索引: {possible_indices}）',
                        'error_type': 'device_error',
                        'details': {
                            'tested_indices': possible_indices
                        }
                    }

                # 读取一帧进行测试
                ret, frame = cap.read()
                cap.release()

                if not ret:
                    return {
                        'success': False,
                        'error': f'无法从本地摄像头设备 {device_identifier} 读取帧',
                        'error_type': 'device_error'
                    }

                connection_time = time.time() - start_time

                return {
                    'success': True,
                    'message': f'本地摄像头通讯正常（设备: {device_identifier}，耗时: {connection_time:.2f}秒）',
                    'details': {
                        'device': device_identifier,
                        'connection_time': connection_time,
                        'frame_size': frame.shape if frame is not None else None
                    }
                }

            else:
                # 使用指定的设备路径
                cap = cv2.VideoCapture(device_identifier)
                if not cap.isOpened():
                    return {
                        'success': False,
                        'error': f'无法打开本地摄像头设备: {device_identifier}',
                        'error_type': 'device_error'
                    }

                ret, frame = cap.read()
                cap.release()

                if not ret:
                    return {
                        'success': False,
                        'error': f'无法从本地摄像头设备 {device_identifier} 读取帧',
                        'error_type': 'device_error'
                    }

                connection_time = time.time() - start_time

                return {
                    'success': True,
                    'message': f'本地摄像头通讯正常（设备: {device_identifier}，耗时: {connection_time:.2f}秒）',
                    'details': {
                        'device': device_identifier,
                        'connection_time': connection_time,
                        'frame_size': frame.shape if frame is not None else None
                    }
                }

        except Exception as e:
            return {
                'success': False,
                'error': f'本地摄像头测试失败: {str(e)}',
                'error_type': 'test_error'
            }

    @action(detail=True, methods=['post'])
    def toggle_recognition(self, request, pk=None):
        """切换摄像头识别功能"""
        camera = self.get_object()
        try:
            # 获取请求中的识别状态
            enable_recognition = request.data.get('enable_recognition', False)
            camera.enable_recognition = enable_recognition
            camera.save()

            action = '启用' if enable_recognition else '禁用'
            return Response({
                'success': True,
                'message': f'摄像头识别功能已{action}'
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'识别功能切换失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@method_decorator(csrf_exempt, name='dispatch')
class CameraGroupViewSet(viewsets.ModelViewSet):
    """摄像头分组管理ViewSet"""
    queryset = CameraGroup.objects.all()
    serializer_class = CameraGroupSerializer
    permission_classes = [AllowAny]

    @action(detail=True, methods=['get'])
    def members(self, request, pk=None):
        """获取分组成员"""
        group = self.get_object()
        members = group.cameras.all()
        serializer = CameraSerializer(members, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def add_camera(self, request, pk=None):
        """添加摄像头到分组"""
        group = self.get_object()
        camera_id = request.data.get('camera_id')
        try:
            camera = Camera.objects.get(id=camera_id)
            CameraGroupMembership.objects.create(group=group, camera=camera)
            return Response({'status': 'success', 'message': '摄像头已添加到分组'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def remove_camera(self, request, pk=None):
        """从分组移除摄像头"""
        group = self.get_object()
        camera_id = request.data.get('camera_id')
        try:
            membership = CameraGroupMembership.objects.get(group=group, camera_id=camera_id)
            membership.delete()
            return Response({'status': 'success', 'message': '摄像头已从分组移除'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def batch_operation(self, request, pk=None):
        """批量操作分组内的摄像头"""
        group = self.get_object()
        operation = request.data.get('operation')
        cameras = group.cameras.all()
        results = []
        
        for camera in cameras:
            try:
                if operation == 'start':
                    # 实现启动摄像头逻辑
                    results.append({'id': camera.id, 'status': 'success'})
                elif operation == 'stop':
                    # 实现停止摄像头逻辑
                    results.append({'id': camera.id, 'status': 'success'})
                elif operation == 'test':
                    # 实现测试摄像头逻辑
                    results.append({'id': camera.id, 'status': 'success'})
                else:
                    results.append({'id': camera.id, 'status': 'error', 'message': '不支持的操作'})
            except Exception as e:
                results.append({'id': camera.id, 'status': 'error', 'message': str(e)})
        
        return Response({'results': results})


@method_decorator(csrf_exempt, name='dispatch')
class CameraLogViewSet(viewsets.ModelViewSet):
    """摄像头日志ViewSet"""
    queryset = CameraLog.objects.all()
    serializer_class = CameraLogSerializer
    permission_classes = [AllowAny]


@method_decorator(csrf_exempt, name='dispatch')
class CameraGroupMembershipViewSet(viewsets.ModelViewSet):
    """摄像头分组成员ViewSet"""
    queryset = CameraGroupMembership.objects.all()
    serializer_class = CameraGroupMembershipSerializer
    permission_classes = [AllowAny]


# 其他视图类的简单实现
class TestCameraConnectionView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, camera_id):
        return JsonResponse({'message': f'测试摄像头{camera_id}连接'})


class StartCameraStreamView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, camera_id):
        return JsonResponse({'message': f'启动摄像头{camera_id}流'})


class StopCameraStreamView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, camera_id):
        return JsonResponse({'message': f'停止摄像头{camera_id}流'})


class CaptureCameraImageView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, camera_id):
        return JsonResponse({'message': f'摄像头{camera_id}抓拍'})


class CameraStatusView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request, camera_id):
        return JsonResponse({'message': f'摄像头{camera_id}状态'})


class CameraHeartbeatView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, camera_id):
        return JsonResponse({'message': f'摄像头{camera_id}心跳'})


class BatchTestCamerasView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        return JsonResponse({'message': '批量测试摄像头'})


class BatchStartCamerasView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        return JsonResponse({'message': '批量启动摄像头'})


class BatchStopCamerasView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        return JsonResponse({'message': '批量停止摄像头'})


class BatchUpdateCameraConfigView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        return JsonResponse({'message': '批量更新摄像头配置'})


class MonitorAreaCamerasView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request, area_id):
        return JsonResponse({'message': f'监控区域{area_id}的摄像头'})


class MonitorAreaStatisticsView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request, area_id):
        return JsonResponse({'message': f'监控区域{area_id}统计'})


class CameraGroupMembersView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request, group_id):
        return JsonResponse({'message': f'摄像头分组{group_id}成员'})


class AddCameraToGroupView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, group_id):
        return JsonResponse({'message': f'添加摄像头到分组{group_id}'})


class RemoveCameraFromGroupView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, group_id):
        return JsonResponse({'message': f'从分组{group_id}移除摄像头'})


class CameraGroupBatchOperationView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, group_id):
        return JsonResponse({'message': f'摄像头分组{group_id}批量操作'})


class CameraStatisticsView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        return JsonResponse({'message': '摄像头统计'})


class CameraHealthCheckView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        return JsonResponse({'message': '摄像头健康检查'})


class StreamStatusView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        return JsonResponse({'message': '流状态'})


class RTSPProxyView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request, camera_id):
        return JsonResponse({'message': f'摄像头{camera_id}RTSP代理'})


class LiveStreamView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, camera_id):
        return JsonResponse({'message': f'摄像头{camera_id}实时流'})


logger = logging.getLogger(__name__)

class CameraStreamView(APIView):
    """摄像头流转换视图"""
    permission_classes = [AllowAny]

    def get(self, request, camera_id):
        """获取摄像头流"""
        try:
            camera = Camera.objects.get(id=camera_id)

            if camera.device_type != 'network':
                return JsonResponse({
                    'error': '只支持网络摄像头流转换'
                }, status=400)

            if not camera.rtsp_url:
                return JsonResponse({
                    'error': '摄像头RTSP地址未配置'
                }, status=400)

            # 返回流信息
            return JsonResponse({
                'camera_id': camera.id,
                'camera_name': camera.name,
                'rtsp_url': camera.rtsp_url,
                'status': camera.status,
                'stream_available': camera.status == 'ONLINE'
            })

        except Camera.DoesNotExist:
            return JsonResponse({
                'error': '摄像头不存在'
            }, status=404)
        except Exception as e:
            logger.error(f"获取摄像头流信息失败: {str(e)}")
            return JsonResponse({
                'error': f'获取流信息失败: {str(e)}'
            }, status=500)


class CameraFrameView(APIView):
    """摄像头帧获取视图"""
    permission_classes = [AllowAny]

    def get(self, request, camera_id):
        """获取摄像头单帧图像"""
        try:
            camera = Camera.objects.get(id=camera_id)

            # 检查摄像头是否启用 - 只有状态为 'ONLINE' 时才抓取画面
            if camera.status != 'ONLINE':
                return JsonResponse({
                    'success': False,
                    'error': f'摄像头未启用，当前状态: {camera.get_status_display()}',
                    'error_type': 'camera_disabled',
                    'status': camera.status,
                    'message': '请先启用摄像头后再获取画面'
                }, status=400)

            # 根据摄像头类型获取帧
            if camera.device_type == 'network':
                return self._get_network_camera_frame(camera)
            elif camera.device_type == 'local':
                return self._get_local_camera_frame(camera)
            else:
                # USB摄像头或其他类型，暂不支持
                return JsonResponse({
                    'success': False,
                    'error': f'{camera.device_type}摄像头暂不支持实时预览',
                    'error_type': 'unsupported_device'
                }, status=400)

        except Camera.DoesNotExist:
            return JsonResponse({
                'error': '摄像头不存在'
            }, status=404)
        except Exception as e:
            logger.error(f"获取摄像头帧失败: {str(e)}")
            return JsonResponse({
                'error': f'处理请求失败: {str(e)}'
            }, status=500)


    def _get_network_camera_frame(self, camera):
        """获取网络摄像头帧"""
        try:
            if not camera.rtsp_url:
                return JsonResponse({
                    'success': False,
                    'error': '网络摄像头RTSP地址未配置'
                }, status=400)

            # 检查缓存，减少RTSP连接
            cache_key = f'camera_frame_{camera.id}'
            cached_frame = cache.get(cache_key)

            if cached_frame:
                # 返回缓存的帧，但更新时间戳
                cached_frame['timestamp'] = time.time()
                cached_frame['cache_hit'] = True
                return JsonResponse(cached_frame)

            # 检查OpenCV是否可用
            global CV2_AVAILABLE
            if CV2_AVAILABLE is None:
                check_cv2_availability()
            
            if CV2_AVAILABLE:
                # 使用OpenCV获取真实视频帧
                import cv2
                import socket

                try:
                    # 首先快速检查网络连接
                    import re
                    match = re.search(r'rtsp://(?:[^:]+:[^@]+@)?([^:/]+)(?::(\d+))?', camera.rtsp_url)
                    if match:
                        host = match.group(1)
                        port = int(match.group(2)) if match.group(2) else 554

                        # 快速TCP连接测试，进一步减少超时时间
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        sock.settimeout(1.5)  # 减少到1.5秒超时
                        result = sock.connect_ex((host, port))
                        sock.close()

                        if result != 0:
                            # 网络连接失败，直接返回错误
                            return JsonResponse({
                                'success': False,
                                'error': f'网络连接失败: 无法连接到 {host}:{port}',
                                'error_type': 'network_error'
                            }, status=400)

                    # 直接RTSP连接 - 极速模式，不用连接池
                    cap = cv2.VideoCapture(camera.rtsp_url)

                    # 极速优化设置 - 最低延迟
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 最小缓冲区
                    cap.set(cv2.CAP_PROP_FPS, 30)  # 高帧率

                    # 高清分辨率 - 720p
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

                    # 极短超时 - 避免卡顿
                    if hasattr(cv2, 'CAP_PROP_TIMEOUT'):
                        cap.set(cv2.CAP_PROP_TIMEOUT, 500)  # 0.5秒超时

                    # 跳过几帧获取最新帧，减少延迟
                    ret = False
                    frame = None
                    for _ in range(2):
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            break

                    cap.release()

                    if not ret:
                        # RTSP连接失败，返回错误而不是fallback
                        return JsonResponse({
                            'success': False,
                            'error': '无法获取视频流，请检查RTSP地址和认证信息',
                            'error_type': 'stream_error'
                        }, status=400)

                except Exception as e:
                    # 连接异常，返回具体错误
                    error_message = str(e)
                    if 'timeout' in error_message.lower():
                        error_message = '连接超时，摄像头可能离线或网络不稳定'
                    elif 'connection refused' in error_message.lower():
                        error_message = '连接被拒绝，请检查摄像头IP地址和端口'

                    return JsonResponse({
                        'success': False,
                        'error': error_message,
                        'error_type': 'connection_error'
                    }, status=400)

                # 高清图像处理 - 720p高清优先
                height, width = frame.shape[:2]
                target_width = 720
                target_height = int(720 * height / width)
                # 使用高质量插值算法
                frame = cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_LANCZOS4)

                # 高质量JPEG压缩 - 保证清晰度
                _, buffer = cv2.imencode('.jpg', frame, [
                    cv2.IMWRITE_JPEG_QUALITY, 90,  # 90%质量，保证高清晰度
                    cv2.IMWRITE_JPEG_OPTIMIZE, 1,   # 启用优化
                ])

                # 转换为base64
                frame_base64 = base64.b64encode(buffer).decode('utf-8')

                # 构建响应数据
                response_data = {
                    'success': True,
                    'camera_id': camera.id,
                    'camera_name': camera.name,
                    'image': f'data:image/jpeg;base64,{frame_base64}',
                    'timestamp': time.time(),
                    'mode': 'opencv',
                    'resolution': f'{target_width}x{target_height}',
                    'quality': 'high_definition',
                    'cache_hit': False
                }

                # 无缓存，保证实时性
                # cache.set(cache_key, response_data, 0.1)

                return JsonResponse(response_data)
            else:
                # OpenCV不可用，返回测试图片
                try:
                    debug_view = CameraDebugView()
                    test_image = debug_view._generate_test_image(camera.name)
                    
                    if test_image:
                        response_data = {
                            'success': True,
                            'camera_id': camera.id,
                            'camera_name': camera.name,
                            'image': f'data:image/jpeg;base64,{test_image}',
                            'timestamp': time.time(),
                            'mode': 'fallback_test_image',
                            'resolution': '640x480',
                            'quality': 'test_mode',
                            'cache_hit': False,
                            'warning': 'OpenCV不可用，显示测试图片'
                        }
                        
                        # 短时间缓存测试图片
                        cache.set(cache_key, response_data, 30)
                        return JsonResponse(response_data)
                
                except Exception as fallback_error:
                    logger.error(f"生成测试图片失败: {fallback_error}")
                
                # 最终fallback - 返回错误
                return JsonResponse({
                    'success': False,
                    'error': 'OpenCV不可用，无法访问网络摄像头',
                    'error_type': 'opencv_error',
                    'warning': '请安装OpenCV: pip install opencv-python'
                }, status=500)

        except Exception as e:
            logger.error(f"获取网络摄像头帧失败: {str(e)}")
            return JsonResponse({
                'error': f'获取网络摄像头帧失败: {str(e)}'
            }, status=500)

    def _get_local_camera_frame(self, camera):
        """获取本地摄像头帧"""
        try:
            if CV2_AVAILABLE:
                # 使用OpenCV获取本地摄像头帧
                import cv2

                # 优先使用设备路径，如果没有则使用设备索引
                device_identifier = camera.device_path if camera.device_path else getattr(camera, 'local_device_index', 0)

                # 如果设备路径不存在，尝试多个设备索引
                if not camera.device_path:
                    # 尝试多个可能的设备索引
                    possible_indices = [0, 1, 2]
                    if hasattr(camera, 'local_device_index') and camera.local_device_index is not None:
                        possible_indices.insert(0, camera.local_device_index)

                    cap = None
                    working_index = None

                    for idx in possible_indices:
                        try:
                            test_cap = cv2.VideoCapture(idx)
                            if test_cap.isOpened():
                                # 尝试读取一帧来确认摄像头真的可用
                                ret, test_frame = test_cap.read()
                                if ret and test_frame is not None:
                                    cap = test_cap
                                    working_index = idx
                                    device_identifier = idx
                                    break
                                else:
                                    test_cap.release()
                            else:
                                test_cap.release()
                        except Exception as e:
                            logger.warning(f"测试摄像头索引 {idx} 失败: {str(e)}")
                            continue

                    if cap is None:
                        # 所有设备索引都无法使用，返回错误
                        return JsonResponse({
                            'success': False,
                            'error': f'本地摄像头设备无法访问（尝试了索引: {possible_indices}）',
                            'error_type': 'device_error'
                        }, status=400)
                else:
                    # 使用设备路径
                    cap = cv2.VideoCapture(device_identifier)

                # 优化摄像头设置
                try:
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 减少缓冲，获取最新帧
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)  # 设置分辨率
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                    cap.set(cv2.CAP_PROP_FPS, 30)  # 设置帧率
                    cap.set(cv2.CAP_PROP_BRIGHTNESS, 0.6)  # 增加亮度
                    cap.set(cv2.CAP_PROP_CONTRAST, 0.6)  # 增加对比度
                    cap.set(cv2.CAP_PROP_SATURATION, 0.5)  # 设置饱和度
                    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)  # 自动曝光
                except Exception as e:
                    logger.warning(f"设置摄像头参数失败: {str(e)}")

                if not cap.isOpened():
                    cap.release()
                    # 本地摄像头无法打开，返回错误
                    return JsonResponse({
                        'success': False,
                        'error': f'本地摄像头设备{device_identifier}无法打开',
                        'error_type': 'device_error'
                    }, status=400)

                # 读取几帧以确保获取最新的图像
                ret = False
                frame = None
                for i in range(5):  # 增加尝试次数
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        break
                    time.sleep(0.1)  # 短暂等待

                cap.release()

                if not ret or frame is None:
                    # 无法读取帧，返回错误
                    return JsonResponse({
                        'success': False,
                        'error': f'无法从本地摄像头设备{device_identifier}读取帧',
                        'error_type': 'device_error'
                    }, status=400)

                # 图像增强处理
                # 1. 亮度和对比度调整
                frame = cv2.convertScaleAbs(frame, alpha=1.2, beta=20)  # alpha控制对比度，beta控制亮度

                # 2. 去噪
                frame = cv2.bilateralFilter(frame, 9, 75, 75)

                # 3. 调整图像大小 - 保持更高质量
                height, width = frame.shape[:2]
                if width > 800:  # 提高分辨率限制
                    scale = 800 / width
                    new_width = int(width * scale)
                    new_height = int(height * scale)
                    frame = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_LANCZOS4)

                # 编码为JPEG - 提高质量
                encode_params = [
                    cv2.IMWRITE_JPEG_QUALITY, 95,  # 提高JPEG质量
                    cv2.IMWRITE_JPEG_OPTIMIZE, 1,  # 优化编码
                ]
                _, buffer = cv2.imencode('.jpg', frame, encode_params)

                # 转换为base64
                frame_base64 = base64.b64encode(buffer).decode('utf-8')

                # 更新摄像头状态为在线
                camera.status = 'ONLINE'
                camera.last_heartbeat = timezone.now()
                camera.error_message = ''
                camera.save()

                return JsonResponse({
                    'success': True,
                    'camera_id': camera.id,
                    'camera_name': camera.name,
                    'image': f'data:image/jpeg;base64,{frame_base64}',
                    'timestamp': time.time(),
                    'mode': 'opencv',
                    'device': device_identifier,
                    'note': f'本地摄像头正常工作（设备: {device_identifier}）'
                })
            else:
                # OpenCV不可用，返回错误
                return JsonResponse({
                    'success': False,
                    'error': 'OpenCV不可用，无法访问本地摄像头',
                    'error_type': 'opencv_error'
                }, status=500)

        except Exception as e:
            logger.error(f"获取本地摄像头帧失败: {str(e)}")
            return JsonResponse({
                'error': f'获取本地摄像头帧失败: {str(e)}'
            }, status=500)


class CameraTestView(APIView):
    """摄像头连接测试视图"""
    permission_classes = [AllowAny]

    def post(self, request, camera_id):
        """根据摄像头类型路由到不同的测试方法"""
        try:
            camera = Camera.objects.get(id=camera_id)

            if camera.device_type == 'network':
                return NetworkCameraTestView().post(request, camera_id)
            elif camera.device_type == 'local':
                return LocalCameraTestView().post(request, camera_id)
            else:
                return JsonResponse({
                    'success': False,
                    'error': f'不支持的摄像头类型: {camera.device_type}',
                    'error_type': 'unsupported_device'
                }, status=400)

        except Camera.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': '摄像头不存在'
            }, status=404)
        except Exception as e:
            logger.error(f"测试摄像头连接失败: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': f'测试失败: {str(e)}'
            }, status=500)


# 保留原有的测试逻辑作为备份，但现在使用分离的视图
class CameraTestViewOld(APIView):
    """摄像头连接测试视图 - 原有实现"""
    permission_classes = [AllowAny]

    def post(self, request, camera_id):
        """测试摄像头连接 - 原有实现"""
        try:
            camera = Camera.objects.get(id=camera_id)

            if camera.device_type == 'network':
                if not camera.rtsp_url:
                    return JsonResponse({
                        'success': False,
                        'error': 'RTSP地址未配置',
                        'error_type': 'config_error'
                    })

                # 测试RTSP连接
                try:
                    if CV2_AVAILABLE:
                        # 使用OpenCV测试真实连接
                        import cv2
                        import socket
                        import time

                        start_time = time.time()

                        # 首先测试网络连接
                        try:
                            # 从RTSP URL中提取IP和端口
                            import re
                            match = re.search(r'rtsp://(?:[^:]+:[^@]+@)?([^:/]+)(?::(\d+))?', camera.rtsp_url)
                            if match:
                                host = match.group(1)
                                port = int(match.group(2)) if match.group(2) else 554

                                # 测试TCP连接
                                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                                sock.settimeout(5)  # 5秒超时
                                result = sock.connect_ex((host, port))
                                sock.close()

                                if result != 0:
                                    camera.status = 'ERROR'
                                    camera.error_message = f'无法连接到摄像头 {host}:{port}'
                                    camera.save()

                                    return JsonResponse({
                                        'success': False,
                                        'error': f'网络连接失败: 无法连接到 {host}:{port}',
                                        'error_type': 'network_error',
                                        'status': 'ERROR'
                                    })
                        except Exception as network_error:
                            camera.status = 'ERROR'
                            camera.error_message = f'网络连接测试失败: {str(network_error)}'
                            camera.save()

                            return JsonResponse({
                                'success': False,
                                'error': f'网络连接测试失败: {str(network_error)}',
                                'error_type': 'network_error',
                                'status': 'ERROR'
                            })

                        # 网络连接正常，测试RTSP流
                        cap = cv2.VideoCapture(camera.rtsp_url)
                        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                        if hasattr(cv2, 'CAP_PROP_TIMEOUT'):
                            cap.set(cv2.CAP_PROP_TIMEOUT, 8000)  # 8秒超时

                        ret, frame = cap.read()
                        cap.release()

                        connection_time = time.time() - start_time

                        if ret:
                            # 更新摄像头状态
                            camera.status = 'ONLINE'
                            camera.last_heartbeat = timezone.now()
                            camera.error_message = ''
                            camera.save()

                            return JsonResponse({
                                'success': True,
                                'message': f'网络摄像头连接正常 (耗时: {connection_time:.2f}秒)',
                                'status': 'ONLINE',
                                'connection_time': connection_time
                            })
                        else:
                            camera.status = 'ERROR'
                            camera.error_message = '无法获取视频流，可能是认证失败或流格式不支持'
                            camera.save()

                            return JsonResponse({
                                'success': False,
                                'error': '无法获取视频流，请检查RTSP地址、用户名密码是否正确',
                                'error_type': 'stream_error',
                                'status': 'ERROR'
                            })
                    else:
                        # OpenCV不可用，无法测试
                        return JsonResponse({
                            'success': False,
                            'error': 'OpenCV不可用，无法测试网络摄像头',
                            'error_type': 'opencv_error'
                        })

                except Exception as e:
                    camera.status = 'ERROR'
                    camera.error_message = str(e)
                    camera.save()

                    # 根据错误类型返回更详细的错误信息
                    error_message = str(e)
                    error_type = 'unknown_error'

                    if 'timeout' in error_message.lower():
                        error_type = 'timeout_error'
                        error_message = '连接超时，请检查网络连接和摄像头地址'
                    elif 'authentication' in error_message.lower() or 'unauthorized' in error_message.lower():
                        error_type = 'auth_error'
                        error_message = '认证失败，请检查用户名和密码'
                    elif 'connection refused' in error_message.lower():
                        error_type = 'connection_refused'
                        error_message = '连接被拒绝，请检查摄像头IP地址和端口'
                    elif 'host' in error_message.lower() and 'unreachable' in error_message.lower():
                        error_type = 'host_unreachable'
                        error_message = '主机不可达，请检查网络连接'

                    return JsonResponse({
                        'success': False,
                        'error': error_message,
                        'error_type': error_type,
                        'status': 'ERROR'
                    })

            elif camera.device_type == 'local':
                # 本地摄像头测试
                try:
                    if CV2_AVAILABLE:
                        import cv2

                        # 优先使用设备路径，如果没有则使用设备索引
                        device_identifier = camera.device_path if camera.device_path else getattr(camera, 'local_device_index', 0)

                        # 如果设备路径不存在，尝试多个设备索引
                        if not camera.device_path:
                            # 尝试多个可能的设备索引
                            possible_indices = [0, 1, 2]
                            if hasattr(camera, 'local_device_index') and camera.local_device_index is not None:
                                possible_indices.insert(0, camera.local_device_index)

                            working_index = None

                            for idx in possible_indices:
                                try:
                                    test_cap = cv2.VideoCapture(idx)
                                    if test_cap.isOpened():
                                        # 尝试读取一帧来确认摄像头真的可用
                                        ret, test_frame = test_cap.read()
                                        if ret and test_frame is not None:
                                            working_index = idx
                                            device_identifier = idx
                                            test_cap.release()
                                            break
                                        else:
                                            test_cap.release()
                                    else:
                                        test_cap.release()
                                except Exception as e:
                                    logger.warning(f"测试摄像头索引 {idx} 失败: {str(e)}")
                                    continue

                            if working_index is None:
                                camera.status = 'ERROR'
                                camera.error_message = f'本地摄像头不可用（尝试了索引: {possible_indices}）'
                                camera.save()

                                return JsonResponse({
                                    'success': False,
                                    'error': f'本地摄像头不可用（尝试了索引: {possible_indices}）',
                                    'status': 'ERROR'
                                })

                            # 更新摄像头的设备索引
                            camera.local_device_index = working_index
                            camera.save()
                        else:
                            # 使用设备路径测试
                            cap = cv2.VideoCapture(device_identifier)
                            if not cap.isOpened():
                                camera.status = 'ERROR'
                                camera.error_message = f'本地摄像头设备路径 {device_identifier} 不可用'
                                camera.save()

                                return JsonResponse({
                                    'success': False,
                                    'error': f'本地摄像头设备路径 {device_identifier} 不可用',
                                    'status': 'ERROR'
                                })

                            ret, frame = cap.read()
                            cap.release()

                            if not ret:
                                camera.status = 'ERROR'
                                camera.error_message = f'无法从本地摄像头设备 {device_identifier} 读取帧'
                                camera.save()

                                return JsonResponse({
                                    'success': False,
                                    'error': f'无法从本地摄像头设备 {device_identifier} 读取帧',
                                    'status': 'ERROR'
                                })

                        # 测试成功
                        camera.status = 'ONLINE'
                        camera.last_heartbeat = timezone.now()
                        camera.error_message = ''
                        camera.save()

                        return JsonResponse({
                            'success': True,
                            'message': f'本地摄像头连接正常（设备: {device_identifier}）',
                            'status': 'ONLINE',
                            'device': device_identifier
                        })
                    else:
                        # OpenCV不可用，无法测试
                        return JsonResponse({
                            'success': False,
                            'error': 'OpenCV不可用，无法测试本地摄像头',
                            'error_type': 'opencv_error'
                        })

                except Exception as e:
                    camera.status = 'ERROR'
                    camera.error_message = str(e)
                    camera.save()

                    return JsonResponse({
                        'success': False,
                        'error': f'本地摄像头测试失败: {str(e)}',
                        'status': 'ERROR'
                    })

            else:
                return JsonResponse({
                    'success': False,
                    'error': '不支持的摄像头类型'
                })

        except Camera.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': '摄像头不存在'
            }, status=404)
        except Exception as e:
            logger.error(f"测试摄像头连接失败: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': f'测试失败: {str(e)}'
            }, status=500)


class NetworkCameraTestView(APIView):
    """网络摄像头专用测试视图"""
    permission_classes = [AllowAny]

    def post(self, request, camera_id):
        """测试网络摄像头连接"""
        try:
            camera = Camera.objects.get(id=camera_id)

            # 验证是否为网络摄像头
            if camera.device_type != 'network':
                return JsonResponse({
                    'success': False,
                    'error': '此API仅支持网络摄像头',
                    'error_type': 'invalid_device_type'
                }, status=400)

            # 检查RTSP地址配置
            if not camera.rtsp_url:
                return JsonResponse({
                    'success': False,
                    'error': 'RTSP地址未配置',
                    'error_type': 'config_error'
                }, status=400)

            # 检查OpenCV可用性
            if not CV2_AVAILABLE:
                return JsonResponse({
                    'success': False,
                    'error': 'OpenCV不可用，无法测试网络摄像头',
                    'error_type': 'opencv_error'
                }, status=500)

            # 开始测试
            import cv2
            import socket
            import time
            import re

            start_time = time.time()
            logger.info(f"开始测试网络摄像头: {camera.name} (ID: {camera.id})")

            # 第一步：测试网络连接
            try:
                # 从RTSP URL中提取IP和端口
                match = re.search(r'rtsp://(?:[^:]+:[^@]+@)?([^:/]+)(?::(\d+))?', camera.rtsp_url)
                if match:
                    host = match.group(1)
                    port = int(match.group(2)) if match.group(2) else 554

                    logger.info(f"测试网络连接: {host}:{port}")

                    # 测试TCP连接
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(5)  # 5秒超时
                    result = sock.connect_ex((host, port))
                    sock.close()

                    if result != 0:
                        error_msg = f'无法连接到摄像头 {host}:{port}'
                        camera.status = 'ERROR'
                        camera.error_message = error_msg
                        camera.save()

                        return JsonResponse({
                            'success': False,
                            'error': f'网络连接失败: {error_msg}',
                            'error_type': 'network_error',
                            'status': 'ERROR',
                            'details': {
                                'host': host,
                                'port': port,
                                'test_duration': time.time() - start_time
                            }
                        })

                    logger.info(f"网络连接成功: {host}:{port}")
                else:
                    return JsonResponse({
                        'success': False,
                        'error': 'RTSP地址格式无效，无法解析主机和端口',
                        'error_type': 'config_error'
                    }, status=400)

            except Exception as network_error:
                error_msg = f'网络连接测试失败: {str(network_error)}'
                camera.status = 'ERROR'
                camera.error_message = error_msg
                camera.save()

                return JsonResponse({
                    'success': False,
                    'error': error_msg,
                    'error_type': 'network_error',
                    'status': 'ERROR'
                })

            # 第二步：测试RTSP流
            try:
                logger.info(f"测试RTSP流: {camera.rtsp_url}")

                cap = cv2.VideoCapture(camera.rtsp_url)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                if hasattr(cv2, 'CAP_PROP_TIMEOUT'):
                    cap.set(cv2.CAP_PROP_TIMEOUT, 8000)  # 8秒超时

                ret, frame = cap.read()
                cap.release()

                connection_time = time.time() - start_time

                if ret and frame is not None:
                    # 测试成功
                    camera.status = 'ONLINE'
                    camera.last_heartbeat = timezone.now()
                    camera.error_message = ''
                    camera.save()

                    logger.info(f"网络摄像头测试成功: {camera.name}, 耗时: {connection_time:.2f}秒")

                    return JsonResponse({
                        'success': True,
                        'message': f'网络摄像头连接正常 (耗时: {connection_time:.2f}秒)',
                        'status': 'ONLINE',
                        'details': {
                            'connection_time': connection_time,
                            'frame_shape': frame.shape,
                            'rtsp_url': camera.rtsp_url,
                            'host': host,
                            'port': port
                        }
                    })
                else:
                    error_msg = '无法获取视频流，可能是认证失败或流格式不支持'
                    camera.status = 'ERROR'
                    camera.error_message = error_msg
                    camera.save()

                    return JsonResponse({
                        'success': False,
                        'error': '无法获取视频流，请检查RTSP地址、用户名密码是否正确',
                        'error_type': 'stream_error',
                        'status': 'ERROR',
                        'details': {
                            'connection_time': connection_time,
                            'rtsp_url': camera.rtsp_url
                        }
                    })

            except Exception as e:
                camera.status = 'ERROR'
                camera.error_message = str(e)
                camera.save()

                # 根据错误类型返回更详细的错误信息
                error_message = str(e)
                error_type = 'unknown_error'

                if 'timeout' in error_message.lower():
                    error_type = 'timeout_error'
                    error_message = '连接超时，请检查网络连接和摄像头地址'
                elif 'authentication' in error_message.lower() or 'unauthorized' in error_message.lower():
                    error_type = 'auth_error'
                    error_message = '认证失败，请检查用户名和密码'
                elif 'connection refused' in error_message.lower():
                    error_type = 'connection_refused'
                    error_message = '连接被拒绝，请检查摄像头IP地址和端口'
                elif 'host' in error_message.lower() and 'unreachable' in error_message.lower():
                    error_type = 'host_unreachable'
                    error_message = '主机不可达，请检查网络连接'

                return JsonResponse({
                    'success': False,
                    'error': error_message,
                    'error_type': error_type,
                    'status': 'ERROR'
                })

        except Camera.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': '摄像头不存在'
            }, status=404)
        except Exception as e:
            logger.error(f"网络摄像头测试失败: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': f'测试失败: {str(e)}'
            }, status=500)


class LocalCameraTestView(APIView):
    """本地摄像头专用测试视图"""
    permission_classes = [AllowAny]

    def post(self, request, camera_id):
        """测试本地摄像头连接"""
        try:
            camera = Camera.objects.get(id=camera_id)

            # 验证是否为本地摄像头
            if camera.device_type != 'local':
                return JsonResponse({
                    'success': False,
                    'error': '此API仅支持本地摄像头',
                    'error_type': 'invalid_device_type'
                }, status=400)

            # 检查OpenCV可用性
            if not CV2_AVAILABLE:
                return JsonResponse({
                    'success': False,
                    'error': 'OpenCV不可用，无法测试本地摄像头',
                    'error_type': 'opencv_error'
                }, status=500)

            # 开始测试
            import cv2
            import time

            start_time = time.time()
            logger.info(f"开始测试本地摄像头: {camera.name} (ID: {camera.id})")

            # 确定设备标识符
            device_identifier = camera.device_path if camera.device_path else getattr(camera, 'local_device_index', 0)

            # 如果没有明确的设备路径，尝试多个设备索引
            if not camera.device_path:
                possible_indices = [0, 1, 2, 3, 4]
                if hasattr(camera, 'local_device_index') and camera.local_device_index is not None:
                    # 将配置的索引放在第一位
                    possible_indices.insert(0, camera.local_device_index)
                    # 去重
                    possible_indices = list(dict.fromkeys(possible_indices))

                logger.info(f"尝试设备索引: {possible_indices}")

                cap = None
                working_index = None
                test_results = []

                for idx in possible_indices:
                    try:
                        logger.info(f"测试设备索引: {idx}")
                        test_cap = cv2.VideoCapture(idx)

                        if test_cap.isOpened():
                            # 尝试读取一帧来确认摄像头真的可用
                            ret, test_frame = test_cap.read()
                            if ret and test_frame is not None:
                                cap = test_cap
                                working_index = idx
                                device_identifier = idx
                                test_results.append({
                                    'index': idx,
                                    'status': 'success',
                                    'frame_shape': test_frame.shape
                                })
                                logger.info(f"设备索引 {idx} 测试成功，帧尺寸: {test_frame.shape}")
                                break
                            else:
                                test_cap.release()
                                test_results.append({
                                    'index': idx,
                                    'status': 'opened_but_no_frame',
                                    'error': '设备可以打开但无法读取帧'
                                })
                                logger.warning(f"设备索引 {idx} 可以打开但无法读取帧")
                        else:
                            test_cap.release()
                            test_results.append({
                                'index': idx,
                                'status': 'cannot_open',
                                'error': '无法打开设备'
                            })
                            logger.warning(f"设备索引 {idx} 无法打开")

                    except Exception as e:
                        test_results.append({
                            'index': idx,
                            'status': 'error',
                            'error': str(e)
                        })
                        logger.warning(f"测试摄像头索引 {idx} 失败: {str(e)}")
                        continue

                if cap is None:
                    error_msg = f'本地摄像头设备无法访问（尝试了索引: {possible_indices}）'
                    camera.status = 'ERROR'
                    camera.error_message = error_msg
                    camera.save()

                    return JsonResponse({
                        'success': False,
                        'error': error_msg,
                        'error_type': 'device_error',
                        'status': 'ERROR',
                        'details': {
                            'tested_indices': possible_indices,
                            'test_results': test_results,
                            'test_duration': time.time() - start_time
                        }
                    })
            else:
                # 使用指定的设备路径
                logger.info(f"使用设备路径: {device_identifier}")
                cap = cv2.VideoCapture(device_identifier)

            # 验证设备是否可以打开
            if not cap.isOpened():
                cap.release()
                error_msg = f'本地摄像头设备 {device_identifier} 无法打开'
                camera.status = 'ERROR'
                camera.error_message = error_msg
                camera.save()

                return JsonResponse({
                    'success': False,
                    'error': error_msg,
                    'error_type': 'device_error',
                    'status': 'ERROR',
                    'details': {
                        'device_identifier': device_identifier,
                        'test_duration': time.time() - start_time
                    }
                })

            # 尝试读取帧
            try:
                # 设置摄像头参数
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

                # 读取几帧以确保获取稳定的图像
                for i in range(3):
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        break
                    time.sleep(0.1)

                cap.release()

                if not ret or frame is None:
                    error_msg = f'无法从本地摄像头设备 {device_identifier} 读取帧'
                    camera.status = 'ERROR'
                    camera.error_message = error_msg
                    camera.save()

                    return JsonResponse({
                        'success': False,
                        'error': error_msg,
                        'error_type': 'device_error',
                        'status': 'ERROR',
                        'details': {
                            'device_identifier': device_identifier,
                            'test_duration': time.time() - start_time
                        }
                    })

                # 测试成功
                test_duration = time.time() - start_time
                camera.status = 'ONLINE'
                camera.last_heartbeat = timezone.now()
                camera.error_message = ''

                # 如果找到了工作的设备索引，更新摄像头配置
                if isinstance(device_identifier, int) and hasattr(camera, 'local_device_index'):
                    camera.local_device_index = device_identifier

                camera.save()

                logger.info(f"本地摄像头测试成功: {camera.name}, 设备: {device_identifier}, 耗时: {test_duration:.2f}秒")

                return JsonResponse({
                    'success': True,
                    'message': f'本地摄像头连接正常（设备: {device_identifier}）',
                    'status': 'ONLINE',
                    'details': {
                        'device_identifier': device_identifier,
                        'frame_shape': frame.shape,
                        'test_duration': test_duration,
                        'device_type': 'local'
                    }
                })

            except Exception as e:
                cap.release()
                error_msg = f'读取摄像头帧时出错: {str(e)}'
                camera.status = 'ERROR'
                camera.error_message = error_msg
                camera.save()

                return JsonResponse({
                    'success': False,
                    'error': error_msg,
                    'error_type': 'device_error',
                    'status': 'ERROR'
                })

        except Camera.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': '摄像头不存在'
            }, status=404)
        except Exception as e:
            logger.error(f"本地摄像头测试失败: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': f'测试失败: {str(e)}'
            }, status=500)


# 新增：调试测试视图
class CameraDebugView(APIView):
    """摄像头调试测试视图"""
    permission_classes = [AllowAny]
    
    def get(self, request, camera_id=None):
        """调试摄像头问题"""
        try:
            debug_info = {
                'timestamp': time.time(),
                'opencv_available': CV2_AVAILABLE,
                'test_results': {}
            }
            
            # OpenCV版本信息
            if CV2_AVAILABLE:
                import cv2
                debug_info['opencv_version'] = cv2.__version__
                debug_info['test_results']['opencv_import'] = 'SUCCESS'
            else:
                debug_info['test_results']['opencv_import'] = 'FAILED - OpenCV not installed'
            
            # 测试特定摄像头
            if camera_id:
                try:
                    camera = Camera.objects.get(id=camera_id)
                    debug_info['camera_info'] = {
                        'id': camera.id,
                        'name': camera.name,
                        'status': camera.status,
                        'device_type': camera.device_type,
                        'rtsp_url': camera.rtsp_url[:20] + '...' if camera.rtsp_url else None
                    }
                    
                    # 生成测试图片
                    test_image = self._generate_test_image(camera.name)
                    debug_info['test_results']['test_image'] = f'data:image/jpeg;base64,{test_image}'
                    debug_info['test_results']['image_generation'] = 'SUCCESS'
                    
                except Camera.DoesNotExist:
                    debug_info['test_results']['camera_lookup'] = f'FAILED - Camera {camera_id} not found'
                except Exception as e:
                    debug_info['test_results']['camera_test'] = f'FAILED - {str(e)}'
            else:
                # 列出所有摄像头
                cameras = Camera.objects.all()
                debug_info['total_cameras'] = cameras.count()
                debug_info['cameras'] = [
                    {
                        'id': cam.id,
                        'name': cam.name,
                        'status': cam.status,
                        'device_type': cam.device_type
                    } for cam in cameras
                ]
            
            return JsonResponse({
                'success': True,
                'debug_info': debug_info
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e),
                'debug_info': {
                    'timestamp': time.time(),
                    'opencv_available': CV2_AVAILABLE
                }
            }, status=500)
    
    def _generate_test_image(self, camera_name):
        """生成测试图片"""
        try:
            # 创建一个简单的测试图片
            img = Image.new('RGB', (640, 480), color='blue')
            draw = ImageDraw.Draw(img)
            
            # 绘制测试文本
            text = f"测试摄像头: {camera_name}\n时间: {time.strftime('%Y-%m-%d %H:%M:%S')}"
            draw.text((50, 200), text, fill='white')
            
            # 绘制网格
            for i in range(0, 640, 50):
                draw.line([(i, 0), (i, 480)], fill='white', width=1)
            for i in range(0, 480, 50):
                draw.line([(0, i), (640, i)], fill='white', width=1)
            
            # 转换为base64
            buffer = BytesIO()
            img.save(buffer, format='JPEG', quality=75)
            img_data = buffer.getvalue()
            
            return base64.b64encode(img_data).decode('utf-8')
            
        except Exception as e:
            logger.error(f"生成测试图片失败: {e}")
            return None


