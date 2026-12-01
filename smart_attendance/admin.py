from django.contrib import admin
from .models import AttendanceSession, AttendanceRecord, FaceRecognitionConfig, AttendanceStatistics


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ['name', 'status', 'start_time', 'end_time', 'unique_persons', 'created_by']
    list_filter = ['status', 'created_at', 'start_time']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at', 'total_detections', 'unique_persons']
    filter_horizontal = ['cameras']


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ['person', 'session', 'camera', 'confidence_score', 'confidence_level', 'detected_at']
    list_filter = ['confidence_level', 'detected_at', 'session', 'camera']
    search_fields = ['person__name', 'person__person_number', 'session__name']
    readonly_fields = ['detected_at', 'processing_time']


@admin.register(FaceRecognitionConfig)
class FaceRecognitionConfigAdmin(admin.ModelAdmin):
    list_display = ['name', 'detector_backend', 'recognition_model', 'confidence_threshold', 'is_active', 'updated_at']
    list_filter = ['detector_backend', 'recognition_model', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(AttendanceStatistics)
class AttendanceStatisticsAdmin(admin.ModelAdmin):
    list_display = ['session', 'total_detections', 'unique_persons', 'successful_recognitions', 'avg_confidence_score', 'last_updated']
    list_filter = ['last_updated']
    search_fields = ['session__name']
    readonly_fields = ['last_updated']
