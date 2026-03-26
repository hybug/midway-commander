# -*- coding: utf-8 -*-
"""
LLM驱动的航海参谋AI v3.0

核心架构：
玩家自然语言 → LLM意图识别 → 参数提取 → 决策分析 → 执行 → 反馈

LLM职责：
1. 意图识别（理解玩家想做什么）
2. 参数提取（航向、速度等数值）
3. 上下文理解（基于对话历史）
4. 决策建议（风险评估、替代方案）
5. 自然语言生成（回复玩家）

本地职责：
1. 调用LLM API
2. 参数验证（范围、边界）
3. 游戏状态修改
4. 结果反馈
"""

import json
import os
import re
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

# 尝试导入 requests
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


class IntentType(Enum):
    """意图类型"""
    COURSE_CHANGE = "course_change"           # 改变航向
    SPEED_CHANGE = "speed_change"             # 改变速度
    POSITION_QUERY = "position_query"         # 查询位置
    ROUTE_PLANNING = "route_planning"         # 航线规划
    CELESTIAL_FIX = "celestial_fix"           # 天文定位
    WEATHER_QUERY = "weather_query"           # 天气查询
    RISK_ASSESSMENT = "risk_assessment"       # 风险评估
    GENERAL_QUERY = "general_query"           # 一般查询
    UNKNOWN = "unknown"                       # 未知


@dataclass
class LLMIntent:
    """LLM识别的意图"""
    intent_type: IntentType
    confidence: float
    parameters: Dict[str, Any] = field(default_factory=dict)
    reasoning: str = ""                       # LLM的理解过程
    needs_clarification: bool = False         # 是否需要澄清
    clarification_question: str = ""          # 澄清问题


@dataclass
class LLMDecision:
    """LLM生成的决策"""
    should_execute: bool                      # 是否应该执行
    execution_parameters: Dict[str, Any]      # 执行参数
    reasoning: List[str]                      # 决策理由
    risks: List[str]                          # 风险评估
    alternatives: List[Dict]                  # 替代方案
    recommendation: str                       # 最终建议
    response_text: str                        # 给玩家的回复


