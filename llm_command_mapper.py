# -*- coding: utf-8 -*-
"""
LLM意图映射器 - 清晰展示LLM如何将用户语言转为操作指令

核心：用户语言 → LLM理解 → 结构化指令 → 执行

示例：
  用户: "往东北方向转，速度快一点"
  LLM:  {
    "thought": "用户想转向东北(45度)，并加速到全速(30节)",
    "commands": [
      {"action": "set_course", "params": {"heading": 45}},
      {"action": "set_speed", "params": {"speed": 30}}
    ]
  }
"""

import json
import os
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class OperationCommand:
    """操作指令"""
    action: str           # 操作类型
    params: Dict          # 操作参数
    description: str      # 人类可读的描述


@dataclass
class UserIntent:
    """用户意图（LLM输出）"""
    original_text: str                    # 原始输入
    thought: str                          # LLM的理解过程
    commands: List[OperationCommand]      # 提取的操作指令列表
    needs_confirmation: bool              # 是否需要确认
    confidence: float                     # 置信度


class LLMCommandMapper:
    """
    LLM命令映射器
    
    职责：让LLM理解用户语言，输出结构化操作指令
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("MOONSHOT_API_KEY", "")
        self.api_url = "https://api.moonshot.cn/v1/chat/completions"
        
        # 可用操作指令定义（给LLM的参考）
        self.available_commands = {
            "set_course": {
                "description": "设置舰队航向",
                "params": {"heading": "角度0-360"}
            },
            "set_speed": {
                "description": "设置舰队速度",
                "params": {"speed": "节0-35"}
            },
            "query_position": {
                "description": "查询当前位置",
                "params": {}
            },
            "query_fuel": {
                "description": "查询燃油状态",
                "params": {}
            },
            "recommend_route": {
                "description": "推荐航线",
                "params": {}
            },
            "celestial_fix": {
                "description": "进行天文定位",
                "params": {}
            }
        }
    
    def map_user_input(self, user_text: str, context: Dict = None) -> UserIntent:
        """
        核心方法：将用户语言映射为操作指令
        
        步骤：
        1. 构建Prompt（告诉LLM可用指令和输出格式）
        2. 调用LLM理解用户意图
        3. 解析LLM输出的结构化指令
        4. 返回意图对象
        """
        # 构建系统Prompt
        system_prompt = self._build_system_prompt(context)
        
        # 调用LLM
        if self.api_key:
            llm_response = self._call_real_llm(system_prompt, user_text)
        else:
            # 无API Key时使用模拟（但逻辑相同）
            llm_response = self._simulate_llm(system_prompt, user_text)
        
        # 解析为意图对象
        return self._parse_llm_response(user_text, llm_response)
    
    def _build_system_prompt(self, context: Dict = None) -> str:
        """构建系统Prompt"""
        context_str = ""
        if context:
            context_str = f"""
【当前情境】
- 舰队航向: {context.get('heading', '未知')}度
- 舰队速度: {context.get('speed', '未知')}节
- 时间: {context.get('time', '未知')}
"""
        
        return f"""你是一个命令映射器，将用户的自然语言转换为结构化操作指令。

任务：分析用户的导航命令，提取意图，输出可执行的操作指令。

{context_str}

【可用操作指令】
1. set_course - 设置航向
   参数: {{"heading": 0-360}}
   
2. set_speed - 设置速度
   参数: {{"speed": 0-35}} 或 {{"description": "全速/巡航/经济/停止"}}
   
3. query_position - 查询位置
   参数: {{}}
   
4. query_fuel - 查询燃油
   参数: {{}}
   
5. recommend_route - 推荐航线
   参数: {{}}
   
6. celestial_fix - 天文定位
   参数: {{}}

【输出格式】
必须按以下JSON格式输出：
{{
    "thought": "我对用户意图的理解...",
    "commands": [
        {{
            "action": "操作名称",
            "params": {{"参数名": "值"}},
            "description": "这个操作的人类描述"
        }}
    ],
    "needs_confirmation": false,
    "confidence": 0.95
}}

【示例】

输入: "转向90度"
输出: {{
    "thought": "用户想改变航向到90度（正东）",
    "commands": [
        {{"action": "set_course", "params": {{"heading": 90}}, "description": "转向090度"}}
    ],
    "needs_confirmation": false,
    "confidence": 0.95
}}

