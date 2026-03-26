# -*- coding: utf-8 -*-
"""
航海参谋AI迭代演示

展示新的历史真实航海参谋系统的对话能力：
1. 情报获取 → 分析 → 建议 → 执行 的完整闭环
2. 符合1942年技术条件的限制
3. 参谋会主动提供风险评估和替代方案
"""

import sys
sys.path.insert(0, '.')

def demo_navigation_officer_v2():
    """演示新版航海参谋"""
    print("=" * 70)
    print("  航海参谋AI v2.0 - 历史真实导航系统演示")
    print("=" * 70)
    print()
    
    from game import MidwayCommanderGame
    from staff.navigation_officer_v2 import HistoricalNavigationOfficer
    
    # 初始化游戏
    game = MidwayCommanderGame()
    game.start_game()
    
    # 替换为新版航海参谋
    nav_officer = HistoricalNavigationOfficer(game)
    
    # 演示对话场景
    scenarios = [
        {
            'title': '场景1: 位置查询（初始状态）',
            'input': '导航官，报告当前位置',
            'description': '查询当前位置 - 初始状态位置未知，需要定位'
        },
        {
            'title': '场景2: 请求天文定位',
            'input': '导航官，进行天文观测定位',
            'description': '请求天文定位 - 1942年标准做法'
        },
        {
            'title': '场景3: 再次查询位置（已定位）',
            'input': '导航官，当前位置在哪里',
            'description': '再次查询 - 现在已有定位数据'
        },
        {
            'title': '场景4: 请求航线建议',
            'input': '导航官，建议航线',
            'description': '请求航线规划建议 - 参谋提供多个选项和风险分析'
        },
        {
            'title': '场景5: 航向变更（带分析）',
            'input': '导航官，航向090度',
            'description': '下令转向 - 参谋分析影响和风险'
        },
        {
            'title': '场景6: 速度变更（带燃油分析）',
            'input': '导航官，全速前进',
            'description': '下令全速 - 参谋分析燃油消耗和风险'
        },
        {
            'title': '场景7: 查询海况',
            'input': '导航官，报告海况',
            'description': '查询海况 - 影响导航和航空作业'
        },
        {
            'title': '场景8: 经济航速',
            'input': '导航官，经济航速',
            'description': '降低速度节省燃油'
        },
    ]
    
    for scenario in scenarios:
        print(f"\n{'='*70}")
        print(f"  {scenario['title']}")
        print(f"  {scenario['description']}")
        print(f"{'='*70}")
        print()
        
        print(f"玩家 > {scenario['input']}")
        print()
        
        result = nav_officer.process_dialogue(scenario['input'])
        
        print(f"导航官 > {result['message']}")
        print()
        
        # 显示决策信息
        if result.get('decision'):
            decision = result['decision']
            print(f"[决策分析]")
            print(f"  类型: {decision.decision_type}")
            print(f"  置信度: {decision.confidence*100:.0f}%")
            if decision.risks:
                print(f"  风险: {len(decision.risks)}项")
            if result.get('executed'):
                print(f"  状态: 已执行")
        
        input("\n按回车继续...")
    
    print("\n" + "="*70)
    print("  演示完成")
    print("="*70)
    print("\n核心改进：")
    print("1. ✓ 情报→分析→建议→执行的完整闭环")
    print("2. ✓ 1942年历史真实导航技术（天文、DR、误差）")
    print("3. ✓ 参谋主动提供风险评估和替代方案")
    print("4. ✓ 燃油、海况、位置精度等真实因素")


def demo_decision_making_process():
    """演示决策过程细节"""
    print("\n" + "="*70)
    print("  参谋决策过程详解")
    print("="*70)
    print()
    
    print("当玩家下令'全速前进'时，参谋的思考过程：")
    print()
    print("1. 【意图识别】")
    print("   → 识别为速度变更命令")
    print("   → 目标速度：30节（全速）")
    print()
    
    print("2. 【情报收集】")
    print("   → 当前速度：15节")
    print("   → 当前位置精度：±5海里（良好）")
    print("   → 海况：多云，浪高8英尺，风速15节")
    print("   → 燃油：10000吨（100%）")
    print()
    
    print("3. 【决策分析】")
    print("   燃油影响：")
    print("     - 速度从15→30节")
    print("     - 燃油消耗增加：(30/15)^3 = 8倍！")
    print("     - 续航从66小时降至8小时")
    print()
    print("   风险评估：")
    print("     ⚠️ 高速尾迹增加被发现概率")
    print("     ⚠️ 飞行甲板摇摆加剧，起降风险增加")
    print()
    print("   替代方案：")
    print("     - 保持15节（续航66小时）")
    print("     - 使用25节（平衡速度和燃油）")
    print()
    
    print("4. 【建议生成】")
    print("   最终建议：可以执行，但需注意燃油消耗")
    print("   置信度：70%（因为有风险因素）")
    print()
    
    print("5. 【执行反馈】")
    print("   ✅ 命令已执行")
    print("   📊 后续监控：每回合检查燃油消耗")


if __name__ == '__main__':
    try:
        demo_navigation_officer_v2()
        demo_decision_making_process()
    except KeyboardInterrupt:
        print("\n\n演示中断")
    except Exception as e:
        print(f"\n演示出错: {e}")
        import traceback
        traceback.print_exc()
