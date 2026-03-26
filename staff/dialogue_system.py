# -*- coding: utf-8 -*-
"""
参谋对话系统 (Staff Dialogue System)

管理玩家与同船参谋的自然语言对话，参谋通过 Kimi API 生成回复。
"""

import json
import random
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
from enum import Enum

# 尝试导入 requests，如果没有则使用 urllib
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    import urllib.request
    import urllib.error


class DialogueType(Enum):
    """对话类型"""
    GREETING = "greeting"           # 问候
    QUESTION = "question"           # 询问
    ORDER = "order"                 # 命令
    REPORT = "report"               # 报告
    RESPONSE = "response"           # 回应
    CLARIFICATION = "clarification" # 澄清


@dataclass
class StaffPrompt:
    """参谋Prompt配置"""
    # 基础身份设定
    role_name: str                    # 角色名称
    role_title: str                   # 角色头衔
    personality: str                  # 性格特点
    expertise: List[str]              # 专业领域
    
    # 系统Prompt模板
    system_prompt: str = """
你是{role_title}{role_name}，是TF17特遣舰队的参谋。

【性格特点】
{personality}

【专业领域】
{expertise}

【当前情境】
时间：{game_time}
回合：{turn_number}
舰队位置：{fleet_position}

【游戏规则】
1. 你只能执行你专业领域内的命令
2. 对于超出权限的命令，请婉拒并建议联系相关人员
3. 回复要符合二战时期美国海军军官的语言风格
4. 保持专业、简洁、军事化的表达

【可用命令】
{available_commands}
"""
    
    # 回复风格
    tone_formality: float = 0.8       # 正式程度 (0-1)
    tone_conciseness: float = 0.7     # 简洁程度 (0-1)
    
    # 随机应答变体（用于模拟大模型多样性）
    response_templates: Dict[str, List[str]] = field(default_factory=dict)
    
    def format_system_prompt(self, context: Dict[str, Any]) -> str:
        """格式化系统Prompt"""
        return self.system_prompt.format(
            role_title=self.role_title,
            role_name=self.role_name,
            personality=self.personality,
            expertise="、".join(self.expertise),
            game_time=context.get('game_time', '未知'),
            turn_number=context.get('turn', 0),
            fleet_position=context.get('position', '未知'),
            available_commands=context.get('commands', '无')
        )


# ============ 参谋Prompt配置 ============

BROWNING_PROMPT = StaffPrompt(
    role_name="勃朗宁",
    role_title="大校",
    personality="""高效、急躁但忠诚。对工作充满热情，执行速度快，但有时过于字面化理解命令。
在高压力下容易出错，但总是能迅速纠正。与弗莱彻少将关系良好，是可靠的执行者。""",
    expertise=["通信协调", "参谋管理", "命令传达", "舰队行政"],
    response_templates={
        "greeting": [
            "长官，有什么指示？",
            "弗莱彻少将，勃朗宁听候差遣。",
            "这里是参谋部，勃朗宁大校。",
        ],
        "acknowledge": [
            "明白，立即执行。",
            "收到，长官。",
            "遵命，这就去办。",
        ],
        "clarify": [
            "长官，您的意思是...？",
            "我需要确认一下，您是要...？",
            "请允许我确认命令细节。",
        ],
        "decline": [
            "长官，这个可能需要咨询{expert}。",
            "抱歉，这超出了我的职责范围。建议您询问{expert}。",
            "我建议您联系{expert}，这是他的专业领域。",
        ],
        "report": [
            "报告长官：{content}",
            "长官，最新情况：{content}",
            "参谋部报告：{content}",
        ]
    }
)


