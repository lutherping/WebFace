from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator


class MonitorArea(models.Model):
    """监控区域模型"""
    AREA_TYPE_CHOICES = [
        ('CELL', '监室'),
        ('CORRIDOR', '走廊'),
        ('CANTEEN', '食堂'),
        ('WORKSHOP', '车间'),
        ('COURTYARD', '院落'),
        ('ENTRANCE', '出入口'),
        ('OTHER', '其他'),
    ]
    
    id = models.AutoField(primary_key=True, verbose_name='区域ID')
    name = models.CharField(max_length=100, verbose_name='区域名称')
    area_type = models.CharField(max_length=20, choices=AREA_TYPE_CHOICES, verbose_name='区域类型')
    description = models.TextField(blank=True, verbose_name='区域描述')
    building = models.CharField(max_length=50, verbose_name='所在建筑')
    floor = models.CharField(max_length=10, verbose_name='楼层')
    
    # 区域坐标信息
    coordinates = models.JSONField(default=dict, blank=True, verbose_name='区域坐标')  # {"lat": 0, "lng": 0}
    
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='创建人')
    
    class Meta:
        verbose_name = '监控区域'
        verbose_name_plural = '监控区域'
        ordering = ['building', 'floor', 'name']
        
    def __str__(self):
        return f"{self.building}-{self.floor}-{self.name}"


class Camera(models.Model):
    """摄像头设备模型"""
    STATUS_CHOICES = [
        ('ONLINE', '在线'),
        ('OFFLINE', '离线'),
        ('MAINTENANCE', '维护中'),
        ('ERROR', '故障'),
    ]

    DEVICE_TYPE_CHOICES = [
        ('network', '网络摄像头'),
        ('local', '本地摄像头'),
        ('usb', 'USB摄像头'),
    ]

    BRAND_CHOICES = [
        ('HIKVISION', '海康威视'),
        ('DAHUA', '大华'),
        ('UNIVIEW', '宇视'),
        ('TIANDY', '天地伟业'),
        ('OTHER', '其他'),
    ]

    RESOLUTION_CHOICES = [
        ('720P', '720P'),
        ('1080P', '1080P'),
        ('4K', '4K'),
        ('8K', '8K'),
    ]
    
    id = models.AutoField(primary_key=True, verbose_name='摄像头ID')
    name = models.CharField(max_length=100, verbose_name='摄像头名称')
    device_id = models.CharField(max_length=50, unique=True, verbose_name='设备编号')
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPE_CHOICES, default='network', verbose_name='设备类型')
    brand = models.CharField(max_length=20, choices=BRAND_CHOICES, default='HIKVISION', verbose_name='品牌')
    model = models.CharField(max_length=100, verbose_name='型号')

    # 网络配置（仅网络摄像头）
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP地址')
    port = models.PositiveIntegerField(default=554, null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(65535)], verbose_name='端口号')
    username = models.CharField(max_length=50, blank=True, verbose_name='用户名')
    password = models.CharField(max_length=100, blank=True, verbose_name='密码')

    # 流地址配置
    rtsp_url = models.CharField(max_length=500, blank=True, verbose_name='RTSP地址')

    # 本地设备配置（仅本地摄像头）
    device_path = models.CharField(max_length=200, blank=True, verbose_name='设备路径')  # /dev/video0
    local_device_index = models.IntegerField(null=True, blank=True, verbose_name='本地设备索引')

    # USB设备配置（仅USB摄像头）
    usb_device_id = models.CharField(max_length=100, blank=True, verbose_name='USB设备ID')
    
    # 摄像头参数
    resolution = models.CharField(max_length=10, choices=RESOLUTION_CHOICES, default='1080P', verbose_name='分辨率')
    fps = models.PositiveIntegerField(default=25, validators=[MinValueValidator(1), MaxValueValidator(60)], verbose_name='帧率')
    
    # 位置信息
    monitor_area = models.ForeignKey(MonitorArea, on_delete=models.CASCADE, related_name='cameras', verbose_name='监控区域')
    description = models.TextField(blank=True, verbose_name='描述')
    
    # 状态信息
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OFFLINE', verbose_name='状态')
    last_heartbeat = models.DateTimeField(null=True, blank=True, verbose_name='最后心跳时间')
    error_message = models.TextField(blank=True, verbose_name='错误信息')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '摄像头设备'
        verbose_name_plural = '摄像头设备'
        ordering = ['monitor_area', 'name']
        
    def __str__(self):
        return f"{self.monitor_area.name} - {self.name}"
    
    @property
    def is_online(self):
        """判断摄像头是否在线"""
        return self.status == 'ONLINE'

    @property
    def stream_url(self):
        """获取流地址"""
        if self.device_type == 'network':
            return self.rtsp_url
        elif self.device_type == 'local':
            return self.device_path
        elif self.device_type == 'usb':
            return f"usb:{self.usb_device_id}"
        return None

    @property
    def device_type_display(self):
        """获取设备类型显示名称"""
        return dict(self.DEVICE_TYPE_CHOICES).get(self.device_type, self.device_type)


class CameraGroup(models.Model):
    """摄像头分组模型"""
    id = models.AutoField(primary_key=True, verbose_name='分组ID')
    name = models.CharField(max_length=100, verbose_name='分组名称')
    description = models.TextField(blank=True, verbose_name='分组描述')
    cameras = models.ManyToManyField(Camera, through='CameraGroupMembership', verbose_name='关联摄像头')
    
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='创建人')
    
    class Meta:
        verbose_name = '摄像头分组'
        verbose_name_plural = '摄像头分组'
        ordering = ['-created_at']
        
    def __str__(self):
        return self.name


class CameraGroupMembership(models.Model):
    """摄像头分组关联模型"""
    camera = models.ForeignKey(Camera, on_delete=models.CASCADE, verbose_name='摄像头')
    group = models.ForeignKey(CameraGroup, on_delete=models.CASCADE, verbose_name='分组')
    added_at = models.DateTimeField(auto_now_add=True, verbose_name='加入时间')
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='操作人')
    
    class Meta:
        verbose_name = '摄像头分组关联'
        verbose_name_plural = '摄像头分组关联'
        unique_together = ['camera', 'group']
        
    def __str__(self):
        return f"{self.camera.name} - {self.group.name}"


class CameraLog(models.Model):
    """摄像头日志模型"""
    LOG_TYPE_CHOICES = [
        ('STATUS', '状态变更'),
        ('ERROR', '错误日志'),
        ('CONFIG', '配置变更'),
        ('MAINTENANCE', '维护记录'),
    ]
    
    id = models.AutoField(primary_key=True, verbose_name='日志ID')
    camera = models.ForeignKey(Camera, on_delete=models.CASCADE, related_name='logs', verbose_name='关联摄像头')
    log_type = models.CharField(max_length=20, choices=LOG_TYPE_CHOICES, verbose_name='日志类型')
    message = models.TextField(verbose_name='日志内容')
    details = models.JSONField(default=dict, blank=True, verbose_name='详细信息')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='操作人')
    
    class Meta:
        verbose_name = '摄像头日志'
        verbose_name_plural = '摄像头日志'
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.camera.name} - {self.log_type} - {self.created_at}"
