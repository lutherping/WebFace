from rest_framework import serializers
from .models import MonitorArea, Camera, CameraGroup, CameraLog, CameraGroupMembership


class MonitorAreaSerializer(serializers.ModelSerializer):
    """监控区域序列化器"""
    camera_count = serializers.IntegerField(source='cameras.count', read_only=True)
    
    class Meta:
        model = MonitorArea
        fields = [
            'id', 'name', 'area_type', 'description', 'building', 'floor',
            'coordinates', 'is_active', 'created_at', 'updated_at', 'camera_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'camera_count']


class CameraSerializer(serializers.ModelSerializer):
    """摄像头序列化器"""
    device_type_display = serializers.CharField(read_only=True)
    stream_url = serializers.CharField(read_only=True)

    class Meta:
        model = Camera
        fields = [
            'id', 'name', 'device_id', 'device_type', 'device_type_display', 'brand', 'model',
            'ip_address', 'port', 'username', 'password', 'rtsp_url',
            'device_path', 'local_device_index', 'usb_device_id',
            'monitor_area', 'resolution', 'fps', 'stream_url',
            'status', 'last_heartbeat', 'error_message',
            'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'device_type_display', 'stream_url', 'status', 'last_heartbeat', 'error_message', 'created_at', 'updated_at']
        extra_kwargs = {
            'name': {'required': True, 'error_messages': {'required': '请输入摄像头名称'}},
            'device_id': {'required': True, 'error_messages': {'required': '请输入设备编号'}},
            'device_type': {'required': True, 'error_messages': {'required': '请选择设备类型'}},
            'brand': {'required': True, 'error_messages': {'required': '请选择品牌'}},
            'model': {'required': True, 'error_messages': {'required': '请输入型号'}},
            'monitor_area': {'required': True, 'error_messages': {'required': '请选择监控区域'}, 'allow_null': False},
            'resolution': {'required': True, 'error_messages': {'required': '请选择分辨率'}},
            'fps': {'required': True, 'error_messages': {'required': '请输入帧率'}}
        }

    def validate_port(self, value):
        """验证端口号"""
        if value is not None and not 1 <= value <= 65535:
            raise serializers.ValidationError('端口号必须在1-65535之间')
        return value

    def validate_fps(self, value):
        """验证帧率"""
        if not 1 <= value <= 60:
            raise serializers.ValidationError('帧率必须在1-60之间')
        return value

    def validate(self, attrs):
        """自定义验证"""
        print(f"序列化器验证数据: {attrs}")

        # 在更新时，如果没有传递device_type，使用现有实例的device_type
        if self.instance and 'device_type' not in attrs:
            device_type = self.instance.device_type
        else:
            device_type = attrs.get('device_type', 'network')

        # 根据设备类型验证必填字段
        if device_type == 'network':
            required_fields = {
                'ip_address': 'IP地址',
                'port': '端口号',
                'username': '用户名',
                'password': '密码',
                'rtsp_url': 'RTSP地址'
            }
            errors = {}
            for field, field_name in required_fields.items():
                value = attrs.get(field)
                if not value or (isinstance(value, str) and not value.strip()):
                    errors[field] = f'网络摄像头必须填写{field_name}'
            if errors:
                print(f"网络摄像头字段验证失败: {errors}")
                raise serializers.ValidationError(errors)
        elif device_type == 'local':
            # 本地摄像头可以使用设备路径或设备索引，两者都不是必填的
            # 如果都没有提供，系统会自动检测可用的摄像头设备
            pass
        elif device_type == 'usb':
            if not attrs.get('usb_device_id'):
                raise serializers.ValidationError({'usb_device_id': 'USB摄像头必须填写设备ID'})

        print(f"序列化器验证通过")
        return attrs

    def validate_monitor_area(self, value):
        """验证监控区域"""
        print(f"验证监控区域: {value}, 类型: {type(value)}")

        if value is None:
            raise serializers.ValidationError('请选择监控区域')

        # 如果已经是MonitorArea实例，直接返回
        if isinstance(value, MonitorArea):
            print(f"监控区域已是实例: {value}")
            return value

        try:
            # 确保value是整数类型
            if isinstance(value, str):
                value = int(value)
            elif not isinstance(value, int):
                raise ValueError(f"Invalid type: {type(value)}")

            # 验证监控区域是否存在
            monitor_area = MonitorArea.objects.get(pk=value)
            print(f"找到监控区域: {monitor_area}")
            return monitor_area
        except MonitorArea.DoesNotExist:
            # 如果监控区域不存在，创建默认的
            print(f"监控区域ID {value} 不存在，创建默认监控区域")
            default_area = MonitorArea.objects.create(
                name='默认监控区域',
                area_type='OTHER',
                building='主楼',
                floor='1F',
                description='系统自动创建的默认监控区域'
            )
            return default_area
        except (ValueError, TypeError) as e:
            raise serializers.ValidationError(f'监控区域ID格式不正确: {str(e)}')


class CameraGroupSerializer(serializers.ModelSerializer):
    """摄像头分组序列化器"""
    camera_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = CameraGroup
        fields = ['id', 'name', 'description', 'camera_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'camera_count', 'created_at', 'updated_at']


class CameraLogSerializer(serializers.ModelSerializer):
    """摄像头日志序列化器"""
    camera_name = serializers.CharField(source='camera.name', read_only=True)
    
    class Meta:
        model = CameraLog
        fields = ['id', 'camera', 'camera_name', 'action', 'status', 'message', 'created_at']
        read_only_fields = ['id', 'created_at']


class CameraGroupMembershipSerializer(serializers.ModelSerializer):
    """摄像头分组成员关系序列化器"""
    camera_name = serializers.CharField(source='camera.name', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    
    class Meta:
        model = CameraGroupMembership
        fields = ['id', 'camera', 'camera_name', 'group', 'group_name', 'created_at']
        read_only_fields = ['id', 'camera_name', 'group_name', 'created_at']


class CameraDetailSerializer(CameraSerializer):
    """摄像头详细信息序列化器"""
    monitor_area_name = serializers.CharField(source='monitor_area.name', read_only=True)
    
    class Meta(CameraSerializer.Meta):
        fields = CameraSerializer.Meta.fields + ['monitor_area_name'] 