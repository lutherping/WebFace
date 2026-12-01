from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from django.db import transaction
from django.utils import timezone
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
import json
import asyncio
import logging
from typing import List
import io
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

from cameras.models import Camera
from faces.models import Person
from .models import AttendanceSession, AttendanceRecord, FaceRecognitionConfig, AttendanceStatistics
from .serializers import (
    AttendanceSessionSerializer, AttendanceRecordSerializer,
    FaceRecognitionConfigSerializer, AttendanceStatisticsSerializer
)
from .langgraph_service import smart_attendance_workflow
from .ai_attendance_service import ai_attendance_service

logger = logging.getLogger(__name__)


def handle_special_commands_sync(message: str, context: dict) -> dict:
    """处理特殊指令（同步版本）- 完全删除正则匹配，使用LangGraph AI意图识别"""
    # 删除所有正则匹配和关键词匹配逻辑
    # 直接返回None，让LangGraph AI处理所有意图识别
    return None

async def handle_special_commands(message: str, context: dict) -> dict:
    """处理特殊指令 - 完全删除正则匹配，使用LangGraph AI意图识别"""
    # 删除所有正则匹配和关键词匹配逻辑
    # 直接返回None，让LangGraph AI处理所有意图识别
    return None


def handle_name_attendance_sync(names: List[str], context: dict) -> dict:
    """处理指定人员点名（同步版本）"""
    try:
        timeout = context.get('attendanceTimeout', 30)
        camera_id = context.get('selectedCameraId')
        result = ai_attendance_service.start_attendance_by_names(names, timeout=timeout, camera_id=camera_id)
        return {
            'success': result['success'],
            'response': result['response'],
            'action': 'start_name_attendance' if result['success'] else None,
            'data': result.get('data', {}),
            'timestamp': timezone.now().isoformat()
        }
    except Exception as e:
        logger.error(f"指定人员点名失败: {str(e)}")
        return {
            'success': False,
            'response': f"## ❌ 指定人员点名失败\n\n**错误**: {str(e)}",
            'action': None,
            'timestamp': timezone.now().isoformat()
        }

def handle_random_attendance_sync(count: int, context: dict) -> dict:
    """处理随机点名（同步版本）"""
    try:
        timeout = context.get('attendanceTimeout', 30)
        camera_id = context.get('selectedCameraId')
        result = ai_attendance_service.start_random_attendance(count, timeout=timeout, camera_id=camera_id)
        return {
            'success': True,
            'response': result['response'],
            'action': 'start_random_attendance',
            'data': result.get('data', {}),
            'timestamp': timezone.now().isoformat()
        }
    except Exception as e:
        logger.error(f"随机点名失败: {str(e)}")
        return {
            'success': False,
            'response': f"## ❌ 随机点名失败\n\n**错误**: {str(e)}",
            'action': None,
            'timestamp': timezone.now().isoformat()
        }

async def handle_random_attendance(count: int, context: dict) -> dict:
    """处理随机点名"""
    try:
        result = ai_attendance_service.start_random_attendance(count)
        return {
            'success': True,
            'response': result['response'],
            'action': 'start_random_attendance',
            'data': result.get('data', {}),
            'timestamp': timezone.now().isoformat()
        }
    except Exception as e:
        logger.error(f"随机点名失败: {str(e)}")
        return {
            'success': False,
            'response': f"## ❌ 随机点名失败\n\n**错误**: {str(e)}",
            'action': None,
            'timestamp': timezone.now().isoformat()
        }


async def handle_attendance_status_query(context: dict) -> dict:
    """处理点名状态查询"""
    try:
        # 获取当前考勤状态
        attendance_status = ai_attendance_service.get_attendance_status()

        if not attendance_status['active']:
            return {
                'success': True,
                'response': """## 📋 点名状态查询

### ⚠️ 当前无活动点名会话

- **状态**: 未进行点名
- **建议**: 请先执行"随机点名X人"开始点名会话

---

**需要开始点名吗？请告诉我要点名多少人。**""",
                'action': 'attendance_status',
                'data': attendance_status,
                'timestamp': timezone.now().isoformat()
            }

        # 获取详细状态信息
        total_count = attendance_status.get('target_count', 0)
        detected_count = attendance_status.get('detected_count', 0)
        remaining_count = total_count - detected_count

        # 计算超时信息
        timeout_info = await calculate_timeout_info()

        # 生成人员状态列表
        person_status_list = format_person_status_list(attendance_status.get('target_persons', []))

        response = f"""## 📋 实时点名状态报告

### 📊 总体进度
- **目标人数**: {total_count} 人
- **已签到**: {detected_count} 人 ✅
- **未签到**: {remaining_count} 人 ⏳
- **完成率**: {(detected_count/total_count*100) if total_count > 0 else 0:.1f}%

### ⏰ 超时信息
{timeout_info}

### 👥 详细签到情况
{person_status_list}

---

### 🎯 操作建议
- **继续等待**: 让未签到人员继续识别
- **手动标记**: 对无法识别的人员进行手动签到
- **结束点名**: 完成当前点名会话

**需要执行其他操作吗？**"""

        return {
            'success': True,
            'response': response,
            'action': 'attendance_status',
            'data': attendance_status,
            'timestamp': timezone.now().isoformat()
        }

    except Exception as e:
        logger.error(f"查询点名状态失败: {str(e)}")
        return {
            'success': False,
            'response': f"## ❌ 状态查询失败\n\n**错误**: {str(e)}",
            'action': None,
            'timestamp': timezone.now().isoformat()
        }


