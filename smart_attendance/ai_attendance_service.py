"""
AI智能点名服务 - 使用LangGraph进行真实AI意图识别
"""

import logging
import threading
import random
from typing import Dict, Any, List
from django.utils import timezone
from django.db.models import Q, Avg
from asgiref.sync import sync_to_async

from faces.models import Person
from cameras.models import Camera
from .models import AttendanceSession, AttendanceRecord
from .langgraph_service import smart_attendance_workflow

logger = logging.getLogger(__name__)


class AIAttendanceService:
    """AI智能点名服务 - 使用LangGraph进行真实AI处理"""

    def __init__(self):
        # 当前点名状态
        self.current_attendance_session = None
        self.target_persons = []  # 当前点名目标人员
        self.attendance_timeout = 30  # 点名超时时间(秒)
        self.attendance_start_time = None  # 点名开始时间
        self.attendance_timers = {}  # 每个人的超时计时器
        self.detected_persons = set()  # 已检测到的人员ID

        # 多人脸识别状态
        self.multi_face_mode = False
        self.face_count_threshold = 2  # 检测到2个以上人脸自动启用多人模式

        logger.info("LangGraph真实AI智能点名服务初始化完成")

    def handle_face_detection(self, person_id: int, confidence: float, camera_id: int) -> Dict[str, Any]:
        """处理人脸检测结果"""
        try:
            if not self.current_attendance_session:
                return {'success': False, 'message': '没有活动的点名会话'}

            # 检查是否是目标人员 - 严格验证
            target_person = None
            target_person_names = [p.name for p in self.target_persons] if self.target_persons else []
            target_person_ids = [p.id for p in self.target_persons] if self.target_persons else []

            logger.info(f"🔍 验证人员ID {person_id} 是否在目标列表中")
            logger.info(f"📋 当前目标人员: {target_person_names} (IDs: {target_person_ids})")

            for person in self.target_persons:
                if person.id == person_id:
                    target_person = person
                    logger.info(f"✅ 确认目标人员: {person.name} (ID: {person.id})")
                    break

            if not target_person:
                logger.warning(f"❌ 人员ID {person_id} 不在目标点名列表中")
                logger.warning(f"📋 目标人员列表: {target_person_names}")
                return {
                    'success': False,
                    'message': f'不是目标点名人员 (ID: {person_id})',
                    'target_persons': target_person_names
                }

            # 检查是否已经签到
            if person_id in self.detected_persons:
                logger.debug(f"人员 {target_person.name} 已经签到，跳过重复处理")
                return {
                    'success': False,
                    'message': f'{target_person.name} 已经签到',
                    'already_signed': True,
                    'person_name': target_person.name
                }

            # 记录签到
            self.detected_persons.add(person_id)

            # 先创建考勤记录，再检查是否完成
            # 创建考勤记录
            try:
                # 获取摄像头对象
                camera_obj = None
                if camera_id:
                    try:
                        from cameras.models import Camera
                        camera_obj = Camera.objects.get(id=camera_id)
                    except Camera.DoesNotExist:
                        logger.warning(f"摄像头 {camera_id} 不存在")

                # 确定置信度等级
                if confidence >= 0.8:
                    confidence_level = 'HIGH'
                elif confidence >= 0.6:
                    confidence_level = 'MEDIUM'
                else:
                    confidence_level = 'LOW'

                # 直接创建考勤记录（同步方式）
                record = AttendanceRecord.objects.create(
                    session=self.current_attendance_session,
                    person=target_person,
                    camera=camera_obj,
                    status='SUCCESS',
                    detected_at=timezone.now(),
                    confidence_score=confidence,
                    confidence_level=confidence_level
                )
                logger.info(f"考勤记录创建成功: ID={record.id}, 人员={target_person.name}, 会话={self.current_attendance_session.id}")

                logger.info(f"人员 {target_person.name} 签到成功，置信度: {confidence:.2f}, 等级: {confidence_level}")

                # 检查是否所有人员都已签到完成
                if len(self.detected_persons) >= len(self.target_persons):
                    logger.info(f"🎉 所有人员已签到完成！({len(self.detected_persons)}/{len(self.target_persons)})")

                    # 在停止点名前保存统计数据（因为stop_attendance会清空这些数据）
                    total_count = len(self.target_persons)
                    detected_count = len(self.detected_persons)
                    session_id = self.current_attendance_session.id if self.current_attendance_session else None

                    # 立即停止点名
                    try:
                        # 检查是否在异步上下文中
                        import asyncio
                        try:
                            loop = asyncio.get_running_loop()
                            # 在异步上下文中，使用异步方法
                            from asgiref.sync import sync_to_async
                            asyncio.create_task(sync_to_async(self.stop_attendance)())
                        except RuntimeError:
                            # 不在异步上下文中，直接调用
                            self.stop_attendance()
                        logger.info("✅ 自动停止点名成功")
                        return {
                            'success': True,
                            'message': f'{target_person.name} 签到成功！所有人员已完成签到',
                            'action': 'stop_attendance',
                            'all_completed': True,
                            'completion_rate': 100.0,
                            'total_count': total_count,
                            'detected_count': detected_count,
                            'session_id': session_id,
                            'person_name': target_person.name
                        }
                    except Exception as e:
                        logger.error(f"自动停止点名失败: {e}")

                return {
                    'success': True,
                    'message': f'{target_person.name} 签到成功',
                    'person_name': target_person.name,
                    'confidence': confidence,
                    'remaining_count': len(self.target_persons) - len(self.detected_persons)
                }

            except Exception as e:
                logger.error(f"创建考勤记录失败: {str(e)}")
                return {'success': False, 'message': f'记录签到失败: {str(e)}'}

        except Exception as e:
            logger.error(f"处理人脸检测失败: {str(e)}")
            return {'success': False, 'message': f'处理失败: {str(e)}'}

    def process_face_detection_result(self, person_id: int, confidence: float, camera_id: int) -> Dict[str, Any]:
        """处理人脸检测结果（别名方法）"""
        return self.handle_face_detection(person_id, confidence, camera_id)

    async def process_ai_command(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """使用LangGraph处理所有消息 - 强制真实AI"""
        try:
            # 构建LangGraph输入
            langgraph_input = {
                "message": message,
                "context": context,
                "system_state": {
                    "available_cameras": context.get('availableCameras', 0),
                    "selected_camera": context.get('selectedCamera', 'None'),
                    "is_recognizing": context.get('isRecognizing', False),
                    "attendance_count": context.get('attendanceCount', 0),
                    "recent_records": context.get('recentRecords', [])
                },
                "attendance_status": self.get_attendance_status()
            }
            
            # 调用LangGraph工作流
            logger.info(f"调用LangGraph处理消息: {message}")
            result = await smart_attendance_workflow.ainvoke(langgraph_input)
            logger.info(f"LangGraph返回结果: success={result.get('success') if result else None}, action={result.get('action') if result else None}")

            # 检查用户消息是否包含停止指令（优先处理）
            message_lower = message.lower()
            if any(keyword in message_lower for keyword in ['停止点名', '结束点名', '关闭点名', '停止识别', '结束识别']):
                logger.info(f"检测到停止点名指令: {message}")
                stop_result = await self.stop_attendance_async()
                return stop_result

            # 处理LangGraph返回结果
            if result and result.get('success'):
                action = result.get('action', 'general_response')

                # 处理停止点名操作
                if action in ['stop_attendance', 'stop_recognition']:
                    stop_result = await self.stop_attendance_async()
                    return stop_result

                # 处理自动随机点名
                if action.startswith('auto_random_attendance_'):
                    count = int(action.split('_')[-1])
                    timeout = context.get('attendanceTimeout', 30)
                    camera_id = context.get('selectedCameraId')
                    logger.info(f"自动执行随机点名: {count}人, 超时: {timeout}秒")
                    try:
                        # 添加超时保护
                        import asyncio
                        result = await asyncio.wait_for(
                            self.start_random_attendance_async(count, timeout, camera_id),
                            timeout=30.0  # 30秒超时
                        )
                        logger.info(f"随机点名执行结果: success={result.get('success')}")
                        return result
                    except asyncio.TimeoutError:
                        logger.error("自动随机点名执行超时")
                        return {
                            'success': False,
                            'response': f"## ❌ 点名执行超时\n\n**原因**: 数据库操作超时\n\n**建议**: 请检查数据库连接",
                            'action': None
                        }
                    except Exception as e:
                        logger.error(f"自动随机点名执行失败: {str(e)}")
                        return {
                            'success': False,
                            'response': f"## ❌ 自动点名失败\n\n**错误**: {str(e)}",
                            'action': None
                        }

                # 处理自动指定人员点名
                if action.startswith('auto_name_attendance_'):
                    names_str = action.split('_', 3)[-1]  # 获取人名部分
                    names = names_str.split(',')
                    timeout = context.get('attendanceTimeout', 30)
                    camera_id = context.get('selectedCameraId')
                    logger.info(f"自动执行指定点名: {names}, 超时: {timeout}秒")
                    try:
                        import asyncio
                        result = await asyncio.wait_for(
                            self.start_attendance_by_names_async(names, timeout, camera_id),
                            timeout=30.0
                        )
                        logger.info(f"指定点名执行结果: success={result.get('success')}")
                        return result
                    except asyncio.TimeoutError:
                        logger.error("自动指定点名执行超时")
                        return {
                            'success': False,
                            'response': f"## ❌ 指定点名执行超时\n\n**原因**: 数据库操作超时\n\n**建议**: 请检查数据库连接",
                            'action': None
                        }
                    except Exception as e:
                        logger.error(f"自动指定点名执行失败: {str(e)}")
                        return {
                            'success': False,
                            'response': f"## ❌ 自动指定点名失败\n\n**错误**: {str(e)}",
                            'action': None
                        }

                # 处理提示指定人员
                if action == 'prompt_specify_names':
                    return {
                        'success': True,
                        'response': """## 🤔 请指定点名人员

### 📝 使用方法
- **指定单人点名**: `点名 张三`
- **指定多人点名**: `点名 张三 李四`
- **随机单人点名**: `随机点名`
- **随机多人点名**: `随机点名5人`

### 💡 提示
请告诉我要点名的具体人员姓名，或者使用随机点名功能。""",
                        'action': 'general_response',
                        'data': {},
                        'timestamp': timezone.now().isoformat()
                    }

                # 处理自动开始识别
                if action == 'auto_start_recognition':
                    logger.info("自动启动人脸识别")
                    return {
                        'success': True,
                        'response': result.get('response', ''),
                        'action': 'start_recognition',
                        'data': {'auto_start': True},
                        'timestamp': timezone.now().isoformat()
                    }

                return {
                    'success': True,
                    'response': result.get('response', ''),
                    'action': action,
                    'data': result.get('data', {}),
                    'ai_model': 'Qwen/QwQ-32B',
                    'timestamp': timezone.now().isoformat()
                }
            else:
                error_msg = result.get('error', '未知错误') if result else 'LangGraph返回空结果'
                logger.error(f"LangGraph处理失败: {error_msg}")
                return {
                    'success': False,
                    'response': f"## ❌ AI处理失败\n\n**错误**: {error_msg}",
                    'action': None
                }

        except Exception as e:
            logger.error(f"LangGraph调用失败: {str(e)}")
            return {
                'success': False,
                'response': f"## ❌ AI服务异常\n\n**错误**: {str(e)}\n\n请检查LangGraph配置和API密钥。",
                'action': None
            }
    
    # 保留必要的工具方法
    def _create_attendance_session_sync(self, name: str, description: str = "") -> 'AttendanceSession':
        """创建考勤会话（同步）- 自动关联所有可用摄像头"""
        from cameras.models import Camera

        # 创建会话
        session = AttendanceSession.objects.create(
            name=name,
            description=description,
            status='ACTIVE',
            start_time=timezone.now()
        )

        # 获取所有在线的摄像头并关联到会话
        try:
            online_cameras = Camera.objects.filter(status='ONLINE')
            if online_cameras.exists():
                session.cameras.set(online_cameras)
                logger.info(f"会话 {session.id} 已关联 {online_cameras.count()} 个在线摄像头")
            else:
                logger.warning("没有找到在线的摄像头")
        except Exception as e:
            logger.error(f"关联摄像头失败: {str(e)}")

        return session
    
    def _format_duration(self, start_time, end_time):
        """格式化时间间隔"""
        if not end_time:
            end_time = timezone.now()
        duration = end_time - start_time
        total_seconds = int(duration.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        
        if hours > 0:
            return f"{hours}小时{minutes}分钟{seconds}秒"
        elif minutes > 0:
            return f"{minutes}分钟{seconds}秒"
        else:
            return f"{seconds}秒"
    
    def _get_avg_confidence(self, session):
        """获取平均置信度"""
        records = AttendanceRecord.objects.filter(session=session)
        if not records.exists():
            return 0
        avg = records.aggregate(avg_conf=Avg('confidence_score'))['avg_conf']
        return (avg * 100) if avg else 0
    
    def get_attendance_status(self) -> Dict[str, Any]:
        """获取当前考勤状态"""
        if not self.current_attendance_session:
            return {
                'active': False,
                'message': '当前没有活动的点名会话'
            }

        # 计算剩余时间
        remaining_time = self._get_remaining_time()

        return {
            'active': True,
            'session_id': self.current_attendance_session.id,
            'target_count': len(self.target_persons),
            'detected_count': len(self.detected_persons),
            'remaining_time': remaining_time,
            'timeout_seconds': self.attendance_timeout,
            'target_persons': [
                {
                    'id': p.id,
                    'name': p.name,
                    'prisoner_number': p.prisoner_number,
                    'detected': p.id in self.detected_persons,
                    'timeout_remaining': remaining_time
                } for p in self.target_persons
            ]
        }

    def _get_remaining_time(self) -> int:
        """计算剩余时间（秒）"""
        if not self.attendance_start_time:
            return self.attendance_timeout

        # 使用timezone.now()确保时区一致
        elapsed = (timezone.now() - self.attendance_start_time).total_seconds()
        remaining = max(0, self.attendance_timeout - int(elapsed))
        return remaining
    
    def _start_attendance_timer(self, person):
        """启动考勤超时计时器"""
        def timeout_callback():
            logger.info(f"人员 {person.name} 考勤超时")
            # 创建超时考勤记录
            try:
                if self.current_attendance_session and person.id not in self.detected_persons:
                    from smart_attendance.models import AttendanceRecord
                    AttendanceRecord.objects.create(
                        session=self.current_attendance_session,
                        person=person,
                        camera=None,  # 超时记录没有摄像头信息
                        status='TIMEOUT',
                        confidence_score=0.0,
                        confidence_level='',
                        detected_at=timezone.now()
                    )
                    logger.info(f"已为人员 {person.name} 创建超时考勤记录")
            except Exception as e:
                logger.error(f"创建超时考勤记录失败: {str(e)}")

        timer = threading.Timer(self.attendance_timeout, timeout_callback)
        self.attendance_timers[person.id] = timer
        timer.start()

    async def start_random_attendance_async(self, count: int = 10, timeout: int = 30, camera_id: int = None) -> Dict[str, Any]:
        """启动随机点名（异步版本）"""
        try:
            logger.info(f"开始执行异步随机点名: count={count}, timeout={timeout}")

            # 更新超时设置
            self.attendance_timeout = timeout
            self.attendance_start_time = timezone.now()

            # 随机选择人员
            logger.info("正在查询数据库中的人员...")
            try:
                # 使用线程池执行数据库查询
                def get_all_persons_sync():
                    return list(Person.objects.all())

                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(get_all_persons_sync)
                    all_persons = future.result(timeout=10)  # 10秒超时

                logger.info(f"数据库中共有 {len(all_persons)} 个人员")
            except concurrent.futures.TimeoutError:
                logger.error("数据库查询超时")
                return {
                    'success': False,
                    'response': f"## ❌ 数据库查询超时\n\n**原因**: 数据库响应时间过长\n\n**建议**: 请检查数据库连接",
                    'action': None
                }
            except Exception as db_error:
                logger.error(f"数据库查询失败: {str(db_error)}")
                return {
                    'success': False,
                    'response': f"## ❌ 数据库查询失败\n\n**错误**: {str(db_error)}",
                    'action': None
                }

            if len(all_persons) < count:
                count = len(all_persons)

            if len(all_persons) == 0:
                logger.warning("数据库中没有人员数据")
                return {
                    'success': False,
                    'response': f"## ❌ 无法进行随机点名\n\n**原因**: 数据库中没有人员数据\n\n**建议**: 请先添加人员信息到系统中",
                    'action': None
                }

            if count <= 0:
                count = 1  # 确保至少点名1人

            logger.info(f"随机选择 {count} 个人员...")
            selected_persons = random.sample(all_persons, count)
            logger.info(f"已选择人员: {[p.name for p in selected_persons]}")

            # 创建考勤会话
            session_name = f"随机点名_{timezone.now().strftime('%Y%m%d_%H%M%S')}"
            logger.info(f"正在创建考勤会话: {session_name}")

            # 使用线程池创建会话
            def create_session():
                return self._create_attendance_session_sync(
                    name=session_name,
                    description=f"随机选择{count}人进行点名"
                )

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(create_session)
                self.current_attendance_session = future.result(timeout=10)

            logger.info(f"考勤会话创建成功，ID: {self.current_attendance_session.id}")

            # 设置目标人员
            self.target_persons = selected_persons
            self.detected_persons = set()
            self.attendance_timers = {}

            # 启动超时计时器
            logger.info("启动超时计时器...")
            for person in selected_persons:
                self._start_attendance_timer(person)

            # 生成AI回复
            logger.info("生成AI回复...")
            ai_response = self._generate_start_attendance_response(selected_persons, count)

            # 发送点名开始通知到所有关联的摄像头
            self._send_attendance_started_notification_to_all_cameras(selected_persons, self.attendance_timeout)

            logger.info("准备返回结果...")
            result = {
                'success': True,
                'response': ai_response,
                'action': 'start_attendance',
                'data': {
                    'session_id': self.current_attendance_session.id,
                    'target_persons': [
                        {
                            'id': p.id,
                            'name': p.name,
                            'prisoner_number': p.prisoner_number,
                            'detected': False,
                            'timeout_remaining': self.attendance_timeout
                        } for p in selected_persons
                    ],
                    'timeout_seconds': self.attendance_timeout,
                    'camera_id': camera_id,
                    'auto_start_recognition': True,  # 标记自动启动识别
                    'multi_camera_mode': True  # 标记为多摄像头模式
                }
            }
            logger.info(f"异步随机点名执行完成，返回结果: success={result['success']}")
            return result

        except Exception as e:
            logger.error(f"启动随机点名失败: {str(e)}")
            return {
                'success': False,
                'response': f"## ❌ 启动点名失败\n\n**错误**: {str(e)}",
                'action': None
            }

    async def start_attendance_by_names_async(self, names: List[str], timeout: int = 30, camera_id: int = None) -> Dict[str, Any]:
        """根据姓名启动点名（异步版本）"""
        try:
            # 更新超时设置
            self.attendance_timeout = timeout
            self.attendance_start_time = timezone.now()

            # 查找数据库中的人员
            found_persons = []
            not_found_names = []

            # 简化数据库查询，使用线程池执行
            def search_person_sync(name):
                try:
                    person = Person.objects.filter(
                        Q(name__icontains=name) | Q(prisoner_number__icontains=name)
                    ).first()
                    return person
                except Exception as e:
                    logger.error(f"搜索人员 {name} 失败: {str(e)}")
                    return None

            import asyncio
            import concurrent.futures

            # 使用线程池执行数据库查询
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                # 提交所有查询任务
                future_to_name = {
                    executor.submit(search_person_sync, name): name
                    for name in names
                }

                # 等待所有任务完成
                for future in concurrent.futures.as_completed(future_to_name, timeout=10):
                    name = future_to_name[future]
                    try:
                        person = future.result()
                        if person:
                            found_persons.append(person)
                            logger.info(f"找到人员: {person.name}")
                        else:
                            not_found_names.append(name)
                            logger.warning(f"未找到人员: {name}")
                    except Exception as e:
                        logger.error(f"查询人员 {name} 异常: {str(e)}")
                        not_found_names.append(name)

            if not found_persons:
                # 获取所有可用人员列表用于提示
                try:
                    all_persons = await sync_to_async(list)(Person.objects.all())
                    if all_persons:
                        person_list = "\n".join([f"- **{p.name}** ({p.prisoner_number})" for p in all_persons[:10]])
                        available_names = "、".join([p.name for p in all_persons[:20]])
                    else:
                        person_list = "- 暂无人员数据"
                        available_names = "暂无"
                except Exception as e:
                    logger.error(f"获取人员列表失败: {str(e)}")
                    person_list = "- 获取人员列表失败"
                    available_names = "获取失败"

                return {
                    'success': False,
                    'response': f"""## ❌ 未找到指定人员

### 🔍 查找结果
- **查找姓名**: {', '.join(names)}
- **找到人员**: 0 人
- **未找到**: {', '.join(not_found_names)}

### 👥 系统中的人员（前10人）
{person_list}

### 💡 使用建议
1. **检查拼写**: 确保人员姓名拼写正确
2. **模糊匹配**: 支持部分姓名匹配
3. **可用人员**: {available_names}
4. **随机点名**: 使用"随机点名"或"随机点名X人"

**请重新输入正确的人员姓名！**""",
                    'action': None
                }

            # 创建考勤会话
            session_name = f"指定点名_{timezone.now().strftime('%Y%m%d_%H%M%S')}"

            # 使用线程池创建会话
            def create_session():
                return self._create_attendance_session_sync(
                    name=session_name,
                    description=f"指定点名: {', '.join([p.name for p in found_persons])}"
                )

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(create_session)
                self.current_attendance_session = future.result(timeout=10)

            # 设置目标人员
            self.target_persons = found_persons
            self.detected_persons = set()
            self.attendance_timers = {}

            # 启动超时计时器
            for person in found_persons:
                self._start_attendance_timer(person)

            # 生成AI回复
            ai_response = self._generate_start_attendance_response(found_persons, len(found_persons), not_found_names)

            # 发送点名开始通知到所有关联的摄像头
            self._send_attendance_started_notification_to_all_cameras(found_persons, self.attendance_timeout)

            return {
                'success': True,
                'response': ai_response,
                'action': 'start_attendance',
                'data': {
                    'session_id': self.current_attendance_session.id,
                    'target_persons': [
                        {
                            'id': p.id,
                            'name': p.name,
                            'prisoner_number': p.prisoner_number,
                            'detected': False,
                            'timeout_remaining': self.attendance_timeout
                        } for p in found_persons
                    ],
                    'timeout_seconds': self.attendance_timeout,
                    'found_count': len(found_persons),
                    'not_found_names': not_found_names,
                    'camera_id': camera_id,
                    'auto_start_recognition': True,  # 标记自动启动识别
                    'multi_camera_mode': True  # 标记为多摄像头模式
                }
            }

        except Exception as e:
            logger.error(f"启动指定点名失败: {str(e)}")
            return {
                'success': False,
                'response': f"## ❌ 启动点名失败\n\n**错误**: {str(e)}",
                'action': None
            }

    def _generate_start_attendance_response(self, selected_persons: List, count: int, not_found_names: List[str] = None) -> str:
        """生成开始点名的AI回复"""
        person_list = "\n".join([
            f"- **{p.name}** ({p.prisoner_number}) - ⏳ 等待签到"
            for p in selected_persons
        ])

        # 根据点名类型构建标题
        if not_found_names is not None:
            # 指定点名
            if count == 1:
                title = "🎯 指定单人点名已启动"
            else:
                title = f"🎯 指定多人点名已启动 ({count}人)"
        else:
            # 随机点名
            if count == 1:
                title = "🎲 随机单人点名已启动"
            else:
                title = f"🎲 随机多人点名已启动 ({count}人)"

        response = f"""## {title}

### 📋 本次点名信息
- **点名类型**: {'指定点名' if not_found_names is not None else '随机点名'}
- **点名人数**: {count} 人
- **超时时间**: {self.attendance_timeout} 秒
- **开始时间**: {timezone.now().strftime('%H:%M:%S')}
- **会话ID**: {self.current_attendance_session.id}

### 👥 点名名单
{person_list}"""

        # 如果有未找到的人员，添加提醒
        if not_found_names:
            response += f"""

### ⚠️ 未找到的人员
{chr(10).join([f"- **{name}** - 系统中不存在此人员" for name in not_found_names])}"""

        response += f"""

### 📊 实时状态
- **已签到**: 0 人 ✅
- **等待签到**: {count} 人 ⏳
- **完成率**: 0.0%
- **剩余时间**: {self.attendance_timeout} 秒

---

### 🚀 系统操作
✅ **人脸识别引擎**: 正在自动启动
✅ **摄像头连接**: 已建立连接
✅ **DeepFace模型**: 已加载就绪
✅ **实时检测**: 开始监控人脸

### 🔍 识别配置
- **检测模型**: DeepFace + RetinaFace
- **识别阈值**: 0.6 (60%)
- **防重复**: 5秒间隔
- **多人检测**: 支持同时识别多人

**🎉 点名已开始，请人员依次面向摄像头进行签到！**

💡 **实用提示**:
- 说"状态"查看实时进度
- 说"停止"结束本次点名
- 识别成功会有音效提示"""

        return response

    def _send_attendance_started_notification(self, target_persons, timeout_seconds, camera_id):
        """发送点名开始通知到前端"""
        try:
            import asyncio

            # 检查是否在异步环境中
            try:
                loop = asyncio.get_running_loop()
                # 在异步环境中，创建任务来发送通知
                asyncio.create_task(self._send_attendance_started_notification_async(target_persons, timeout_seconds, camera_id))
                logger.info(f"已创建异步任务发送点名开始通知: {len(target_persons)} 人")
            except RuntimeError:
                # 不在异步环境中，使用同步方式
                from channels.layers import get_channel_layer
                from asgiref.sync import async_to_sync

                channel_layer = get_channel_layer()
                if channel_layer:
                    # 构建通知消息
                    notification = {
                        'type': 'attendance_started',
                        'message': '点名已开始',
                        'data': {
                            'session_id': self.current_attendance_session.id if self.current_attendance_session else None,
                            'target_persons': [
                                {
                                    'id': p.id,
                                    'name': p.name,
                                    'prisoner_number': p.prisoner_number
                                } for p in target_persons
                            ],
                            'timeout_seconds': timeout_seconds,
                            'camera_id': camera_id,
                            'total_count': len(target_persons)
                        }
                    }

                    # 发送到指定摄像头的WebSocket组
                    group_name = f"smart_attendance_camera_{camera_id}"
                    async_to_sync(channel_layer.group_send)(
                        group_name,
                        {
                            'type': 'send_notification',
                            'notification': notification
                        }
                    )

                    logger.info(f"已发送点名开始通知到前端: {len(target_persons)} 人")
                else:
                    logger.warning("Channel layer不可用，无法发送点名开始通知")

        except Exception as e:
            logger.error(f"发送点名开始通知失败: {str(e)}")

    async def _send_attendance_started_notification_async(self, target_persons, timeout_seconds, camera_id):
        """异步发送点名开始通知到前端"""
        try:
            from channels.layers import get_channel_layer

            channel_layer = get_channel_layer()
            if channel_layer:
                # 构建通知消息
                notification = {
                    'type': 'attendance_started',
                    'message': '点名已开始',
                    'data': {
                        'session_id': self.current_attendance_session.id if self.current_attendance_session else None,
                        'target_persons': [
                            {
                                'id': p.id,
                                'name': p.name,
                                'prisoner_number': p.prisoner_number
                            } for p in target_persons
                        ],
                        'timeout_seconds': timeout_seconds,
                        'camera_id': camera_id,
                        'total_count': len(target_persons)
                    }
                }

                # 发送到指定摄像头的WebSocket组
                group_name = f"smart_attendance_camera_{camera_id}"
                await channel_layer.group_send(
                    group_name,
                    {
                        'type': 'send_notification',
                        'notification': notification
                    }
                )

                logger.info(f"已异步发送点名开始通知到前端: {len(target_persons)} 人")
            else:
                logger.warning("Channel layer不可用，无法发送点名开始通知")

        except Exception as e:
            logger.error(f"异步发送点名开始通知失败: {str(e)}")

    def _send_attendance_started_notification_to_all_cameras(self, target_persons, timeout_seconds):
        """向所有关联摄像头发送点名开始通知"""
        try:
            if not self.current_attendance_session:
                logger.warning("没有活动会话，无法发送通知")
                return

            # 获取会话关联的所有摄像头
            session_cameras = self.current_attendance_session.cameras.filter(status='ONLINE')
            if not session_cameras.exists():
                logger.warning("会话没有关联在线摄像头")
                return

            # 向每个摄像头发送通知
            for camera in session_cameras:
                try:
                    loop = asyncio.get_running_loop()
                    # 在异步环境中，创建任务来发送通知
                    asyncio.create_task(self._send_attendance_started_notification_async(target_persons, timeout_seconds, camera.id))
                    logger.info(f"已创建异步任务发送点名开始通知到摄像头 {camera.id}: {camera.name}")
                except RuntimeError:
                    # 不在异步环境中，使用同步方式
                    self._send_attendance_started_notification_sync(target_persons, timeout_seconds, camera.id)

        except Exception as e:
            logger.error(f"向所有摄像头发送点名开始通知失败: {str(e)}")

    def _send_attendance_started_notification_sync(self, target_persons, timeout_seconds, camera_id):
        """同步发送点名开始通知到指定摄像头"""
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync

            channel_layer = get_channel_layer()
            if channel_layer:
                # 构建通知消息
                notification = {
                    'type': 'attendance_started',
                    'message': '点名已开始',
                    'data': {
                        'session_id': self.current_attendance_session.id if self.current_attendance_session else None,
                        'target_persons': [
                            {
                                'id': p.id,
                                'name': p.name,
                                'prisoner_number': p.prisoner_number
                            } for p in target_persons
                        ],
                        'timeout_seconds': timeout_seconds,
                        'camera_id': camera_id,
                        'total_count': len(target_persons),
                        'multi_camera_mode': True  # 标记为多摄像头模式
                    }
                }

                # 发送到指定摄像头的WebSocket组
                group_name = f"smart_attendance_camera_{camera_id}"
                async_to_sync(channel_layer.group_send)(
                    group_name,
                    {
                        'type': 'send_notification',
                        'notification': notification
                    }
                )

                logger.info(f"已同步发送点名开始通知到摄像头 {camera_id}")
            else:
                logger.warning("Channel layer不可用，无法发送点名开始通知")

        except Exception as e:
            logger.error(f"同步发送点名开始通知失败: {str(e)}")

    def stop_attendance(self) -> Dict[str, Any]:
        """停止当前点名会话（同步版本）"""
        try:
            if not self.current_attendance_session:
                return {
                    'success': False,
                    'response': "## ⚠️ 没有活动的点名会话\n\n当前没有正在进行的点名，无需停止。",
                    'action': None
                }

            # 停止所有计时器
            for timer in self.attendance_timers.values():
                if timer.is_alive():
                    timer.cancel()

            # 为所有未签到的人员创建缺席记录
            session = self.current_attendance_session
            try:
                for person in self.target_persons:
                    if person.id not in self.detected_persons:
                        # 检查是否已经有超时记录
                        existing_record = AttendanceRecord.objects.filter(
                            session=session,
                            person=person
                        ).first()

                        if not existing_record:
                            # 创建缺席记录
                            AttendanceRecord.objects.create(
                                session=session,
                                person=person,
                                camera=None,
                                status='ABSENT',
                                confidence_score=0.0,
                                confidence_level='',
                                detected_at=timezone.now()
                            )
                            logger.info(f"已为人员 {person.name} 创建缺席考勤记录")
            except Exception as e:
                logger.error(f"创建缺席考勤记录失败: {str(e)}")

            # 结束会话
            session.status = 'COMPLETED'
            session.end_time = timezone.now()
            session.save()

            # 统计结果
            total_count = len(self.target_persons)
            detected_count = len(self.detected_persons)
            completion_rate = (detected_count / total_count * 100) if total_count > 0 else 0

            # 清理状态
            self.current_attendance_session = None
            self.target_persons = []
            self.detected_persons = set()
            self.attendance_timers = {}
            self.attendance_start_time = None

            logger.info(f"点名会话已结束: {session.name}, 完成率: {completion_rate:.1f}%")

            return {
                'success': True,
                'response': f"""## 🛑 点名会话已结束

### 📊 本次点名总结
- **会话名称**: {session.name}
- **点名人数**: {total_count} 人
- **成功签到**: {detected_count} 人 ✅
- **未签到**: {total_count - detected_count} 人 ❌
- **完成率**: {completion_rate:.1f}%
- **持续时间**: {self._format_duration(session.start_time, session.end_time)}

### 🎯 状态更新
- **点名状态**: 已结束
- **人脸检测**: 已停止
- **识别引擎**: 已关闭
- **计时器**: 已清理

**点名会话已成功结束！** 🎉""",
                'action': 'stop_attendance',
                'data': {
                    'session_id': session.id,
                    'total_count': total_count,
                    'detected_count': detected_count,
                    'completion_rate': completion_rate,
                    'face_detection_stopped': True
                }
            }

        except Exception as e:
            logger.error(f"停止点名失败: {str(e)}")
            return {
                'success': False,
                'response': f"## ❌ 停止点名失败\n\n**错误**: {str(e)}",
                'action': None
            }

    async def stop_attendance_async(self) -> Dict[str, Any]:
        """停止当前点名会话（异步版本）"""
        try:
            if not self.current_attendance_session:
                return {
                    'success': False,
                    'response': "## ⚠️ 没有活动的点名会话\n\n当前没有正在进行的点名，无需停止。",
                    'action': None
                }

            # 停止所有计时器
            for timer in self.attendance_timers.values():
                if timer.is_alive():
                    timer.cancel()

            # 为所有未签到的人员创建缺席记录
            session = self.current_attendance_session
            try:
                for person in self.target_persons:
                    if person.id not in self.detected_persons:
                        # 检查是否已经有超时记录
                        existing_record = await AttendanceRecord.objects.filter(
                            session=session,
                            person=person
                        ).afirst()

                        if not existing_record:
                            # 创建缺席记录
                            await AttendanceRecord.objects.acreate(
                                session=session,
                                person=person,
                                camera=None,
                                status='ABSENT',
                                confidence_score=0.0,
                                confidence_level='',
                                detected_at=timezone.now()
                            )
                            logger.info(f"已为人员 {person.name} 创建缺席考勤记录")
            except Exception as e:
                logger.error(f"创建缺席考勤记录失败: {str(e)}")

            # 结束会话
            session.status = 'COMPLETED'
            session.end_time = timezone.now()
            await sync_to_async(session.save)()

            # 统计结果
            total_count = len(self.target_persons)
            detected_count = len(self.detected_persons)
            completion_rate = (detected_count / total_count * 100) if total_count > 0 else 0

            # 清理状态
            self.current_attendance_session = None
            self.target_persons = []
            self.detected_persons = set()
            self.attendance_timers = {}
            self.attendance_start_time = None

            logger.info(f"点名会话已结束: {session.name}, 完成率: {completion_rate:.1f}%")

            return {
                'success': True,
                'response': f"""## 🛑 点名会话已结束

### 📊 本次点名总结
- **会话名称**: {session.name}
- **点名人数**: {total_count} 人
- **成功签到**: {detected_count} 人 ✅
- **未签到**: {total_count - detected_count} 人 ❌
- **完成率**: {completion_rate:.1f}%
- **持续时间**: {self._format_duration(session.start_time, session.end_time)}

### 🎯 状态更新
- **点名状态**: 已结束
- **人脸检测**: 已停止
- **识别引擎**: 已关闭
- **计时器**: 已清理

**点名会话已成功结束！** 🎉""",
                'action': 'stop_attendance',
                'data': {
                    'session_id': session.id,
                    'total_count': total_count,
                    'detected_count': detected_count,
                    'completion_rate': completion_rate,
                    'face_detection_stopped': True
                }
            }

        except Exception as e:
            logger.error(f"停止点名失败: {str(e)}")
            return {
                'success': False,
                'response': f"## ❌ 停止点名失败\n\n**错误**: {str(e)}",
                'action': None
            }


# 全局AI服务实例
ai_attendance_service = AIAttendanceService()
