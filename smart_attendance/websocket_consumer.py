"""
智能点名专用WebSocket消费者
提供高清晰度、高流畅度的视频流，专为智能点名优化
不影响监控大屏的WebSocket服务
"""
import cv2
import base64
import asyncio
import json
import logging
import numpy as np
import time
from typing import Dict, Optional, List, Tuple
from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils import timezone
from cameras.models import Camera
from faces.models import Person, FaceData
from .models import AttendanceSession, AttendanceRecord, FaceRecognitionConfig
# from .face_recognition_service import FaceRecognitionService  # 已删除
from .ai_attendance_service import ai_attendance_service

logger = logging.getLogger(__name__)


class SmartAttendanceStreamConsumer(AsyncWebsocketConsumer):
    """智能点名专用摄像头流WebSocket消费者"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.camera_id = None
        self.camera = None
        self.capture = None
        self.is_streaming = False
        self.stream_task = None
        # self.face_recognition_service = FaceRecognitionService()  # 已删除
        self.recognition_config = None
        self.active_session = None
        self.last_recognition_time = {}  # 用于去重
        self.recognition_cooldown = 3.0  # 同一人员识别冷却时间3秒
        self.is_processing = False
        self.timeout_check_task = None  # 超时检测任务
        self.low_confidence_retry_count = {}  # 低置信度重试计数
        self.max_retry_attempts = 3  # 最大重试次数

        # 摄像头连接重试控制
        self.connection_retry_count = 0
        self.max_connection_retries = 3  # 最大连接重试次数
        self.last_connection_attempt = 0
        self.connection_retry_interval = 30  # 重试间隔30秒
        self.connection_failed = False  # 标记连接是否已失败
        
    async def connect(self):
        """WebSocket连接"""
        try:
            # 从URL参数获取摄像头ID
            self.camera_id = self.scope['url_route']['kwargs']['camera_id']

            # 直接接受连接
            await self.accept()

            # 加入智能点名WebSocket组
            await self.channel_layer.group_add(
                "smart_attendance",
                self.channel_name
            )

            logger.info(f"智能点名WebSocket连接成功: {self.camera_id}")

            # 验证摄像头是否存在
            try:
                self.camera = await Camera.objects.aget(id=self.camera_id)
            except Camera.DoesNotExist:
                logger.error(f"摄像头不存在: {self.camera_id}")
                await self.send_error("摄像头不存在")
                return

            logger.info(f"智能点名摄像头: {self.camera.name}, 类型: {self.camera.device_type}")

        except Exception as e:
            logger.error(f"智能点名WebSocket连接失败: {str(e)}")
            await self.close()
    
    async def disconnect(self, close_code):
        """WebSocket断开连接"""
        # 先停止流和任务，但不发送消息
        await self.stop_stream_silent()

        # 离开智能点名WebSocket组
        try:
            await self.channel_layer.group_discard(
                "smart_attendance",
                self.channel_name
            )
        except Exception as e:
            logger.debug(f"离开WebSocket组失败: {e}")

        logger.info(f"智能点名摄像头流连接断开: {self.camera_id}")

    async def _timeout_check_loop(self):
        """独立的超时检测循环"""
        try:
            while True:
                await asyncio.sleep(1)  # 每秒检查一次

                # 检查是否有活跃的点名会话
                from .ai_attendance_service import ai_attendance_service
                if not ai_attendance_service.current_attendance_session:
                    continue

                # 检查是否超时
                remaining_time = ai_attendance_service._get_remaining_time()
                if remaining_time <= 0:
                    logger.info("超时检测：点名已超时，发送通知")

                    # 在发送通知前获取准确的统计数据
                    session = ai_attendance_service.current_attendance_session
                    target_persons = ai_attendance_service.target_persons.copy()
                    detected_persons = ai_attendance_service.detected_persons.copy()
                    timeout_seconds = ai_attendance_service.attendance_timeout

                    # 计算未检测人员列表
                    undetected_persons = [
                        {
                            'name': p.name,
                            'prisoner_number': p.prisoner_number
                        } for p in target_persons
                        if p.id not in detected_persons
                    ]

                    # 发送超时通知到前端
                    timeout_message = {
                        'type': 'attendance_timeout',
                        'message': '点名已超时',
                        'session_id': session.id if session else None,
                        'timeout_seconds': timeout_seconds,
                        'detected_count': len(detected_persons),
                        'target_count': len(target_persons),
                        'undetected_persons': undetected_persons
                    }

                    await self.send(text_data=json.dumps(timeout_message))
                    logger.info("已发送超时通知到前端")

                    # 自动结束超时的点名会话
                    try:
                        from asgiref.sync import sync_to_async
                        await sync_to_async(ai_attendance_service.stop_attendance)()
                        logger.info("自动结束超时的点名会话")
                    except Exception as e:
                        logger.error(f"自动结束超时会话失败: {str(e)}")

                    # 停止超时检测
                    break

        except asyncio.CancelledError:
            logger.info("超时检测任务被取消")
        except Exception as e:
            logger.error(f"超时检测循环异常: {str(e)}")

    async def _retry_recognition_with_new_frame(self, target_person, face_index, confidence_threshold):
        """重新获取画面并进行识别"""
        try:
            print(f"🔄 开始重新获取画面识别 {target_person.name}...")

            # 等待一小段时间让摄像头获取新画面
            await asyncio.sleep(0.2)  # 200ms等待新画面

            # 强制清理摄像头缓存，获取最新画面
            if self.capture and self.capture.isOpened():
                # 丢弃缓存中的旧帧
                for _ in range(5):
                    ret, _ = self.capture.read()
                    if not ret:
                        break

                # 获取新的画面
                ret, new_frame = self.capture.read()
                if ret and new_frame is not None:
                    print(f"✅ 成功获取新画面，尺寸: {new_frame.shape}")

                    # 对新画面进行识别
                    retry_results = await self._recognize_single_person_in_frame(
                        new_frame, target_person, confidence_threshold
                    )

                    if retry_results:
                        print(f"🎉 重新识别成功: {target_person.name}")
                        # 处理成功的识别结果
                        await self._handle_successful_recognition(retry_results[0])
                    else:
                        print(f"⚠️ 重新识别仍未达到置信度要求: {target_person.name}")
                else:
                    print(f"❌ 无法获取新画面进行重新识别")
            else:
                print(f"❌ 摄像头不可用，无法重新获取画面")

        except Exception as e:
            logger.error(f"重新识别失败: {str(e)}")
            print(f"❌ 重新识别异常: {str(e)}")

    async def _recognize_single_person_in_frame(self, frame, target_person, confidence_threshold):
        """对单个人员在指定画面中进行识别"""
        try:
            import tempfile
            import os
            from concurrent.futures import ThreadPoolExecutor
            from deepface import DeepFace

            # 保存当前帧到临时文件
            temp_dir = tempfile.mkdtemp(prefix='retry_recognition_')
            temp_frame_path = os.path.join(temp_dir, 'retry_frame.jpg')

            # 图像预处理 - 增强质量
            enhanced_frame = cv2.convertScaleAbs(frame, alpha=1.2, beta=20)
            success = cv2.imwrite(temp_frame_path, enhanced_frame)

            if not success:
                return []

            # 获取目标人员的人脸数据
            known_face_paths = []
            async for face_data in target_person.face_data.all():
                if face_data.image and os.path.exists(face_data.image.path):
                    # 复制到临时目录
                    import shutil
                    temp_face_filename = f'target_face_{face_data.id}.jpg'
                    temp_face_path = os.path.join(temp_dir, temp_face_filename)
                    shutil.copy2(face_data.image.path, temp_face_path)
                    known_face_paths.append(temp_face_path)

            if not known_face_paths:
                return []

            # 获取引擎配置
            from .engine_manager import engine_manager
            active_config = await engine_manager.get_current_config()

            if active_config:
                detector_backend = active_config.detector_backend.lower()
                recognition_model = active_config.recognition_model
                enforce_detection = active_config.enforce_detection
                align_faces = active_config.align_faces
                expand_percentage = active_config.expand_percentage
            else:
                detector_backend = 'mtcnn'
                recognition_model = 'VGG-Face'
                enforce_detection = False
                align_faces = True
                expand_percentage = 20

            # 在线程池中执行识别
            loop = asyncio.get_event_loop()
            results = []

            with ThreadPoolExecutor() as executor:
                # 检测人脸
                face_objs = await loop.run_in_executor(
                    executor,
                    lambda: DeepFace.extract_faces(
                        img_path=temp_frame_path,
                        detector_backend=detector_backend,
                        enforce_detection=enforce_detection,
                        align=align_faces,
                        expand_percentage=expand_percentage
                    )
                )

                if face_objs and len(face_objs) > 0:
                    # 只处理第一个检测到的人脸
                    face_obj = face_objs[0]

                    # 保存检测到的人脸
                    detected_face_path = os.path.join(temp_dir, 'detected_face.jpg')

                    if isinstance(face_obj, dict) and 'face' in face_obj:
                        face_array = face_obj['face']
                    else:
                        face_array = face_obj

                    if face_array.max() <= 1.0:
                        face_img = (face_array * 255).astype(np.uint8)
                    else:
                        face_img = face_array.astype(np.uint8)

                    if len(face_img.shape) == 3 and face_img.shape[2] == 3:
                        face_img = cv2.cvtColor(face_img, cv2.COLOR_RGB2BGR)

                    cv2.imwrite(detected_face_path, face_img)

                    # 与已知人脸进行比较
                    best_confidence = 0.0
                    best_distance = float('inf')

                    for known_face_path in known_face_paths:
                        try:
                            result = await loop.run_in_executor(
                                executor,
                                lambda: DeepFace.verify(
                                    img1_path=detected_face_path,
                                    img2_path=known_face_path,
                                    model_name=recognition_model,
                                    detector_backend=detector_backend,
                                    enforce_detection=enforce_detection,
                                    align=True
                                )
                            )

                            distance = result.get('distance', 1.0)
                            verified = result.get('verified', False)
                            confidence = max(0.0, 1.0 - distance)

                            if verified and confidence > best_confidence:
                                best_confidence = confidence
                                best_distance = distance

                        except Exception as e:
                            continue

                    # 检查是否达到置信度要求
                    if best_confidence >= confidence_threshold:
                        print(f"🎯 重新识别成功: {target_person.name}, 置信度: {best_confidence:.2%}")

                        results.append({
                            'person_id': target_person.id,
                            'person_name': target_person.name,
                            'prisoner_number': target_person.prisoner_number,
                            'confidence': best_confidence,
                            'distance': best_distance,
                            'model': f'DeepFace+{recognition_model}',
                            'retry_recognition': True
                        })
                    else:
                        print(f"⚠️ 重新识别置信度仍不足: {best_confidence:.2%} < {confidence_threshold:.1%}")

            # 清理临时文件
            try:
                import shutil
                shutil.rmtree(temp_dir)
            except:
                pass

            return results

        except Exception as e:
            logger.error(f"单人识别失败: {str(e)}")
            return []

    async def _handle_successful_recognition(self, recognition_result):
        """处理成功的识别结果"""
        try:
            person_id = recognition_result['person_id']
            confidence = recognition_result['confidence']

            # 清除该人员的重试计数
            keys_to_remove = [k for k in self.low_confidence_retry_count.keys() if k.startswith(f"{person_id}_")]
            for key in keys_to_remove:
                self.low_confidence_retry_count.pop(key, None)

            # 通知AI服务处理识别结果
            from asgiref.sync import sync_to_async
            from .ai_attendance_service import ai_attendance_service

            ai_result = await sync_to_async(ai_attendance_service.handle_face_detection)(
                person_id, confidence, self.camera_id
            )

            print(f"✅ 重新识别结果已处理: {recognition_result['person_name']}")

            # 发送识别成功通知到前端
            if ai_result.get('success'):
                await self.send(text_data=json.dumps({
                    'type': 'person_checked_in',
                    'message': f"✅ {recognition_result['person_name']} 重新识别成功！",
                    'data': {
                        'person_name': recognition_result['person_name'],
                        'prisoner_number': recognition_result['prisoner_number'],
                        'confidence': confidence,
                        'retry_recognition': True
                    }
                }))

        except Exception as e:
            logger.error(f"处理成功识别结果失败: {str(e)}")

    def _cleanup_retry_counts(self):
        """清理过期的重试计数"""
        try:
            # 检查是否有活跃的点名会话
            from .ai_attendance_service import ai_attendance_service
            if not ai_attendance_service.current_attendance_session:
                # 没有活跃会话时清空所有重试计数
                self.low_confidence_retry_count.clear()
                return

            # 获取当前目标人员ID列表
            current_target_ids = {p.id for p in ai_attendance_service.target_persons}

            # 清理不在当前目标列表中的重试计数
            keys_to_remove = []
            for key in self.low_confidence_retry_count.keys():
                person_id_str = key.split('_')[0]
                try:
                    person_id = int(person_id_str)
                    if person_id not in current_target_ids:
                        keys_to_remove.append(key)
                except (ValueError, IndexError):
                    keys_to_remove.append(key)

            for key in keys_to_remove:
                self.low_confidence_retry_count.pop(key, None)

            if keys_to_remove:
                logger.debug(f"清理了 {len(keys_to_remove)} 个过期的重试计数")

        except Exception as e:
            logger.error(f"清理重试计数失败: {str(e)}")

    async def receive(self, text_data):
        """接收WebSocket消息"""
        try:
            data = json.loads(text_data)
            action = data.get('action')
            
            if action == 'start_stream':
                await self.start_stream()
            elif action == 'stop_stream':
                await self.stop_stream()
            elif action == 'start_recognition':
                await self.start_recognition(data.get('data', {}))
            elif action == 'stop_recognition':
                await self.stop_recognition()
            else:
                await self.send_error(f"未知操作: {action}")
                
        except json.JSONDecodeError:
            await self.send_error("无效的JSON格式")
        except Exception as e:
            logger.error(f"处理消息失败: {str(e)}")
            await self.send_error(str(e))
    
    async def start_stream(self):
        """启动智能点名专用高质量视频流"""
        if self.is_streaming:
            await self.send_message("流已经在运行中")
            return
        
        try:
            # 根据摄像头类型初始化OpenCV视频捕获
            if self.camera.device_type == 'local':
                # 本地摄像头使用设备索引
                self.capture = cv2.VideoCapture(self.camera.local_device_index)
                logger.info(f"智能点名连接本地摄像头: 设备索引 {self.camera.local_device_index}")
            else:
                # 网络摄像头使用RTSP URL，添加连接超时和重试机制
                rtsp_url = self.camera.rtsp_url
                logger.info(f"智能点名连接网络摄像头: {rtsp_url}")

                # 设置网络摄像头连接参数
                self.capture = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)

                # 设置网络连接超时（毫秒）
                self.capture.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 10000)  # 10秒连接超时
                self.capture.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000)   # 5秒读取超时

                # 设置网络缓冲区
                self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 最小缓冲区

                logger.info(f"网络摄像头连接参数已设置: 连接超时10s, 读取超时5s")

            # 智能点名专用优化设置 - 更高质量
            if self.camera.device_type == 'local':
                self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 本地摄像头最小缓冲区减少延迟

            # 智能点名专用高帧率设置
            if self.camera.device_type == 'local':
                self.capture.set(cv2.CAP_PROP_FPS, 20)  # 本地摄像头20fps
            else:
                self.capture.set(cv2.CAP_PROP_FPS, 15)  # 网络摄像头15fps，更稳定

            # 智能点名专用高分辨率设置
            if self.camera.resolution == '1080P':
                self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
                self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
            elif self.camera.resolution == '720P':
                self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            else:
                # 智能点名默认使用720P以确保清晰度
                self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

            # 设置编码格式以提升质量
            self.capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
            
            # 检查是否成功打开
            if not self.capture.isOpened():
                if self.camera.device_type == 'local':
                    raise Exception(f"无法连接到本地摄像头 (设备索引: {self.camera.local_device_index})")
                else:
                    raise Exception(f"无法连接到网络摄像头 (RTSP: {self.camera.rtsp_url})\n请检查:\n1. 网络连接是否正常\n2. RTSP地址是否正确\n3. 摄像头是否在线\n4. 用户名密码是否正确")

            # 测试读取一帧以确保连接正常
            ret, test_frame = self.capture.read()
            if not ret:
                if self.camera.device_type == 'local':
                    raise Exception(f"本地摄像头无法读取画面 (设备索引: {self.camera.local_device_index})")
                else:
                    raise Exception(f"网络摄像头无法读取画面 (RTSP: {self.camera.rtsp_url})\n可能原因:\n1. 网络延迟过高\n2. 摄像头编码格式不支持\n3. 带宽不足\n4. 摄像头正在被其他程序使用")

            logger.info(f"摄像头连接测试成功，画面尺寸: {test_frame.shape[:2] if test_frame is not None else '未知'}")
            
            self.is_streaming = True
            
            # 启动智能点名专用流处理任务
            self.stream_task = asyncio.create_task(self.smart_attendance_stream_frames())

            # 启动超时检测任务
            if not self.timeout_check_task:
                self.timeout_check_task = asyncio.create_task(self._timeout_check_loop())

            await self.send_message("智能点名视频流启动成功")
            logger.info(f"智能点名摄像头流启动成功: {self.camera_id}")
            
        except Exception as e:
            logger.error(f"启动智能点名视频流失败: {str(e)}")
            await self.send_error(f"启动视频流失败: {str(e)}")
    
    async def stop_stream(self):
        """停止视频流"""
        await self.stop_stream_silent()

        # 只有在连接仍然活跃时才发送消息
        try:
            await self.send_message("智能点名视频流已停止")
        except Exception as e:
            logger.debug(f"发送停止消息失败（连接可能已关闭）: {e}")

        logger.info(f"智能点名摄像头流已停止: {self.camera_id}")

    async def stop_stream_silent(self):
        """静默停止视频流（不发送WebSocket消息）"""
        self.is_streaming = False

        if self.stream_task:
            self.stream_task.cancel()
            try:
                await self.stream_task
            except asyncio.CancelledError:
                pass
            self.stream_task = None

        # 停止超时检测任务
        if self.timeout_check_task:
            self.timeout_check_task.cancel()
            try:
                await self.timeout_check_task
            except asyncio.CancelledError:
                pass
            self.timeout_check_task = None

        if self.capture:
            self.capture.release()
            self.capture = None
    
    async def smart_attendance_stream_frames(self):
        """智能点名专用高质量流处理循环"""
        frame_count = 0
        last_frame_time = 0
        error_count = 0
        max_errors = 5

        try:
            while self.is_streaming and self.capture:
                current_time = asyncio.get_event_loop().time()

                # 适度清理摄像头缓存 - 防止遮挡后仍识别缓存画面
                if self.camera.device_type == 'local':
                    # 本地摄像头：适度清空缓存
                    self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    # 读取并丢弃少量帧
                    for _ in range(3):
                        temp_ret, _ = self.capture.read()
                        if not temp_ret:
                            break
                elif self.camera.device_type == 'network':
                    # 网络摄像头：设置更小的缓冲区
                    self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)

                # 读取实际使用的帧
                ret, frame = self.capture.read()

                if not ret:
                    error_count += 1
                    logger.warning(f"智能点名无法读取视频帧: {self.camera_id}, 错误次数: {error_count}")

                    # 网络摄像头重连机制 - 添加重试限制
                    if (self.camera.device_type == 'network' and
                        error_count <= 3 and
                        not self.connection_failed and
                        self.connection_retry_count < self.max_connection_retries):

                        current_time = time.time()

                        # 检查重试间隔
                        if current_time - self.last_connection_attempt < self.connection_retry_interval:
                            logger.info(f"摄像头 {self.camera_id} 重连间隔未到，跳过重连")
                            await asyncio.sleep(1)
                            continue

                        self.connection_retry_count += 1
                        self.last_connection_attempt = current_time

                        logger.info(f"尝试第 {self.connection_retry_count} 次重连网络摄像头: {self.camera.rtsp_url}")

                        try:
                            self.capture.release()
                            await asyncio.sleep(2)  # 等待2秒

                            # 重新连接
                            self.capture = cv2.VideoCapture(self.camera.rtsp_url, cv2.CAP_FFMPEG)
                            self.capture.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000)  # 5秒连接超时
                            self.capture.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 3000)   # 3秒读取超时
                            self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)

                            if self.capture.isOpened():
                                logger.info(f"网络摄像头第 {self.connection_retry_count} 次重连成功")
                                error_count = 0  # 重置错误计数
                                self.connection_retry_count = 0  # 重置重连计数
                                continue
                            else:
                                logger.warning(f"网络摄像头第 {self.connection_retry_count} 次重连失败")

                        except Exception as e:
                            logger.error(f"网络摄像头第 {self.connection_retry_count} 次重连异常: {str(e)}")

                        # 如果达到最大重试次数，标记连接失败
                        if self.connection_retry_count >= self.max_connection_retries:
                            self.connection_failed = True
                            logger.error(f"摄像头 {self.camera_id} 达到最大重连次数 {self.max_connection_retries}，停止重连")
                            await self.send_error(f"摄像头连接失败，已停止重连")
                            break

                    if error_count >= max_errors:
                        logger.error(f"智能点名连续读取失败，停止流: {self.camera_id}")
                        await self.send_error("视频流连接中断")
                        break

                    await asyncio.sleep(0.5)
                    continue

                # 重置错误计数
                error_count = 0

                # 智能点名专用实时流：20fps（更高帧率，更流畅）
                frame_count += 1
                if current_time - last_frame_time < 0.05:  # 50ms间隔，20fps
                    continue

                last_frame_time = current_time

                # 智能点名专用图像处理 - 保持高分辨率
                height, width = frame.shape[:2]

                # 智能点名专用分辨率策略：保持更高清晰度
                if width >= 1920:  # 1080P及以上
                    target_width = 960   # 保持更高分辨率
                    target_height = int(960 * height / width)
                elif width >= 1280:  # 720P
                    target_width = 800   # 保持更高分辨率
                    target_height = int(800 * height / width)
                else:  # 低分辨率
                    target_width = width  # 保持原分辨率
                    target_height = height

                # 使用高质量插值算法
                frame = cv2.resize(frame, (target_width, target_height),
                                 interpolation=cv2.INTER_LANCZOS4)

                # 智能点名专用图像增强
                # 增强对比度和亮度以提升人脸识别效果
                frame = cv2.convertScaleAbs(frame, alpha=1.15, beta=15)

                # 进行智能人脸识别
                recognition_results = await self._perform_face_recognition(frame)

                # 检查是否有活动的点名会话
                from .ai_attendance_service import ai_attendance_service
                attendance_active = ai_attendance_service.current_attendance_session is not None

                # 只有在点名状态下才处理AI智能检测逻辑
                if attendance_active and recognition_results:
                    logger.info(f"点名状态下检测到 {len(recognition_results)} 个人脸，开始处理识别结果")

                    # 处理每个识别到的人脸
                    for face_result in recognition_results:
                        person_id = face_result.get('person_id')
                        confidence = face_result.get('confidence', 0)

                        if person_id and confidence > 0:
                            # 让AI服务处理检测结果
                            try:
                                from asgiref.sync import sync_to_async
                                ai_result = await sync_to_async(ai_attendance_service.process_face_detection_result)(
                                    person_id=person_id,
                                    confidence=confidence,
                                    camera_id=self.camera_id
                                )

                                # 如果有新检测到的目标人员，发送通知
                                if ai_result and ai_result.get('newly_detected'):
                                    await self.send(text_data=json.dumps({
                                        'type': 'target_detected',
                                        'newly_detected': ai_result['newly_detected'],
                                        'total_detected': ai_result.get('total_detected', 0),
                                        'total_targets': ai_result.get('total_targets', 0),
                                        'all_completed': ai_result.get('all_completed', False)
                                    }))
                            except Exception as e:
                                logger.error(f"处理AI检测结果失败: {str(e)}")
                elif not attendance_active and recognition_results:
                    logger.debug(f"非点名状态，跳过人脸识别处理（检测到 {len(recognition_results)} 个人脸）")

                # 智能点名专用高质量JPEG编码
                encode_params = [
                    cv2.IMWRITE_JPEG_QUALITY, 90,  # 90%质量，比监控大屏更高
                    cv2.IMWRITE_JPEG_OPTIMIZE, 1,
                    cv2.IMWRITE_JPEG_PROGRESSIVE, 1,
                    cv2.IMWRITE_JPEG_LUMA_QUALITY, 90,
                    cv2.IMWRITE_JPEG_CHROMA_QUALITY, 90
                ]

                _, buffer = cv2.imencode('.jpg', frame, encode_params)

                # 转换为base64
                frame_base64 = base64.b64encode(buffer).decode('utf-8')

                # 检查点名状态
                from .ai_attendance_service import ai_attendance_service
                attendance_active = ai_attendance_service.current_attendance_session is not None

                # 发送智能点名专用帧数据
                frame_data = {
                    'type': 'smart_attendance_frame',
                    'data': frame_base64,
                    'timestamp': current_time,
                    'resolution': f'{target_width}x{target_height}',
                    'quality': 'smart_attendance_hq_90',
                    'fps': '20fps_realtime',
                    'enhancement': 'face_recognition_optimized',
                    'camera_id': self.camera_id,
                    'camera_name': self.camera.name,
                    'attendance_active': attendance_active,  # 点名状态
                    'face_detection_enabled': attendance_active  # 人脸检测是否启用
                }

                # 添加智能识别结果
                if recognition_results:
                    frame_data['faces'] = recognition_results
                    frame_data['face_count'] = len(recognition_results)
                    frame_data['multi_face_mode'] = ai_attendance_service.multi_face_mode
                    frame_data['attendance_status'] = ai_attendance_service.get_attendance_status()

                await self.send(text_data=json.dumps(frame_data))

                # 定期清理过期的重试计数（每100帧清理一次）
                if frame_count % 100 == 0:
                    self._cleanup_retry_counts()

                # 智能点名专用实时流帧间隔控制
                await asyncio.sleep(0.05)  # 50ms间隔，20fps实时流

        except asyncio.CancelledError:
            logger.info(f"智能点名流处理任务被取消: {self.camera_id}")
        except Exception as e:
            logger.error(f"智能点名流处理错误: {str(e)}")
            await self.send_error(f"流处理错误: {str(e)}")
    
    async def send_message(self, message: str):
        """发送普通消息"""
        try:
            await self.send(text_data=json.dumps({
                'type': 'message',
                'message': message
            }))
        except Exception as e:
            logger.debug(f"发送消息失败（连接可能已关闭）: {e}")

    async def send_error(self, error: str):
        """发送错误消息"""
        try:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'error': error
            }))
        except Exception as e:
            logger.debug(f"发送错误消息失败（连接可能已关闭）: {e}")

    async def send_notification(self, event):
        """处理来自AI服务的通知"""
        try:
            notification = event['notification']
            await self.send(text_data=json.dumps(notification))
            logger.debug(f"发送通知到前端: {notification['type']}")
        except Exception as e:
            logger.debug(f"发送通知失败（连接可能已关闭）: {str(e)}")

    async def _perform_face_recognition(self, frame: np.ndarray) -> List[Dict]:
        """执行多人脸识别 - 集成识别引擎"""
        try:
            # 获取识别配置
            if not self.recognition_config:
                self.recognition_config = await FaceRecognitionConfig.objects.filter(is_active=True).afirst()
                if not self.recognition_config:
                    return []

            # 获取活动会话
            if not self.active_session:
                self.active_session = await AttendanceSession.objects.filter(status='ACTIVE').afirst()
                if not self.active_session:
                    return []

            # 检查是否有活动的点名会话，只有点名时才进行人脸识别
            from .ai_attendance_service import ai_attendance_service
            attendance_active = ai_attendance_service.current_attendance_session is not None

            # 检查是否超时
            if attendance_active:
                remaining_time = ai_attendance_service._get_remaining_time()
                if remaining_time <= 0:
                    logger.info("点名已超时，停止人脸识别")
                    attendance_active = False

                    # 在发送通知前获取准确的统计数据
                    session = ai_attendance_service.current_attendance_session
                    target_persons = ai_attendance_service.target_persons.copy()
                    detected_persons = ai_attendance_service.detected_persons.copy()
                    timeout_seconds = ai_attendance_service.attendance_timeout

                    # 计算未检测人员列表
                    undetected_persons = [
                        {
                            'name': p.name,
                            'prisoner_number': p.prisoner_number
                        } for p in target_persons
                        if p.id not in detected_persons
                    ]

                    # 发送超时通知到前端
                    timeout_message = {
                        'type': 'attendance_timeout',
                        'message': '点名已超时',
                        'session_id': session.id if session else None,
                        'timeout_seconds': timeout_seconds,
                        'detected_count': len(detected_persons),
                        'target_count': len(target_persons),
                        'undetected_persons': undetected_persons
                    }

                    await self.send(text_data=json.dumps(timeout_message))
                    logger.info("已发送超时通知到前端")

                    # 自动结束超时的点名会话
                    try:
                        from asgiref.sync import sync_to_async
                        await sync_to_async(ai_attendance_service.stop_attendance)()
                        logger.info("自动结束超时的点名会话")
                    except Exception as e:
                        logger.error(f"自动结束超时会话失败: {str(e)}")

            if attendance_active:
                # 调用识别引擎进行多人脸识别
                recognition_results = await self._call_recognition_engine(frame)
                logger.debug(f"点名状态下进行人脸识别，检测到 {len(recognition_results)} 个结果")
            else:
                # 非点名状态或已超时，不进行人脸识别
                recognition_results = []
                logger.debug("非点名状态或已超时，跳过人脸识别")

            # 处理识别结果
            processed_results = []
            current_time = asyncio.get_event_loop().time()

            for result in recognition_results:
                person_id = result.get('person_id')
                confidence = result.get('confidence', 0)

                # 检查去重窗口 - 避免同一人员频繁识别
                if self._should_skip_duplicate(person_id, current_time):
                    logger.debug(f"跳过重复识别: 人员{person_id}在冷却时间内")
                    continue

                # 记录识别结果
                if person_id and confidence >= self.recognition_config.confidence_threshold:
                    await self._save_attendance_record(result)
                    processed_results.append({
                        'person_id': person_id,
                        'person_name': result.get('person_name', ''),
                        'prisoner_number': result.get('prisoner_number', ''),
                        'confidence': confidence,
                        'bbox': result.get('bbox', []),
                        'timestamp': current_time,
                        'model': result.get('model', 'DeepFace+VGGFace'),
                        'distance': result.get('distance', 'N/A')
                    })

                    # 更新去重记录
                    self.last_recognition_time[person_id] = current_time

                    # 通知AI服务处理识别结果 (使用线程池避免异步问题)
                    try:
                        from asgiref.sync import sync_to_async
                        await sync_to_async(ai_attendance_service.handle_face_detection)(
                            person_id, confidence, self.camera_id
                        )
                    except Exception as e:
                        logger.error(f"通知AI服务失败: {str(e)}")

            return processed_results

        except Exception as e:
            logger.error(f"人脸识别失败: {str(e)}")
            return []

    async def _call_recognition_engine(self, frame: np.ndarray) -> List[Dict]:
        """调用DeepFace + VGGFace进行多人脸识别 - 强制真实识别，支持同时识别多张人脸"""
        # 初始化变量，避免在异常处理中出现NameError
        results = []
        face_objs = []
        attendance_active = True

        try:
            # 强制使用DeepFace，不允许降级或模拟
            try:
                from deepface import DeepFace
                print("🤖 强制使用DeepFace真实识别，支持多人脸同时识别")
                logger.info("✅ DeepFace库加载成功 - 多人脸识别模式")
            except ImportError as e:
                logger.error(f"❌ DeepFace库导入失败: {str(e)}")
                print(f"❌ DeepFace库导入失败，无法进行真实识别: {str(e)}")
                raise ImportError("DeepFace库未安装或导入失败")

            import asyncio
            from concurrent.futures import ThreadPoolExecutor
            import tempfile
            import os

            # 画面质量检查 - 严格检查画面质量
            frame_brightness = frame.mean()
            frame_std = frame.std()

            print(f"🔍 画面质量检查: 亮度={frame_brightness:.1f}, 标准差={frame_std:.1f}")

            # 严格的画面质量检查，质量不足时跳过识别
            if frame_brightness < 20:
                print(f"❌ 画面亮度过低 (亮度: {frame_brightness:.1f} < 20) - 跳过识别")
                return []
            elif frame_std < 10:
                print(f"❌ 画面变化过小 (标准差: {frame_std:.1f} < 10) - 可能是遮挡或静态画面 - 跳过识别")
                return []
            elif frame_brightness > 240:
                print(f"❌ 画面过度曝光 (亮度: {frame_brightness:.1f} > 240) - 跳过识别")
                return []
            else:
                print(f"✅ 画面质量正常 (亮度: {frame_brightness:.1f}, 变化: {frame_std:.1f}) - 继续识别")

            # 保存当前帧到临时文件 - 使用更安全的临时文件管理
            temp_dir = tempfile.mkdtemp(prefix='deepface_recognition_')
            temp_frame_path = os.path.join(temp_dir, 'current_frame.jpg')

            # 确保临时目录存在且可写
            os.makedirs(temp_dir, exist_ok=True)

            # 保存帧图像
            success = cv2.imwrite(temp_frame_path, frame)
            if not success:
                logger.error(f"保存临时帧失败: {temp_frame_path}")
                return []

            # 验证文件是否成功创建
            if not os.path.exists(temp_frame_path):
                logger.error(f"临时帧文件不存在: {temp_frame_path}")
                return []

            # 调试：同时保存到固定位置供检查
            debug_frame_path = '/tmp/debug_recognition_frame.jpg'
            cv2.imwrite(debug_frame_path, frame)
            print(f"🔍 调试：当前识别画面已保存到 {debug_frame_path}")
            print(f"📊 画面尺寸: {frame.shape}, 文件大小: {os.path.getsize(debug_frame_path)} bytes")
            print(f"📁 临时目录: {temp_dir}")
            print(f"📄 临时帧文件: {temp_frame_path} (大小: {os.path.getsize(temp_frame_path)} bytes)")

            # 获取当前点名目标人员的人脸数据，复制到系统临时目录（完全英文路径）
            known_persons = []
            known_face_paths = []

            # 获取AI服务的目标人员列表
            from .ai_attendance_service import ai_attendance_service
            target_persons = ai_attendance_service.target_persons if ai_attendance_service.target_persons else []

            if not target_persons:
                print("❌ 没有活跃的点名会话或目标人员！")
                logger.error("没有活跃的点名会话或目标人员，无法进行人脸识别")
                return []

            print(f"🎯 当前点名目标人员: {[p.name for p in target_persons]}")

            # 只处理目标人员的人脸数据 - 严格限制识别范围
            target_person_ids = {p.id for p in target_persons}
            print(f"🎯 严格限制识别范围，只识别目标人员ID: {target_person_ids}")

            for person in target_persons:
                # 确保人员在目标列表中
                if person.id not in target_person_ids:
                    logger.warning(f"跳过非目标人员: {person.name} (ID: {person.id})")
                    continue

                async for face_data in person.face_data.all():
                    if face_data.image:
                        try:
                            # 获取原始文件路径
                            original_face_path = face_data.image.path
                            if os.path.exists(original_face_path):
                                # 复制到系统临时目录，确保完全英文路径
                                import shutil
                                temp_face_filename = f'known_face_{person.id}_{face_data.id}.jpg'
                                temp_face_path = os.path.join(temp_dir, temp_face_filename)
                                shutil.copy2(original_face_path, temp_face_path)

                                known_persons.append(person)
                                known_face_paths.append(temp_face_path)
                                logger.debug(f"✅ 加载目标人员人脸: {person.name} (ID: {person.id}) -> {temp_face_path}")
                        except Exception as e:
                            logger.warning(f"处理目标人员人脸数据失败 {person.name}: {str(e)}")
                            continue

            if not known_face_paths:
                print("❌ 没有找到已知人脸数据！")
                logger.error("没有找到已知人脸数据，无法进行人脸识别")
                return []

            print(f"📁 加载了 {len(known_face_paths)} 个已知人脸数据")

            # 在线程池中执行DeepFace识别
            loop = asyncio.get_event_loop()

            try:
                # 再次验证临时文件存在
                if not os.path.exists(temp_frame_path):
                    logger.error(f"DeepFace调用前临时文件不存在: {temp_frame_path}")
                    return []

                print(f"🔍 开始DeepFace人脸检测，文件: {temp_frame_path}")

                with ThreadPoolExecutor() as executor:
                    # 使用引擎管理器获取配置
                    from .engine_manager import engine_manager
                    active_config = await engine_manager.get_current_config()

                    if active_config:
                        # 使用配置中的DeepFace参数
                        confidence_threshold = active_config.confidence_threshold
                        max_faces_per_frame = active_config.max_faces_per_frame
                        detector_backend = active_config.detector_backend.lower()
                        recognition_model = active_config.recognition_model
                        enforce_detection = active_config.enforce_detection
                        align_faces = active_config.align_faces
                        expand_percentage = active_config.expand_percentage

                        # 根据配置选择检测器优先级
                        detectors = engine_manager.get_detector_priority(active_config.detector_backend)

                        print(f"🔧 使用DeepFace配置: {active_config.name}")
                        print(f"   检测器: {active_config.detector_backend}")
                        print(f"   识别模型: {recognition_model}")
                        print(f"   置信度阈值: {confidence_threshold:.1%}")
                        print(f"   最大人脸数: {max_faces_per_frame}")
                        print(f"   强制检测: {enforce_detection}")
                        print(f"   人脸对齐: {align_faces}")
                        print(f"   扩展百分比: {expand_percentage}%")
                    else:
                        # 使用默认DeepFace配置
                        detectors = ['mtcnn', 'ssd', 'opencv']
                        confidence_threshold = 0.6
                        max_faces_per_frame = 10
                        detector_backend = 'mtcnn'
                        recognition_model = 'VGG-Face'
                        enforce_detection = False
                        align_faces = True
                        expand_percentage = 20
                        print("⚠️ 未找到活跃的DeepFace配置，使用默认设置")

                    face_objs = []

                    for detector in detectors:
                        try:
                            print(f"🔍 尝试使用 {detector} 检测器...")

                            current_face_objs = await loop.run_in_executor(
                                executor,
                                lambda d=detector: DeepFace.extract_faces(
                                    img_path=temp_frame_path,
                                    detector_backend=d,
                                    enforce_detection=enforce_detection,
                                    align=align_faces,
                                    expand_percentage=expand_percentage
                                )
                            )

                            # 限制检测到的人脸数量
                            if current_face_objs and len(current_face_objs) > max_faces_per_frame:
                                current_face_objs = current_face_objs[:max_faces_per_frame]
                                print(f"⚠️ 检测到 {len(current_face_objs)} 个人脸，限制为 {max_faces_per_frame} 个")

                            if current_face_objs and len(current_face_objs) > 0:
                                face_objs = current_face_objs
                                print(f"✅ {detector} 检测到 {len(face_objs)} 个人脸")

                                # 更新检测统计
                                engine_manager.update_detection_stats(detector, len(face_objs))

                                # 如果检测到多张人脸，优先使用这个结果
                                if len(face_objs) > 1:
                                    print(f"🎯 {detector} 检测到多张人脸，使用此结果")
                                    break

                        except Exception as e:
                            print(f"⚠️ {detector} 检测器失败: {e}")
                            continue

                    if not face_objs:
                        print("❌ DeepFace未检测到任何人脸")
                        return []

                    print(f"🎯 DeepFace检测到 {len(face_objs)} 个人脸，开始多人脸并行识别...")
                    logger.info(f"DeepFace检测到 {len(face_objs)} 个人脸，启动多人脸识别模式")

                    # 启用多人脸模式
                    from .ai_attendance_service import ai_attendance_service
                    if len(face_objs) >= 2:
                        ai_attendance_service.multi_face_mode = True
                        print(f"🔄 启用多人脸识别模式：检测到 {len(face_objs)} 张人脸")

                    # 对每个检测到的人脸进行并行识别
                    for i, face_obj in enumerate(face_objs):
                        if face_obj is None:
                            continue

                        # 保存检测到的人脸到临时文件
                        detected_face_path = os.path.join(temp_dir, f'detected_face_{i}.jpg')

                        # 检查face_obj的类型并正确处理
                        try:
                            if isinstance(face_obj, dict):
                                # 如果是字典，尝试获取face数组
                                if 'face' in face_obj:
                                    face_array = face_obj['face']
                                else:
                                    logger.warning(f"字典中没有找到face键: {face_obj.keys()}")
                                    continue
                            elif isinstance(face_obj, np.ndarray):
                                # 如果是numpy数组，直接使用
                                face_array = face_obj
                            else:
                                logger.warning(f"未知的face_obj类型: {type(face_obj)}")
                                continue

                            # 确保数组在0-1范围内，然后转换为0-255
                            if face_array.max() <= 1.0:
                                face_img = (face_array * 255).astype(np.uint8)
                            else:
                                face_img = face_array.astype(np.uint8)

                            # 确保是3通道图像
                            if len(face_img.shape) == 3 and face_img.shape[2] == 3:
                                # RGB转BGR (OpenCV格式)
                                face_img = cv2.cvtColor(face_img, cv2.COLOR_RGB2BGR)
                            elif len(face_img.shape) == 2:
                                # 灰度图转BGR
                                face_img = cv2.cvtColor(face_img, cv2.COLOR_GRAY2BGR)

                            cv2.imwrite(detected_face_path, face_img)

                        except Exception as e:
                            logger.error(f"处理人脸图像失败: {str(e)}")
                            continue

                        # 与已知人脸进行比较
                        best_match = None
                        best_distance = float('inf')
                        best_person = None

                        for j, (person, known_face_path) in enumerate(zip(known_persons, known_face_paths)):
                            try:
                                # 使用DeepFace + VGGFace进行人脸验证 - 降低检测要求
                                result = await loop.run_in_executor(
                                    executor,
                                    lambda: DeepFace.verify(
                                        img1_path=detected_face_path,
                                        img2_path=known_face_path,
                                        model_name=recognition_model,
                                        detector_backend=detector_backend,
                                        enforce_detection=enforce_detection,
                                        align=True  # 启用人脸对齐
                                    )
                                )

                                distance = result.get('distance', 1.0)
                                verified = result.get('verified', False)

                                if verified and distance < best_distance:
                                    best_distance = distance
                                    best_person = person
                                    best_match = result

                            except Exception as e:
                                logger.debug(f"人脸比较失败 {person.name}: {str(e)}")
                                continue

                        # 如果找到匹配的人脸
                        if best_match and best_person:
                            # 计算置信度 (距离越小，置信度越高)
                            confidence = max(0.0, 1.0 - best_distance)

                            # 验证匹配的人员是否在目标点名列表中
                            is_target_person = any(p.id == best_person.id for p in target_persons)

                            if not is_target_person:
                                print(f"⚠️ 识别到非目标人员: {best_person.name}，跳过处理")
                                logger.warning(f"识别到非目标人员 {best_person.name}，当前点名目标: {[p.name for p in target_persons]}")
                                continue

                            if confidence >= confidence_threshold:  # 使用配置中的置信度阈值
                                # 估算人脸位置 (简化处理)
                                h, w = frame.shape[:2]
                                face_size = min(w, h) // 4
                                x = (w - face_size) // 2 + i * 50
                                y = (h - face_size) // 2 + i * 30

                                # 打印识别结果
                                print(f"🎯 识别成功！")
                                print(f"   姓名: {best_person.name}")
                                print(f"   囚号: {best_person.prisoner_number}")
                                print(f"   置信度: {confidence:.2%}")
                                print(f"   距离: {best_distance:.4f}")
                                print(f"   模型: DeepFace+VGGFace")
                                print(f"   时间: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}")
                                print(f"   目标验证: ✅ 是点名目标人员")
                                print("-" * 50)

                                # 更新识别成功统计
                                engine_manager.update_recognition_stats(True, confidence)

                                # 清除该人员的重试计数（识别成功）
                                person_key_prefix = f"{best_person.id}_"
                                keys_to_remove = [k for k in self.low_confidence_retry_count.keys() if k.startswith(person_key_prefix)]
                                for key in keys_to_remove:
                                    self.low_confidence_retry_count.pop(key, None)

                                # 立即通知AI服务处理识别结果
                                try:
                                    from .ai_attendance_service import ai_attendance_service
                                    from asgiref.sync import sync_to_async

                                    # 立即处理识别结果，不等待后续流程
                                    ai_result = await sync_to_async(ai_attendance_service.handle_face_detection)(
                                        best_person.id, confidence, self.camera_id
                                    )

                                    print(f"✅ AI服务处理结果: {ai_result}")

                                    # 如果该人员已经签到，停止对该人员的识别
                                    if not ai_result.get('success') and '已经签到' in ai_result.get('message', ''):
                                        print(f"⏹️ {best_person.name} 已签到，停止重复识别")
                                        # 可以在这里添加逻辑来避免重复识别同一人员
                                        continue

                                    # 检查是否点名完成，发送通知到前端
                                    if ai_result.get('success') and ai_result.get('action') == 'stop_attendance':
                                        # 发送点名完成通知
                                        await self.send(text_data=json.dumps({
                                            'type': 'attendance_completed',
                                            'message': f"🎉 {best_person.name} 签到成功！所有人员签到完成！",
                                            'data': {
                                                'person_name': best_person.name,
                                                'prisoner_number': best_person.prisoner_number,
                                                'confidence': confidence,
                                                'all_completed': True,
                                                'completion_rate': ai_result.get('completion_rate', 100.0),
                                                'total_count': ai_result.get('total_count', 1),
                                                'detected_count': ai_result.get('detected_count', 1),
                                                'session_id': ai_result.get('session_id'),
                                                'auto_completed': True
                                            }
                                        }))
                                        logger.info(f"🎉 发送点名完成通知到前端: {best_person.name}")

                                        # 标记点名已完成，但继续处理当前帧中的其他人脸
                                        logger.info("🛑 所有人员签到完成，将在处理完当前帧后停止识别")
                                        attendance_active = False
                                        self.is_processing = False
                                        # 不立即break，继续处理当前帧中的其他人脸以确保统计准确

                                    elif ai_result.get('success') and ai_result.get('person_name'):
                                        # 发送签到成功通知
                                        await self.send(text_data=json.dumps({
                                            'type': 'person_checked_in',
                                            'message': f"✅ {best_person.name} 签到成功！",
                                            'data': {
                                                'person_id': best_person.id,  # 添加人员ID
                                                'person_name': best_person.name,
                                                'prisoner_number': best_person.prisoner_number,
                                                'confidence': confidence,
                                                'remaining_count': ai_result.get('remaining_count', 0)
                                            }
                                        }))
                                        logger.info(f"发送签到成功通知到前端: {best_person.name}")

                                except Exception as e:
                                    logger.error(f"立即通知AI服务失败: {str(e)}")
                                    print(f"❌ AI服务通知失败: {str(e)}")

                                results.append({
                                    'person_id': best_person.id,
                                    'person_name': best_person.name,
                                    'prisoner_number': best_person.prisoner_number,
                                    'confidence': confidence,
                                    'bbox': [x, y, face_size, face_size],
                                    'face_location': (y, x + face_size, y + face_size, x),
                                    'distance': best_distance,
                                    'model': 'DeepFace+VGGFace'
                                })
                            else:
                                # 置信度不足，准备重新识别
                                person_key = f"{best_person.id}_{i}"
                                retry_count = self.low_confidence_retry_count.get(person_key, 0)

                                print(f"⚠️ 检测到人脸但置信度不足: {confidence:.2%} < {confidence_threshold:.1%}")
                                print(f"   姓名: {best_person.name}")
                                print(f"   囚号: {best_person.prisoner_number}")
                                print(f"   距离: {best_distance:.4f}")
                                print(f"   需要置信度 >= {confidence_threshold:.1%} 才能识别")
                                print(f"   当前重试次数: {retry_count}/{self.max_retry_attempts}")

                                if retry_count < self.max_retry_attempts:
                                    # 增加重试计数
                                    self.low_confidence_retry_count[person_key] = retry_count + 1

                                    print(f"🔄 准备重新获取画面进行第 {retry_count + 1} 次识别...")

                                    # 触发重新获取画面和识别
                                    await self._retry_recognition_with_new_frame(best_person, i, confidence_threshold)
                                else:
                                    print(f"❌ 已达到最大重试次数，跳过识别")
                                    # 重置重试计数
                                    self.low_confidence_retry_count.pop(person_key, None)

                                print("-" * 30)

                                # 更新识别失败统计
                                engine_manager.update_recognition_stats(False, confidence)

                        # 检查是否在处理过程中点名已完成，如果是则退出循环
                        if not attendance_active:
                            logger.info("🛑 点名已完成，停止处理剩余人脸")
                            break

                    # 在处理完所有人脸后输出统计信息
                    logger.info(f"DeepFace+VGGFace识别完成: 检测到 {len(face_objs)} 个人脸，识别出 {len(results)} 个人员")

            finally:
                # 延迟清理临时文件，避免DeepFace还在使用时被删除
                try:
                    import shutil
                    import asyncio

                    async def delayed_cleanup():
                        await asyncio.sleep(2)  # 等待2秒确保DeepFace完成
                        try:
                            shutil.rmtree(temp_dir)
                            logger.debug(f"已清理临时目录: {temp_dir}")
                        except Exception as e:
                            logger.warning(f"清理临时目录失败: {e}")

                    # 创建异步清理任务
                    asyncio.create_task(delayed_cleanup())

                except Exception as e:
                    logger.warning(f"创建清理任务失败: {e}")

            return results

        except ImportError as e:
            logger.error(f"DeepFace库未安装，无法进行人脸识别: {str(e)}")
            print(f"❌ DeepFace库导入失败: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"DeepFace识别引擎调用失败: {str(e)}")
            print(f"❌ DeepFace识别失败: {str(e)}")
            # 强制使用真实识别，失败时返回空结果
            return []





    def _should_skip_duplicate(self, person_id: int, current_time: float) -> bool:
        """检查是否应该跳过重复识别"""
        if not person_id:
            return False

        last_time = self.last_recognition_time.get(person_id)
        if not last_time:
            return False

        # 使用固定的冷却时间，避免同一人员频繁识别
        return (current_time - last_time) < self.recognition_cooldown

    async def _save_attendance_record(self, result: Dict):
        """保存考勤记录"""
        try:
            person_id = result.get('person_id')
            if not person_id:
                return

            # 获取AI服务的当前会话
            from smart_attendance.ai_attendance_service import ai_attendance_service
            current_session = ai_attendance_service.current_attendance_session

            if not current_session:
                logger.warning("没有活跃的考勤会话，跳过记录保存")
                return

            person = await Person.objects.aget(id=person_id)

            # 创建考勤记录
            record = await AttendanceRecord.objects.acreate(
                session=current_session,
                person=person,
                camera=self.camera,
                status='SUCCESS',  # 添加状态字段
                confidence_score=result.get('confidence', 0),
                confidence_level=self._get_confidence_level(result.get('confidence', 0)),
                detected_at=timezone.now()
            )

            logger.info(f"WebSocket保存考勤记录成功: ID={record.id}, 人员={person.name}, 会话={current_session.id}")

        except Exception as e:
            logger.error(f"WebSocket保存考勤记录失败: {str(e)}")

    def _get_confidence_level(self, confidence: float) -> str:
        """获取置信度等级"""
        if confidence >= 0.8:
            return 'HIGH'
        elif confidence >= 0.6:
            return 'MEDIUM'
        else:
            return 'LOW'

    async def start_recognition(self, data: dict):
        """开始人脸识别"""
        try:
            # 如果流还没有启动，先启动流
            if not self.is_streaming:
                await self.start_stream()

            # 获取当前活跃的考勤会话
            from .ai_attendance_service import ai_attendance_service
            if not ai_attendance_service.current_attendance_session:
                await self.send_error("没有活跃的考勤会话，请先开始点名")
                return

            self.active_session = ai_attendance_service.current_attendance_session

            # 启动超时检测任务
            if not self.timeout_check_task or self.timeout_check_task.done():
                self.timeout_check_task = asyncio.create_task(self._timeout_check_loop())

            await self.send_message("人脸识别已启动")
            logger.info(f"WebSocket人脸识别已启动: 摄像头{self.camera_id}, 会话{self.active_session.id}")

        except Exception as e:
            logger.error(f"启动人脸识别失败: {str(e)}")
            await self.send_error(f"启动人脸识别失败: {str(e)}")

    async def stop_recognition(self):
        """停止人脸识别"""
        try:
            # 停止超时检测任务
            if self.timeout_check_task and not self.timeout_check_task.done():
                self.timeout_check_task.cancel()
                try:
                    await self.timeout_check_task
                except asyncio.CancelledError:
                    pass

            self.active_session = None

            await self.send_message("人脸识别已停止")
            logger.info(f"WebSocket人脸识别已停止: 摄像头{self.camera_id}")

        except Exception as e:
            logger.error(f"停止人脸识别失败: {str(e)}")
            await self.send_error(f"停止人脸识别失败: {str(e)}")