输入: "全速前进"
输出: {{
    "thought": "用户想将速度提升到最大（30节）",
    "commands": [
        {{"action": "set_speed", "params": {{"speed": 30}}, "description": "全速前进"}}
    ],
    "needs_confirmation": false,
    "confidence": 0.95
}}

输入: "先转向东北然后全速"
输出: {{
    "thought": "用户有两个意图：1)转向东北(45度) 2)全速前进(30节)",
    "commands": [
        {{"action": "set_course", "params": {{"heading": 45}}, "description": "转向东北（45度）"}},
        {{"action": "set_speed", "params": {{"speed": 30}}, "description": "全速前进"}}
    ],
    "needs_confirmation": true,
    "confidence": 0.90
}}

输入: "速度能不能再快点"
输出: {{
    "thought": "用户想加速，但没有指定具体速度，建议全速",
    "commands": [
        {{"action": "set_speed", "params": {{"speed": 30}}, "description": "全速前进（用户要求加速）"}}
    ],
    "needs_confirmation": true,
    "confidence": 0.75
}}

注意：
- 如果命令模糊或不确定，设置 needs_confirmation: true
- confidence 表示你对理解用户意图的置信度（0-1）
- 一个输入可能对应多个命令（复合命令）
- 用中文描述 command.description

请分析以下用户输入："""
    
    def _call_real_llm(self, system_prompt: str, user_text: str) -> str:
        """调用真实LLM"""
        try:
            import requests
            
            response = requests.post(
                self.api_url,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}"
                },
                json={
                    "model": "moonshot-v1-8k",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_text}
                    ],
                    "temperature": 0.1,
                    "max_tokens": 500
                },
                timeout=10
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
            
        except Exception as e:
            print(f"[LLM调用失败] {e}")
            raise
    
    def _simulate_llm(self, system_prompt: str, user_text: str) -> str:
        """模拟LLM响应（展示逻辑）"""
        # 这是一个模拟，展示LLM会输出什么
        # 真实场景应该调用真实LLM
        
        # 简单规则匹配模拟
        user_lower = user_text.lower()
        
        # 航向命令
        import re
        heading_match = re.search(r'(\d{1,3})', user_text)
        if heading_match and ('航向' in user_text or '转向' in user_text or '转' in user_text):
            heading = int(heading_match.group(1))
            return json.dumps({
                "thought": f"用户想改变航向到{heading}度",
                "commands": [{"action": "set_course", "params": {"heading": heading}, "description": f"转向{heading:03d}度"}],
                "needs_confirmation": False,
                "confidence": 0.95
            }, ensure_ascii=False)
        
        # 方向词
        directions = {'东北': 45, '东': 90, '东南': 135, '南': 180, '西南': 225, '西': 270, '西北': 315, '北': 0}
        for dir_name, deg in directions.items():
            if dir_name in user_text and ('转向' in user_text or '航向' in user_text):
                return json.dumps({
                    "thought": f"用户想转向{dir_name}方向（{deg}度）",
                    "commands": [{"action": "set_course", "params": {"heading": deg}, "description": f"转向{dir_name}（{deg}度）"}],
                    "needs_confirmation": False,
                    "confidence": 0.90
                }, ensure_ascii=False)
        
        # 速度命令
        if '速度' in user_text:
            speed_match = re.search(r'(\d{1,2})', user_text)
            if speed_match:
                speed = int(speed_match.group(1))
                return json.dumps({
                    "thought": f"用户想将速度设置为{speed}节",
                    "commands": [{"action": "set_speed", "params": {"speed": speed}, "description": f"速度调整至{speed}节"}],
                    "needs_confirmation": False,
                    "confidence": 0.95
                }, ensure_ascii=False)
        
        if '全速' in user_text:
            return json.dumps({
                "thought": "用户想全速前进（最大速度30节）",
                "commands": [{"action": "set_speed", "params": {"speed": 30}, "description": "全速前进"}],
                "needs_confirmation": False,
                "confidence": 0.95
            }, ensure_ascii=False)
        
        if '停止' in user_text or '停车' in user_text:
            return json.dumps({
                "thought": "用户想停止舰队",
                "commands": [{"action": "set_speed", "params": {"speed": 0}, "description": "舰队停止"}],
                "needs_confirmation": False,
                "confidence": 0.95
            }, ensure_ascii=False)
        
        if '经济' in user_text or '省油' in user_text:
            return json.dumps({
                "thought": "用户想使用经济航速节省燃油",
                "commands": [{"action": "set_speed", "params": {"speed": 15}, "description": "经济航速15节"}],
                "needs_confirmation": False,
                "confidence": 0.90
            }, ensure_ascii=False)
        
        # 查询命令
        if '位置' in user_text or '在哪' in user_text:
            return json.dumps({
                "thought": "用户想查询当前位置",
                "commands": [{"action": "query_position", "params": {}, "description": "查询当前位置"}],
                "needs_confirmation": False,
                "confidence": 0.90
            }, ensure_ascii=False)
        
        if '燃油' in user_text or '油量' in user_text:
            return json.dumps({
                "thought": "用户想查询燃油状态",
                "commands": [{"action": "query_fuel", "params": {}, "description": "查询燃油状态"}],
                "needs_confirmation": False,
                "confidence": 0.90
            }, ensure_ascii=False)
        
        if '航线' in user_text or '路线' in user_text:
            return json.dumps({
                "thought": "用户想要航线建议",
                "commands": [{"action": "recommend_route", "params": {}, "description": "推荐最佳航线"}],
                "needs_confirmation": False,
                "confidence": 0.85
            }, ensure_ascii=False)
        
        # 默认：无法理解
        return json.dumps({
            "thought": "无法确定用户意图",
            "commands": [],
            "needs_confirmation": False,
            "confidence": 0.30
        }, ensure_ascii=False)
    
    def _parse_llm_response(self, original_text: str, llm_response: str) -> UserIntent:
        """解析LLM响应为意图对象"""
        try:
            parsed = json.loads(llm_response)
            
            commands = []
            for cmd in parsed.get("commands", []):
                commands.append(OperationCommand(
                    action=cmd["action"],
                    params=cmd["params"],
                    description=cmd.get("description", cmd["action"])
                ))
            
            return UserIntent(
                original_text=original_text,
                thought=parsed.get("thought", ""),
                commands=commands,
                needs_confirmation=parsed.get("needs_confirmation", False),
                confidence=parsed.get("confidence", 0.5)
            )
            
        except json.JSONDecodeError as e:
            print(f"[JSON解析错误] {e}")
            print(f"LLM原始输出: {llm_response[:200]}")
            # 返回空意图
            return UserIntent(
                original_text=original_text,
                thought="解析失败",
                commands=[],
                needs_confirmation=False,
                confidence=0.0
            )


# ============ 演示 ============

def demo_llm_mapping():
    """演示LLM如何将用户语言映射为操作指令"""
    print("=" * 70)
    print("  LLM命令映射器演示")
    print("=" * 70)
    print()
    
    mapper = LLMCommandMapper()  # 使用模拟模式
    
    test_cases = [
        "航向090度",
        "转向东北",
        "全速前进",
        "速度25节",
        "停止",
        "经济航速",
        "报告位置",
        "建议航线",
        "先转向90度然后全速",  # 复合命令
        "速度能不能再快点",     # 模糊请求
    ]
    
    context = {
        'heading': 0,
        'speed': 15,
        'time': '1942-06-04 07:00'
    }
    
    for text in test_cases:
        print(f"\n{'='*70}")
        print(f"用户输入: \"{text}\"")
        print("="*70)
        
        intent = mapper.map_user_input(text, context)
        
        print(f"\n🧠 LLM思考过程:")
        print(f"   {intent.thought}")
        
        print(f"\n🎯 置信度: {intent.confidence*100:.0f}%")
        
        if intent.needs_confirmation:
            print(f"⚠️  需要确认: 是")
        
        print(f"\n📋 提取的操作指令:")
        for i, cmd in enumerate(intent.commands, 1):
            print(f"   {i}. {cmd.action}")
            print(f"      参数: {cmd.params}")
            print(f"      描述: {cmd.description}")
        
        if not intent.commands:
            print("   (无操作指令)")
    
    print("\n" + "=" * 70)
    print("演示完成")
    print("=" * 70)


if __name__ == '__main__':
    demo_llm_mapping()
