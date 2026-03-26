# -*- coding: utf-8 -*-
"""
参谋AI导航功能单元测试

测试内容：
1. 自然语言命令解析
2. 与参谋AI对话（接入Kimi模型）
3. 航向/速度设置的准确性
4. 燃料计算的正确性
5. 边界情况处理
"""

import sys
sys.path.insert(0, '.')

import unittest
from datetime import datetime


class TestNavigationCommandParser(unittest.TestCase):
    """测试导航命令解析器"""
    
    def setUp(self):
        from staff.navigation_advisor import NavigationCommandParser
        self.parser = NavigationCommandParser()
    
    def test_parse_heading_numeric(self):
        """测试数字航向解析"""
        test_cases = [
            ("航向090度", 90),
            ("转向270", 270),
            ("heading 180", 180),
            ("course: 45", 45),
            ("转到 135 度", 135),
        ]
        
        for text, expected in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse(text)
                self.assertEqual(result.params.get('heading'), expected)
                self.assertGreater(result.confidence, 0.8)
    
    def test_parse_heading_direction(self):
        """测试方向词解析"""
        test_cases = [
            ("转向东北", 45),
            ("航向正北", 0),
            ("转到西北方向", 315),
            ("向东南航行", 135),
        ]
        
        for text, expected in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse(text)
                self.assertEqual(result.params.get('heading'), expected)
    
    def test_parse_speed(self):
        """测试速度命令解析"""
        test_cases = [
            ("速度25节", 25),
            ("speed 30", 30),
            ("全速前进", 30),
            ("巡航速度", 20),
            ("经济航速", 15),
            ("停止", 0),
        ]
        
        for text, expected in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse(text)
                self.assertEqual(result.params.get('speed'), expected)
    
    def test_invalid_input(self):
        """测试无效输入处理"""
        test_cases = [
            "航向500度",  # 超出范围
            "速度abc",    # 无效数字
            "",           # 空字符串
            "   ",        # 空白
            "未知命令",   # 不相关文本
        ]
        
        for text in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse(text)
                # 无效输入应该返回低置信度或UNKNOWN
                self.assertTrue(
                    result.confidence < 0.6 or 
                    result.intent.name == 'UNKNOWN'
                )


class TestFleetCommandAdvisor(unittest.TestCase):
    """测试舰队命令顾问（集成测试）"""
    
    def test_setUp(self):
        from game import MidwayCommanderGame
        self.game = MidwayCommanderGame()
        self.game.start_game()
        # 获取导航官
        from staff.staff_manager import StaffRole
        nav_officer = self.game.staff_manager.get_staff(StaffRole.NAVIGATION)
        if nav_officer and hasattr(nav_officer, 'advisor'):
            self.advisor = nav_officer.advisor
        else:
            self.advisor = None
    
    def test_set_course_execution(self):
        """测试设置航向执行"""
        if not self.advisor:
            self.skipTest("Advisor not initialized")
        
        initial_heading = self.game.player_fleet.heading
        
        # 执行转向命令
        result = self.advisor.process_command("航向090度")
        
        # 验证结果
        self.assertTrue(result['success'])
        self.assertEqual(self.game.player_fleet.heading, 90)
        self.assertNotEqual(initial_heading, self.game.player_fleet.heading)
    
    def test_set_speed_execution(self):
        """测试设置速度执行"""
        if not self.advisor:
            self.skipTest("Advisor not initialized")
        
        # 执行调速命令
        result = self.advisor.process_command("速度25节")
        
        # 验证结果
        self.assertTrue(result['success'])
        self.assertEqual(self.game.player_fleet.speed, 25)
    
    def test_fuel_calculation(self):
        """测试燃料计算"""
        if not self.advisor:
            self.skipTest("Advisor not initialized")
        
        # 查询燃料状态
        result = self.advisor.process_command("燃料状态")
        
        # 验证返回信息包含燃料数据
        self.assertTrue(result['success'])
        self.assertIn('燃料', result['message'])