class LLMNavigationOfficer:
    """
    LLM驱动的航海参谋
    
    核心：所有理解、决策、生成都通过LLM完成
    """
    
    def __init__(self, game):
        self.game = game
        self.api_key = os.environ.get("MOONSHOT_API_KEY", 
                                     "sk-kimi-Buq1NYVTThAl4qh30y5WmvWS2ISzcP3fmPRsXFzCTz88ulwUIWSQOTsRL2TZlh0C")
        self.api_url = "https://api.moonshot.cn/v1/chat/completions"
        self.model = "moonshot-v1-8k"
        
        # 身份设定
        self.name = "马克斯韦尔"
        self.rank = "少校"
        self.role = "航海参谋"
        
        # 对话历史（用于上下文理解）
        self.conversation_history: List[Dict] = []
        self.max_history = 5
        
        # 导航系统集成
        from core.historical_navigation import HistoricalNavigationSystem
        self.nav_system = HistoricalNavigationSystem(game)
    
    def process_dialogue(self, player_input: str) -> Dict[str, Any]:
        """
        处理玩家对话 - LLM驱动流程
        
        步骤：
        1. LLM识别意图和提取参数
        2. 参数验证
        3. LLM生成决策分析
        4. 执行命令
        5. 返回结果
        """
        # 第1步：LLM意图识别
        intent = self._llm_recognize_intent(player_input)
        
        if intent.needs_clarification:
            # 需要澄清，返回问题
            return {
                'success': False,
                'message': intent.clarification_question,
                'needs_clarification': True
            }
        
        if intent.confidence < 0.5:
            # 置信度太低
            return {
                'success': False,
                'message': f'长官，我不太确定您的意思。您是想{"调整航向" if "航向" in player_input else "改变速度" if "速度" in player_input else "查询位置"}吗？请明确指示。'
            }
        
        # 第2步：参数验证
        validated_params = self._validate_parameters(intent)
        if not validated_params['valid']:
            return {
                'success': False,
                'message': validated_params['error']
            }
        
        # 第3步：LLM生成决策分析
        decision = self._llm_generate_decision(intent, validated_params['params'])
        
        # 第4步：执行命令
        execution_result = self._execute_command(intent.intent_type, decision.execution_parameters)
        
        # 第5步：记录对话历史
        self._add_to_history(player_input, decision.response_text, intent)
        
        return {
            'success': execution_result['success'],
            'message': decision.response_text,
            'decision': decision,
            'executed': execution_result['executed'],
            'intent': intent
        }
    
    def _llm_recognize_intent(self, player_input: str) -> LLMIntent:
        """
        使用LLM识别意图
        
        Prompt设计：让LLM理解玩家的真实意图，提取参数
        """
        system_prompt = """你是美国海军约克城号航母的航海参谋，负责理解舰长的导航命令。

当前舰队状态：
- 航向：{}度
- 速度：{}节  
- 位置：{}
- 时间：{}

任务：分析舰长的命令，提取：
1. 意图类型（改变航向/改变速度/查询位置/航线规划/其他）
2. 具体参数（航向角度、速度值等）
3. 置信度（0-1）
4. 是否需要澄清

可用意图类型：
- course_change: 改变航向（如"转向90度"）
- speed_change: 改变速度（如"全速前进"、"速度25节"）
- position_query: 查询位置（如"我们在哪"）
- route_planning: 航线规划（如"建议航线"）
- celestial_fix: 天文定位（如"进行观测"）
- weather_query: 天气查询（如"海况如何"）
- general_query: 一般查询

以JSON格式返回：
{{
    "intent_type": "意图类型",
    "confidence": 0.9,
    "parameters": {{
        "heading": 90,  // 如果改变航向
        "speed": 25,    // 如果改变速度
    }},
    "reasoning": "我理解舰长想...",
    "needs_clarification": false,
    "clarification_question": ""
}}""".format(
            self.game.player_fleet.heading,
            self.game.player_fleet.speed,
            self._get_position_description(),
            self.game.game_clock.get_formatted_time()
        )
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": player_input}
        ]
        
        # 添加历史上下文
        for msg in self.conversation_history[-3:]:
            messages.insert(1, {"role": "user", "content": msg['player']})
            messages.insert(2, {"role": "assistant", "content": msg['officer']})
        
        # 调用LLM
        try:
            response = self._call_llm(messages)
            parsed = json.loads(response)
            
            return LLMIntent(
                intent_type=IntentType(parsed.get('intent_type', 'unknown')),
                confidence=parsed.get('confidence', 0.5),
                parameters=parsed.get('parameters', {}),
                reasoning=parsed.get('reasoning', ''),
                needs_clarification=parsed.get('needs_clarification', False),
                clarification_question=parsed.get('clarification_question', '')
            )
        except Exception as e:
            print(f"[LLM Intent Error] {e}")
            # 回退到关键词匹配
            return self._fallback_intent_recognition(player_input)
    
    def _llm_generate_decision(self, intent: LLMIntent, params: Dict) -> LLMDecision:
        """
        使用LLM生成决策分析
        
        让LLM基于当前态势做决策分析
        """
        # 收集当前态势
        situation = self._collect_situation()
        
        system_prompt = f"""你是经验丰富的航海参谋，为舰长提供决策建议。

当前态势：
{situation}

舰长命令：{intent.intent_type.value}
参数：{json.dumps(params, ensure_ascii=False)}

任务：
1. 分析执行此命令的影响
2. 评估风险
3. 提供替代方案
4. 给出最终建议
5. 生成给舰长的回复（专业、简洁、军事化风格，100字以内）

以JSON格式返回：
{{
    "should_execute": true,
    "execution_parameters": {{}},
    "reasoning": ["理由1", "理由2"],
    "risks": ["风险1", "风险2"],
    "alternatives": [{{"action": "替代方案1", "pros": "优点", "cons": "缺点"}}],
    "recommendation": "建议执行，但注意...",
    "response_text": "收到。转向90度。预计..."
}}"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"舰长下令：{intent.reasoning}"}
        ]
        
        try:
            response = self._call_llm(messages)
            parsed = json.loads(response)
            
            return LLMDecision(
                should_execute=parsed.get('should_execute', True),
                execution_parameters=parsed.get('execution_parameters', params),
                reasoning=parsed.get('reasoning', []),
                risks=parsed.get('risks', []),
                alternatives=parsed.get('alternatives', []),
                recommendation=parsed.get('recommendation', ''),
                response_text=parsed.get('response_text', '收到。')
            )
        except Exception as e:
            print(f"[LLM Decision Error] {e}")
            # 回退到本地决策
            return self._fallback_decision(intent, params)
    
    def _validate_parameters(self, intent: LLMIntent) -> Dict:
        """验证LLM提取的参数"""
        params = intent.parameters
        
        if intent.intent_type == IntentType.COURSE_CHANGE:
            heading = params.get('heading')
            if heading is not None:
                # 航向必须在0-360度
                if not (0 <= heading <= 360):
                    return {'valid': False, 'error': f'航向{heading}度超出范围（0-360度）'}
                return {'valid': True, 'params': {'heading': heading}}
            
            # 检查方向词
            direction = params.get('direction')
            if direction:
                direction_map = {
                    '北': 0, '东北': 45, '东': 90, '东南': 135,
                    '南': 180, '西南': 225, '西': 270, '西北': 315
                }
                if direction in direction_map:
                    return {'valid': True, 'params': {'heading': direction_map[direction]}}
            
            return {'valid': False, 'error': '请明确指定航向角度（如"90度"）或方向（如"东北"）'}
        
        elif intent.intent_type == IntentType.SPEED_CHANGE:
            speed = params.get('speed')
            if speed is not None:
                # 速度限制在0-35节
                speed = max(0, min(35, speed))
                return {'valid': True, 'params': {'speed': speed}}
            
            # 检查描述词
            description = params.get('description', '').lower()
            speed_map = {
                'flank': 30, 'full': 30, 'maximum': 30, '全速': 30,
                'cruise': 20, 'standard': 20, '巡航': 20,
                'economy': 15, 'slow': 15, '经济': 15,
                'stop': 0, 'halt': 0, '停止': 0, '停车': 0
            }
            for key, val in speed_map.items():
                if key in description:
                    return {'valid': True, 'params': {'speed': val}}
            
            return {'valid': False, 'error': '请明确指定速度（如"25节"、"全速"、"经济航速"）'}
        
        return {'valid': True, 'params': params}
    
    def _execute_command(self, intent_type: IntentType, params: Dict) -> Dict:
        """执行命令"""
        try:
            if intent_type == IntentType.COURSE_CHANGE:
                heading = params.get('heading')
                if heading is not None:
                    self.game.player_fleet.set_course(heading)
                    return {'success': True, 'executed': True}
            
            elif intent_type == IntentType.SPEED_CHANGE:
                speed = params.get('speed')
                if speed is not None:
                    self.game.player_fleet.set_speed(speed)
                    return {'success': True, 'executed': True}
            
            elif intent_type == IntentType.POSITION_QUERY:
                # 查询不需要修改状态
                return {'success': True, 'executed': False}
            
            return {'success': True, 'executed': False}
        
        except Exception as e:
            return {'success': False, 'executed': False, 'error': str(e)}
    
    def _call_llm(self, messages: List[Dict]) -> str:
        """调用LLM API"""
        if not HAS_REQUESTS:
            raise Exception("requests not available")
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,  # 低温度确保结构化输出稳定
            "max_tokens": 500
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=10
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[LLM API Error] {e}")
            raise
    
    def _collect_situation(self) -> str:
        """收集当前态势"""
        pos = self.nav_system.get_current_position_estimate()
        sea = self.nav_system.current_sea_state
        
        lines = [
            f"- 航向：{self.game.player_fleet.heading}度",
            f"- 速度：{self.game.player_fleet.speed}节",
            f"- 位置精度：±{pos.get('accuracy_nm', '未知')}海里" if pos['status'] == 'estimated' else "- 位置：未知",
        ]
        
        if sea:
            lines.extend([
                f"- 海况：{sea.condition.name}",
                f"- 浪高：{sea.wave_height_ft:.1f}英尺",
                f"- 能见度：{sea.visibility_nm:.1f}海里",
            ])
        
        return "\n".join(lines)
    
    def _get_position_description(self) -> str:
        """获取位置描述"""
        pos = self.nav_system.get_current_position_estimate()
        if pos['status'] == 'estimated':
            return f"精度±{pos['accuracy_nm']:.0f}海里"
        return "未知"
    
    def _add_to_history(self, player: str, officer: str, intent: LLMIntent):
        """添加对话历史"""
        self.conversation_history.append({
            'player': player,
            'officer': officer,
            'intent': intent.intent_type.value,
            'timestamp': datetime.now()
        })
        
        # 限制历史长度
        if len(self.conversation_history) > self.max_history:
            self.conversation_history = self.conversation_history[-self.max_history:]
    
    def _fallback_intent_recognition(self, player_input: str) -> LLMIntent:
        """LLM失败时的回退方案 - 使用关键词匹配"""
        text = player_input.lower()
        
        # 简单的关键词匹配
        if any(kw in text for kw in ['航向', '转向', 'heading']):
            match = re.search(r'(\d{1,3})', text)
            return LLMIntent(
                intent_type=IntentType.COURSE_CHANGE,
                confidence=0.6,
                parameters={'heading': int(match.group(1))} if match else {},
                reasoning="关键词匹配回退"
            )
        
        elif any(kw in text for kw in ['速度', 'speed', '全速']):
            return LLMIntent(
                intent_type=IntentType.SPEED_CHANGE,
                confidence=0.6,
                parameters={},
                reasoning="关键词匹配回退"
            )
        
        elif any(kw in text for kw in ['位置', '在哪里']):
            return LLMIntent(
                intent_type=IntentType.POSITION_QUERY,
                confidence=0.8,
                parameters={}
            )
        
        return LLMIntent(
            intent_type=IntentType.UNKNOWN,
            confidence=0.3,
            parameters={},
            clarification_question="长官，请明确指示。您是想调整航向、改变速度，还是查询位置？"
        )
    
    def _fallback_decision(self, intent: LLMIntent, params: Dict) -> LLMDecision:
        """LLM失败时的回退决策"""
        return LLMDecision(
            should_execute=True,
            execution_parameters=params,
            reasoning=["执行命令"],
            risks=[],
            alternatives=[],
            recommendation="建议执行",
            response_text="收到，立即执行。"
        )
