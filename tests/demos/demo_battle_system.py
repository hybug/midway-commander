# -*- coding: utf-8 -*-
"""
战斗系统和参谋AI演示脚本

展示新功能：
1. 敌方AI系统
2. 空中战斗模拟
3. 舰船伤害系统
4. 参谋自然语言命令
"""

import sys
sys.path.insert(0, '.')

from game import MidwayCommanderGame


def demo_navigation_advisor():
    """演示导航命令顾问"""
    print("=" * 60)
    print("演示1: 航海参谋 - 自然语言导航命令")
    print("=" * 60)
    
    game = MidwayCommanderGame()
    game.start_game()
    
    # 测试导航命令
    commands = [
        "导航官，航向090度",
        "导航官，速度25节", 
        "导航官，全速前进",
        "导航官，燃料状态",
        "导航官，建议航线",
    ]
    
    print("\n玩家可以像跟真人参谋对话一样下达命令：\n")
    
    for cmd in commands:
        print(f"> {cmd}")
        result = game.process_player_command(cmd)
        if result.get('message'):
            print(result['message'])
        print()
    
    print("✓ 航海参谋能理解自然语言并执行相应操作\n")


def demo_battle_system():
    """演示战斗系统"""
    print("=" * 60)
    print("演示2: 战斗系统状态")
    print("=" * 60)
    
    game = MidwayCommanderGame()
    game.start_game()
    
    # 查看战斗状态
    print("\n> battle")
    result = game.process_player_command("battle")
    print(result.get('message', ''))
    
    # 查看攻击选项
    print("\n> attack")
    result = game.process_player_command("attack")
    print(result.get('message', ''))
    
    print("\n✓ 战斗系统已集成到游戏中\n")


def demo_enemy_ai():
    """演示敌方AI"""
    print("=" * 60)
    print("演示3: 敌方AI系统")
    print("=" * 60)
    
    game = MidwayCommanderGame()
    
    # 获取敌方AI状态
    if hasattr(game, 'combat') and game.combat:
        enemy_status = game.combat.enemy_ai.get_status_report()
        
        print("\n敌方AI初始状态：")
        print(f"  警戒等级: {enemy_status['alert_level']}")
        print(f"  当前意图: {enemy_status['current_intent']}")
        print(f"  情报置信度: {enemy_status['intel_confidence']*100:.0f}%")
        print(f"\n航空队状态：")
        print(f"  总计: {enemy_status['air_groups']['total']}个")
        print(f"  就绪: {enemy_status['air_groups']['ready']}个")
        print(f"  损失: {enemy_status['air_groups']['destroyed']}个")
    
    print("\n✓ 敌方AI会自主决策：侦察、攻击、撤退\n")


def demo_ship_damage():
    """演示舰船伤害系统"""
    print("=" * 60)
    print("演示4: 舰船伤害系统")
    print("=" * 60)
    
    from core.ship_damage import ShipDamageManager, DamageType
    
    # 创建约克城号伤害管理器
    yorktown = ShipDamageManager("约克城号", "carrier")
    
    # 显示初始状态（约克城在珊瑚海受损）
    print("\n约克城号初始状态（珊瑚海战后）：")
    print(yorktown.get_detailed_report())
    
    # 模拟受到攻击
    print("\n模拟受到炸弹命中...")
    report = yorktown.apply_damage(DamageType.BOMB_HIT, 0.4)
    print(f"伤害报告: {report.description}")
    
    if report.fire_started:
        print("🔥 引发火灾！")
    
    print("\n当前状态：")
    print(yorktown.get_detailed_report())
    
    print("\n✓ 伤害系统包含：部位伤害、火灾、进水、损管\n")


def demo_air_combat():
    """演示空中战斗"""
    print("=" * 60)
    print("演示5: 空中战斗模拟")
    print("=" * 60)
    
    from core.air_combat import AirCombatSimulator, CombatUnit
    
    simulator = AirCombatSimulator()
    
    # 模拟CAP拦截
    print("\n场景：CAP拦截来袭日军攻击波次")
    print("-" * 40)
    
    cap_fighters = CombatUnit(
        id="CAP",
        name="F4F野猫战斗机",
        type="fighter",
        count=8,
        pilot_skill=0.7
    )
    
    incoming = {
        'fighters': 12,
        'bombers': 18,
        'torpedo': 12
    }
    
    print(f"美军CAP: {cap_fighters.count}架F4F")
    print(f"来袭日军: {incoming['fighters']}架零式, "
          f"{incoming['bombers']}架九九舰爆, "
          f"{incoming['torpedo']}架九七舰攻")
    print()
    
    result = simulator.simulate_cap_intercept(cap_fighters, incoming)
    print(f"拦截结果: {result.description}")
    print(f"  击落敌机: {result.defender_losses}架")
    print(f"  CAP损失: {result.attacker_losses}架")
    
    print("\n✓ 空战系统包含：CAP拦截、空战、防空火力\n")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("  中途岛战役指挥游戏 - 战斗系统优化演示")
    print("=" * 60 + "\n")
    
    try:
        demo_navigation_advisor()
        demo_battle_system()
        demo_enemy_ai()
        demo_ship_damage()
        demo_air_combat()
        
        print("=" * 60)
        print("所有演示完成！")
        print("=" * 60)
        print("\n新增功能总结：")
        print("1. ✓ 航海参谋自然语言命令（航向、速度、燃料）")
        print("2. ✓ 敌方AI系统（智能侦察、攻击、撤退）")
        print("3. ✓ 空中战斗模拟（CAP、拦截、防空）")
        print("4. ✓ 舰船伤害系统（部位伤害、损管）")
        print("5. ✓ 战斗系统集成到游戏主循环")
        print()
        
    except Exception as e:
        print(f"\n演示出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
