# Generated manually for attendance status field
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('smart_attendance', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='attendancerecord',
            name='status',
            field=models.CharField(
                choices=[
                    ('SUCCESS', '签到成功'),
                    ('TIMEOUT', '超时未到'),
                    ('FAILED', '识别失败'),
                    ('ABSENT', '缺席'),
                ],
                default='SUCCESS',
                max_length=10,
                verbose_name='考勤状态'
            ),
        ),
        migrations.AlterField(
            model_name='attendancerecord',
            name='camera',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=models.deletion.CASCADE,
                related_name='smart_attendance_records',
                to='cameras.camera',
                verbose_name='摄像头'
            ),
        ),
        migrations.AlterField(
            model_name='attendancerecord',
            name='confidence_score',
            field=models.FloatField(default=0.0, verbose_name='置信度分数'),
        ),
        migrations.AlterField(
            model_name='attendancerecord',
            name='confidence_level',
            field=models.CharField(
                blank=True,
                choices=[
                    ('HIGH', '高'),
                    ('MEDIUM', '中'),
                    ('LOW', '低'),
                ],
                max_length=10,
                verbose_name='置信度等级'
            ),
        ),
    ]
