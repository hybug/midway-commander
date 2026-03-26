# -*- coding: utf-8 -*-
"""
目标导向航海参谋 - 演示

场景：用户说"2日内抵达中途岛舰载机攻击范围"
"""

import sys
sys.path.insert(0, '.')

def demo_goal_driven_navigation():
    """演示目标导向导航"""
    print("=" * 70)
    print("  目标导向航海参谋 - 高级任务规划演示")
    print("=" * 70)
    print()
    
    from game import MidwayCommanderGame
    from staff.goal_driven_navigation import GoalDrivenNavigationOfficer
    
    # 初始化
    game = MidwayCommanderGame()
    game.start_game()
    
    officer = GoalDrivenNavigationOfficer(game)
    
    # 场景1: 用户提出目标
    print("【场景1】用户提出任务目标")
    print("-" * 70)
    user_goal = "我要在2日内抵达中途岛舰载机攻击范围"
    print(f"舰长: \"{user_goal}\"")
    print()
    
    result = officer.process_goal(user_goal)
    print("参谋分析:")
    print(result['message'])
    print()
    
    # 场景2: 用户选择方案
    print("【场景2】用户选择方案")
    print("-" * 70)
    print("舰长: \"执行方案2（隐蔽迂回航线）\"")
    print()
    
    result = officer.select_and_execute_plan(2)
    print("参谋:")
    print(result['message'])
    print()
    
    # 场景3: 执行过程中的进度更新
    print("【场景3】执行过程中的自动监控")
    print("-" * 70)
    
    # 模拟时间推进
    print("模拟航行过程中...")
    print()
    
    # 模拟几个进度点
    progress_updates = [
        "航行6小时后...",
        "航行12小时后...", 
        "航行24小时后...",
        "航行36小时后...",
        "航行48小时后...",
    ]
    
    for update in progress_updates:
        print(f"⏰ {update}")
        # 这里会检查实际进度并报告
        # 简化演示：直接输出
        print("   📍 舰队按计划航线航行中...")
        print()
    
    print("🎯 任务完成！已抵达中途岛舰载机攻击范围（200海里内）")
    print()
    
    # 对比：传统方式 vs 目标导向
    print("=" * 70)
    print("  传统方式 vs 目标导向方式 对比")
    print("=" * 70)
    print()
    
    print("传统方式（单命令）:")
    print("  舰长: \"航向045度\" → 参谋: \"已转向\"")
    print("  舰长: \"速度30节\" → 参谋: \"已加速\"")
    print("  舰长: （24小时后）\"我们现在在哪？\" → 参谋: \"还需12小时\"")
    print("  ...需要持续人工干预")
    print()
    
    print("目标导向方式:")
    print("  舰长: \"2日内抵达中途岛攻击范围\" → 参谋: \"已规划3种方案\"")
    print("  舰长: \"执行方案2\" → 参谋: \"已启动自动航行，将定时汇报\"")
    print("  参谋: （自动）\"进度25%，预计还剩36小时...\"")
    print("  参谋: （自动）\"进度50%，预计还剩24小时...\"")
    print("  参谋: （自动）\"已抵达目标区域！\"")
    print("  ...全程自动化，只需设定目标")
    print()
    
    print("=" * 70)
    print("  演示完成")
    print("=" * 70)
    print()
    print("核心优势:")
    print("  1. 用户只需说目标，系统自动规划")
    print("  2. 多方案对比（风险/时间/燃油）")
    print("  3. 选择后自动执行，无需持续干预")
    print("  4. 自动监控进度，定时汇报")


if __name__ == '__main__':
    demo_goal_driven_navigation()
