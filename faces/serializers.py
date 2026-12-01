from rest_framework import serializers
from .models import Person, FaceData, FaceGroup, PersonGroup


class PersonSerializer(serializers.ModelSerializer):
    """人员序列化器"""
    avatar_url = serializers.SerializerMethodField()
    face_count = serializers.SerializerMethodField()

    class Meta:
        model = Person
        fields = [
            'id', 'prisoner_number', 'name', 'gender', 'birth_date',
            'id_card', 'cell_number', 'entry_date', 'release_date',
            'status', 'remarks', 'created_at', 'updated_at', 'avatar_url', 'face_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'avatar_url', 'face_count']

    def validate_birth_date(self, value):
        """验证出生日期"""
        if value:
            from datetime import date
            if value > date.today():
                raise serializers.ValidationError("出生日期不能大于今天")
        return value

    def validate_entry_date(self, value):
        """验证入监日期"""
        if value:
            from datetime import date
            if value > date.today():
                raise serializers.ValidationError("入监日期不能大于今天")
        return value

    def validate(self, data):
        """交叉验证"""
        birth_date = data.get('birth_date')
        entry_date = data.get('entry_date')
        release_date = data.get('release_date')

        # 验证入监日期不能早于出生日期
        if birth_date and entry_date and entry_date <= birth_date:
            raise serializers.ValidationError("入监日期必须晚于出生日期")

        # 验证出监日期不能早于入监日期
        if entry_date and release_date and release_date <= entry_date:
            raise serializers.ValidationError("出监日期必须晚于入监日期")

        return data

    def get_avatar_url(self, obj):
        """获取头像URL，优先使用主要人脸，其次使用第一张人脸，最后使用默认头像"""
        # 优先获取主要人脸
        primary_face = obj.face_data.filter(is_primary=True, is_active=True).first()
        if primary_face and primary_face.image:
            return primary_face.image.url

        # 如果没有主要人脸，获取第一张人脸
        first_face = obj.face_data.filter(is_active=True).order_by('-quality_score', '-created_at').first()
        if first_face and first_face.image:
            return first_face.image.url

        # 如果没有人脸，返回默认头像
        return '/static/images/default-avatar.svg'

    def get_face_count(self, obj):
        """获取人脸数量"""
        return obj.face_data.filter(is_active=True).count()


class FaceDataSerializer(serializers.ModelSerializer):
    """人脸数据序列化器"""
    person_name = serializers.CharField(source='person.name', read_only=True)

    class Meta:
        model = FaceData
        fields = [
            'id', 'person', 'person_name', 'image', 'encoding',
            'quality_score', 'quality_level', 'face_bbox', 'confidence_score',
            'landmarks', 'is_primary', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'person_name']


class FaceGroupSerializer(serializers.ModelSerializer):
    """人脸分组序列化器"""
    person_count = serializers.IntegerField(source='persons.count', read_only=True)

    class Meta:
        model = FaceGroup
        fields = [
            'id', 'name', 'description', 'is_active',
            'person_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'person_count']


class PersonGroupSerializer(serializers.ModelSerializer):
    """人员分组关联序列化器"""
    person_name = serializers.CharField(source='person.name', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)

    class Meta:
        model = PersonGroup
        fields = [
            'id', 'person', 'person_name', 'group', 'group_name',
            'added_at'
        ]
        read_only_fields = ['id', 'person_name', 'group_name', 'added_at']


class PersonDetailSerializer(PersonSerializer):
    """人员详情序列化器"""
    face_data = FaceDataSerializer(many=True, read_only=True)
    face_count = serializers.IntegerField(source='face_data.count', read_only=True)
    
    class Meta(PersonSerializer.Meta):
        fields = PersonSerializer.Meta.fields + ['face_data', 'face_count'] 