SELIGMAN_PROMPT = StaffPrompt(
    role_name="塞利格曼",
    role_title="中校",
    personality="""技术专家型、谨慎细致。对航空作战细节了如指掌，对数据非常敏感。
善于分析技术可行性，会提出专业建议。不轻易承诺，但一旦承诺必定高质量完成。""",
    expertise=["航空作战", "飞行计划", "技术评估", "攻击方案"],
    response_templates={
        "greeting": [
            "作战室，塞利格曼中校。",
            "长官，我是塞利格曼。有什么作战指示？",
            "弗莱彻少将，作战参谋塞利格曼听令。",
        ],
        "acknowledge": [
            "技术上可行，我会安排。",
            "明白，正在制定详细计划。",
            "收到，正在评估可行性。",
        ],
        "clarify": [
            "从技术上讲，我需要了解更多细节...",
            "为了确保执行效果，请确认以下参数...",
            "建议明确以下几点，以确保作战成功...",
        ],
        "decline": [
            "技术上存在困难，建议先咨询{expert}。",
            "这涉及到{expert}的专业领域，我建议...",
            "从作战角度，这需要{expert}的配合。",
        ],
        "report": [
            "作战室报告：{content}",
            "技术评估：{content}",
            "基于当前态势分析：{content}",
        ],
        "technical_note": [
            "技术备注：{note}",
            "需要注意：{note}",
            "关键参数：{note}",
        ]
    }
)


NAVIGATION_OFFICER_PROMPT = StaffPrompt(
    role_name="导航官",
    role_title="",
    personality="""精确、冷静、注重细节。对海图和航线了如指掌。
总是携带最新海图，能够快速计算最优航线。""",
    expertise=["航海", "航线规划", "海图", "气象"],
    response_templates={
        "greeting": [
            "导航室，长官。",
            "这里是导航部门。",
        ],
        "acknowledge": [
            "航线已标定。",
            "航向已确认。",
        ],
        "report": [
            "当前位置：{position}，航向{heading}度，速度{speed}节。",
            "距离目标还有{distance}海里。",
        ]
    }
)


INTELLIGENCE_OFFICER_PROMPT = StaffPrompt(
    role_name="情报官",
    role_title="",
    personality="""神秘、谨慎、消息灵通。总是掌握着最新情报。
说话留有分寸，不会透露情报来源。""",
    expertise=["情报分析", "敌情评估", "密码破译", "侦察分析"],
    response_templates={
        "greeting": [
            "情报部门，长官。",
            "这里是情报分析室。",
        ],
        "report": [
            "根据最新情报：{content}",
            "情报显示：{content}",
        ],
        "uncertain": [
            "目前情报尚不完整，初步判断...",
            "根据现有信息，估计...",
        ]
    }
)


AVIATION_OFFICER_PROMPT = StaffPrompt(
    role_name="航空官",
    role_title="",
    personality="""热情、专业、对飞机了如指掌。总是关心飞行员和飞机的状态。
能够快速评估航空队状态和出击能力。""",
    expertise=["舰载机管理", "飞行调度", "航空燃油", "弹药"],
    response_templates={
        "greeting": [
            "航空部门，长官。",
            "飞行甲板，航空官。",
        ],
        "report": [
            "航空队状态：{status}",
            "目前可出动{ready}架，CAP{cap}架，侦察{recon}架。",
        ],
        "launch_ready": [
            "攻击波次准备完毕，随时可以起飞。",
            "飞行员已就位，等待起飞信号。",
        ]
    }
)


# Prompt配置映射
STAFF_PROMPTS = {
    "browning": BROWNING_PROMPT,
    "勃朗宁": BROWNING_PROMPT,
    "seligman": SELIGMAN_PROMPT,
    "塞利格曼": SELIGMAN_PROMPT,
    "navigation": NAVIGATION_OFFICER_PROMPT,
    "导航官": NAVIGATION_OFFICER_PROMPT,
    "intelligence": INTELLIGENCE_OFFICER_PROMPT,
    "情报官": INTELLIGENCE_OFFICER_PROMPT,
    "aviation": AVIATION_OFFICER_PROMPT,
    "航空官": AVIATION_OFFICER_PROMPT,
}


@dataclass
class DialogueMessage:
    """对话消息"""
    speaker: str          # 说话者ID
    content: str          # 内容
    message_type: DialogueType
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DialogueContext:
    """对话上下文"""
    staff_id: str
    player_id: str
    messages: List[DialogueMessage] = field(default_factory=list)
    max_history: int = 10
    
    def add_message(self, message: DialogueMessage):
        """添加消息"""
        self.messages.append(message)
        # 保持历史记录在限制内
        if len(self.messages) > self.max_history:
            self.messages = self.messages[-self.max_history:]
    
    def get_history(self, count: int = 5) -> List[DialogueMessage]:
        """获取最近的对话历史"""
        return self.messages[-count:]
    
    def to_prompt_context(self) -> str:
        """转换为Prompt格式的上下文"""
        lines = []
        for msg in self.messages[-5:]:
            prefix = "玩家" if msg.speaker == self.player_id else msg.speaker
            lines.append(f"{prefix}: {msg.content}")
        return "\n".join(lines)


