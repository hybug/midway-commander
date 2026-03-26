# -*- coding: utf-8 -*-
"""
方案A快速测试 - 最简单的LLM意图识别
"""

import sys
sys.path.insert(0, '.')

def test_simple_officer():
    """测试简版航海参谋"""
    print("=" * 70)
    print("  方案A：直接Prompt工程 - 快速测试")
    print("=" * 70)
    print()
    
    from game import MidwayCommanderGame
    from staff.navigation_officer_simple import SimpleNavigationOfficer
    
    # 初始化
    print("[1/3] 初始化游戏和参谋...")
    game = MidwayCommanderGame()
    game.start_game()
    officer = SimpleNavigationOfficer(game)
    print("✅ 初始化完成\n")
    
    # 测试用例
    test_cases = [
        "航向090度",
        "转向东北",
        "全速前进",
        "速度25节",
        "停止",
        "报告位置",
        "建议航线",
    ]
    
    print("[2/3] 测试命令识别...")
    print("-" * 70)
    
    for cmd in test_cases:
        print(f"\n玩家: \"{cmd}\"")
        
        try:
            result = officer.process(cmd)
            print(f"参谋: {result['message']}")
            print(f"意图: {result['intent_type']}, 置信度: {result['confidence']:.2f}")
            
            if result.get('params'):
                print(f"参数: {result['params']}")
        
        except Exception as e:
            print(f"❌ 错误: {e}")
    
    print("\n" + "-" * 70)
    print("[3/3] 验证游戏状态更新...")
    
    # 执行几个命令验证状态
    officer.process("航向180度")
    print(f"航向: {game.player_fleet.heading}度 (应为180)")
    
    officer.process("速度20节")
    print(f"速度: {game.player_fleet.speed}节 (应为20)")
    
    officer.process("全速前进")
    print(f"速度: {game.player_fleet.speed}节 (应为30)")
    
    print("\n" + "=" * 70)
    print("  测试完成")
    print("=" * 70)
    print()
    print("方案A特点:")
    print("  • 单轮LLM调用 (~500ms)")
    print("  • JSON格式输出")
    print("  • 参数自动验证")
    print("  • 失败自动回退")


def show_prompt_example():
    """展示Prompt示例"""
    print("\n" + "=" * 70)
    print("  方案A核心：Prompt设计")
    print("=" * 70)
    print()
    
    prompt = """你是1942年美国海军约克城号航母的航海参谋。

【当前舰队状态】
- 航向: 90度
- 速度: 15节
- 时间: 1942年06月04日 07:00

【任务】
分析舰长命令，提取意图和参数。

【输出格式】JSON：
{
    "intent": "意图类型",
    "params": {"参数": 值},
    "confidence": 0.95,
    "response": "给舰长的回复"
}

【示例】
输入: "转向90度"
输出: {"intent": "course_change", "params": {"heading": 90}, ...}

现在处理命令: """
    
    print("系统Prompt:")
    print("-" * 70)
    print(prompt[:500] + "...")
    print("-" * 70)
    print()
    
    print("LLM调用示例:")
    print("-" * 70)
    print("输入: \"全速前进\"")
    print()
    print("LLM输出:")
    print('  {')
    print('    "intent": "speed_change",')
    print('    "params": {"description": "全速"},')
    print('    "confidence": 0.95,')
    print('    "response": "收到。全速前进，注意燃油消耗。"')
    print('  }')
    print("-" * 70)


if __name__ == '__main__':
    test_simple_officer()
    show_prompt_example()
