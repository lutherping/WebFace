from django.shortcuts import render
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from django.http import JsonResponse

from .models import Person, FaceData, FaceGroup, PersonGroup
from .serializers import (
    PersonSerializer, PersonDetailSerializer, FaceDataSerializer,
    FaceGroupSerializer, PersonGroupSerializer
)


class PersonViewSet(viewsets.ModelViewSet):
    """人员管理ViewSet"""
    queryset = Person.objects.all().order_by('-created_at')
    serializer_class = PersonSerializer
    permission_classes = [AllowAny]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PersonDetailSerializer
        return PersonSerializer

    def get_queryset(self):
        """自定义查询集，支持搜索和过滤"""
        queryset = Person.objects.all().order_by('-created_at')

        # 获取查询参数
        name = self.request.query_params.get('name', None)
        prisoner_number = self.request.query_params.get('prisoner_number', None)
        id_card = self.request.query_params.get('id_card', None)
        cell_number = self.request.query_params.get('cell_number', None)
        status = self.request.query_params.get('status', None)

        # 应用过滤条件
        if name:
            queryset = queryset.filter(name__icontains=name)
        if prisoner_number:
            queryset = queryset.filter(prisoner_number__icontains=prisoner_number)
        if id_card:
            queryset = queryset.filter(id_card__icontains=id_card)
        if cell_number:
            queryset = queryset.filter(cell_number__icontains=cell_number)
        if status:
            queryset = queryset.filter(status=status)

        return queryset

    @action(detail=True, methods=['post'])
    def upload_face(self, request, pk=None):
        """上传人脸图片"""
        return Response({'message': '人脸图片上传功能'})


class FaceDataViewSet(viewsets.ModelViewSet):
    """人脸数据管理ViewSet"""
    queryset = FaceData.objects.all()
    serializer_class = FaceDataSerializer
    permission_classes = [AllowAny]


class FaceGroupViewSet(viewsets.ModelViewSet):
    """人脸分组管理ViewSet"""
    queryset = FaceGroup.objects.all()
    serializer_class = FaceGroupSerializer
    permission_classes = [AllowAny]


class PersonGroupViewSet(viewsets.ModelViewSet):
    """人员分组管理ViewSet"""
    queryset = PersonGroup.objects.all()
    serializer_class = PersonGroupSerializer
    permission_classes = [AllowAny]


# 其他视图类 - 暂时使用简单实现
class PersonFaceDataListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, person_id):
        try:
            # 检查人员是否存在
            try:
                person = Person.objects.get(id=person_id)
            except Person.DoesNotExist:
                return JsonResponse({'error': '人员不存在'}, status=404)

            # 获取该人员的所有人脸数据
            face_data_list = FaceData.objects.filter(person=person).order_by('-created_at')

            # 序列化数据
            faces = []
            for face_data in face_data_list:
                faces.append({
                    'id': face_data.id,
                    'image_url': face_data.image.url if face_data.image else None,
                    'quality_score': face_data.quality_score,
                    'quality_level': face_data.quality_level,
                    'confidence_score': face_data.confidence_score,
                    'face_bbox': face_data.face_bbox,
                    'created_at': face_data.created_at.isoformat() if face_data.created_at else None,
                    'updated_at': face_data.updated_at.isoformat() if face_data.updated_at else None
                })

            return JsonResponse({
                'success': True,
                'faces': faces,
                'count': len(faces),
                'person': {
                    'id': person.id,
                    'name': person.name,
                    'prisoner_number': person.prisoner_number
                }
            })

        except Exception as e:
            return JsonResponse({'error': f'获取人脸数据失败: {str(e)}'}, status=500)


class PersonFaceUploadView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, person_id):
        return JsonResponse({'message': f'为人员{person_id}上传人脸'})


class PersonBatchImportView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        return JsonResponse({'message': '批量导入人员'})


class PersonExportView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        return JsonResponse({'message': '导出人员数据'})


class SetPrimaryFaceView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, face_id):
        return JsonResponse({'message': f'设置人脸{face_id}为主要人脸'})


class BatchDeleteFaceDataView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        return JsonResponse({'message': '批量删除人脸数据'})


class FaceQualityAnalysisView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        return JsonResponse({'message': '人脸质量分析'})


class FaceGroupMembersView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request, group_id):
        return JsonResponse({'message': f'分组{group_id}的成员'})


