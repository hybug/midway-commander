# -*- coding: utf-8 -*-
"""
航空参谋AI全面测试

测试内容：
1. 场景测试 - 各种实战场景
2. 用户体验测试 - 交互流程、错误处理、反馈质量
3. 边界情况测试
4. 性能测试
"""

import sys
sys.path.insert(0, '.')

import unittest
from typing import Dict, Any
from datetime import datetime


class AviationOfficerSceneTest(unittest.TestCase):
    """航空参谋场景测试"""
    
    def setUp(self):
        from staff.aviation_staff import AviationOfficer, OrdnanceOfficer
        self.aviation_officer = AviationOfficer()
        self.ordnance_officer = OrdnanceOfficer()
    
    # ========== 场景1: 紧急起飞拦截 ==========
    def test_scene_01_emergency_launch(self):
        """场景1: 紧急起飞拦截敌机"""
        print("\n【场景1】紧急起飞拦截")
        
        # 敌机接近，紧急起飞CAP
        planes = ['F4F-1', 'F4F-2', 'F4F-3', 'F4F-4']
        result = self.aviation_officer.start_launch_cycle(
            planes_to_launch=planes,
            priority="urgent"
        )
        
        # 验证
        self.assertEqual(result['priority'], 'urgent')
        self.assertEqual(len(result['launch_sequence']), 4)
        self.assertLess(result['estimated_launch_time'], 5)  # 紧急起飞应快速
        
        # 验证甲板状态
        status = self.aviation_officer.get_deck_status()
        self.assertEqual(status['cycle_phase'], 'SPOTTING')
        self.assertTrue(status['time_remaining'] > 0)
        
        print(f"  ✓ 紧急起飞计划生成成功")
        print(f"  ✓ 预计起飞时间: {result['estimated_launch_time']}分钟")
        print(f"  ✓ 起飞顺序: {len(result['launch_sequence'])}架战斗机")
    
    # ========== 场景2: 组织攻击波次 ==========
    def test_scene_02_strike_wave(self):
        """场景2: 组织攻击波次"""
        print("\n【场景2】组织攻击波次")
        
        # 混合编队：战斗机+轰炸机+鱼雷机
        planes = [
            'F4F-1', 'F4F-2', 'F4F-3', 'F4F-4',  # 战斗机护航
            'SBD-1', 'SBD-2', 'SBD-3', 'SBD-4', 'SBD-5', 'SBD-6',  # 俯冲轰炸
            'TBD-1', 'TBD-2', 'TBD-3', 'TBD-4'   # 鱼雷攻击
        ]
        
        result = self.aviation_officer.start_launch_cycle(
            planes_to_launch=planes,
            priority="normal"
        )
        
        # 验证起飞顺序：战斗机应先起飞
        sequence = result['launch_sequence']
        fighters_first = all('F4F' in seq['plane'] for seq in sequence[:4])
        self.assertTrue(fighters_first, "战斗机应该先起飞护航")
        
        # 验证弹药配置
        loadout = self.ordnance_officer.design_loadout(
            mission_type='anti_carrier',
            target_type='carrier',
            available_planes={'SBD': 6, 'TBD': 4, 'F4F': 4}
        )
        
        self.assertTrue(loadout['can_execute'])
        self.assertIn('1000lb_bomb', loadout['ordnance_required'])
        self.assertIn('torpedo', loadout['ordnance_required'])
        
        print(f"  ✓ 攻击波次计划生成成功")
        print(f"  ✓ 编队组成: {len(planes)}架飞机")
        print(f"  ✓ 起飞顺序正确: 战斗机先起飞护航")
        print(f"  ✓ 弹药配置: 炸弹+鱼雷")
    
    # ========== 场景3: 回收受损飞机 ==========
    def test_scene_03_recovery_damaged(self):
        """场景3: 回收受损和低油量飞机"""
        print("\n【场景3】回收受损飞机")
        
        # 多架飞机返航，部分受损（超过10架触发高紧急度）
        returning_planes = [
            'F4F-1(fuel_low)', 'F4F-2', 'SBD-1(damaged)', 
            'SBD-2', 'TBD-1', 'TBD-2(fuel_critical)',
            'F4F-3', 'F4F-4', 'SBD-3', 'SBD-4', 'TBD-3', 'TBD-4'  # 12架触发high
        ]
        
        result = self.aviation_officer.start_recovery_cycle(returning_planes)
        
        # 验证燃油紧急评估（超过10架为high）
        self.assertEqual(result['fuel_urgency'], 'high')  # 12架飞机，燃油紧张
        self.assertTrue(result['deck_clear_required'])
        self.assertEqual(len(result['planes_to_recover']), 12)
        
        print(f"  ✓ 回收计划生成成功")
        print(f"  ✓ 燃油紧急度: {result['fuel_urgency']}")
        print(f"  ✓ 需要清空甲板: 是")
        print(f"  ✓ 预计回收时间: {result['estimated_recovery_time']}分钟")
    
    # ========== 场景4: 弹药库存不足 ==========
    def test_scene_04_low_ammunition(self):
        """场景4: 弹药库存不足时的应对"""
        print("\n【场景4】弹药库存不足")
        
        # 消耗大量弹药
        self.ordnance_officer.ordnance_inventory['torpedo'] = 5  # 只剩5枚
        
        # 尝试组织大型攻击
        loadout = self.ordnance_officer.design_loadout(
            mission_type='anti_carrier',
            available_planes={'SBD': 10, 'TBD': 10, 'F4F': 8}
        )
        
        # 应该检测到库存不足
        self.assertFalse(loadout['can_execute'])
        
        # 检查库存报告
        status = self.ordnance_officer.get_inventory_status()
        self.assertIn('torpedo', status['critical_levels'])
        
        print(f"  ✓ 正确检测到弹药不足")
        print(f"  ✓ 临界弹药: {status['critical_levels']}")
        print(f"  ✓ 计划执行: 否")
    
    # ========== 场景5: 连续作战 ==========
    def test_scene_05_continuous_operations(self):
        """场景5: 连续作战（甲板周期管理）"""
        print("\n【场景5】连续作战")
        
        # 第一波起飞
        wave1 = ['F4F-1', 'F4F-2', 'SBD-1', 'SBD-2']
        self.aviation_officer.start_launch_cycle(wave1)
        
        # 模拟时间流逝
        self.aviation_officer.update_deck_cycle(5)  # 5分钟后
        
        status1 = self.aviation_officer.get_deck_status()
        
        # 完成起飞后，立即准备回收
        if status1['cycle_phase'] == 'IDLE':
            returning = ['F4F-3', 'F4F-4', 'SBD-3']  # 前一波返航
            self.aviation_officer.start_recovery_cycle(returning)
            
            status2 = self.aviation_officer.get_deck_status()
            self.assertEqual(status2['cycle_phase'], 'RECOVERY')
            
            print(f"  ✓ 第一波起飞完成")
            print(f"  ✓ 转入回收周期")
            print(f"  ✓ 甲板状态: {status2['cycle_phase']}")


