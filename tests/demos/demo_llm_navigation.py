# -*- coding: utf-8 -*-
"""
LLM驱动航海参谋演示

对比：
- v2.0: 关键词匹配（死板、有限）
- v3.0: LLM驱动（灵活、理解上下文）
"""

import sys
sys.path.insert(0, '.')

def demo_llm_vs_keyword():
    """对比演示"""
    print("=" * 70)
    print("  LLM驱动 vs 关键词匹配 - 航海参谋对比演示")
    print("=" * 70)
    print()
    
    from game import MidwayCommanderGame
    
    game = MidwayCommanderGame()
    game.start_game()
    
    # 测试用例 - 复杂自然语言
    test_cases = [
        {
            'input': '往东北方向转',
            'description': '口语化命令（缺少数值）',
            'expected': '理解"东北"=45度'
        },
        {
            'input': '速度能不能再快点',
            'description': '模糊请求（没有具体数值）',
            'expected': '理解为增加速度，询问或默认全速'
        },
        {
            'input': '我们现在在哪儿',
            'description': '口语化查询',
            'expected': '正确识别为位置查询'
        },
        {
            'input': '先转向90度，然后全速前进',
            'description': '复合命令（多个动作）',
            'expected': '识别为两个意图，或澄清'
        },
        {
            'input': '刚才说的航向再改一下',
            'description': '依赖上下文的引用',
            'expected': '需要对话历史才能理解'
        },
    ]
    
    print("测试用例说明：")
    print("-" * 70)
    for i, tc in enumerate(test_cases, 1):
        print(f"{i}. {tc['description']}")
        print(f"   输入: \"{tc['input']}\"")
        print(f"   期望: {tc['expected']}")
        print()
    
    print("=" * 70)
    print("  v2.0 关键词匹配系统表现")
    print("=" * 70)
    print()
    
    from staff.navigation_officer_v2 import HistoricalNavigationOfficer
    nav_v2 = HistoricalNavigationOfficer(game)
    
    for i, tc in enumerate(test_cases, 1):
        result = nav_v2.process_dialogue(tc['input'])
        status = "✅" if result['success'] else "❌"
        print(f"{status} 用例{i}: \"{tc['input'][:30]}...\"")
        print(f"   结果: {result['message'][:60]}...")
        print()
    
    print()
    print("=" * 70)
    print("  v3.0 LLM驱动系统表现（需要API Key）")
    print("=" * 70)
    print()
    
    try:
        from staff.navigation_officer_llm import LLMNavigationOfficer
        nav_v3 = LLMNavigationOfficer(game)
        
        for i, tc in enumerate(test_cases, 1):
            print(f"测试 {i}: \"{tc['input']}\"")
            print("-" * 50)
            
            # 显示LLM的意图识别
            intent = nav_v3._llm_recognize_intent(tc['input'])
            print(f"  LLM识别意图: {intent.intent_type.value}")
            print(f"  置信度: {intent.confidence}")
            print(f"  参数: {intent.parameters}")
            print(f"  理解过程: {intent.reasoning[:80]}...")
            
            # 执行结果
            result = nav_v3.process_dialogue(tc['input'])
            print(f"  回复: {result['message'][:100]}...")
            print()
            
    except Exception as e:
        print(f"⚠️  LLM系统需要有效的API Key")
        print(f"   错误: {e}")
        print()
        print("LLM系统的优势：")
        print("  1. 理解口语化表达（\"快点\"→\"增加速度\"）")
        print("  2. 处理复合命令（\"先...然后...\"）")
        print("  3. 上下文记忆（\"刚才说的\"）")
        print("  4. 智能澄清（不确定时主动询问）")
        print("  5. 自然语言生成（更人性化的回复）")
    
    print()
    print("=" * 70)
    print("  架构对比")
    print("=" * 70)
    print()
    print("v2.0 关键词匹配:")
    print("  输入 → 正则匹配 → 提取参数 → 执行")
    print("  优点: 快速、确定性强、无需网络")
    print("  缺点: 死板、无法处理变体、无上下文")
    print()
    print("v3.0 LLM驱动:")
    print("  输入 → LLM理解 → 提取参数 → 验证 → 执行 → LLM生成回复")
    print("  优点: 灵活、理解上下文、自然交互")
    print("  缺点: 需要API、有延迟、成本较高")
    print()


def demo_architecture():
    """展示架构设计"""
    print("=" * 70)
    print("  v3.0 LLM驱动架构")
    print("=" * 70)
    print()
    
    print("┌─────────────────────────────────────────────────────────────────┐")
    print("│                        航海参谋AI v3.0                           │")
    print("├─────────────────────────────────────────────────────────────────┤")
    print("│                                                                  │")
    print("│  ┌──────────────┐                                               │")
    print("│  │  玩家输入     │  \"往东北方向转，速度快一点\"                     │")
    print("│  └──────┬───────┘                                               │")
    print("│         │                                                        │")
    print("│         ▼                                                        │")
    print("│  ┌──────────────────────────────────────┐                       │")
    print("│  │  LLM意图识别 (Step 1)                 │                       │")
    print("│  │  - 理解口语化表达                      │                       │")
    print("│  │  - 提取参数 {heading: \"东北\", speed: \"快\"}│                       │")
    print("│  │  - 置信度评估                          │                       │")
    print("│  └──────┬───────────────────────────────┘                       │")
    print("│         │                                                        │")
    print("│         ▼                                                        │")
    print("│  ┌──────────────────────────────────────┐                       │")
    print("│  │  参数验证 (Step 2)                    │                       │")
    print("│  │  - \"东北\" → 45度                     │                       │")
    print("│  │  - \"快\" → 30节 (全速)                │                       │")
    print("│  │  - 边界检查 0-360度, 0-35节           │                       │")
    print("│  └──────┬───────────────────────────────┘                       │")
    print("│         │                                                        │")
    print("│         ▼                                                        │")
    print("│  ┌──────────────────────────────────────┐                       │")
    print("│  │  LLM决策分析 (Step 3)                 │                       │")
    print("│  │  - 风险评估：高速增加被发现概率       │                       │")
    print("│  │  - 替代方案：建议分步执行             │                       │")
    print("│  │  - 生成专业回复                       │                       │")
    print("│  └──────┬───────────────────────────────┘                       │")
    print("│         │                                                        │")
    print("│         ▼                                                        │")
    print("│  ┌──────────────────────────────────────┐                       │")
    print("│  │  执行命令 (Step 4)                    │                       │")
    print("│  │  - fleet.set_course(45)               │                       │")
    print("│  │  - fleet.set_speed(30)                │                       │")
    print("│  └──────┬───────────────────────────────┘                       │")
    print("│         │                                                        │")
    print("│         ▼                                                        │")
    print("│  ┌──────────────────────────────────────┐                       │")
    print("│  │  反馈玩家                            │                       │")
    print("│  │  \"收到。转向东北（45度），全速前进。   │                       │")
    print("│  │   注意：高速会增加燃油消耗和被发现的  │                       │")
    print("│  │   风险。\"                             │                       │")
    print("│  └──────────────────────────────────────┘                       │")
    print("│                                                                  │")
    print("│  ┌──────────────────────────────────────┐                       │")
    print("│  │  对话历史存储                         │                       │")
    print("│  │  - 支持上下文理解                     │                       │")
    print("│  │  - 多轮对话连贯性                     │                       │")
    print("│  └──────────────────────────────────────┘                       │")
    print("│                                                                  │")
    print("└─────────────────────────────────────────────────────────────────┘")


if __name__ == '__main__':
    demo_llm_vs_keyword()
    print()
    demo_architecture()
