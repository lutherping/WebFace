from rest_framework import serializers
from django.contrib.auth.models import User
from django.utils import timezone
from cameras.models import Camera
from faces.models import Person
from .models import AttendanceSession, AttendanceRecord, FaceRecognitionConfig, AttendanceStatistics


class AttendanceSessionSerializer(serializers.ModelSerializer):
    """考勤会话序列化器"""
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    cameras_info = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    duration = serializers.SerializerMethodField()
    
    class Meta:
        model = AttendanceSession
        fields = [
            'id', 'name', 'description', 'status', 'status_display',
            'cameras', 'cameras_info', 'start_time', 'end_time', 'duration',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
            'total_detections', 'unique_persons'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at', 'total_detections', 'unique_persons']
    
    def get_cameras_info(self, obj):
        """获取摄像头信息"""
        cameras = obj.cameras.all()
        return [
            {
                'id': camera.id,
                'name': camera.name,
                'device_type': camera.device_type,
                'status': camera.status
            }
            for camera in cameras
        ]
    
    def get_duration(self, obj):
        """计算会话持续时间"""
        if obj.start_time:
            end_time = obj.end_time or timezone.now()
            duration = end_time - obj.start_time
            return duration.total_seconds()
        return 0


class AttendanceRecordSerializer(serializers.ModelSerializer):
    """考勤记录序列化器"""
    session_name = serializers.CharField(source='session.name', read_only=True)
    person_name = serializers.CharField(source='person.name', read_only=True)
    person_number = serializers.CharField(source='person.prisoner_number', read_only=True)
    camera_name = serializers.CharField(source='camera.name', read_only=True, allow_null=True)
    confidence_level_display = serializers.CharField(source='get_confidence_level_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = [
            'id', 'session', 'session_name', 'person', 'person_name', 'person_number',
            'camera', 'camera_name', 'status', 'status_display',
            'confidence_score', 'confidence_level', 'confidence_level_display',
            'face_location', 'captured_image', 'image_base64', 'detected_at', 'processing_time'
        ]
        read_only_fields = ['detected_at']


class FaceRecognitionConfigSerializer(serializers.ModelSerializer):
    """DeepFace识别配置序列化器"""
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    detector_backend_display = serializers.CharField(source='get_detector_backend_display', read_only=True)
    recognition_model_display = serializers.CharField(source='get_recognition_model_display', read_only=True)

    class Meta:
        model = FaceRecognitionConfig
        fields = [
            'id', 'name', 'description', 'is_active',
            'detector_backend', 'detector_backend_display',
            'recognition_model', 'recognition_model_display',
            'confidence_threshold', 'face_detection_threshold',
            'detection_timeout', 'processing_timeout',
            'max_faces_per_frame', 'frame_skip_count', 'resize_factor',
            'enforce_detection', 'align_faces', 'expand_percentage',
            'enable_face_tracking', 'enable_quality_check', 'min_face_size',
            'duplicate_detection_window', 'advanced_config',
            'created_at', 'updated_at', 'created_by', 'created_by_name'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at']
    
    def validate_confidence_threshold(self, value):
        """验证置信度阈值"""
        if not 0 <= value <= 1:
            raise serializers.ValidationError("置信度阈值必须在0到1之间")
        return value
    
    def validate_face_detection_threshold(self, value):
        """验证人脸检测阈值"""
        if not 0 <= value <= 1:
            raise serializers.ValidationError("人脸检测阈值必须在0到1之间")
        return value
    
    def validate_resize_factor(self, value):
        """验证图像缩放因子"""
        if not 0.1 <= value <= 2.0:
            raise serializers.ValidationError("图像缩放因子必须在0.1到2.0之间")
        return value


class AttendanceStatisticsSerializer(serializers.ModelSerializer):
    """考勤统计序列化器"""
    session_name = serializers.CharField(source='session.name', read_only=True)
    success_rate = serializers.SerializerMethodField()
    confidence_distribution = serializers.SerializerMethodField()
    
    class Meta:
        model = AttendanceStatistics
        fields = [
            'id', 'session', 'session_name',
            'total_detections', 'unique_persons', 'successful_recognitions', 'failed_recognitions',
            'success_rate', 'avg_processing_time', 'max_processing_time', 'min_processing_time',
            'avg_confidence_score', 'high_confidence_count', 'medium_confidence_count', 'low_confidence_count',
            'confidence_distribution', 'camera_stats', 'hourly_stats', 'last_updated'
        ]
        read_only_fields = ['last_updated']
    
    def get_success_rate(self, obj):
        """计算成功率"""
        total = obj.successful_recognitions + obj.failed_recognitions
        if total > 0:
            return round((obj.successful_recognitions / total) * 100, 2)
        return 0
    
    def get_confidence_distribution(self, obj):
        """获取置信度分布"""
        total = obj.high_confidence_count + obj.medium_confidence_count + obj.low_confidence_count
        if total > 0:
            return {
                'high': round((obj.high_confidence_count / total) * 100, 2),
                'medium': round((obj.medium_confidence_count / total) * 100, 2),
                'low': round((obj.low_confidence_count / total) * 100, 2)
            }
        return {'high': 0, 'medium': 0, 'low': 0}


class CameraSelectionSerializer(serializers.Serializer):
    """摄像头选择序列化器"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    device_type = serializers.CharField()
    device_type_display = serializers.CharField()
    status = serializers.CharField()
    ip_address = serializers.CharField(allow_null=True)
    
    class Meta:
        fields = ['id', 'name', 'device_type', 'device_type_display', 'status', 'ip_address']


class PersonSelectionSerializer(serializers.Serializer):
    """人员选择序列化器"""
    id = serializers.IntegerField()
    name = serializers.CharField()
    person_number = serializers.CharField()
    department = serializers.CharField(allow_null=True)
    position = serializers.CharField(allow_null=True)
    photo = serializers.ImageField(allow_null=True)
    
    class Meta:
        fields = ['id', 'name', 'person_number', 'department', 'position', 'photo']


class AttendanceSessionCreateSerializer(serializers.ModelSerializer):
    """考勤会话创建序列化器"""
    camera_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        help_text="摄像头ID列表"
    )
    
    class Meta:
        model = AttendanceSession
        fields = ['name', 'description', 'camera_ids']
    
    def create(self, validated_data):
        camera_ids = validated_data.pop('camera_ids', [])
        session = AttendanceSession.objects.create(**validated_data)
        
        # 添加摄像头
        if camera_ids:
            cameras = Camera.objects.filter(id__in=camera_ids)
            session.cameras.set(cameras)
        
        return session


class AttendanceReportSerializer(serializers.Serializer):
    """考勤报告序列化器"""
    session_id = serializers.IntegerField()
    session_name = serializers.CharField()
    start_time = serializers.DateTimeField()
    end_time = serializers.DateTimeField(allow_null=True)
    total_detections = serializers.IntegerField()
    unique_persons = serializers.IntegerField()
    cameras_count = serializers.IntegerField()
    
    # 人员列表
    persons = serializers.ListField(
        child=serializers.DictField(),
        help_text="参与考勤的人员列表"
    )
    
    # 摄像头统计
    camera_stats = serializers.DictField(
        help_text="各摄像头的统计数据"
    )
    
    # 时间分布
    hourly_distribution = serializers.DictField(
        help_text="按小时的考勤分布"
    )
    
    class Meta:
        fields = [
            'session_id', 'session_name', 'start_time', 'end_time',
            'total_detections', 'unique_persons', 'cameras_count',
            'persons', 'camera_stats', 'hourly_distribution'
        ]