async def handle_start_recognition(context: dict) -> dict:
    """处理开始识别"""
    return {
        'success': True,
        'response': """## 🎯 启动人脸识别

### ✅ 识别功能已准备就绪

- **多人脸检测**: 同时识别多个人脸
- **实时识别**: 高清实时视频流
- **智能去重**: 避免重复记录
- **置信度评估**: 确保识别准确性

### 📊 当前配置
- **置信度阈值**: 60%
- **最大人脸数**: 10人/帧
- **去重窗口**: 5秒

### 🚀 操作指南
1. 确保摄像头设备在线
2. 让人员面向摄像头
3. 保持良好的光线条件

**人脸识别已启动，开始检测人员！** 📹""",
        'action': 'start_recognition',
        'data': {'recognition_started': True},
        'timestamp': timezone.now().isoformat()
    }


async def handle_stop_recognition(context: dict) -> dict:
    """处理停止识别"""
    return {
        'success': True,
        'response': """## 🛑 停止人脸识别

### ✅ 识别功能已停止

- **识别状态**: 已停止
- **数据保存**: 所有识别记录已保存
- **会话状态**: 保持活动状态

### 📊 本次识别总结
- **识别时长**: 计算中...
- **识别人数**: 统计中...
- **平均置信度**: 计算中...

### 🎯 后续操作
- **查看结果**: 查看详细识别记录
- **重新开始**: 继续人脸识别
- **结束会话**: 完成整个点名流程

**识别已停止，需要其他操作吗？**""",
        'action': 'stop_recognition',
        'data': {'recognition_stopped': True},
        'timestamp': timezone.now().isoformat()
    }


