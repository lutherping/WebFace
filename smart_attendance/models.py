from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from cameras.models import Camera
from faces.models import Person
import json


class AttendanceSession(models.Model):
    """考勤会话模型"""
    SESSION_STATUS_CHOICES = [
        ('ACTIVE', '进行中'),
        ('PAUSED', '暂停'),
        ('STOPPED', '已停止'),
        ('COMPLETED', '已完成'),
    ]

    name = models.CharField(max_length=200, verbose_name='会话名称')
    description = models.TextField(blank=True, verbose_name='会话描述')
    status = models.CharField(max_length=20, choices=SESSION_STATUS_CHOICES, default='ACTIVE', verbose_name='状态')

    # 关联的摄像头
    cameras = models.ManyToManyField(Camera, verbose_name='关联摄像头')

    # 时间信息
    start_time = models.DateTimeField(default=timezone.now, verbose_name='开始时间')
    end_time = models.DateTimeField(null=True, blank=True, verbose_name='结束时间')

    # 创建信息
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='smart_attendance_sessions', verbose_name='创建人')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    # 统计信息
    total_detections = models.IntegerField(default=0, verbose_name='总检测次数')
    unique_persons = models.IntegerField(default=0, verbose_name='识别人数')

    class Meta:
        db_table = 'smart_attendance_session'
        verbose_name = '考勤会话'
        verbose_name_plural = '考勤会话'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"


class AttendanceRecord(models.Model):
    """考勤记录模型"""
    CONFIDENCE_LEVEL_CHOICES = [
        ('HIGH', '高'),
        ('MEDIUM', '中'),
        ('LOW', '低'),
    ]

    ATTENDANCE_STATUS_CHOICES = [
        ('SUCCESS', '签到成功'),
        ('TIMEOUT', '超时未到'),
        ('FAILED', '识别失败'),
        ('ABSENT', '缺席'),
    ]

    session = models.ForeignKey(AttendanceSession, on_delete=models.CASCADE, related_name='records', verbose_name='考勤会话')
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name='smart_attendance_records', verbose_name='人员')
    camera = models.ForeignKey(Camera, on_delete=models.CASCADE, related_name='smart_attendance_records', verbose_name='摄像头', null=True, blank=True)

    # 考勤状态
    status = models.CharField(max_length=10, choices=ATTENDANCE_STATUS_CHOICES, default='SUCCESS', verbose_name='考勤状态')

    # 识别信息
    confidence_score = models.FloatField(default=0.0, verbose_name='置信度分数')
    confidence_level = models.CharField(max_length=10, choices=CONFIDENCE_LEVEL_CHOICES, blank=True, verbose_name='置信度等级')

    # 人脸位置信息
    face_location = models.JSONField(default=dict, verbose_name='人脸位置')  # {"top": 0, "right": 0, "bottom": 0, "left": 0}

    # 图像信息
    captured_image = models.ImageField(upload_to='attendance/captures/', null=True, blank=True, verbose_name='抓拍图像')
    image_base64 = models.TextField(blank=True, verbose_name='图像Base64')

    # 时间信息
    detected_at = models.DateTimeField(default=timezone.now, verbose_name='检测时间')

    # 处理信息
    processing_time = models.FloatField(default=0.0, verbose_name='处理耗时(秒)')

    class Meta:
        db_table = 'smart_attendance_record'
        verbose_name = '考勤记录'
        verbose_name_plural = '考勤记录'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['session', 'person']),
            models.Index(fields=['detected_at']),
            models.Index(fields=['confidence_score']),
        ]

    def __str__(self):
        return f"{self.person.name} - {self.detected_at.strftime('%Y-%m-%d %H:%M:%S')}"


