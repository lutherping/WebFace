from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'persons', views.PersonViewSet, basename='person')
router.register(r'face-data', views.FaceDataViewSet, basename='facedata')
router.register(r'face-groups', views.FaceGroupViewSet, basename='facegroup')

urlpatterns = [
    # 人员管理相关 - 必须在router之前
    path('persons/<int:person_id>/face-data/', views.PersonFaceDataListView.as_view(), name='person-face-data'),
    path('persons/<int:person_id>/upload-face/', views.PersonFaceUploadView.as_view(), name='person-face-upload'),
    path('persons/batch-import/', views.PersonBatchImportView.as_view(), name='person-batch-import'),
    path('persons/export/', views.PersonExportView.as_view(), name='person-export'),

    # 人脸数据相关 - 必须在router之前
    path('face-data/<int:face_id>/set-primary/', views.SetPrimaryFaceView.as_view(), name='set-primary-face'),
    path('face-data/batch-delete/', views.BatchDeleteFaceDataView.as_view(), name='batch-delete-face-data'),
    path('face-data/quality-analysis/', views.FaceQualityAnalysisView.as_view(), name='face-quality-analysis'),

    # 人脸分组相关 - 必须在router之前
    path('face-groups/<int:group_id>/members/', views.FaceGroupMembersView.as_view(), name='face-group-members'),
    path('face-groups/<int:group_id>/add-person/', views.AddPersonToGroupView.as_view(), name='add-person-to-group'),
    path('face-groups/<int:group_id>/remove-person/', views.RemovePersonFromGroupView.as_view(), name='remove-person-from-group'),

    # 人脸采集相关 - 必须在router之前
    path('detect/', views.FaceDetectionView.as_view(), name='face-detection'),
    path('upload/', views.FaceUploadView.as_view(), name='face-upload'),

    # 统计和搜索 - 必须在router之前
    path('statistics/', views.FaceStatisticsView.as_view(), name='face-statistics'),
    path('search/', views.FaceSearchView.as_view(), name='face-search'),

    # Router URLs - 必须在自定义URL之后
    path('', include(router.urls)),
]