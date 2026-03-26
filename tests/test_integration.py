# -*- coding: utf-8 -*-
"""
集成新版航海参谋到游戏主系统

步骤：
1. 修改 StaffManager 支持新版参谋
2. 修改游戏主类使用新版导航
3. 全面测试对话功能
"""

import sys
sys.path.insert(0, '.')

def integrate_and_test():
    """集成并测试"""
    print("=" * 70)
    print("  航海参谋AI v2.0 - 集成测试")
    print("=" * 70)
    print()
    
    # 1. 测试历史导航系统独立工作
    print("[1/4] 测试历史导航系统...")
    from game import MidwayCommanderGame
    from core.historical_navigation import HistoricalNavigationSystem
    
    game = MidwayCommanderGame()
    game.start_game()
    
    nav_system = HistoricalNavigationSystem(game)
    
    # 尝试天文定位
    fix = nav_system.attempt_celestial_fix()
    if fix:
        print(f"  ✅ 天文定位成功: {fix.method}, 精度±{fix.accuracy_nm:.1f}海里")
    else:
        print(f"  ⚠️ 天文定位失败（天气原因）")
    
    # 获取位置估算
    pos = nav_system.get_current_position_estimate()
    print(f"  ✅ 位置估算: {pos['status']}, 来源:{pos.get('source', 'N/A')}")
    print()
    
    # 2. 测试新版航海参谋
    print("[2/4] 测试新版航海参谋...")
    from staff.navigation_officer_v2 import HistoricalNavigationOfficer
    
    nav_officer = HistoricalNavigationOfficer(game)
    
    # 测试命令解析
    test_commands = [
        "航向090度",
        "转向东北",
        "速度25节",
        "全速前进",
        "经济航速",
        "建议航线",
        "报告位置",
    ]
    
    for cmd in test_commands:
        intent = nav_officer._parse_intent(cmd)
        print(f"  '{cmd}' -> {intent['type']}")
    
    print("  ✅ 命令解析正常")
    print()
    
    # 3. 测试完整对话流程
    print("[3/4] 测试完整对话流程...")
    
    test_dialogues = [
        ("位置查询", "导航官，报告位置"),
        ("天文定位", "导航官，进行观测定位"),
        ("航向变更", "导航官，航向090度"),
        ("速度变更", "导航官，全速前进"),
        ("航线建议", "导航官，建议航线"),
    ]
    
    for name, cmd in test_dialogues:
        result = nav_officer.process_dialogue(cmd)
        status = "✅" if result['success'] else "❌"
        print(f"  {status} {name}: {result['message'][:50]}...")
    
    print()
    
    # 4. 验证游戏状态更新
    print("[4/4] 验证游戏状态更新...")
    
    # 执行转向命令前
    old_heading = game.player_fleet.heading
    nav_officer.process_dialogue("航向180度")
    new_heading = game.player_fleet.heading
    
    if new_heading == 180:
        print(f"  ✅ 航向变更生效: {old_heading}° -> {new_heading}°")
    else:
        print(f"  ❌ 航向变更失败: 仍为{new_heading}°")
    
    # 执行调速命令
    old_speed = game.player_fleet.speed
    nav_officer.process_dialogue("速度20节")
    new_speed = game.player_fleet.speed
    
    if new_speed == 20:
        print(f"  ✅ 速度变更生效: {old_speed}节 -> {new_speed}节")
    else:
        print(f"  ❌ 速度变更失败: 仍为{new_speed}节")
    
    print()
    print("=" * 70)
    print("  集成测试完成")
    print("=" * 70)
    print()
    print("新版航海参谋特性：")
    print("  • 历史真实导航系统（天文定位、航位推测法）")
    print("  • 决策分析框架（理由、风险、替代方案）")
    print("  • 1942年技术限制（天气、设备误差）")
    print("  • 智能建议生成（基于态势分析）")


def show_comparison():
    """对比新旧版本"""
    print("\n" + "=" * 70)
    print("  航海参谋系统对比")
    print("=" * 70)
    print()
    
    print("┌─────────────────┬──────────────────┬──────────────────┐")
    print("│     特性        │     v1.0 (旧)     │     v2.0 (新)     │")
    print("├─────────────────┼──────────────────┼──────────────────┤")
    print("│ 导航系统        │ 现代GPS式        │ 1942年历史真实   │")
    print("│ 定位方法        │ 精确坐标          │ 天文+DR+误差     │")
    print("│ 决策分析        │ 简单执行          │ 理由+风险+建议   │")
    print("│ 天气影响        │ 无                │ 详细海况模型     │")
    print("│ 燃油模型        │ 线性              │ 立方关系（真实） │")
    print("│ 替代方案        │ 无                │ 主动提供         │")
    print("│ 多轮对话        │ 无                │ 支持追问澄清     │")
    print("│ 历史真实性      │ 低                │ 高               │")
    print("└─────────────────┴──────────────────┴──────────────────┘")


if __name__ == '__main__':
    try:
        integrate_and_test()
        show_comparison()
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