class TestStaffDialogueIntegration(unittest.TestCase):
    """测试参谋对话集成（通过游戏主类）"""
    
    def setUp(self):
        from game import MidwayCommanderGame
        self.game = MidwayCommanderGame()
        self.game.start_game()
    
    def test_navigation_dialogue_set_course(self):
        """测试通过对话设置航向"""
        result = self.game.process_player_command("导航官，航向180度")
        
        self.assertTrue(result['success'])
        self.assertEqual(result.get('staff'), 'navigation')
        self.assertEqual(self.game.player_fleet.heading, 180)
    
    def test_navigation_dialogue_set_speed(self):
        """测试通过对话设置速度"""
        result = self.game.process_player_command("导航官，全速前进")
        
        self.assertTrue(result['success'])
        self.assertEqual(self.game.player_fleet.speed, 30)
    
    def test_navigation_dialogue_status_query(self):
        """测试状态查询对话"""
        result = self.game.process_player_command("导航官，当前状态")
        
        self.assertTrue(result['success'])
        self.assertIn('舰队状态', result['message'])
    
    def test_navigation_dialogue_fuel_query(self):
        """测试燃料查询对话"""
        result = self.game.process_player_command("导航官，燃料状态")
        
        self.assertTrue(result['success'])
        self.assertIn('燃料', result['message'])
    
    def test_navigation_dialogue_recommendation(self):
        """测试航线建议对话"""
        result = self.game.process_player_command("导航官，建议航线")
        
        # 可能有API调用失败的情况，但应该返回成功
        if result['success']:
            self.assertIn('航线', result['message'])


class TestNavigationEdgeCases(unittest.TestCase):
    """测试导航边界情况"""
    
    def setUp(self):
        from game import MidwayCommanderGame
        self.game = MidwayCommanderGame()
        self.game.start_game()
    
    def test_rapid_course_changes(self):
        """测试快速连续转向"""
        headings = [0, 90, 180, 270, 0]
        
        for heading in headings:
            result = self.game.process_player_command(f"导航官，航向{heading:03d}度")
            self.assertTrue(result['success'])
            self.assertEqual(self.game.player_fleet.heading, heading)
    
    def test_speed_boundary_values(self):
        """测试速度边界值"""
        test_cases = [
            ("速度0节", 0),      # 最小值
            ("速度35节", 35),    # 最大值
            ("速度-5节", 0),     # 负数应被限制为0
            ("速度50节", 35),    # 超最大值应被限制
        ]
        
        for command, expected in test_cases:
            with self.subTest(command=command):
                self.game.process_player_command(f"导航官，{command}")
                self.assertEqual(self.game.player_fleet.speed, expected)
    
    def test_mixed_navigation_commands(self):
        """测试混合导航命令"""
        # 先设置航向
        self.game.process_player_command("导航官，航向090度")
        self.assertEqual(self.game.player_fleet.heading, 90)
        
        # 再设置速度
        self.game.process_player_command("导航官，速度20节")
        self.assertEqual(self.game.player_fleet.speed, 20)
        
        # 验证两者都生效
        self.assertEqual(self.game.player_fleet.heading, 90)
        self.assertEqual(self.game.player_fleet.speed, 20)


def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("参谋AI导航功能单元测试")
    print("=" * 60)
    print()
    
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试类
    suite.addTests(loader.loadTestsFromTestCase(TestNavigationCommandParser))
    suite.addTests(loader.loadTestsFromTestCase(TestFleetCommandAdvisor))
    suite.addTests(loader.loadTestsFromTestCase(TestStaffDialogueIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestNavigationEdgeCases))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出摘要
    print()
    print("=" * 60)
    print("测试结果摘要")
    print("=" * 60)
    print(f"测试总数: {result.testsRun}")
    print(f"通过: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    
    if result.failures:
        print()
        print("失败的测试:")
        for test, trace in result.failures:
            print(f"  - {test}")
    
    if result.errors:
        print()
        print("出错的测试:")
        for test, trace in result.errors:
            print(f"  - {test}")
            print(f"    {trace[:200]}...")
    
    print()
    print("=" * 60)
    if result.wasSuccessful():
        print("✅ 所有测试通过！")
    else:
        print("❌ 部分测试失败")
    print("=" * 60)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
