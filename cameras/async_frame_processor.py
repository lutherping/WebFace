"""
异步帧处理器
使用线程池和异步IO来提高处理效率
保持画质的同时大幅提升流畅度
"""

import asyncio
import threading
import time
import cv2
import base64
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Optional, Tuple
from django.core.cache import cache
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

class AsyncFrameProcessor:
    """异步帧处理器"""
    
    def __init__(self):
        # 线程池配置 - 根据CPU核心数调整
        self.max_workers = min(32, (threading.cpu_count() or 1) + 4)
        self.thread_pool = ThreadPoolExecutor(max_workers=self.max_workers)
        
        # 连接池管理
        self.connection_pool = {}
        self.connection_lock = threading.Lock()
        
        # 缓存配置
        self.frame_cache_duration = 5  # 5秒缓存
        self.processing_cache = {}  # 内存缓存，更快访问
        
        # 性能监控
        self.performance_stats = {
            'processed_frames': 0,
            'cache_hits': 0,
            'processing_times': [],
            'error_count': 0
        }
        
        logger.info(f"异步帧处理器初始化完成，线程池大小: {self.max_workers}")
    
    def get_connection(self, camera_id: int, rtsp_url: str) -> Optional[cv2.VideoCapture]:
        """获取或创建摄像头连接（连接池）"""
        with self.connection_lock:
            # 检查现有连接
            if camera_id in self.connection_pool:
                cap = self.connection_pool[camera_id]
                if cap and cap.isOpened():
                    return cap
                else:
                    # 清理失效连接
                    if cap:
                        cap.release()
                    del self.connection_pool[camera_id]
            
            # 创建新连接
            try:
                cap = cv2.VideoCapture(rtsp_url)
                if cap.isOpened():
                    # 优化设置
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    cap.set(cv2.CAP_PROP_FPS, 15)
                    self.connection_pool[camera_id] = cap
                    logger.info(f"为摄像头 {camera_id} 创建新连接")
                    return cap
                else:
                    if cap:
                        cap.release()
                    return None
            except Exception as e:
                logger.error(f"创建摄像头连接失败: {e}")
                return None
    
    def release_connection(self, camera_id: int):
        """释放摄像头连接"""
        with self.connection_lock:
            if camera_id in self.connection_pool:
                cap = self.connection_pool[camera_id]
                if cap:
                    cap.release()
                del self.connection_pool[camera_id]
                logger.info(f"释放摄像头 {camera_id} 连接")
    
    def _process_frame_sync(self, frame: np.ndarray, target_width: int = 640, target_height: int = 480, quality: int = 75) -> str:
        """同步处理单个帧（在线程池中运行）"""
        try:
            start_time = time.time()
            
            # 高质量缩放
            height, width = frame.shape[:2]
            if width != target_width or height != target_height:
                # 使用高质量插值算法
                frame = cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_CUBIC)
            
            # 图像增强（可选）
            # frame = cv2.convertScaleAbs(frame, alpha=1.1, beta=10)  # 轻微增强对比度和亮度
            
            # 高质量JPEG编码
            encode_params = [
                cv2.IMWRITE_JPEG_QUALITY, quality,
                cv2.IMWRITE_JPEG_OPTIMIZE, 1,
                cv2.IMWRITE_JPEG_PROGRESSIVE, 1
            ]
            
            success, buffer = cv2.imencode('.jpg', frame, encode_params)
            if not success:
                raise Exception("JPEG编码失败")
            
            # 转换为base64
            frame_base64 = base64.b64encode(buffer).decode('utf-8')
            
            # 记录处理时间
            processing_time = time.time() - start_time
            self.performance_stats['processing_times'].append(processing_time)
            if len(self.performance_stats['processing_times']) > 100:
                self.performance_stats['processing_times'] = self.performance_stats['processing_times'][-50:]
            
            return frame_base64
            
        except Exception as e:
            self.performance_stats['error_count'] += 1
            logger.error(f"帧处理失败: {e}")
            raise
    
    async def process_camera_frame_async(self, camera_id: int, rtsp_url: str, 
                                       target_width: int = 640, target_height: int = 480, 
                                       quality: int = 75) -> Dict:
        """异步处理摄像头帧"""
        try:
            # 检查缓存
            cache_key = f'async_frame_{camera_id}_{target_width}x{target_height}_{quality}'
            
            # 先检查内存缓存（更快）
            if cache_key in self.processing_cache:
                cache_data = self.processing_cache[cache_key]
                if time.time() - cache_data['timestamp'] < self.frame_cache_duration:
                    self.performance_stats['cache_hits'] += 1
                    return cache_data['data']
                else:
                    del self.processing_cache[cache_key]
            
            # 检查Django缓存
            cached_frame = cache.get(cache_key)
            if cached_frame:
                self.performance_stats['cache_hits'] += 1
                # 同时更新内存缓存
                self.processing_cache[cache_key] = {
                    'data': cached_frame,
                    'timestamp': time.time()
                }
                return cached_frame
            
            # 获取连接
            cap = self.get_connection(camera_id, rtsp_url)
            if not cap:
                raise Exception("无法获取摄像头连接")
            
            # 在线程池中异步读取帧
            loop = asyncio.get_event_loop()
            ret, frame = await loop.run_in_executor(self.thread_pool, cap.read)
            
            if not ret or frame is None:
                raise Exception("无法读取视频帧")
            
            # 在线程池中异步处理帧
            frame_base64 = await loop.run_in_executor(
                self.thread_pool,
                self._process_frame_sync,
                frame, target_width, target_height, quality
            )
            
            # 构建响应数据
            response_data = {
                'success': True,
                'image': f'data:image/jpeg;base64,{frame_base64}',
                'timestamp': time.time(),
                'resolution': f'{target_width}x{target_height}',
                'quality': f'{quality}%',
                'mode': 'async_optimized',
                'cache_hit': False
            }
            
            # 异步更新缓存
            asyncio.create_task(self._update_cache_async(cache_key, response_data))
            
            self.performance_stats['processed_frames'] += 1
            return response_data
            
        except Exception as e:
            self.performance_stats['error_count'] += 1
            logger.error(f"异步处理摄像头帧失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': time.time(),
                'mode': 'async_optimized'
            }
    
    async def _update_cache_async(self, cache_key: str, data: Dict):
        """异步更新缓存"""
        try:
            # 更新Django缓存
            cache.set(cache_key, data, self.frame_cache_duration)
            
            # 更新内存缓存
            self.processing_cache[cache_key] = {
                'data': data,
                'timestamp': time.time()
            }
            
            # 清理过期的内存缓存
            current_time = time.time()
            expired_keys = [
                key for key, value in self.processing_cache.items()
                if current_time - value['timestamp'] > self.frame_cache_duration
            ]
            for key in expired_keys:
                del self.processing_cache[key]
                
        except Exception as e:
            logger.error(f"更新缓存失败: {e}")
    
    async def batch_process_cameras(self, camera_requests: list) -> Dict[int, Dict]:
        """批量处理多个摄像头（并发处理）"""
        try:
            # 创建并发任务
            tasks = []
            for camera_id, rtsp_url, width, height, quality in camera_requests:
                task = asyncio.create_task(
                    self.process_camera_frame_async(camera_id, rtsp_url, width, height, quality)
                )
                tasks.append((camera_id, task))
            
            # 等待所有任务完成
            results = {}
            for camera_id, task in tasks:
                try:
                    result = await asyncio.wait_for(task, timeout=10.0)  # 10秒超时
                    results[camera_id] = result
                except asyncio.TimeoutError:
                    results[camera_id] = {
                        'success': False,
                        'error': '处理超时',
                        'timestamp': time.time()
                    }
                except Exception as e:
                    results[camera_id] = {
                        'success': False,
                        'error': str(e),
                        'timestamp': time.time()
                    }
            
            return results
            
        except Exception as e:
            logger.error(f"批量处理摄像头失败: {e}")
            return {}
    
    def get_performance_stats(self) -> Dict:
        """获取性能统计"""
        avg_processing_time = 0
        if self.performance_stats['processing_times']:
            avg_processing_time = sum(self.performance_stats['processing_times']) / len(self.performance_stats['processing_times'])
        
        cache_hit_rate = 0
        total_requests = self.performance_stats['processed_frames'] + self.performance_stats['cache_hits']
        if total_requests > 0:
            cache_hit_rate = self.performance_stats['cache_hits'] / total_requests
        
        return {
            'processed_frames': self.performance_stats['processed_frames'],
            'cache_hits': self.performance_stats['cache_hits'],
            'cache_hit_rate': cache_hit_rate,
            'avg_processing_time': avg_processing_time,
            'error_count': self.performance_stats['error_count'],
            'active_connections': len(self.connection_pool),
            'thread_pool_size': self.max_workers
        }
    
    def cleanup(self):
        """清理资源"""
        logger.info("开始清理异步帧处理器资源")
        
        # 释放所有连接
        with self.connection_lock:
            for camera_id, cap in list(self.connection_pool.items()):
                if cap:
                    cap.release()
            self.connection_pool.clear()
        
        # 关闭线程池
        self.thread_pool.shutdown(wait=True)
        
        # 清理内存缓存
        self.processing_cache.clear()
        
        logger.info("异步帧处理器资源清理完成")

# 全局实例
async_frame_processor = AsyncFrameProcessor() 