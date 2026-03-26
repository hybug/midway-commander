# -*- coding: utf-8 -*-
"""
航海参谋AI - 方案A：直接Prompt工程（最简单快速落地）

核心设计：
玩家输入 → 单轮LLM Prompt → JSON意图 → 验证执行 → 反馈

特点：
- 1个API调用完成意图识别
- 简单直接，无复杂架构
- 易于调试和迭代Prompt
"""

import json
import os
import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

# 尝试导入 requests
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


@dataclass
class CommandIntent:
    """命令意图"""
    intent_type: str      # 意图类型
    params: Dict          # 提取的参数
    confidence: float     # 置信度
    response: str         # LLM建议的回复


class SimpleNavigationOfficer:
    """
    简版航海参谋 - 方案A实现
    
    核心：一个Prompt搞定意图识别+参数提取+回复建议
    """
    
    def __init__(self, game):
        self.game = game
        # 从环境变量获取API Key（需要用户设置）
        self.api_key = os.environ.get("MOONSHOT_API_KEY", "")
        if not self.api_key:
            print("[警告] 未设置 MOONSHOT_API_KEY 环境变量，将使用回退模式")
            print("[提示] 设置方法: export MOONSHOT_API_KEY='your-api-key'")
        self.api_url = "https://api.moonshot.cn/v1/chat/completions"
        
        # 系统Prompt - 核心！定义LLM的角色和输出格式
        self.system_prompt = """你是1942年美国海军约克城号航母的航海参谋，负责理解舰长的导航命令。

【当前舰队状态】
- 航向: __HEADING__度
- 速度: __SPEED__节
- 位置精度: ±__ACCURACY__海里
- 时间: __TIME__

【你的任务】
分析舰长的命令，提取意图和参数，给出专业建议。

【输出格式】
必须严格按以下JSON格式输出（不要有任何其他文字）：
{{
    "intent": "意图类型",
    "params": {{"参数名": 值}},
    "confidence": 0.95,
    "response": "给舰长的回复（专业、简洁、军事化，50字以内）"
}}

【意图类型说明】
- course_change: 改变航向（参数: heading=0-360）
- speed_change: 改变速度（参数: speed=0-35或description="全速/巡航/经济/停止"）
- position_query: 查询位置（无参数）
- route_planning: 航线建议（无参数）
- celestial_fix: 天文定位（无参数）
- unknown: 无法理解

【示例】
输入: "转向90度"
输出: {{"intent": "course_change", "params": {{"heading": 90}}, "confidence": 0.95, "response": "收到。转向090度。"}}

输入: "全速前进"
输出: {{"intent": "speed_change", "params": {{"description": "全速"}}, "confidence": 0.95, "response": "收到。全速前进，注意燃油消耗。"}}

输入: "我们在哪"
输出: {{"intent": "position_query", "params": {{}}, "confidence": 0.9, "response": "正在确定位置，建议进行天文观测。"}}"""
    
    def process(self, player_input: str) -> Dict[str, Any]:
        """
        处理玩家命令 - 核心流程
        
        步骤：
        1. 准备Prompt（填充当前状态）
        2. 调用LLM
        3. 解析JSON
        4. 验证参数
        5. 执行命令
        6. 返回结果
        """
        # 1. 准备Prompt
        prompt = self._prepare_prompt()
        
        # 2. 调用LLM识别意图
        try:
            intent = self._call_llm(prompt, player_input)
        except Exception as e:
            print(f"[LLM Error] {e}")
            # LLM失败，回退到关键词匹配
            intent = self._fallback_recognize(player_input)
        
        # 3. 验证参数
        validated = self._validate_params(intent)
        if not validated['valid']:
            return {
                'success': False,
                'message': validated['error'],
                'raw_intent': intent
            }
        
        # 4. 执行命令
        execution = self._execute(intent.intent_type, validated['params'])
        
        # 5. 返回结果
        return {
            'success': execution['success'],
            'message': intent.response if execution['success'] else execution.get('error', '执行失败'),
            'intent_type': intent.intent_type,
            'params': validated['params'],
            'confidence': intent.confidence
        }
    
    def _prepare_prompt(self) -> str:
        """准备Prompt，填充当前状态"""
        # 获取导航精度
        try:
            from core.historical_navigation import HistoricalNavigationSystem
            nav = HistoricalNavigationSystem(self.game)
            pos = nav.get_current_position_estimate()
            accuracy = pos.get('accuracy_nm', '未知') if pos['status'] == 'estimated' else '未知'
        except:
            accuracy = '未知'
        
        # 使用简单字符串替换
        prompt = self.system_prompt
        prompt = prompt.replace('__HEADING__', str(self.game.player_fleet.heading))
        prompt = prompt.replace('__SPEED__', str(self.game.player_fleet.speed))
        prompt = prompt.replace('__ACCURACY__', str(accuracy))
        prompt = prompt.replace('__TIME__', self.game.game_clock.get_formatted_time())
        return prompt
    
    def _call_llm(self, system_prompt: str, user_input: str) -> CommandIntent:
        """调用LLM识别意图 - 支持Mock模式"""
        # 如果没有API Key，使用智能Mock
        if not self.api_key:
            return self._mock_llm_recognize(user_input)
        
        if not HAS_REQUESTS:
            raise Exception("requests not available")
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        data = {
            "model": "moonshot-v1-8k",
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 200
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=5
            )
            response.raise_for_status()
            
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            
            # 解析JSON
            parsed = json.loads(content)
            
            return CommandIntent(
                intent_type=parsed.get('intent', 'unknown'),
                params=parsed.get('params', {}),
                confidence=parsed.get('confidence', 0.5),
                response=parsed.get('response', '收到。')
            )
            
        except Exception as e:
            print(f"[LLM API Error] {e}, 使用Mock模式")
            return self._mock_llm_recognize(user_input)
    
    def _mock_llm_recognize(self, text: str) -> CommandIntent:
        """Mock LLM识别 - 智能模拟LLM响应"""
        text_lower = text.lower()
        
        # 首先检查停止命令（优先级最高，避免被其他匹配拦截）
        if text == '停止' or text == '停车' or text == 'stop' or text == 'halt':
            return CommandIntent(
                intent_type='speed_change',
                params={'speed': 0},
                confidence=0.95,
                response='收到。舰队停止。'
            )
        
        # 航向命令 - 智能提取
        if any(kw in text for kw in ['航向', '转向', 'heading', 'course', '转']):
            # 尝试提取数字
            match = re.search(r'(\d{1,3})', text)
            if match:
                heading = int(match.group(1))
                return CommandIntent(
                    intent_type='course_change',
                    params={'heading': heading},
                    confidence=0.95,
                    response=f'收到。转向{heading:03d}度。'
                )
            # 方向词
            direction_map = {
                '东北': 45, '东': 90, '东南': 135, '南': 180,
                '西南': 225, '西': 270, '西北': 315, '北': 0
            }
            for dir_name, deg in direction_map.items():
                if dir_name in text:
                    return CommandIntent(
                        intent_type='course_change',
                        params={'heading': deg},
                        confidence=0.9,
                        response=f'收到。转向{dir_name}（{deg}度）。'
                    )
        
        # 速度命令 - 智能提取
        if any(kw in text_lower for kw in ['速度', 'speed', '航速', '加快', '减速', '前进', '开']):
            # 数字速度
            match = re.search(r'(\d{1,2})', text)
            if match:
                speed = int(match.group(1))
                return CommandIntent(
                    intent_type='speed_change',
                    params={'speed': speed},
                    confidence=0.95,
                    response=f'收到。速度调整至{speed}节。'
                )
            # 描述性速度
            if any(kw in text for kw in ['全速', 'flank', 'maximum']):
                return CommandIntent(
                    intent_type='speed_change',
                    params={'speed': 30},
                    confidence=0.95,
                    response='收到。全速前进，注意燃油消耗！'
                )
            if any(kw in text for kw in ['巡航', 'cruise']):
                return CommandIntent(
                    intent_type='speed_change',
                    params={'speed': 20},
                    confidence=0.9,
                    response='收到。巡航速度20节。'
                )
            if any(kw in text for kw in ['经济', 'economy', '省油']):
                return CommandIntent(
                    intent_type='speed_change',
                    params={'speed': 15},
                    confidence=0.9,
                    response='收到。经济航速15节，节省燃油。'
                )
            if any(kw in text for kw in ['停止', '停车', 'stop', 'halt', '停']):
                return CommandIntent(
                    intent_type='speed_change',
                    params={'speed': 0},
                    confidence=0.95,
                    response='收到。舰队停止。'
                )
        
        # 位置查询
        if any(kw in text for kw in ['位置', '在哪', '坐标', '定位', '方位']):
            return CommandIntent(
                intent_type='position_query',
                params={},
                confidence=0.9,
                response='正在查询当前位置...'
            )
        
        # 航线建议
        if any(kw in text for kw in ['航线', '路线', '怎么走', '建议', '推荐']):
            return CommandIntent(
                intent_type='route_planning',
                params={},
                confidence=0.85,
                response='建议采取迂回航线，避开可能的敌军位置。'
            )
        
        # 默认 - 无法理解
        return CommandIntent(
            intent_type='unknown',
            params={},
            confidence=0.3,
            response='长官，请明确指示航向、速度或查询位置。'
        )
    
    def _validate_params(self, intent: CommandIntent) -> Dict:
        """验证LLM提取的参数"""
        params = intent.params
        
        if intent.intent_type == 'course_change':
            heading = params.get('heading')
            
            # 如果没有数字，但有描述，尝试解析
            if heading is None:
                description = params.get('description', '')
                direction_map = {
                    '北': 0, '东北': 45, '东': 90, '东南': 135,
                    '南': 180, '西南': 225, '西': 270, '西北': 315
                }
                for dir_name, deg in direction_map.items():
                    if dir_name in description or dir_name in intent.response:
                        heading = deg
                        break
            
            if heading is None:
                return {'valid': False, 'error': '无法识别目标航向'}
            
            # 范围检查
            if not (0 <= heading <= 360):
                return {'valid': False, 'error': f'航向{heading}度超出范围（0-360度）'}
            
            return {'valid': True, 'params': {'heading': heading}}
        
        elif intent.intent_type == 'speed_change':
            speed = params.get('speed')
            description = params.get('description', '')
            
            # 如果有数字，直接使用
            if speed is not None:
                speed = max(0, min(35, speed))  # 限制范围
                return {'valid': True, 'params': {'speed': speed}}
            
            # 解析描述词
            desc_lower = description.lower()
            if any(kw in desc_lower for kw in ['flank', 'full', 'maximum', '全速']):
                return {'valid': True, 'params': {'speed': 30}}
            elif any(kw in desc_lower for kw in ['cruise', 'standard', '巡航']):
                return {'valid': True, 'params': {'speed': 20}}
            elif any(kw in desc_lower for kw in ['economy', 'slow', '经济']):
                return {'valid': True, 'params': {'speed': 15}}
            elif any(kw in desc_lower for kw in ['stop', 'halt', '停止', '停车']):
                return {'valid': True, 'params': {'speed': 0}}
            
            return {'valid': False, 'error': '无法识别目标速度'}
        
        # 查询类命令不需要参数验证
        elif intent.intent_type in ['position_query', 'route_planning', 'celestial_fix']:
            return {'valid': True, 'params': {}}
        
        return {'valid': True, 'params': params}
    
    def _execute(self, intent_type: str, params: Dict) -> Dict:
        """执行命令"""
        try:
            if intent_type == 'course_change':
                heading = params.get('heading')
                if heading is not None:
                    self.game.player_fleet.set_course(heading)
                    return {'success': True}
            
            elif intent_type == 'speed_change':
                speed = params.get('speed')
                if speed is not None:
                    self.game.player_fleet.set_speed(speed)
                    return {'success': True}
            
            elif intent_type == 'position_query':
                # 查询命令，不修改状态
                from core.historical_navigation import HistoricalNavigationSystem
                nav = HistoricalNavigationSystem(self.game)
                report = nav.get_navigation_assessment()
                return {'success': True, 'report': report}
            
            return {'success': True}  # 其他命令默认成功
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _fallback_recognize(self, text: str) -> CommandIntent:
        """LLM失败时的回退识别 - 关键词匹配"""
        text_lower = text.lower()
        
        # 航向命令
        if any(kw in text_lower for kw in ['航向', '转向', 'heading']):
            match = re.search(r'(\d{1,3})', text)
            if match:
                return CommandIntent(
                    intent_type='course_change',
                    params={'heading': int(match.group(1))},
                    confidence=0.7,
                    response='收到，立即转向。'
                )
        
        # 速度命令
        if any(kw in text_lower for kw in ['速度', 'speed', '全速']):
            if '全速' in text:
                return CommandIntent(
                    intent_type='speed_change',
                    params={'speed': 30},
                    confidence=0.8,
                    response='全速前进！'
                )
            match = re.search(r'(\d{1,2})', text)
            if match:
                return CommandIntent(
                    intent_type='speed_change',
                    params={'speed': int(match.group(1))},
                    confidence=0.7,
                    response='收到，调整速度。'
                )
        
        # 位置查询
        if any(kw in text_lower for kw in ['位置', '在哪里', '在哪儿']):
            return CommandIntent(
                intent_type='position_query',
                params={},
                confidence=0.8,
                response='正在查询位置...'
            )
        
        # 默认
        return CommandIntent(
            intent_type='unknown',
            params={},
            confidence=0.3,
            response='长官，请明确指示。'
        )