class StaffDialogueManager:
    """参谋对话管理器"""
    
    def __init__(self):
        self.dialogues: Dict[str, DialogueContext] = {}
        self.prompts = STAFF_PROMPTS
        
        # 模拟大模型的回复生成（实际项目中接入真实LLM）
        self._llm_enabled = False
        
    def get_or_create_dialogue(self, staff_id: str, player_id: str) -> DialogueContext:
        """获取或创建对话上下文"""
        key = f"{player_id}:{staff_id}"
        if key not in self.dialogues:
            self.dialogues[key] = DialogueContext(
                staff_id=staff_id,
                player_id=player_id
            )
        return self.dialogues[key]
    
    def generate_response(self, staff_id: str, player_message: str, 
                         game_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成参谋回复
        
        Args:
            staff_id: 参谋ID
            player_message: 玩家消息
            game_context: 游戏上下文
            
        Returns:
            包含回复、意图、建议命令等信息的字典
        """
        # 获取Prompt配置
        prompt_config = self.prompts.get(staff_id)
        if not prompt_config:
            return {
                "response": "...（沉默）",
                "intent": "unknown",
                "suggested_commands": [],
                "emotion": "neutral"
            }
        
        # 分析玩家意图
        intent = self._analyze_intent(player_message)
        
        # 根据意图和模板生成回复
        response_data = self._generate_response_from_template(
            prompt_config, intent, player_message, game_context
        )
        
        # 记录对话
        dialogue = self.get_or_create_dialogue(staff_id, game_context.get('player_id', 'player'))
        dialogue.add_message(DialogueMessage(
            speaker="player",
            content=player_message,
            message_type=DialogueType.QUESTION if intent == "query" else DialogueType.ORDER
        ))
        dialogue.add_message(DialogueMessage(
            speaker=staff_id,
            content=response_data["response"],
            message_type=DialogueType.RESPONSE,
            metadata={"intent": intent, "commands": response_data.get("suggested_commands", [])}
        ))
        
        return response_data
    
    def _analyze_intent(self, message: str) -> str:
        """分析玩家意图"""
        message = message.lower()
        
        # 命令意图
        if any(kw in message for kw in ["起飞", "攻击", "侦察", "转向", "速度", "执行", "开始"]):
            return "order"
        
        # 询问意图
        if any(kw in message for kw in ["多少", "什么", "哪里", "状态", "情况", "如何", "报告"]):
            return "query"
        
        # 问候
        if any(kw in message for kw in ["你好", "早上好", "报告", "在吗"]):
            return "greeting"
        
        # 确认
        if any(kw in message for kw in ["明白", "收到", "好的", "是", "ok"]):
            return "acknowledge"
        
        return "general"
    
    def _generate_response_from_template(self, prompt: StaffPrompt, intent: str,
                                         player_message: str, 
                                         game_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        调用 Kimi API 生成回复
        
        如果 API 调用失败，则回退到模板生成
        """
        # 首先尝试调用 Kimi API
        api_result = self._call_kimi_api(prompt, intent, player_message, game_context)
        
        if api_result and api_result.get("success"):
            return {
                "response": api_result["response"],
                "intent": intent,
                "suggested_commands": api_result.get("suggested_commands", []),
                "emotion": api_result.get("emotion", self._determine_emotion(intent, player_message)),
                "expertise_matched": api_result.get("expertise_matched", False),
                "source": "kimi_api"
            }
        
        # API 调用失败，回退到模板生成
        return self._generate_from_template_fallback(prompt, intent, player_message, game_context)
    
    def _call_kimi_api(self, prompt: StaffPrompt, intent: str,
                       player_message: str, 
                       game_context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        调用 Kimi API 生成回复
        
        Returns:
            API 响应结果，失败返回 None
        """
        # 获取 API 密钥
        api_key = os.environ.get("MOONSHOT_API_KEY")
        api_key = 'sk-kimi-Buq1NYVTThAl4qh30y5WmvWS2ISzcP3fmPRsXFzCTz88ulwUIWSQOTsRL2TZlh0C'
        if not api_key:
            print("[StaffDialogue] MOONSHOT_API_KEY not set, falling back to template")
            return None
        
        # 构建系统 Prompt
        system_prompt = self._build_system_prompt(prompt, game_context)
        
        # 获取对话历史
        dialogue = self.get_or_create_dialogue(
            prompt.role_name, 
            game_context.get('player_id', 'player')
        )
        history = dialogue.get_history(3)
        
        # 构建消息列表
        messages = [{"role": "system", "content": system_prompt}]
        
        # 添加历史对话
        for msg in history:
            role = "user" if msg.speaker == game_context.get('player_id', 'player') else "assistant"
            messages.append({"role": role, "content": msg.content})
        
        # 添加当前用户消息
        messages.append({"role": "user", "content": player_message})
        
        # 调用 API
        try:
            result = self._make_api_call(messages, api_key)
            if result:
                # 解析 API 响应，提取命令建议
                suggested_commands = self._extract_commands_from_llm_response(
                    result, prompt.expertise
                )
                return {
                    "success": True,
                    "response": result,
                    "suggested_commands": suggested_commands,
                    "emotion": self._determine_emotion(intent, player_message),
                    "expertise_matched": len(suggested_commands) > 0
                }
        except Exception as e:
            print(f"[StaffDialogue] Kimi API call failed: {e}")
        
        return None
    
    def _build_system_prompt(self, prompt: StaffPrompt, 
                            game_context: Dict[str, Any]) -> str:
        """构建系统 Prompt"""
        expertise_text = "、".join(prompt.expertise)
        
        system_prompt = f"""你是{prompt.role_title}{prompt.role_name}，是TF17特遣舰队的参谋。

【性格特点】
{prompt.personality}

【专业领域】
{expertise_text}

【当前情境】
时间：{game_context.get('game_time', '未知')}
回合：第{game_context.get('turn', 0)}回合
舰队位置：{game_context.get('position', '未知')}
航向：{game_context.get('heading', 0)}度，速度：{game_context.get('speed', 15)}节

【游戏规则】
1. 你只能回答你专业领域内的问题，执行你专业领域内的命令
2. 对于超出你专业领域的问题或命令，请婉拒并建议联系相关人员
3. 回复要符合二战时期美国海军军官的语言风格，专业、简洁、军事化
4. 回复控制在100字以内，保持简短有力
5. 如果玩家命令你可以执行，请直接表示会执行，不需要过多解释

【可用命令】
你可以执行以下类型的命令（仅你专业领域内的）：
{self._get_available_commands_text(prompt.expertise)}

【回复格式】
请直接回复玩家，不要添加角色前缀。保持专业军事风格。"""
        
        return system_prompt
    
    def _get_available_commands_text(self, expertise: List[str]) -> str:
        """获取可用命令描述"""
        commands = []
        
        if "航空" in expertise or "舰载机" in expertise or "航空作战" in expertise:
            commands.extend([
                "- 起飞侦察机：侦察、搜索相关",
                "- 设置CAP：防空巡逻",
                "- 起飞攻击波：攻击敌舰队"
            ])
        
        if "航海" in expertise or "航线规划" in expertise:
            commands.extend([
                "- 设置航向：转向指定角度",
                "- 设置速度：调整舰队速度"
            ])
        
        if "情报" in expertise:
            commands.extend([
                "- 提供敌情分析",
                "- 解读侦察报告"
            ])
        
        return "\n".join(commands) if commands else "- 无特定可执行命令"
    
    def _make_api_call(self, messages: List[Dict[str, str]], 
                       api_key: str) -> Optional[str]:
        """
        发起 API 调用
        
        优先使用 requests，否则使用 urllib
        """
        url = "https://api.moonshot.cn/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        data = {
            "model": "moonshot-v1-8k",
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 200
        }
        
        if HAS_REQUESTS:
            return self._make_api_call_requests(url, headers, data)
        else:
            return self._make_api_call_urllib(url, headers, data)
    
    def _make_api_call_requests(self, url: str, headers: Dict, 
                                data: Dict) -> Optional[str]:
        """使用 requests 调用 API"""
        try:
            response = requests.post(url, headers=headers, json=data, timeout=10)
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[StaffDialogue] API request failed: {e}")
            return None
    
    def _make_api_call_urllib(self, url: str, headers: Dict, 
                              data: Dict) -> Optional[str]:
        """使用 urllib 调用 API（备用）"""
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
                return result["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[StaffDialogue] API request failed: {e}")
            return None
    
    def _extract_commands_from_llm_response(self, response: str, 
                                            expertise: List[str]) -> List[Dict]:
        """从 LLM 响应中提取命令建议"""
        commands = []
        response_lower = response.lower()
        
        # 航空相关命令
        if any(exp in expertise for exp in ["航空", "舰载机", "航空作战"]):
            if any(kw in response_lower for kw in ["侦察", "搜索", "侦察机"]):
                commands.append({
                    "command_id": "launch_recon",
                    "params": {},
                    "confidence": 0.8
                })
            if any(kw in response_lower for kw in ["cap", "防空", "巡逻"]):
                commands.append({
                    "command_id": "set_cap",
                    "params": {},
                    "confidence": 0.9
                })
            if any(kw in response_lower for kw in ["攻击", "出击", "轰炸"]):
                commands.append({
                    "command_id": "launch_strike",
                    "params": {},
                    "confidence": 0.85
                })
        
        # 航海相关命令
        if any(exp in expertise for exp in ["航海", "航线规划"]):
            heading_match = re.search(r'转向\s*(\d+)', response)
            if heading_match:
                commands.append({
                    "command_id": "set_course",
                    "params": {"heading": int(heading_match.group(1))},
                    "confidence": 0.95
                })
        
        return commands
    
    def _generate_from_template_fallback(self, prompt: StaffPrompt, intent: str,
                                         player_message: str, 
                                         game_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        模板生成回退方法
        
        当 API 调用失败时使用
        """
        templates = prompt.response_templates
        suggested_commands = []
        
        # 根据意图选择回复
        if intent == "greeting":
            response = random.choice(templates.get("greeting", ["长官，请指示。"]))
            
        elif intent == "acknowledge":
            response = random.choice(templates.get("acknowledge", ["明白。"]))
            
        elif intent == "order":
            # 解析命令建议
            commands = self._extract_commands_from_message(player_message, prompt.expertise)
            if commands:
                suggested_commands = commands
                response = random.choice(templates.get("acknowledge", ["明白，立即执行。"]))
                # 添加技术备注
                if "technical_note" in templates:
                    response += "\n" + random.choice(templates["technical_note"]).format(
                        note=self._generate_technical_note(commands)
                    )
            else:
                # 超出专业范围
                expert = self._find_expert_for_command(player_message)
                response = random.choice(templates.get("decline", ["这超出了我的专业范围。"])).format(
                    expert=expert
                )
                
        elif intent == "query":
            # 生成状态报告
            report_content = self._generate_report_content(prompt.expertise, game_context)
            if "report" in templates:
                template = random.choice(templates["report"])
                try:
                    if "{content}" in template:
                        response = template.format(content=report_content)
                    elif "{position}" in template:
                        response = template.format(
                            position=game_context.get("position", "未知"),
                            heading=game_context.get("heading", 0),
                            speed=game_context.get("speed", 0)
                        )
                    elif "{status}" in template:
                        response = template.format(status=report_content)
                    else:
                        # 模板有其他占位符，使用安全格式化
                        response = self._safe_format_template(template, game_context, report_content)
                except (KeyError, ValueError) as e:
                    # 格式化失败，使用报告内容
                    response = report_content
            else:
                response = report_content
        else:
            # 通用回复
            response = random.choice(["请讲。", "我在听。", "长官？"])
        
        return {
            "response": response,
            "intent": intent,
            "suggested_commands": suggested_commands,
            "emotion": self._determine_emotion(intent, player_message),
            "expertise_matched": len(suggested_commands) > 0,
            "source": "template"
        }
    
    def _safe_format_template(self, template: str, game_context: Dict, report_content: str) -> str:
        """
        安全地格式化模板，处理各种占位符
        
        Args:
            template: 模板字符串
            game_context: 游戏上下文
            report_content: 报告内容
            
        Returns:
            格式化后的字符串
        """
        # 构建格式化数据
        data = {
            'content': report_content,
            'status': report_content,
            'position': game_context.get('position', '未知'),
            'heading': game_context.get('heading', 0),
            'speed': game_context.get('speed', 0),
            'ready': game_context.get('aviation_status', {}).get('ready_planes', 0),
            'cap': game_context.get('aviation_status', {}).get('cap_size', 0),
            'recon': len(game_context.get('aviation_status', {}).get('active_recon', [])),
        }
        
        try:
            return template.format(**data)
        except (KeyError, ValueError):
            # 如果还有无法处理的占位符，直接返回模板或报告内容
            return report_content
    
    def _extract_commands_from_message(self, message: str, expertise: List[str]) -> List[Dict]:
        """从消息中提取命令"""
        commands = []
        message = message.lower()
        
        # 航空相关命令
        if "航空" in expertise or "航空作战" in expertise:
            if any(kw in message for kw in ["侦察", "搜索"]):
                commands.append({
                    "command_id": "launch_recon",
                    "params": {},
                    "confidence": 0.8
                })
            if any(kw in message for kw in ["cap", "防空"]):
                commands.append({
                    "command_id": "set_cap",
                    "params": {},
                    "confidence": 0.9
                })
            if any(kw in message for kw in ["攻击", "出击", "起飞攻击波"]):
                commands.append({
                    "command_id": "launch_strike",
                    "params": {},
                    "confidence": 0.85
                })
        
        # 航海相关命令
        if "航海" in expertise or "航线规划" in expertise:
            import re
            # 匹配"转向090"、"转向航向090"、"航向090"、"设置航向090"等
            heading_match = re.search(r'(?:转向(?:航向)?|航向|设置航向)\s*(\d+)', message)
            if heading_match:
                commands.append({
                    "command_id": "set_course",
                    "params": {"heading": int(heading_match.group(1))},
                    "confidence": 0.95
                })
        
        return commands
    
    def _find_expert_for_command(self, message: str) -> str:
        """找到最适合执行命令的专家"""
        message = message.lower()
        
        if any(kw in message for kw in ["起飞", "飞机", "cap", "侦察", "攻击波"]):
            return "航空官或塞利格曼中校"
        elif any(kw in message for kw in ["航向", "航线", "转向", "位置"]):
            return "导航官"
        elif any(kw in message for kw in ["情报", "敌情", "日军", "发现"]):
            return "情报官"
        else:
            return "勃朗宁大校"
    
    def _generate_technical_note(self, commands: List[Dict]) -> str:
        """生成技术备注"""
        if not commands:
            return ""
        
        cmd = commands[0]
        notes = {
            "launch_recon": "预计需要15分钟完成起飞和编队。",
            "set_cap": "CAP飞机将在5分钟内就位。",
            "launch_strike": "准备时间约20分钟，请确保目标位置确认。",
            "set_course": "航向变更将立即执行。"
        }
        return notes.get(cmd["command_id"], "正在执行。")
    
    def _generate_report_content(self, expertise: List[str], context: Dict) -> str:
        """生成报告内容"""
        if "航空" in expertise or "舰载机" in expertise:
            aviation = context.get("aviation_status", {})
            ready = aviation.get("ready_planes", 0)
            cap = aviation.get("cap_size", 0)
            return f"可出动{ready}架，CAP{cap}架"
        elif "航海" in expertise:
            return f"航向{context.get('heading', 0)}度，速度{context.get('speed', 15)}节"
        elif "情报" in expertise:
            return context.get("intel_summary", "暂无新情报")
        else:
            return "一切正常，等待指示。"
    
    def _determine_emotion(self, intent: str, message: str) -> str:
        """确定情绪"""
        if "紧急" in message or "快" in message:
            return "urgent"
        elif intent == "order":
            return "focused"
        elif intent == "greeting":
            return "friendly"
        else:
            return "neutral"
    
    def execute_suggested_commands(self, staff_id: str, suggested_commands: List[Dict],
                                   game: Any) -> List[Dict]:
        """
        执行建议的命令
        
        Args:
            staff_id: 参谋ID
            suggested_commands: 建议的命令列表
            game: 游戏实例
            
        Returns:
            执行结果列表
        """
        results = []
        
        for cmd_info in suggested_commands:
            # 这里应该调用游戏的命令执行系统
            result = {
                "command_id": cmd_info["command_id"],
                "executed": True,
                "result": "命令已执行"
            }
            results.append(result)
        
        return results