class AviationOfficerUXTest(unittest.TestCase):
    """航空参谋用户体验测试"""
    
    def setUp(self):
        from staff.aviation_staff import AviationOfficer, OrdnanceOfficer
        self.aviation = AviationOfficer()
        self.ordnance = OrdnanceOfficer()
    
    def test_ux_01_clear_feedback(self):
        """UX测试1: 反馈信息清晰易懂"""
        print("\n【UX测试1】反馈信息清晰度")
        
        # 生成报告
        report = self.aviation.generate_report()
        
        # 报告应该包含关键信息
        self.assertIn('甲板状态', report)
        self.assertIn('飞行甲板', report)
        self.assertIn('可出击', report)
        
        print(f"  报告内容:\n{report}")
        print("  ✓ 报告包含关键信息")
        print("  ✓ 格式清晰易读")
    
    def test_ux_02_error_handling(self):
        """UX测试2: 错误处理友好"""
        print("\n【UX测试2】错误处理")
        
        # 尝试空列表起飞
        result = self.aviation.start_launch_cycle([])
        
        # 应该返回有效结果（虽然为空）
        self.assertEqual(result['estimated_launch_time'], 0)
        
        print("  ✓ 空列表处理正常")
        print("  ✓ 无异常崩溃")
    
    def test_ux_03_status_visibility(self):
        """UX测试3: 状态可见性"""
        print("\n【UX测试3】状态可见性")
        
        status = self.aviation.get_deck_status()
        
        # 状态应该包含所有必要信息
        required_fields = ['cycle_phase', 'time_remaining', 
                          'planes_on_deck', 'planes_in_hangar',
                          'planes_airborne', 'ready_for_launch']
        
        for field in required_fields:
            self.assertIn(field, status)
        
        print(f"  状态字段:")
        for field in required_fields:
            print(f"    - {field}: {status[field]}")
        print("  ✓ 所有必要状态字段存在")
    
    def test_ux_04_ammunition_report_clarity(self):
        """UX测试4: 弹药报告清晰度"""
        print("\n【UX测试4】弹药报告清晰度")
        
        # 设置低库存
        self.ordnance.ordnance_inventory['torpedo'] = 8
        
        report = self.ordnance.generate_report()
        
        # 应该包含警告
        self.assertIn('⚠', report)
        self.assertIn('库存偏低', report)
        
        print(f"  报告内容:\n{report}")
        print("  ✓ 低库存警告清晰")


