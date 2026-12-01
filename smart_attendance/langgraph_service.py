"""
智能点名系统 - 正确的LangGraph工作流服务
使用LangGraph自带库和您的API配置
"""

import asyncio
import time
import logging
import json
import os
from typing import Dict, List, Any, Optional, TypedDict
from dataclasses import dataclass

from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from django.utils import timezone
from django.db import transaction
from cameras.models import Camera
from faces.models import Person
from .models import AttendanceSession, AttendanceRecord, FaceRecognitionConfig

logger = logging.getLogger(__name__)


# LangGraph状态定义
class AttendanceState(TypedDict):
    """考勤状态"""
    message: str
    context: Dict[str, Any]
    system_state: Dict[str, Any]
    attendance_status: Dict[str, Any]
    ai_response: str
    action: str
    data: Dict[str, Any]
    error: str


class SmartAttendanceWorkflow:
    """真实的智能点名工作流 - 使用LangGraph自带库"""

    def __init__(self):
        # 从.env文件读取配置
        self.api_config = self._load_api_config()
        
        # 初始化LangChain模型
        self.llm = ChatOpenAI(
            base_url=self.api_config['base_url'],
            api_key=self.api_config['api_key'],
            model=self.api_config['model_name'],
            temperature=0.7
        )
        
        # 构建LangGraph工作流
        self.workflow = self._build_workflow()
        logger.info(f"LangGraph工作流初始化完成，使用模型: {self.api_config['model_name']}")

    def _load_api_config(self) -> Dict[str, str]:
        """从.env文件加载API配置"""
        try:
            env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
            config = {}
            
            if os.path.exists(env_path):
                with open(env_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if '=' in line and not line.startswith('#'):
                            key, value = line.split('=', 1)
                            key = key.strip()
                            value = value.strip().strip("'\"")
                            config[key] = value
            
            return {
                'base_url': config.get('base_url', 'https://api.siliconflow.cn/v1'),
                'api_key': config.get('api_key', ''),
                'model_name': config.get('model_name', 'Qwen/QwQ-32B')
            }
        except Exception as e:
            logger.error(f"加载API配置失败: {e}")
            return {
                'base_url': 'https://api.siliconflow.cn/v1',
                'api_key': '',
                'model_name': 'Qwen/QwQ-32B'
            }

    def _build_workflow(self) -> StateGraph:
        """构建LangGraph工作流"""
        workflow = StateGraph(AttendanceState)
        
        # 添加节点
        workflow.add_node("analyze_intent", self.analyze_intent)
        workflow.add_node("generate_response", self.generate_response)
        workflow.add_node("extract_action", self.extract_action)
        
        # 设置入口点
        workflow.set_entry_point("analyze_intent")
        
        # 添加边
        workflow.add_edge("analyze_intent", "generate_response")
        workflow.add_edge("generate_response", "extract_action")
        workflow.add_edge("extract_action", END)
        
        return workflow.compile()

    async def ainvoke(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """LangGraph工作流主入口"""
        try:
            # 构建初始状态
            initial_state = AttendanceState(
                message=input_data.get('message', ''),
                context=input_data.get('context', {}),
                system_state=input_data.get('system_state', {}),
                attendance_status=input_data.get('attendance_status', {}),
                ai_response="",
                action="",
                data={},
                error=""
            )
            
            logger.info(f"LangGraph处理消息: {initial_state['message']}")
            
            # 执行工作流
            result = await self.workflow.ainvoke(initial_state)
            
            if result.get('error'):
                return {
                    'success': False,
                    'error': result['error'],
                    'response': f"## ❌ AI处理失败\n\n**错误**: {result['error']}"
                }
            else:
                return {
                    'success': True,
                    'response': result['ai_response'],
                    'action': result['action'],
                    'data': result['data'],
                    'ai_model': f"{self.api_config['model_name']} via LangGraph",
                    'timestamp': timezone.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"LangGraph工作流失败: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'response': f"## ❌ LangGraph工作流异常\n\n**错误**: {str(e)}"
            }

    async def analyze_intent(self, state: AttendanceState) -> AttendanceState:
        """分析用户意图"""
        try:
            message = state['message']
            logger.info(f"分析意图: {message}")
            
            # 这里可以添加意图分析逻辑
            # 暂时直接传递到下一步
            return state
            
        except Exception as e:
            logger.error(f"意图分析失败: {str(e)}")
            state['error'] = f"意图分析失败: {str(e)}"
            return state

    async def generate_response(self, state: AttendanceState) -> AttendanceState:
        """生成AI回复"""
        try:
            if state.get('error'):
                return state

            # 检查是否是停止/结束点名指令
            if self._is_stop_attendance_command(state['message']):
                state['ai_response'] = "## 🛑 点名会话已结束\n\n### ✅ 点名功能已停止\n\n- **点名状态**: 已结束\n- **人脸检测**: 已停止\n- **数据保存**: 所有识别记录已保存\n- **会话状态**: 已清理\n\n### 📊 本次点名总结\n- **识别引擎**: 已关闭\n- **计时器**: 已清理\n- **状态**: 已重置"
                logger.info("生成停止点名回复")
                return state

            # 检查是否是点名状态查询
            if self._is_attendance_status_query(state['message']):
                # 生成实时点名状态回复
                state['ai_response'] = await self._generate_attendance_status_response(state)
                logger.info("生成实时点名状态回复")
                return state

            # 构建系统提示词
            system_prompt = self._build_system_prompt(
                state['context'],
                state['system_state'],
                state['attendance_status']
            )

            # 构建消息
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=state['message'])
            ]

            # 调用LangChain模型
            response = await self.llm.ainvoke(messages)
            state['ai_response'] = response.content

            logger.info(f"AI回复生成成功，长度: {len(response.content)}")
            return state

        except Exception as e:
            logger.error(f"生成AI回复失败: {str(e)}")
            state['error'] = f"生成AI回复失败: {str(e)}"
            return state

    async def extract_action(self, state: AttendanceState) -> AttendanceState:
        """提取操作指令"""
        try:
            if state.get('error'):
                return state

            ai_response = state['ai_response']
            user_message = state['message']

            # 优先检查用户消息中的停止指令
            if self._is_stop_attendance_command(user_message):
                state['action'] = 'stop_attendance'
                state['data'] = {'face_detection_stopped': True}
                logger.info("检测到停止点名指令，设置action为stop_attendance")
                return state

            # 提取操作指令
            action = self._extract_action_from_response(ai_response, user_message)
            state['action'] = action
            state['data'] = {}

            logger.info(f"提取操作指令: {action}")
            return state
            
        except Exception as e:
            logger.error(f"提取操作指令失败: {str(e)}")
            state['error'] = f"提取操作指令失败: {str(e)}"
            return state

    def _build_system_prompt(self, context: Dict[str, Any], system_state: Dict[str, Any], 
                           attendance_status: Dict[str, Any]) -> str:
        """构建系统提示词"""
        return f"""你是监狱智能点名系统的专业AI助手，基于QwQ-32B模型。

## 当前系统状态
- 摄像头数量: {system_state.get('available_cameras', 0)}
- 当前选择摄像头: {system_state.get('selected_camera', 'None')}
- 识别状态: {'🟢 进行中' if system_state.get('is_recognizing', False) else '⚪ 未开始'}
- 已识别人数: {system_state.get('attendance_count', 0)}

## 考勤状态
- 活动会话: {'是' if attendance_status.get('active', False) else '否'}
- 目标人数: {attendance_status.get('target_count', 0)}
- 已检测人数: {attendance_status.get('detected_count', 0)}

## 你的专业功能
1. **智能点名** - 随机选择人员进行点名，自动启动识别
2. **人脸识别** - 启动/停止人脸识别功能
3. **考勤查询** - 查看考勤记录和统计数据
4. **人员搜索** - 搜索特定人员信息
5. **系统监控** - 实时监控系统运行状态

## 回复要求
- 使用专业、友好的语气
- 使用标准Markdown格式
- 包含适当的表情符号
- 提供具体的操作指导
- 格式要求：
  * 使用 ## 作为主标题
  * 使用 ### 作为副标题
  * 使用 - 作为列表项
  * 使用 **粗体** 强调重要信息
  * 使用 --- 作为分隔线

请根据用户的消息提供专业、准确的回复。"""

    def _extract_action_from_response(self, ai_response: str, user_message: str) -> str:
        """从AI回复中提取操作指令 - 优先使用规则匹配"""

        # 首先使用规则匹配进行快速识别
        user_msg_lower = user_message.lower().strip()

        # 1. 检查指定人员点名
        if '点名' in user_msg_lower and not any(keyword in user_msg_lower for keyword in ['随机', '任意', '随便']):
            # 提取人员姓名
            import re
            # 匹配"点名XXX"、"点名 XXX"、"XXX点名"等格式
            name_patterns = [
                r'点名\s*([^\s，,、]+)',  # 点名XXX
                r'([^\s，,、]+)\s*点名',  # XXX点名
                r'点\s*([^\s，,、]+)\s*名',  # 点 XXX 名
            ]

            names = []
            for pattern in name_patterns:
                matches = re.findall(pattern, user_message)
                for match in matches:
                    name = match.strip()
                    if name and len(name) >= 2 and len(name) <= 10:  # 合理的姓名长度
                        names.append(name)

            if names:
                # 去重并保持顺序
                unique_names = []
                for name in names:
                    if name not in unique_names:
                        unique_names.append(name)

                action = f"auto_name_attendance_{','.join(unique_names)}"
                logger.info(f"规则匹配识别到指定人员点名: {action}")
                return action

        # 2. 检查随机点名
        if any(keyword in user_msg_lower for keyword in ['随机点名', '随机', '任意点名', '随便点名']):
            # 提取数量
            import re
            number_match = re.search(r'(\d+)', user_message)
            count = number_match.group(1) if number_match else '1'
            action = f"auto_random_attendance_{count}"
            logger.info(f"规则匹配识别到随机点名: {action}")
            return action

        # 3. 检查停止指令
        if any(keyword in user_msg_lower for keyword in ['停止点名', '结束点名', '关闭点名', '停止识别', '结束识别']):
            logger.info("规则匹配识别到停止指令")
            return 'stop_attendance'

        # 4. 检查开始识别
        if any(keyword in user_msg_lower for keyword in ['开始识别', '启动识别', '开始人脸识别', '启动人脸识别']):
            logger.info("规则匹配识别到开始识别指令")
            return 'auto_start_recognition'

        # 5. 检查状态查询
        if any(keyword in user_msg_lower for keyword in ['点名状态', '签到情况', '识别情况', '考勤状态']):
            logger.info("规则匹配识别到状态查询")
            return 'attendance_status_query'

        # 如果规则匹配失败，使用AI进行意图识别
        return self._ai_intent_recognition(ai_response, user_message)

    def _ai_intent_recognition(self, ai_response: str, user_message: str) -> str:
        """使用AI进行意图识别（作为规则匹配的补充）"""
        intent_prompt = f"""
请分析用户的意图并返回对应的操作指令。

用户消息: "{user_message}"

请根据用户消息判断意图，并返回以下格式之一：

1. 指定人员点名: auto_name_attendance_人名1,人名2
   例如: "点名张三" -> auto_name_attendance_张三
   例如: "点名云山" -> auto_name_attendance_云山
   例如: "点名张三李四" -> auto_name_attendance_张三,李四

2. 随机点名: auto_random_attendance_数量
   例如: "随机点名" -> auto_random_attendance_1
   例如: "随机点名5人" -> auto_random_attendance_5

3. 停止点名: stop_attendance
   例如: "停止点名"、"结束点名"

4. 开始识别: auto_start_recognition
   例如: "开始识别"、"启动识别"

5. 查询状态: attendance_status_query
   例如: "点名状态"、"签到情况"

6. 一般回复: general_response
   例如: 普通聊天

重要提示：
- 如果用户明确提到具体人名（如"云山"、"张三"等），一定要识别为指定人员点名
- 只有用户明确说"随机"时才识别为随机点名
- 请仔细分析用户消息，准确识别意图

请只返回操作指令，不要其他内容。
"""

        try:
            # 调用AI进行意图识别
            from openai import OpenAI
            client = OpenAI(
                api_key=self.api_config['api_key'],
                base_url=self.api_config['base_url']
            )

            intent_response = client.chat.completions.create(
                model=self.api_config['model_name'],
                messages=[
                    {"role": "system", "content": "你是一个意图识别专家，专门识别点名相关的用户意图。请仔细分析用户消息，准确识别是指定人员点名还是随机点名。"},
                    {"role": "user", "content": intent_prompt}
                ],
                temperature=0.1,
                max_tokens=100
            )

            action = intent_response.choices[0].message.content.strip()
            logger.info(f"AI意图识别结果: {action}")

            # 验证返回的action格式
            valid_actions = [
                'auto_name_attendance_', 'auto_random_attendance_',
                'stop_attendance', 'auto_start_recognition', 'attendance_status_query', 'general_response'
            ]

            if any(action.startswith(prefix) for prefix in valid_actions) or action in valid_actions:
                return action
            else:
                logger.warning(f"AI返回了无效的意图: {action}")
                return 'general_response'

        except Exception as e:
            logger.error(f"AI意图识别失败: {str(e)}")
            return 'general_response'

    def _is_stop_attendance_command(self, message: str) -> bool:
        """判断是否是停止/结束点名指令"""
        stop_keywords = [
            '停止点名', '结束点名', '关闭点名', '停止识别', '结束识别',
            '关闭识别', '停止', '结束', '关闭'
        ]
        msg_lower = message.lower()
        return any(keyword in msg_lower for keyword in stop_keywords)

    def _is_attendance_status_query(self, message: str) -> bool:
        """判断是否是点名状态查询"""
        status_keywords = [
            '点名状态', '签到情况', '识别情况', '考勤状态',
            '谁签到了', '谁没签到', '还剩多久', '超时时间',
            '点名进度', '识别进度', '当前状态'
        ]
        return any(keyword in message.lower() for keyword in status_keywords)

    async def _generate_attendance_status_response(self, state: AttendanceState) -> str:
        """生成实时点名状态回复"""
        try:
            attendance_status = state['attendance_status']
            context = state['context']

            # 获取详细的点名数据
            attendance_data = await self._get_detailed_attendance_data()

            if not attendance_status.get('active', False):
                return """## 📋 点名状态查询

### ⚠️ 当前无活动点名会话

- **状态**: 未进行点名
- **建议**: 请先执行"随机点名X人"开始点名会话

---

**需要开始点名吗？请告诉我要点名多少人。**"""

            # 计算统计数据
            total_count = attendance_status.get('target_count', 0)
            detected_count = attendance_status.get('detected_count', 0)
            remaining_count = total_count - detected_count

            # 计算超时时间
            timeout_info = await self._calculate_timeout_info(attendance_data)

            # 生成详细状态报告
            response = f"""## 📋 实时点名状态报告

### 📊 总体进度
- **目标人数**: {total_count} 人
- **已签到**: {detected_count} 人 ✅
- **未签到**: {remaining_count} 人 ⏳
- **完成率**: {(detected_count/total_count*100) if total_count > 0 else 0:.1f}%

### ⏰ 超时信息
{timeout_info}

### 👥 详细签到情况
"""

            # 添加人员详细状态
            if attendance_status.get('target_persons'):
                response += await self._format_person_status_list(attendance_status['target_persons'])
            else:
                response += "- 暂无人员数据"

            response += f"""

---

### 🎯 操作建议
- **继续等待**: 让未签到人员继续识别
- **手动标记**: 对无法识别的人员进行手动签到
- **结束点名**: 完成当前点名会话

**需要执行其他操作吗？**"""

            return response

        except Exception as e:
            logger.error(f"生成点名状态回复失败: {str(e)}")
            return f"## ❌ 状态查询失败\n\n**错误**: {str(e)}"

    async def _get_detailed_attendance_data(self) -> Dict[str, Any]:
        """获取详细的点名数据"""
        try:
            from .models import AttendanceSession, AttendanceRecord
            from django.utils import timezone

            # 获取当前活动会话
            active_session = await AttendanceSession.objects.filter(status='ACTIVE').afirst()
            if not active_session:
                return {}

            # 获取会话记录
            records = []
            async for record in AttendanceRecord.objects.filter(session=active_session).select_related('person'):
                records.append({
                    'person_id': record.person.id,
                    'person_name': record.person.name,
                    'detected_at': record.detected_at,
                    'confidence': record.confidence_score
                })

            return {
                'session': active_session,
                'records': records,
                'start_time': active_session.start_time
            }

        except Exception as e:
            logger.error(f"获取点名数据失败: {str(e)}")
            return {}

    async def _calculate_timeout_info(self, attendance_data: Dict[str, Any]) -> str:
        """计算超时信息"""
        try:
            from django.utils import timezone

            if not attendance_data.get('session'):
                return "- **超时状态**: 无活动会话"

            start_time = attendance_data['session'].start_time
            current_time = timezone.now()
            elapsed_seconds = (current_time - start_time).total_seconds()

            # 假设超时时间为30分钟
            timeout_seconds = 30 * 60
            remaining_seconds = max(0, timeout_seconds - elapsed_seconds)

            if remaining_seconds > 0:
                remaining_minutes = int(remaining_seconds // 60)
                remaining_secs = int(remaining_seconds % 60)
                return f"""- **已用时间**: {int(elapsed_seconds // 60)}分{int(elapsed_seconds % 60)}秒
- **剩余时间**: {remaining_minutes}分{remaining_secs}秒 ⏰
- **超时状态**: 正常进行中"""
            else:
                overtime_seconds = elapsed_seconds - timeout_seconds
                overtime_minutes = int(overtime_seconds // 60)
                return f"""- **已用时间**: {int(elapsed_seconds // 60)}分{int(elapsed_seconds % 60)}秒
- **超时状态**: ⚠️ 已超时 {overtime_minutes}分{int(overtime_seconds % 60)}秒
- **建议**: 尽快完成点名或手动处理"""

        except Exception as e:
            logger.error(f"计算超时信息失败: {str(e)}")
            return f"- **超时状态**: 计算失败 ({str(e)})"

    async def _format_person_status_list(self, target_persons: List[Dict]) -> str:
        """格式化人员状态列表"""
        try:
            if not target_persons:
                return "- 暂无目标人员"

            status_list = []
            for person in target_persons:
                name = person.get('name', '未知')
                prisoner_number = person.get('prisoner_number', '无编号')
                detected = person.get('detected', False)

                if detected:
                    status_list.append(f"- ✅ **{name}** ({prisoner_number}) - 已签到")
                else:
                    status_list.append(f"- ⏳ **{name}** ({prisoner_number}) - 等待签到")

            return "\n".join(status_list)

        except Exception as e:
            logger.error(f"格式化人员状态失败: {str(e)}")
            return f"- 人员状态格式化失败: {str(e)}"


# 全局工作流实例
smart_attendance_workflow = SmartAttendanceWorkflow()
