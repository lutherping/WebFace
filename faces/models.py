from django.db import models
from django.contrib.auth.models import User
import uuid
import os


def face_image_upload_path(instance, filename):
    """生成人脸图片上传路径（使用英文路径避免DeepFace问题）"""
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    # 使用英文路径，避免DeepFace的中文路径问题
    return os.path.join('faces_en', str(instance.person.id), filename)


class Person(models.Model):
    """人员基本信息模型"""
    GENDER_CHOICES = [
        ('M', '男'),
        ('F', '女'),
    ]
    
    STATUS_CHOICES = [
        ('ACTIVE', '在监'),
        ('RELEASED', '释放'),
        ('TRANSFERRED', '转移'),
        ('SUSPENDED', '暂停'),
    ]
    
    id = models.AutoField(primary_key=True, verbose_name='人员ID')
    prisoner_number = models.CharField(max_length=50, unique=True, verbose_name='囚号')
    name = models.CharField(max_length=100, verbose_name='姓名')
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, verbose_name='性别')
    birth_date = models.DateField(verbose_name='出生日期')
    id_card = models.CharField(max_length=18, unique=True, verbose_name='身份证号')
    cell_number = models.CharField(max_length=20, verbose_name='监室号')
    entry_date = models.DateField(verbose_name='入监日期')
    release_date = models.DateField(null=True, blank=True, verbose_name='出监日期')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE', verbose_name='状态')
    remarks = models.TextField(blank=True, verbose_name='备注')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_persons', verbose_name='创建人')
    
    class Meta:
        verbose_name = '人员信息'
        verbose_name_plural = '人员信息'
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.prisoner_number} - {self.name}"
    
    @property
    def age(self):
        """计算年龄"""
        from datetime import date
        today = date.today()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))


class FaceData(models.Model):
    """人脸数据模型"""
    QUALITY_CHOICES = [
        ('HIGH', '高质量'),
        ('MEDIUM', '中等质量'),
        ('LOW', '低质量'),
    ]
    
    id = models.AutoField(primary_key=True, verbose_name='人脸数据ID')
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name='face_data', verbose_name='关联人员')
    image = models.ImageField(upload_to=face_image_upload_path, verbose_name='人脸图片')
    encoding = models.TextField(verbose_name='人脸编码数据')
    quality_score = models.FloatField(default=0.0, verbose_name='质量评分')
    quality_level = models.CharField(max_length=10, choices=QUALITY_CHOICES, default='MEDIUM', verbose_name='质量等级')
    
    # 人脸检测信息
    face_bbox = models.JSONField(default=dict, verbose_name='人脸边界框')  # {"x": 0, "y": 0, "width": 0, "height": 0}
    confidence_score = models.FloatField(default=0.0, verbose_name='检测置信度')
    
    # 人脸特征点
    landmarks = models.JSONField(default=dict, blank=True, verbose_name='人脸特征点')
    
    is_primary = models.BooleanField(default=False, verbose_name='主要人脸')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='创建人')
    
    class Meta:
        verbose_name = '人脸数据'
        verbose_name_plural = '人脸数据'
        ordering = ['-is_primary', '-quality_score', '-created_at']
        
    def __str__(self):
        return f"{self.person.name} - 人脸数据 {self.id}"
    
    def save(self, *args, **kwargs):
        # 如果设置为主要人脸，取消其他人脸的主要标记
        if self.is_primary:
            FaceData.objects.filter(person=self.person, is_primary=True).update(is_primary=False)
        super().save(*args, **kwargs)


class FaceGroup(models.Model):
    """人脸分组模型"""
    id = models.AutoField(primary_key=True, verbose_name='分组ID')
    name = models.CharField(max_length=100, verbose_name='分组名称')
    description = models.TextField(blank=True, verbose_name='分组描述')
    persons = models.ManyToManyField(Person, through='PersonGroup', verbose_name='关联人员')
    
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='创建人')
    
    class Meta:
        verbose_name = '人脸分组'
        verbose_name_plural = '人脸分组'
        ordering = ['-created_at']
        
    def __str__(self):
        return self.name


class PersonGroup(models.Model):
    """人员分组关联模型"""
    person = models.ForeignKey(Person, on_delete=models.CASCADE, verbose_name='人员')
    group = models.ForeignKey(FaceGroup, on_delete=models.CASCADE, verbose_name='分组')
    added_at = models.DateTimeField(auto_now_add=True, verbose_name='加入时间')
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='操作人')
    
    class Meta:
        verbose_name = '人员分组关联'
        verbose_name_plural = '人员分组关联'
        unique_together = ['person', 'group']
        
    def __str__(self):
        return f"{self.person.name} - {self.group.name}"
