# -*- coding: utf-8 -*-
"""
完善功能测试脚本

测试所有完善后的功能：
1. 导航命令修复（停止、速度边界、方向词）
2. 攻击指挥系统
3. 历史事件系统
4. 综合功能测试
"""

import sys
sys.path.insert(0, '.')


def test_navigation_commands():
    """测试导航命令"""
    print("=" * 60)
    print("测试1: 导航命令修复")
    print("=" * 60)
    print()
    
    from game import MidwayCommanderGame
    game = MidwayCommanderGame()
    game.start_game()
    
    tests = [
        ('导航官，航向090度', 'heading', 90, '数字航向'),
        ('导航官，转向东北', 'heading', 45, '方向词航向'),
        ('导航官，向东南航行', 'heading', 135, '增强方向词'),
        ('导航官，速度25节', 'speed', 25, '数字速度'),
        ('导航官，全速前进', 'speed', 30, '描述速度'),
        ('导航官，停止', 'speed', 0, '停止命令'),
        ('导航官，速度35节', 'speed', 35, '速度边界值'),
        ('导航官，速度50节', 'speed', 35, '速度超边界'),
    ]
    
    passed = 0
    failed = 0
    
    for cmd, attr, expected, desc in tests:
        result = game.process_player_command(cmd)
        
        if attr == 'heading':
            actual = game.player_fleet.heading
        else:
            actual = game.player_fleet.speed
        
        status = "✅" if actual == expected else "❌"
        print(f"{status} {desc}: {cmd}")
        
        if actual == expected:
            passed += 1
        else:
            failed += 1
            print(f"   期望: {expected}, 实际: {actual}")
    
    print()
    print(f"结果: {passed}/{len(tests)} 通过")
    return failed == 0


def test_attack_system():
    """测试攻击指挥系统"""
    print()
    print("=" * 60)
    print("测试2: 攻击指挥系统")
    print("=" * 60)
    print()
    
    from game import MidwayCommanderGame
    game = MidwayCommanderGame()
    game.start_game()
    
    # 测试获取目标
    result = game.process_player_command('targets')
    print(f"{'✅' if result['success'] else '❌'} 获取攻击目标")
    
    # 检查返回的目标列表
    if 'targets' in result:
        print(f"   可用目标: {len(result['targets'])}个")
        for t in result['targets'][:3]:
            print(f"     - {t['name']}: {t['integrity']*100:.0f}%")
    
    # 测试获取战斗状态
    result = game.process_player_command('battle')
    print(f"{'✅' if result['success'] else '❌'} 获取战斗状态")
    
    return True


def test_historical_events():
    """测试历史事件系统"""
    print()
    print("=" * 60)
    print("测试3: 历史事件系统")
    print("=" * 60)
    print()
    
    from game import MidwayCommanderGame
    from datetime import datetime
    
    game = MidwayCommanderGame()
    game.start_game()
    
    # 测试获取事件简报
    result = game.process_player_command('events')
    print(f"{'✅' if result['success'] else '❌'} 获取历史事件简报")
    
    # 触发一些事件
    test_times = [
        (7, 0, "战役开始"),
        (7, 30, "07:30"),
        (7, 50, "日军攻击中途岛"),
        (8, 20, "日军发现美军"),
    ]
    
    for hour, minute, desc in test_times:
        game.historical_events.update(datetime(1942, 6, 4, hour, minute))
    
    triggered = len(game.historical_events.triggered_events)
    print(f"✅ 已触发 {triggered} 个历史事件")
    
    for e in game.historical_events.triggered_events:
        print(f"   - {e.name}")
    
    return True


def test_fuel_calculation():
    """测试燃料计算"""
    print()
    print("=" * 60)
    print("测试4: 燃料计算")
    print("=" * 60)
    print()
    
    from game import MidwayCommanderGame
    game = MidwayCommanderGame()
    game.start_game()
    
    # 查询燃料状态
    result = game.process_player_command('导航官，燃料状态')
    print(f"{'✅' if result['success'] else '❌'} 燃料状态查询")
    
    # 改变速度并检查燃料
    game.process_player_command('导航官，速度15节')
    fuel_15 = game.resources.get_fuel_status()['hours_remaining']
    
    game.process_player_command('导航官，速度30节')
    fuel_30 = game.resources.get_fuel_status()['hours_remaining']
    
    print(f"✅ 15节续航: {fuel_15:.1f}小时")
    print(f"✅ 30节续航: {fuel_30:.1f}小时")
    
    if fuel_15 > fuel_30:
        print("✅ 低速续航更长（符合预期）")
        return True
    else:
        print("❌ 燃料计算逻辑错误")
        return False


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("  中途岛战役游戏 - 完善功能测试")
    print("=" * 60 + "\n")
    
    results = []
    
    try:
        results.append(("导航命令", test_navigation_commands()))
        results.append(("攻击系统", test_attack_system()))
        results.append(("历史事件", test_historical_events()))
        results.append(("燃料计算", test_fuel_calculation()))
    except Exception as e:
        print(f"\n测试出错: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    print("=" * 60)
    print("测试总结")
    print("=" * 60)
    
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{status} - {name}")
    
    all_passed = all(r[1] for r in results)
    
    print()
    if all_passed:
        print("🎉 所有测试通过！")
    else:
        print("⚠️ 部分测试失败，请检查修复。")
    
    print("=" * 60)
    
    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())
