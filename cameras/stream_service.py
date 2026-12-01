"""
摄像头流转换服务
将RTSP流转换为WebSocket流，供前端播放
"""
import cv2
import base64
import asyncio
import json
import logging
from typing import Dict, Optional
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.exceptions import DenyConnection
from .models import Camera

logger = logging.getLogger(__name__)


class CameraStreamConsumer(AsyncWebsocketConsumer):
    """摄像头流WebSocket消费者"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.camera_id = None
        self.camera = None
        self.capture = None
        self.is_streaming = False
        self.stream_task = None
        
    async def connect(self):
        """WebSocket连接"""
        try:
            # 从URL参数获取摄像头ID
            self.camera_id = self.scope['url_route']['kwargs']['camera_id']

            # 直接接受连接，不做权限检查
            await self.accept()
            logger.info(f"监控大屏WebSocket连接成功: {self.camera_id}")

            # 验证摄像头是否存在
            try:
                self.camera = await Camera.objects.aget(id=self.camera_id)
            except Camera.DoesNotExist:
                logger.error(f"摄像头不存在: {self.camera_id}")
                await self.send_error("摄像头不存在")
                return

            logger.info(f"摄像头信息: {self.camera.name}, 类型: {self.camera.device_type}")

        except Exception as e:
            logger.error(f"WebSocket连接失败: {str(e)}")
            await self.close()
    
    async def disconnect(self, close_code):
        """WebSocket断开连接"""
        await self.stop_stream()
        logger.info(f"摄像头流连接断开: {self.camera_id}")
    
    async def receive(self, text_data):
        """接收WebSocket消息"""
        try:
            data = json.loads(text_data)
            action = data.get('action')
            
            if action == 'start_stream':
                await self.start_stream()
            elif action == 'stop_stream':
                await self.stop_stream()
            else:
                await self.send_error(f"未知操作: {action}")
                
        except json.JSONDecodeError:
            await self.send_error("无效的JSON格式")
        except Exception as e:
            logger.error(f"处理消息失败: {str(e)}")
            await self.send_error(str(e))
    
    async def start_stream(self):
        """启动视频流"""
        if self.is_streaming:
            await self.send_message("流已经在运行中")
            return
        
        try:
            # 根据摄像头类型初始化OpenCV视频捕获
            if self.camera.device_type == 'local':
                # 本地摄像头使用设备索引
                self.capture = cv2.VideoCapture(self.camera.local_device_index)
                logger.info(f"连接本地摄像头: 设备索引 {self.camera.local_device_index}")
            else:
                # 网络摄像头使用RTSP URL
                self.capture = cv2.VideoCapture(self.camera.rtsp_url)
                logger.info(f"连接网络摄像头: {self.camera.rtsp_url}")
            
            # 优化缓冲区设置以减少延迟并提升清晰度
            self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 2)  # 增加缓冲区以提升稳定性

            # 设置帧率以优化性能
            self.capture.set(cv2.CAP_PROP_FPS, 15)  # 设置为15fps以平衡性能和流畅度

            # 优化分辨率设置
            if self.camera.resolution == '720P':
                self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            elif self.camera.resolution == '1080P':
                self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
                self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
            else:
                # 默认720P以确保清晰度
                self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

            # 设置编码格式以提升质量
            self.capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
            
            # 检查是否成功打开
            if not self.capture.isOpened():
                raise Exception("无法连接到RTSP流")
            
            self.is_streaming = True
            
            # 启动流处理任务
            self.stream_task = asyncio.create_task(self.stream_frames())
            
            await self.send_message("视频流启动成功")
            logger.info(f"摄像头流启动成功: {self.camera_id}")
            
        except Exception as e:
            logger.error(f"启动视频流失败: {str(e)}")
            await self.send_error(f"启动视频流失败: {str(e)}")
    
    async def stop_stream(self):
        """停止视频流"""
        self.is_streaming = False
        
        if self.stream_task:
            self.stream_task.cancel()
            try:
                await self.stream_task
            except asyncio.CancelledError:
                pass
            self.stream_task = None
        
        if self.capture:
            self.capture.release()
            self.capture = None
        
        await self.send_message("视频流已停止")
        logger.info(f"摄像头流已停止: {self.camera_id}")
    
    async def stream_frames(self):
        """优化的流处理循环 - 监狱系统专用"""
        frame_count = 0
        last_frame_time = 0
        error_count = 0
        max_errors = 5

        try:
            while self.is_streaming and self.capture:
                current_time = asyncio.get_event_loop().time()

                # 读取帧
                ret, frame = self.capture.read()

                if not ret:
                    error_count += 1
                    logger.warning(f"无法读取视频帧: {self.camera_id}, 错误次数: {error_count}")

                    if error_count >= max_errors:
                        logger.error(f"连续读取失败，停止流: {self.camera_id}")
                        await self.send_error("视频流连接中断，请检查摄像头状态")
                        break

                    await asyncio.sleep(1.0)  # 增加等待时间，避免频繁重试
                    continue

                # 重置错误计数
                error_count = 0

                # 智能跳帧策略：根据监狱系统需求优化
                frame_count += 1
                if frame_count % 3 != 0:  # 每3帧发送一次，提升流畅度
                    continue

                # 帧率控制：确保不超过10fps
                if current_time - last_frame_time < 0.1:  # 100ms间隔
                    continue

                last_frame_time = current_time

                # 智能分辨率调整 - 监狱系统专用
                height, width = frame.shape[:2]

                # 根据原始分辨率智能缩放
                if width >= 1920:  # 1080P及以上
                    target_width = 720   # 缩放到720p以保证清晰度
                    target_height = int(720 * height / width)
                elif width >= 1280:  # 720P
                    target_width = 640   # 缩放到640p
                    target_height = int(640 * height / width)
                else:  # 低分辨率
                    target_width = width  # 保持原分辨率
                    target_height = height

                # 使用高质量插值算法
                frame = cv2.resize(frame, (target_width, target_height),
                                 interpolation=cv2.INTER_LANCZOS4)

                # 图像增强 - 监狱系统专用
                # 增强对比度和亮度以提升监控效果
                frame = cv2.convertScaleAbs(frame, alpha=1.1, beta=10)

                # 高质量JPEG编码
                encode_params = [
                    cv2.IMWRITE_JPEG_QUALITY, 75,  # 提升到75%保证监狱系统清晰度要求
                    cv2.IMWRITE_JPEG_OPTIMIZE, 1,
                    cv2.IMWRITE_JPEG_PROGRESSIVE, 1,
                    cv2.IMWRITE_JPEG_LUMA_QUALITY, 75,
                    cv2.IMWRITE_JPEG_CHROMA_QUALITY, 75
                ]

                _, buffer = cv2.imencode('.jpg', frame, encode_params)

                # 转换为base64
                frame_base64 = base64.b64encode(buffer).decode('utf-8')

                # 发送帧数据
                await self.send(text_data=json.dumps({
                    'type': 'frame',
                    'data': frame_base64,
                    'timestamp': current_time,
                    'resolution': f'{target_width}x{target_height}',
                    'quality': 'prison_optimized',
                    'fps': '10fps_max',
                    'enhancement': 'contrast_brightness_enhanced'
                }))

                # 动态帧间隔控制
                await asyncio.sleep(0.1)  # 100ms间隔，最大10fps

        except asyncio.CancelledError:
            logger.info(f"流处理任务被取消: {self.camera_id}")
        except Exception as e:
            logger.error(f"流处理错误: {str(e)}")
            await self.send_error(f"流处理错误: {str(e)}")
    
    async def send_message(self, message: str):
        """发送普通消息"""
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message': message
        }))
    
    async def send_error(self, error: str):
        """发送错误消息"""
        await self.send(text_data=json.dumps({
            'type': 'error',
            'error': error
        }))


class StreamManager:
    """流管理器"""
    
    def __init__(self):
        self.active_streams: Dict[int, Dict] = {}
    
    def add_stream(self, camera_id: int, consumer):
        """添加活动流"""
        self.active_streams[camera_id] = {
            'consumer': consumer,
            'start_time': asyncio.get_event_loop().time()
        }
    
    def remove_stream(self, camera_id: int):
        """移除活动流"""
        if camera_id in self.active_streams:
            del self.active_streams[camera_id]
    
    def get_active_streams(self) -> Dict[int, Dict]:
        """获取所有活动流"""
        return self.active_streams.copy()
    
    def is_stream_active(self, camera_id: int) -> bool:
        """检查流是否活动"""
        return camera_id in self.active_streams


# 全局流管理器实例
stream_manager = StreamManager()