class AddPersonToGroupView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, group_id):
        return JsonResponse({'message': f'添加人员到分组{group_id}'})


class RemovePersonFromGroupView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, group_id):
        return JsonResponse({'message': f'从分组{group_id}移除人员'})


class FaceStatisticsView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        return JsonResponse({'message': '人脸统计数据'})


class FaceSearchView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return JsonResponse({'message': '人脸搜索'})


class FaceDetectionView(APIView):
    """人脸检测API"""
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            import base64
            import json
            from django.core.files.base import ContentFile

            data = json.loads(request.body)
            image_data = data.get('image')

            if not image_data:
                return JsonResponse({'error': '缺少图片数据'}, status=400)

            # 解析base64图片数据
            if image_data.startswith('data:image'):
                # 移除data:image/jpeg;base64,前缀
                image_data = image_data.split(',')[1]

            try:
                # 解码base64数据
                image_bytes = base64.b64decode(image_data)

                # 模拟人脸检测结果
                # 在实际项目中，这里应该调用真实的人脸检测算法
                faces = [
                    {
                        'bbox': [100, 100, 200, 200],  # x, y, width, height
                        'confidence': 0.95,
                        'landmarks': [
                            [120, 130], [180, 130],  # 眼睛
                            [150, 150],              # 鼻子
                            [130, 180], [170, 180]   # 嘴角
                        ]
                    }
                ]

                return JsonResponse({
                    'success': True,
                    'faces': faces,
                    'count': len(faces)
                })

            except Exception as e:
                return JsonResponse({'error': f'图片解析失败: {str(e)}'}, status=400)

        except json.JSONDecodeError:
            return JsonResponse({'error': '无效的JSON数据'}, status=400)
        except Exception as e:
            return JsonResponse({'error': f'检测失败: {str(e)}'}, status=500)


class FaceUploadView(APIView):
    """人脸上传API"""
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            import base64
            import json
            import uuid
            import os
            from django.core.files.base import ContentFile
            from django.conf import settings

            data = json.loads(request.body)
            person_id = data.get('person_id')
            image_data = data.get('image')

            if not person_id:
                return JsonResponse({'error': '缺少人员ID'}, status=400)

            if not image_data:
                return JsonResponse({'error': '缺少图片数据'}, status=400)

            # 检查人员是否存在
            try:
                person = Person.objects.get(id=person_id)
            except Person.DoesNotExist:
                return JsonResponse({'error': '人员不存在'}, status=404)

            # 解析base64图片数据
            if image_data.startswith('data:image'):
                # 移除data:image/jpeg;base64,前缀
                image_data = image_data.split(',')[1]

            try:
                # 解码base64数据
                image_bytes = base64.b64decode(image_data)

                # 生成英文文件名，避免中文路径问题
                file_name = f"face_{person_id}_{uuid.uuid4().hex[:8]}.jpg"

                # 保存图片文件到英文路径
                media_root = getattr(settings, 'MEDIA_ROOT', 'media')
                faces_dir = os.path.join(media_root, 'faces_en', str(person_id))  # 使用英文目录
                os.makedirs(faces_dir, exist_ok=True)

                file_path = os.path.join(faces_dir, file_name)
                with open(file_path, 'wb') as f:
                    f.write(image_bytes)

                # 创建ContentFile对象，使用英文路径
                from django.core.files.base import ContentFile
                # 直接使用相对路径，避免中文问题
                relative_path = f"faces_en/{person_id}/{file_name}"
                image_file = ContentFile(image_bytes, name=relative_path)

                # 创建人脸数据记录
                face_data = FaceData.objects.create(
                    person=person,
                    image=image_file,
                    encoding="",  # 暂时为空
                    quality_score=0.85,  # 模拟质量分数
                    confidence_score=0.95,  # 模拟置信度
                    face_bbox={"x": 100, "y": 100, "width": 200, "height": 200}
                )

                return JsonResponse({
                    'success': True,
                    'message': '人脸上传成功',
                    'face_id': face_data.id,
                    'image_url': face_data.image.url if face_data.image else None
                })

            except Exception as e:
                return JsonResponse({'error': f'图片保存失败: {str(e)}'}, status=500)

        except json.JSONDecodeError:
            return JsonResponse({'error': '无效的JSON数据'}, status=400)
        except Exception as e:
            return JsonResponse({'error': f'上传失败: {str(e)}'}, status=500)