class FaceRecognitionConfig(models.Model):
    """DeepFace人脸识别配置模型"""
    DETECTOR_CHOICES = [
        ('MTCNN', 'MTCNN检测器'),
        ('SSD', 'SSD检测器'),
        ('OPENCV', 'OpenCV检测器'),
        ('RETINAFACE', 'RetinaFace检测器'),
        ('DLIB', 'DLIB检测器'),
    ]

    MODEL_CHOICES = [
        ('VGG-Face', 'VGG-Face模型'),
        ('Facenet', 'Facenet模型'),
        ('OpenFace', 'OpenFace模型'),
        ('DeepFace', 'DeepFace模型'),
        ('ArcFace', 'ArcFace模型'),
    ]

    # 基本配置
    name = models.CharField(max_length=100, unique=True, verbose_name='配置名称')
    description = models.TextField(blank=True, verbose_name='配置描述')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')

    # DeepFace配置
    detector_backend = models.CharField(
        max_length=20,
        choices=DETECTOR_CHOICES,
        default='MTCNN',
        verbose_name='DeepFace检测器'
    )
    recognition_model = models.CharField(
        max_length=20,
        choices=MODEL_CHOICES,
        default='VGG-Face',
        verbose_name='DeepFace识别模型'
    )
    enforce_detection = models.BooleanField(default=False, verbose_name='强制检测')
    align_faces = models.BooleanField(default=True, verbose_name='人脸对齐')
    expand_percentage = models.IntegerField(default=20, verbose_name='人脸区域扩展百分比')

    # 阈值配置
    confidence_threshold = models.FloatField(default=0.6, verbose_name='置信度阈值')
    face_detection_threshold = models.FloatField(default=0.5, verbose_name='人脸检测阈值')

    # 超时配置
    detection_timeout = models.IntegerField(default=30, verbose_name='检测超时时间(秒)')
    processing_timeout = models.IntegerField(default=10, verbose_name='处理超时时间(秒)')

    # 性能配置
    max_faces_per_frame = models.IntegerField(default=10, verbose_name='每帧最大人脸数')
    frame_skip_count = models.IntegerField(default=1, verbose_name='跳帧数量')
    resize_factor = models.FloatField(default=0.5, verbose_name='图像缩放因子')

    # 高级配置
    enable_face_tracking = models.BooleanField(default=True, verbose_name='启用人脸跟踪')
    enable_quality_check = models.BooleanField(default=True, verbose_name='启用质量检查')
    min_face_size = models.IntegerField(default=50, verbose_name='最小人脸尺寸(像素)')

    # 去重配置
    duplicate_detection_window = models.IntegerField(default=5, verbose_name='重复检测窗口(秒)')

    # 其他配置 (JSON格式存储)
    advanced_config = models.JSONField(default=dict, blank=True, verbose_name='高级配置')

    def to_dict(self):
        """转换为字典格式"""
        return {
            'name': self.name,
            'description': self.description,
            'is_active': self.is_active,
            'recognition_engine': self.recognition_engine,
            'confidence_threshold': self.confidence_threshold,
            'face_detection_threshold': self.face_detection_threshold,
            'detection_timeout': self.detection_timeout,
            'processing_timeout': self.processing_timeout,
            'max_faces_per_frame': self.max_faces_per_frame,
            'frame_skip_count': self.frame_skip_count,
            'resize_factor': self.resize_factor,
            'enable_face_tracking': self.enable_face_tracking,
            'enable_quality_check': self.enable_quality_check,
            'min_face_size': self.min_face_size,
            'duplicate_detection_window': self.duplicate_detection_window,
            'advanced_config': self.advanced_config
        }

    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='smart_face_configs', verbose_name='创建人')

    class Meta:
        db_table = 'smart_attendance_config'
        verbose_name = '人脸识别配置'
        verbose_name_plural = '人脸识别配置'
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.name} ({'启用' if self.is_active else '禁用'})"

    def to_dict(self):
        """转换为字典格式"""
        return {
            'recognition_engine': self.recognition_engine,
            'confidence_threshold': self.confidence_threshold,
            'face_detection_threshold': self.face_detection_threshold,
            'detection_timeout': self.detection_timeout,
            'processing_timeout': self.processing_timeout,
            'max_faces_per_frame': self.max_faces_per_frame,
            'frame_skip_count': self.frame_skip_count,
            'resize_factor': self.resize_factor,
            'enable_face_tracking': self.enable_face_tracking,
            'enable_quality_check': self.enable_quality_check,
            'min_face_size': self.min_face_size,
            'duplicate_detection_window': self.duplicate_detection_window,
            'advanced_config': self.advanced_config,
        }


class AttendanceStatistics(models.Model):
    """考勤统计模型"""
    session = models.OneToOneField(AttendanceSession, on_delete=models.CASCADE, related_name='statistics', verbose_name='考勤会话')

    # 基本统计
    total_detections = models.IntegerField(default=0, verbose_name='总检测次数')
    unique_persons = models.IntegerField(default=0, verbose_name='识别人数')
    successful_recognitions = models.IntegerField(default=0, verbose_name='成功识别次数')
    failed_recognitions = models.IntegerField(default=0, verbose_name='失败识别次数')

    # 性能统计
    avg_processing_time = models.FloatField(default=0.0, verbose_name='平均处理时间(秒)')
    max_processing_time = models.FloatField(default=0.0, verbose_name='最大处理时间(秒)')
    min_processing_time = models.FloatField(default=0.0, verbose_name='最小处理时间(秒)')

    # 置信度统计
    avg_confidence_score = models.FloatField(default=0.0, verbose_name='平均置信度')
    high_confidence_count = models.IntegerField(default=0, verbose_name='高置信度次数')
    medium_confidence_count = models.IntegerField(default=0, verbose_name='中置信度次数')
    low_confidence_count = models.IntegerField(default=0, verbose_name='低置信度次数')

    # 摄像头统计
    camera_stats = models.JSONField(default=dict, verbose_name='摄像头统计')  # {"camera_id": {"detections": 0, "persons": []}}

    # 时间统计
    hourly_stats = models.JSONField(default=dict, verbose_name='小时统计')  # {"hour": count}

    # 更新时间
    last_updated = models.DateTimeField(auto_now=True, verbose_name='最后更新时间')

    class Meta:
        db_table = 'smart_attendance_statistics'
        verbose_name = '考勤统计'
        verbose_name_plural = '考勤统计'

    def __str__(self):
        return f"{self.session.name} - 统计"