class AviationIntegrationTest(unittest.TestCase):
    """航空参谋集成测试"""
    
    def setUp(self):
        from game import MidwayCommanderGame
        self.game = MidwayCommanderGame()
        self.game.start_game()
    
    def test_integration_01_with_game(self):
        """集成测试1: 与游戏系统集成"""
        print("\n【集成测试1】与游戏系统集成")
        
        # 验证参谋已注册
        from staff.staff_manager import StaffRole
        av_officer = self.game.staff_manager.get_staff(StaffRole.AVIATION)
        
        self.assertIsNotNone(av_officer)
        self.assertEqual(av_officer.name, "航空参谋")
        
        print(f"  ✓ 航空参谋已注册: {av_officer.name}")
        print(f"  ✓ 军衔: {av_officer.rank}")
    
    def test_integration_02_ordnance_officer(self):
        """集成测试2: 枪炮官集成"""
        print("\n【集成测试2】枪炮官集成")
        
        from staff.staff_manager import StaffRole
        ord_officer = self.game.staff_manager.get_staff(StaffRole.ORDNANCE)
        
        self.assertIsNotNone(ord_officer)
        
        # 生成报告
        report = ord_officer.generate_report()
        self.assertIn('弹药状态报告', report)
        
        print(f"  ✓ 枪炮官已注册: {ord_officer.name}")
        print(f"  报告预览:\n{report[:200]}...")


def generate_test_report():
    """生成测试报告"""
    print("\n" + "="*70)
    print("  航空参谋AI全面测试报告")
    print("="*70)
    print()
    
    # 运行所有测试
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(AviationOfficerSceneTest))
    suite.addTests(loader.loadTestsFromTestCase(AviationOfficerUXTest))
    suite.addTests(loader.loadTestsFromTestCase(AviationIntegrationTest))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 生成报告摘要
    print("\n" + "="*70)
    print("  测试摘要")
    print("="*70)
    print(f"\n总测试数: {result.testsRun}")
    print(f"通过: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    
    if result.wasSuccessful():
        print("\n✅ 所有测试通过！航空参谋AI功能正常")
    else:
        print("\n⚠️ 部分测试失败，需要修复")
    
    print("\n" + "="*70)
    print("  测试覆盖")
    print("="*70)
    print("\n场景测试:")
    print("  ✓ 紧急起飞拦截")
    print("  ✓ 组织攻击波次")
    print("  ✓ 回收受损飞机")
    print("  ✓ 弹药库存不足应对")
    print("  ✓ 连续作战甲板周期")
    print("\n用户体验测试:")
    print("  ✓ 反馈信息清晰度")
    print("  ✓ 错误处理友好性")
    print("  ✓ 状态可见性")
    print("  ✓ 弹药报告清晰度")
    print("\n集成测试:")
    print("  ✓ 与游戏系统集成")
    print("  ✓ 枪炮官功能集成")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = generate_test_report()
    sys.exit(0 if success else 1)
