"""
识别引擎管理器 - 管理当前正在使用的识别引擎
"""

import logging
import time
from typing import Dict, Optional
from django.utils import timezone
from .models import FaceRecognitionConfig

logger = logging.getLogger(__name__)


class RecognitionEngineManager:
    """识别引擎管理器 - 单例模式"""
    
    _instance = None
    _current_config = None
    _last_update = None
    _engine_stats = {
        'total_detections': 0,
        'successful_recognitions': 0,
        'failed_recognitions': 0,
        'average_confidence': 0.0,
        'last_detection_time': None,
        'engine_start_time': None,
        'current_detector': None
    }
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._initialized = True
            self._engine_stats['engine_start_time'] = timezone.now()
            logger.info("识别引擎管理器初始化完成")
    
    async def get_current_config(self) -> Optional[FaceRecognitionConfig]:
        """获取当前活跃的识别引擎配置"""
        try:
            # 缓存配置，避免频繁数据库查询
            current_time = time.time()
            if (self._current_config is None or 
                self._last_update is None or 
                current_time - self._last_update > 30):  # 30秒缓存
                
                self._current_config = await FaceRecognitionConfig.objects.filter(
                    is_active=True
                ).afirst()
                self._last_update = current_time
                
                if self._current_config:
                    logger.info(f"加载识别引擎配置: {self._current_config.name}")
                else:
                    logger.warning("未找到活跃的识别引擎配置")
            
            return self._current_config
        except Exception as e:
            logger.error(f"获取识别引擎配置失败: {e}")
            return None
    
    def update_detection_stats(self, detector_name: str, face_count: int):
        """更新检测统计"""
        self._engine_stats['total_detections'] += 1
        self._engine_stats['last_detection_time'] = timezone.now()
        self._engine_stats['current_detector'] = detector_name
        
        logger.debug(f"检测统计更新: 检测器={detector_name}, 人脸数={face_count}")
    
    def update_recognition_stats(self, success: bool, confidence: float = 0.0):
        """更新识别统计"""
        if success:
            self._engine_stats['successful_recognitions'] += 1
            # 更新平均置信度
            total_success = self._engine_stats['successful_recognitions']
            current_avg = self._engine_stats['average_confidence']
            self._engine_stats['average_confidence'] = (
                (current_avg * (total_success - 1) + confidence) / total_success
            )
        else:
            self._engine_stats['failed_recognitions'] += 1
        
        logger.debug(f"识别统计更新: 成功={success}, 置信度={confidence:.2%}")
    
    def get_engine_stats(self) -> Dict:
        """获取引擎统计信息"""
        stats = self._engine_stats.copy()
        
        # 计算成功率
        total_attempts = stats['successful_recognitions'] + stats['failed_recognitions']
        if total_attempts > 0:
            stats['success_rate'] = stats['successful_recognitions'] / total_attempts
        else:
            stats['success_rate'] = 0.0
        
        # 计算运行时间
        if stats['engine_start_time']:
            stats['uptime_seconds'] = (timezone.now() - stats['engine_start_time']).total_seconds()
        else:
            stats['uptime_seconds'] = 0
        
        return stats
    
    def reset_stats(self):
        """重置统计信息"""
        self._engine_stats = {
            'total_detections': 0,
            'successful_recognitions': 0,
            'failed_recognitions': 0,
            'average_confidence': 0.0,
            'last_detection_time': None,
            'engine_start_time': timezone.now(),
            'current_detector': None
        }
        logger.info("识别引擎统计信息已重置")
    
    async def reload_config(self):
        """强制重新加载配置"""
        self._current_config = None
        self._last_update = None
        config = await self.get_current_config()
        logger.info(f"强制重新加载配置: {config.name if config else '无配置'}")
        return config
    
    def get_detector_priority(self, detector_preference: str = None) -> list:
        """获取DeepFace检测器优先级"""
        # DeepFace支持的检测器
        detector_map = {
            'MTCNN': ['mtcnn', 'ssd', 'opencv'],
            'SSD': ['ssd', 'opencv', 'mtcnn'],
            'OPENCV': ['opencv', 'ssd', 'mtcnn'],
            'RETINAFACE': ['retinaface', 'mtcnn', 'ssd'],
            'DLIB': ['dlib', 'opencv', 'ssd']
        }
        return detector_map.get(detector_preference, ['mtcnn', 'ssd', 'opencv'])


# 全局引擎管理器实例
engine_manager = RecognitionEngineManager()