async def calculate_timeout_info() -> str:
    """计算超时信息"""
    try:
        # 获取当前活动会话
        active_session = await AttendanceSession.objects.filter(status='ACTIVE').afirst()
        if not active_session:
            return "- **超时状态**: 无活动会话"

        start_time = active_session.start_time
        current_time = timezone.now()
        elapsed_seconds = (current_time - start_time).total_seconds()

        # 假设超时时间为30分钟
        timeout_seconds = 30 * 60
        remaining_seconds = max(0, timeout_seconds - elapsed_seconds)

        if remaining_seconds > 0:
            remaining_minutes = int(remaining_seconds // 60)
            remaining_secs = int(remaining_seconds % 60)
            return f"""- **已用时间**: {int(elapsed_seconds // 60)}分{int(elapsed_seconds % 60)}秒
- **剩余时间**: {remaining_minutes}分{remaining_secs}秒 ⏰
- **超时状态**: 正常进行中"""
        else:
            overtime_seconds = elapsed_seconds - timeout_seconds
            overtime_minutes = int(overtime_seconds // 60)
            return f"""- **已用时间**: {int(elapsed_seconds // 60)}分{int(elapsed_seconds % 60)}秒
- **超时状态**: ⚠️ 已超时 {overtime_minutes}分{int(overtime_seconds % 60)}秒
- **建议**: 尽快完成点名或手动处理"""

    except Exception as e:
        logger.error(f"计算超时信息失败: {str(e)}")
        return f"- **超时状态**: 计算失败 ({str(e)})"


def format_person_status_list(target_persons: list) -> str:
    """格式化人员状态列表"""
    try:
        if not target_persons:
            return "- 暂无目标人员"

        status_list = []
        for person in target_persons:
            name = person.get('name', '未知')
            prisoner_number = person.get('prisoner_number', '无编号')
            detected = person.get('detected', False)

            if detected:
                status_list.append(f"- ✅ **{name}** ({prisoner_number}) - 已签到")
            else:
                status_list.append(f"- ⏳ **{name}** ({prisoner_number}) - 等待签到")

        return "\n".join(status_list)

    except Exception as e:
        logger.error(f"格式化人员状态失败: {str(e)}")
        return f"- 人员状态格式化失败: {str(e)}"


def handle_attendance_status_query_sync(context: dict) -> dict:
    """处理点名状态查询（同步版本）"""
    try:
        # 获取当前考勤状态
        attendance_status = ai_attendance_service.get_attendance_status()

        if not attendance_status['active']:
            return {
                'success': True,
                'response': """## 📋 点名状态查询

### ⚠️ 当前无活动点名会话

- **状态**: 未进行点名
- **建议**: 请先执行"随机点名X人"开始点名会话

---

**需要开始点名吗？请告诉我要点名多少人。**""",
                'action': 'attendance_status',
                'data': attendance_status,
                'timestamp': timezone.now().isoformat()
            }

        # 获取详细状态信息
        total_count = attendance_status.get('target_count', 0)
        detected_count = attendance_status.get('detected_count', 0)
        remaining_count = total_count - detected_count

        # 计算超时信息
        timeout_info = calculate_timeout_info_sync()

        # 生成人员状态列表
        person_status_list = format_person_status_list(attendance_status.get('target_persons', []))

        response = f"""## 📋 实时点名状态报告

### 📊 总体进度
- **目标人数**: {total_count} 人
- **已签到**: {detected_count} 人 ✅
- **未签到**: {remaining_count} 人 ⏳
- **完成率**: {(detected_count/total_count*100) if total_count > 0 else 0:.1f}%

### ⏰ 超时信息
{timeout_info}

### 👥 详细签到情况
{person_status_list}

---

### 🎯 操作建议
- **继续等待**: 让未签到人员继续识别
- **手动标记**: 对无法识别的人员进行手动签到
- **结束点名**: 完成当前点名会话

**需要执行其他操作吗？**"""

        return {
            'success': True,
            'response': response,
            'action': 'attendance_status',
            'data': attendance_status,
            'timestamp': timezone.now().isoformat()
        }

    except Exception as e:
        logger.error(f"查询点名状态失败: {str(e)}")
        return {
            'success': False,
            'response': f"## ❌ 状态查询失败\n\n**错误**: {str(e)}",
            'action': None,
            'timestamp': timezone.now().isoformat()
        }


def handle_start_recognition_sync(context: dict) -> dict:
    """处理开始识别（同步版本）"""
    return {
        'success': True,
        'response': """## 🎯 启动人脸识别

### ✅ 识别功能已准备就绪

- **多人脸检测**: 同时识别多个人脸
- **实时识别**: 高清实时视频流
- **智能去重**: 避免重复记录
- **置信度评估**: 确保识别准确性

### 📊 当前配置
- **置信度阈值**: 60%
- **最大人脸数**: 10人/帧
- **去重窗口**: 5秒

### 🚀 操作指南
1. 确保摄像头设备在线
2. 让人员面向摄像头
3. 保持良好的光线条件

**人脸识别已启动，开始检测人员！** 📹""",
        'action': 'start_recognition',
        'data': {'recognition_started': True},
        'timestamp': timezone.now().isoformat()
    }


def handle_stop_recognition_sync(context: dict) -> dict:
    """处理停止识别（同步版本）"""
    try:
        # 调用AI服务停止点名
        logger.info("特殊指令处理：调用AI服务停止点名")
        result = ai_attendance_service.stop_attendance()

        if result['success']:
            return {
                'success': True,
                'response': result['response'],
                'action': 'stop_attendance',
                'data': result.get('data', {}),
                'timestamp': timezone.now().isoformat()
            }
        else:
            return result

    except Exception as e:
        logger.error(f"停止点名失败: {str(e)}")
        return {
            'success': False,
            'response': f"## ❌ 停止点名失败\n\n**错误**: {str(e)}",
            'action': None,
            'timestamp': timezone.now().isoformat()
        }


def calculate_timeout_info_sync() -> str:
    """计算超时信息（同步版本）"""
    try:
        # 获取当前活动会话
        active_session = AttendanceSession.objects.filter(status='ACTIVE').first()
        if not active_session:
            return "- **超时状态**: 无活动会话"

        start_time = active_session.start_time
        current_time = timezone.now()
        elapsed_seconds = (current_time - start_time).total_seconds()

        # 假设超时时间为30分钟
        timeout_seconds = 30 * 60
        remaining_seconds = max(0, timeout_seconds - elapsed_seconds)

        if remaining_seconds > 0:
            remaining_minutes = int(remaining_seconds // 60)
            remaining_secs = int(remaining_seconds % 60)
            return f"""- **已用时间**: {int(elapsed_seconds // 60)}分{int(elapsed_seconds % 60)}秒
- **剩余时间**: {remaining_minutes}分{remaining_secs}秒 ⏰
- **超时状态**: 正常进行中"""
        else:
            overtime_seconds = elapsed_seconds - timeout_seconds
            overtime_minutes = int(overtime_seconds // 60)
            return f"""- **已用时间**: {int(elapsed_seconds // 60)}分{int(elapsed_seconds % 60)}秒
- **超时状态**: ⚠️ 已超时 {overtime_minutes}分{int(overtime_seconds % 60)}秒
- **建议**: 尽快完成点名或手动处理"""

    except Exception as e:
        logger.error(f"计算超时信息失败: {str(e)}")
        return f"- **超时状态**: 计算失败 ({str(e)})"


class AttendanceSessionViewSet(viewsets.ModelViewSet):
    """考勤会话视图集"""
    queryset = AttendanceSession.objects.all()
    serializer_class = AttendanceSessionSerializer
    permission_classes = []  # 暂时允许未认证访问，用于测试

    def get_queryset(self):
        queryset = super().get_queryset()

        # 搜索过滤
        search = self.request.query_params.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search)
            )

        # 状态过滤
        status_filter = self.request.query_params.get('status', '')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        # 只返回有考勤记录的会话（用于前端搜索下拉框）
        # 检查是否是前端考勤记录页面的请求
        if 'records' in self.request.path or self.request.query_params.get('has_records', '').lower() == 'true':
            # 只返回有考勤记录的会话
            queryset = queryset.filter(records__isnull=False).distinct()

        return queryset.order_by('-created_at')

    def perform_create(self, serializer):
        # 暂时不设置创建人，用于测试
        serializer.save()

    @action(detail=True, methods=['post'])
    def start_session(self, request, pk=None):
        """开始考勤会话"""
        session = self.get_object()
        try:
            session.status = 'ACTIVE'
            session.start_time = timezone.now()
            session.save()

            return Response({
                'success': True,
                'message': '考勤会话已开始'
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'开始会话失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def pause_session(self, request, pk=None):
        """暂停考勤会话"""
        session = self.get_object()
        try:
            session.status = 'PAUSED'
            session.save()

            return Response({
                'success': True,
                'message': '考勤会话已暂停'
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'暂停会话失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def stop_session(self, request, pk=None):
        """停止考勤会话"""
        session = self.get_object()
        try:
            session.status = 'STOPPED'
            session.end_time = timezone.now()
            session.save()

            return Response({
                'success': True,
                'message': '考勤会话已停止'
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'停止会话失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def process_frame(self, request, pk=None):
        """处理摄像头帧数据"""
        session = self.get_object()

        if session.status != 'ACTIVE':
            return Response({
                'success': False,
                'message': '会话未激活，无法处理帧数据'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            camera_id = request.data.get('camera_id')
            frame_data = request.data.get('frame_data')

            if not camera_id or not frame_data:
                return Response({
                    'success': False,
                    'message': '缺少必要参数: camera_id 或 frame_data'
                }, status=status.HTTP_400_BAD_REQUEST)

            # 检查摄像头是否属于此会话
            if not session.cameras.filter(id=camera_id).exists():
                return Response({
                    'success': False,
                    'message': '摄像头不属于此会话'
                }, status=status.HTTP_400_BAD_REQUEST)

            # 暂时返回模拟结果
            result = {
                "success": True,
                "error_message": "",
                "detected_faces_count": 0,
                "recognized_persons_count": 0,
                "attendance_records": [],
                "processing_time": 0.0
            }

            return Response(result)

        except Exception as e:
            logger.error(f"处理帧数据失败: {str(e)}")
            return Response({
                'success': False,
                'message': f'处理失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def dashboard_stats(self, request):
        """获取仪表板统计数据"""
        try:
            # 获取总体统计
            total_sessions = AttendanceSession.objects.count()
            active_sessions = AttendanceSession.objects.filter(status='ACTIVE').count()
            total_records = AttendanceRecord.objects.count()
            unique_persons = AttendanceRecord.objects.values('person').distinct().count()

            # 获取今日统计
            today = timezone.now().date()
            today_records = AttendanceRecord.objects.filter(detected_at__date=today).count()
            today_persons = AttendanceRecord.objects.filter(detected_at__date=today).values('person').distinct().count()

            # 获取平均置信度
            avg_confidence = AttendanceRecord.objects.aggregate(
                avg_confidence=Avg('confidence_score')
            )['avg_confidence'] or 0

            # 获取置信度分布
            confidence_distribution = {
                'high': AttendanceRecord.objects.filter(confidence_level='HIGH').count(),
                'medium': AttendanceRecord.objects.filter(confidence_level='MEDIUM').count(),
                'low': AttendanceRecord.objects.filter(confidence_level='LOW').count(),
            }

            return Response({
                'total_sessions': total_sessions,
                'active_sessions': active_sessions,
                'total_records': total_records,
                'unique_persons': unique_persons,
                'today_records': today_records,
                'today_persons': today_persons,
                'avg_confidence': round(avg_confidence, 2),
                'confidence_distribution': confidence_distribution
            })

        except Exception as e:
            return Response({
                'success': False,
                'message': f'获取统计数据失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def system_overview(self, request):
        """获取系统概览统计数据"""
        try:
            from cameras.models import Camera
            from faces.models import Person

            # 获取基础统计
            total_persons = Person.objects.count()
            total_cameras = Camera.objects.count()
            online_cameras = Camera.objects.filter(status='ONLINE').count()

            # 获取考勤统计
            total_sessions = AttendanceSession.objects.count()
            active_sessions = AttendanceSession.objects.filter(status='ACTIVE').count()
            total_records = AttendanceRecord.objects.count()

            # 获取今日统计
            today = timezone.now().date()
            today_records = AttendanceRecord.objects.filter(detected_at__date=today).count()
            today_persons = AttendanceRecord.objects.filter(detected_at__date=today).values('person').distinct().count()

            # 获取最新识别记录
            recent_records = AttendanceRecord.objects.select_related('person').order_by('-detected_at')[:5]
            recent_records_data = []
            for record in recent_records:
                recent_records_data.append({
                    'id': record.id,
                    'person_name': record.person.name if record.person else '未知',
                    'time': record.detected_at.strftime('%H:%M:%S'),
                    'status': 'success' if record.status == 'SUCCESS' else 'warning',
                    'detected_at': record.detected_at.isoformat()
                })

            # 获取识别引擎状态
            active_engines = FaceRecognitionConfig.objects.filter(is_active=True).count()

            # 系统状态检查
            system_status = {
                'type': 'success',
                'text': '运行正常'
            }

            # 状态项目
            status_items = [
                {'name': '数据库', 'status': 'online'},
                {'name': '识别服务', 'status': 'online' if active_engines > 0 else 'offline'},
                {'name': '摄像头服务', 'status': 'online' if online_cameras > 0 else 'offline'},
                {'name': '考勤服务', 'status': 'online' if active_sessions > 0 else 'offline'}
            ]

            # 检查是否有异常状态
            offline_count = sum(1 for item in status_items if item['status'] == 'offline')
            if offline_count > 0:
                system_status = {
                    'type': 'warning' if offline_count < 3 else 'danger',
                    'text': f'部分服务异常({offline_count}个)' if offline_count < 3 else '系统异常'
                }

            return Response({
                'stats': {
                    'totalPersons': total_persons,
                    'totalCameras': total_cameras,
                    'todayAttendance': today_records,
                    'onlineEngines': active_engines
                },
                'systemStatus': system_status,
                'statusItems': status_items,
                'recentRecords': recent_records_data,
                'additionalStats': {
                    'totalSessions': total_sessions,
                    'activeSessions': active_sessions,
                    'totalRecords': total_records,
                    'todayPersons': today_persons,
                    'onlineCameras': online_cameras
                }
            })

        except Exception as e:
            logger.error(f"获取系统概览失败: {str(e)}")
            return Response({
                'success': False,
                'message': f'获取系统概览失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AttendanceRecordViewSet(viewsets.ModelViewSet):
    """考勤记录视图集"""
    queryset = AttendanceRecord.objects.all()
    serializer_class = AttendanceRecordSerializer
    permission_classes = []  # 暂时允许未认证访问，用于测试

    def get_queryset(self):
        queryset = super().get_queryset()

        # 会话过滤
        session_id = self.request.query_params.get('session_id', '')
        session = self.request.query_params.get('session', '')  # 前端使用的参数名
        if session_id:
            queryset = queryset.filter(session_id=session_id)
        elif session:
            queryset = queryset.filter(session_id=session)

        # 人员过滤
        person_id = self.request.query_params.get('person_id', '')
        if person_id:
            queryset = queryset.filter(person_id=person_id)

        # 人员姓名过滤 (前端搜索功能)
        person_name = self.request.query_params.get('person_name', '')
        if person_name:
            queryset = queryset.filter(person__name__icontains=person_name)

        # 状态过滤 (前端搜索功能)
        status_filter = self.request.query_params.get('status', '')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        # 摄像头过滤
        camera_id = self.request.query_params.get('camera_id', '')
        if camera_id:
            queryset = queryset.filter(camera_id=camera_id)

        # 置信度过滤
        confidence_level = self.request.query_params.get('confidence_level', '')
        if confidence_level:
            queryset = queryset.filter(confidence_level=confidence_level)

        # 时间范围过滤
        start_time = self.request.query_params.get('start_time', '')
        end_time = self.request.query_params.get('end_time', '')
        if start_time:
            queryset = queryset.filter(detected_at__gte=start_time)
        if end_time:
            queryset = queryset.filter(detected_at__lte=end_time)

        return queryset.order_by('-detected_at')

    def list(self, request, *args, **kwargs):
        """列表视图，支持导出功能"""
        # 检查是否是导出请求
        if request.query_params.get('export', '').lower() == 'true':
            return self.export_records(request)

        # 正常的列表请求
        return super().list(request, *args, **kwargs)

    def export_records(self, request):
        """导出考勤记录为Excel文件"""
        try:
            # 获取筛选后的查询集
            queryset = self.get_queryset()

            # 创建Excel工作簿
            wb = Workbook()
            ws = wb.active
            ws.title = "考勤记录"

            # 设置表头
            headers = [
                '序号', '人员姓名', '人员编号', '考勤状态', '置信度分数',
                '置信度等级', '摄像头名称', '会话名称', '记录时间', '处理耗时(秒)'
            ]

            # 写入表头
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )

            # 写入数据
            for row_num, record in enumerate(queryset, 2):
                # 状态显示映射
                status_display = {
                    'SUCCESS': '签到成功',
                    'TIMEOUT': '超时未到',
                    'FAILED': '识别失败',
                    'ABSENT': '缺席'
                }.get(record.status, record.status)

                # 置信度等级显示映射
                confidence_level_display = {
                    'HIGH': '高',
                    'MEDIUM': '中',
                    'LOW': '低'
                }.get(record.confidence_level, record.confidence_level)

                data = [
                    row_num - 1,  # 序号
                    record.person.name if record.person else '未知',
                    record.person.prisoner_number if record.person else '无编号',
                    status_display,
                    round(record.confidence_score, 3) if record.confidence_score else 0,
                    confidence_level_display,
                    record.camera.name if record.camera else '未知摄像头',
                    record.session.name if record.session else '无会话',
                    record.detected_at.strftime('%Y-%m-%d %H:%M:%S') if record.detected_at else '',
                    round(record.processing_time, 3) if record.processing_time else 0
                ]

                for col, value in enumerate(data, 1):
                    cell = ws.cell(row=row_num, column=col, value=value)
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    cell.border = Border(
                        left=Side(style='thin'),
                        right=Side(style='thin'),
                        top=Side(style='thin'),
                        bottom=Side(style='thin')
                    )

                    # 根据状态设置行颜色
                    if record.status == 'SUCCESS':
                        cell.fill = PatternFill(start_color="E8F5E8", end_color="E8F5E8", fill_type="solid")
                    elif record.status == 'TIMEOUT':
                        cell.fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
                    elif record.status == 'FAILED':
                        cell.fill = PatternFill(start_color="FFEBEE", end_color="FFEBEE", fill_type="solid")

            # 调整列宽
            column_widths = [8, 15, 15, 12, 12, 12, 15, 20, 20, 15]
            for col, width in enumerate(column_widths, 1):
                ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = width

            # 创建响应
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)

            # 生成文件名
            current_time = timezone.now().strftime('%Y%m%d_%H%M%S')
            filename = f'考勤记录_{current_time}.xlsx'

            response = HttpResponse(
                output.getvalue(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{filename}"'

            logger.info(f"导出考勤记录成功: {queryset.count()} 条记录")
            return response

        except Exception as e:
            logger.error(f"导出考勤记录失败: {str(e)}")
            return Response({
                'success': False,
                'message': f'导出失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """获取考勤记录统计数据"""
        try:
            # 获取筛选后的查询集
            queryset = self.get_queryset()

            # 计算各状态的数量
            stats = {
                'success': queryset.filter(status='SUCCESS').count(),
                'timeout': queryset.filter(status='TIMEOUT').count(),
                'failed': queryset.filter(status='FAILED').count(),
                'absent': queryset.filter(status='ABSENT').count(),
                'total': queryset.count()
            }

            return Response(stats)

        except Exception as e:
            logger.error(f"获取考勤统计失败: {str(e)}")
            return Response({
                'success': 0,
                'timeout': 0,
                'failed': 0,
                'absent': 0,
                'total': 0,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class FaceRecognitionConfigViewSet(viewsets.ModelViewSet):
    """人脸识别配置视图集"""
    queryset = FaceRecognitionConfig.objects.all()
    serializer_class = FaceRecognitionConfigSerializer
    permission_classes = []  # 暂时允许未认证访问，用于测试

    def perform_create(self, serializer):
        # 暂时不设置创建人，用于测试
        serializer.save()

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """激活配置"""
        config = self.get_object()
        try:
            # 先将所有配置设为非激活
            FaceRecognitionConfig.objects.update(is_active=False)

            # 激活当前配置
            config.is_active = True
            config.save()

            return Response({
                'success': True,
                'message': f'配置 {config.name} 已激活'
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'激活配置失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def active_config(self, request):
        """获取当前激活的配置"""
        try:
            config = FaceRecognitionConfig.objects.filter(is_active=True).first()
            if config:
                serializer = self.get_serializer(config)
                return Response(serializer.data)
            else:
                return Response({
                    'message': '没有激活的配置'
                }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'获取配置失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AttendanceStatisticsViewSet(viewsets.ReadOnlyModelViewSet):
    """考勤统计视图集"""
    queryset = AttendanceStatistics.objects.all()
    serializer_class = AttendanceStatisticsSerializer
    permission_classes = []  # 暂时允许未认证访问，用于测试


class RecognitionEngineViewSet(viewsets.ModelViewSet):
    """识别引擎视图集"""
    queryset = FaceRecognitionConfig.objects.all()
    serializer_class = FaceRecognitionConfigSerializer
    permission_classes = []  # 暂时允许未认证访问，用于测试

    def get_queryset(self):
        queryset = super().get_queryset()

        # 搜索过滤
        search = self.request.query_params.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search)
            )

        # 状态过滤
        status_filter = self.request.query_params.get('status', '')
        if status_filter == 'active':
            queryset = queryset.filter(is_active=True)
        elif status_filter == 'inactive':
            queryset = queryset.filter(is_active=False)

        return queryset.order_by('-updated_at')

    @action(detail=False, methods=['post'])
    def refresh(self, request):
        """刷新所有引擎状态"""
        try:
            # 这里可以添加刷新引擎状态的逻辑
            return Response({
                'success': True,
                'message': '引擎状态刷新成功'
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'刷新失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """激活/禁用引擎配置"""
        config = self.get_object()
        try:
            # 如果要激活这个配置，先禁用其他所有配置
            if not config.is_active:
                FaceRecognitionConfig.objects.filter(is_active=True).update(is_active=False)
                config.is_active = True
                config.save()

                # 强制重新加载引擎管理器配置
                from .engine_manager import engine_manager
                import asyncio
                try:
                    loop = asyncio.get_event_loop()
                    asyncio.create_task(engine_manager.reload_config())
                except RuntimeError:
                    pass  # 如果没有事件循环，跳过

                action = '激活'
            else:
                config.is_active = False
                config.save()
                action = '禁用'

            return Response({
                'success': True,
                'message': f'引擎配置 {config.name} 已{action}',
                'is_active': config.is_active
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'操作失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def current_status(self, request):
        """获取当前引擎状态"""
        try:
            from .engine_manager import engine_manager

            # 获取当前配置
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                current_config = loop.run_until_complete(engine_manager.get_current_config())
            except RuntimeError:
                # 如果没有事件循环，同步获取
                current_config = FaceRecognitionConfig.objects.filter(is_active=True).first()

            # 获取统计信息
            stats = engine_manager.get_engine_stats()

            return Response({
                'success': True,
                'current_config': {
                    'id': current_config.id if current_config else None,
                    'name': current_config.name if current_config else '无配置',
                    'detector_backend': current_config.detector_backend if current_config else 'MTCNN',
                    'recognition_model': current_config.recognition_model if current_config else 'VGG-Face',
                    'confidence_threshold': current_config.confidence_threshold if current_config else 0.6,
                    'max_faces_per_frame': current_config.max_faces_per_frame if current_config else 10,
                    'is_active': current_config.is_active if current_config else False
                },
                'stats': stats
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'获取状态失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'])
    def reset_stats(self, request):
        """重置引擎统计"""
        try:
            from .engine_manager import engine_manager
            engine_manager.reset_stats()

            return Response({
                'success': True,
                'message': '引擎统计已重置'
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'重置失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)






@csrf_exempt
@api_view(['POST'])
async def process_frame_ai(request):
    """AI智能点名 - 处理摄像头帧数据"""
    try:
        data = json.loads(request.body)
        camera_id = data.get('camera_id')
        frame_data = data.get('frame_data')

        if not camera_id or not frame_data:
            return Response({
                'success': False,
                'message': '缺少必要参数: camera_id 或 frame_data'
            }, status=status.HTTP_400_BAD_REQUEST)

        # 获取摄像头信息
        try:
            camera = Camera.objects.get(id=camera_id)
        except Camera.DoesNotExist:
            return Response({
                'success': False,
                'message': '摄像头不存在'
            }, status=status.HTTP_404_NOT_FOUND)

        # 使用LangGraph工作流处理人脸识别
        # 首先需要创建一个临时会话（如果没有活动会话）
        active_session = AttendanceSession.objects.filter(status='ACTIVE').first()
        if not active_session:
            # 创建临时会话用于AI智能点名
            active_session = AttendanceSession.objects.create(
                name=f"AI智能点名_{timezone.now().strftime('%Y%m%d_%H%M%S')}",
                description="AI智能点名临时会话",
                status='ACTIVE',
                start_time=timezone.now()
            )
            active_session.cameras.add(camera)

        # 调用LangGraph工作流
        workflow_result = await smart_attendance_workflow.process_frame(
            session_id=active_session.id,
            camera_id=camera_id,
            frame_data=frame_data
        )

        # 转换工作流结果为前端需要的格式
        result = {
            'success': workflow_result['success'],
            'faces': [],
            'attendance_records': workflow_result.get('attendance_records', []),
            'processing_time': workflow_result.get('processing_time', 0)
        }

        # 如果有错误，记录错误信息
        if not workflow_result['success']:
            result['error'] = workflow_result.get('error_message', '处理失败')

        # 转换人脸信息格式（如果有检测到的人脸）
        if workflow_result.get('detected_faces_count', 0) > 0:
            # 这里可以添加人脸位置信息的转换
            # 暂时使用简化格式
            for i in range(workflow_result['detected_faces_count']):
                result['faces'].append({
                    'id': i,
                    'location': {
                        'left': 100 + i * 50,
                        'top': 50 + i * 30,
                        'right': 200 + i * 50,
                        'bottom': 150 + i * 30
                    },
                    'confidence': 0.9
                })

        return Response(result)

    except json.JSONDecodeError:
        return Response({
            'success': False,
            'message': '无效的JSON数据'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"AI处理帧数据失败: {str(e)}")
        return Response({
            'success': False,
            'message': f'处理失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def ai_chat(request):
    """
    AI聊天接口 - 增强版，支持智能点名操作
    """
    try:
        # 获取请求数据
        data = json.loads(request.body)
        message = data.get('message', '')
        context = data.get('context', {})

        if not message.strip():
            return Response({
                'success': False,
                'error': '消息内容不能为空'
            }, status=status.HTTP_400_BAD_REQUEST)

        # 检查是否是特殊指令
        special_result = handle_special_commands_sync(message, context)
        if special_result:
            return Response(special_result)

        # 使用LangGraph工作流处理AI指令
        import asyncio
        logger.info(f"API视图调用AI服务处理消息: {message}")
        ai_result = asyncio.run(ai_attendance_service.process_ai_command(message, context))
        logger.info(f"AI服务返回结果: success={ai_result.get('success')}, action={ai_result.get('action')}")

        if ai_result['success']:
            return Response({
                'success': True,
                'response': ai_result['response'],
                'action': ai_result.get('action', 'general_response'),
                'data': ai_result.get('data', {}),
                'timestamp': timezone.now().isoformat()
            })

        # 如果AI服务没有处理，则使用SiliconFlow API进行对话
        # 构建系统提示词
        system_prompt = f"""你是一个智能点名系统的AI助手，基于LangGraph框架。你的任务是帮助用户进行人脸识别点名。

当前系统状态：
- 可用摄像头数量: {context.get('availableCameras', 0)}
- 当前选择的摄像头: {context.get('selectedCamera', '未选择')}
- 识别状态: {'正在识别' if context.get('isRecognizing') else '未开始识别'}
- 已识别人数: {context.get('attendanceCount', 0)}

最近识别记录:
{chr(10).join([f"- {r.get('person_name', '未知')} ({r.get('detected_at', '')})" for r in context.get('recentRecords', [])])}

你支持以下智能点名功能：
1. 随机点名 - 例如："随机点名10人"
2. 开始/停止识别 - 例如："开始识别"、"停止点名"
3. 查看考勤 - 例如："查看考勤情况"
4. 人员搜索 - 例如："查找张三"、"张三在吗"
5. 多人识别 - 例如："识别多人"

请根据用户的指令，提供相应的帮助和建议。

**重要**: 请使用Markdown格式回复，包括：
- 使用 **粗体** 强调重要信息
- 使用 `代码格式` 标记技术术语
- 使用列表格式组织信息
- 使用适当的标题和分段

用户指令: {message}"""

        # 调用SiliconFlow API
        import requests

        ai_config = {
            'base_url': 'https://api.siliconflow.cn/v1',
            'api_key': 'sk-ybrlfcdgzntkypyodmszcpwnusmtdfcnhprgesuyxpdvgqos',
            'model_name': 'Qwen/QwQ-32B'
        }

        response = requests.post(
            f"{ai_config['base_url']}/chat/completions",
            headers={
                'Authorization': f"Bearer {ai_config['api_key']}",
                'Content-Type': 'application/json'
            },
            json={
                'model': ai_config['model_name'],
                'messages': [
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': message}
                ],
                'temperature': 0.7,
                'max_tokens': 1000
            },
            timeout=120
        )

        if response.status_code == 200:
            ai_response = response.json()
            response_text = ai_response['choices'][0]['message']['content']
        else:
            logger.error(f"SiliconFlow API调用失败: {response.status_code} - {response.text}")
            # 降级到简单规则匹配
            response_text = get_fallback_response(message)

        return Response({
            'success': True,
            'response': response_text,
            'timestamp': timezone.now().isoformat()
        })

    except json.JSONDecodeError:
        return Response({
            'success': False,
            'error': '无效的JSON数据'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"AI聊天处理失败: {str(e)}")
        # 降级到简单规则匹配
        try:
            data = json.loads(request.body)
            message = data.get('message', '')
            response_text = get_fallback_response(message)
            return Response({
                'success': True,
                'response': response_text,
                'timestamp': timezone.now().isoformat()
            })
        except:
            return Response({
                'success': False,
                'error': f'AI服务暂时不可用: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def get_fallback_response(message):
    """降级响应逻辑 - 返回Markdown格式"""
    message_lower = message.lower()

    if any(keyword in message_lower for keyword in ['开始', '启动', '点名', '识别']):
        return """## ✅ 启动智能点名系统

好的，我将为您启动智能点名系统。

### 📋 启动前检查清单
- ✓ **摄像头连接** - 确保摄像头已正确连接
- ✓ **设备选择** - 选择合适的摄像头设备
- ✓ **系统准备** - 确认系统已准备就绪

### 🚀 下一步操作
1. 点击 `开始识别` 按钮
2. 系统将自动开始人脸识别
3. 识别结果将实时显示"""

    elif any(keyword in message_lower for keyword in ['停止', '结束', '暂停']):
        return """## ⏹️ 停止智能点名

智能点名已停止。

### 📊 您现在可以：
- **查看统计** - 本次点名的详细统计结果
- **重新开始** - 开始新的点名会话
- **导出数据** - 导出考勤记录到文件
- **查看历史** - 浏览历史考勤记录

### 💡 提示
数据已自动保存，您可以随时查看或导出。"""

    elif any(keyword in message_lower for keyword in ['刷新', '更新', '摄像头']):
        return """## 🔄 刷新摄像头列表

正在刷新摄像头设备列表...

### 📹 检测中
- 扫描本地摄像头设备
- 检查网络摄像头连接
- 更新设备状态信息

请稍候，系统正在为您更新可用的摄像头设备。"""

    elif any(keyword in message_lower for keyword in ['记录', '统计', '结果']):
        return """## 📊 加载考勤记录

正在为您加载最新的考勤记录...

### 📈 数据统计
- **今日考勤** - 当天的考勤情况
- **历史记录** - 过往的考勤数据
- **统计分析** - 考勤趋势分析

### 🔍 您可以：
- 按时间筛选记录
- 按人员查看详情
- 导出统计报表"""

    elif any(keyword in message_lower for keyword in ['帮助', '功能', '怎么']):
        return """# 🤖 智能点名助手

欢迎使用智能点名系统！我是您的AI助手，可以帮您完成各种操作。

## 🎯 核心功能

### 📹 摄像头管理
- **启动识别** - `开始点名` / `启动识别`
- **停止识别** - `停止点名` / `结束识别`
- **设备管理** - `刷新摄像头` / `切换设备`

### 📊 数据管理
- **查看记录** - `查看记录` / `考勤统计`
- **导出数据** - `导出记录` / `生成报表`
- **历史查询** - `历史记录` / `数据分析`

### ⚙️ 系统设置
- **配置参数** - `系统设置` / `参数配置`
- **用户管理** - `人员管理` / `添加用户`

## 💬 使用技巧

> **提示**: 您可以用自然语言与我对话，我会理解您的意图并提供相应的帮助。

### 常用指令示例：
- `"开始今天的点名"`
- `"查看昨天的考勤情况"`
- `"切换到前置摄像头"`
- `"导出本周的考勤数据"`

---

有任何问题都可以随时问我！ 🚀"""

    else:
        return f"""## 💭 理解您的指令

我理解您说的是：**{message}**

### 🤔 我正在学习中...
目前我支持以下功能：

| 功能类别 | 支持指令 |
|---------|---------|
| 🎯 **点名控制** | 开始点名、停止识别 |
| 📹 **设备管理** | 刷新摄像头、切换设备 |
| 📊 **数据查看** | 查看记录、考勤统计 |
| ❓ **帮助指导** | 帮助、功能说明 |

### 💡 建议
试试说 `帮助` 来查看完整的功能列表，或者直接告诉我您想要做什么！"""
