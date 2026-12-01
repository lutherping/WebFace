from django.core.management.base import BaseCommand
from cameras.models import MonitorArea


class Command(BaseCommand):
    help = '初始化监控区域数据'

    def handle(self, *args, **options):
        # 创建默认监控区域
        monitor_areas = [
            {
                'name': 'A栋1楼监室1',
                'area_type': 'CELL',
                'description': 'A栋1楼第1间监室',
                'building': 'A栋',
                'floor': '1楼',
                'coordinates': {'lat': 0, 'lng': 0}
            },
            {
                'name': 'A栋1楼监室2',
                'area_type': 'CELL',
                'description': 'A栋1楼第2间监室',
                'building': 'A栋',
                'floor': '1楼',
                'coordinates': {'lat': 0, 'lng': 0}
            },
            {
                'name': 'A栋1楼走廊',
                'area_type': 'CORRIDOR',
                'description': 'A栋1楼走廊区域',
                'building': 'A栋',
                'floor': '1楼',
                'coordinates': {'lat': 0, 'lng': 0}
            },
            {
                'name': 'B栋食堂',
                'area_type': 'CANTEEN',
                'description': 'B栋食堂区域',
                'building': 'B栋',
                'floor': '1楼',
                'coordinates': {'lat': 0, 'lng': 0}
            },
            {
                'name': 'C栋车间',
                'area_type': 'WORKSHOP',
                'description': 'C栋生产车间',
                'building': 'C栋',
                'floor': '1楼',
                'coordinates': {'lat': 0, 'lng': 0}
            }
        ]

        created_count = 0
        for area_data in monitor_areas:
            area, created = MonitorArea.objects.get_or_create(
                name=area_data['name'],
                defaults=area_data
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'创建监控区域: {area.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'监控区域已存在: {area.name}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'成功创建 {created_count} 个监控区域')
        )
