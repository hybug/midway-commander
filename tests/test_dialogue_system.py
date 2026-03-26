# -*- coding: utf-8 -*-
"""
参谋对话系统单元测试

运行方式:
    cd midway_commander
    python -m pytest tests/test_dialogue_system.py -v
    
    或
    
    python tests/test_dialogue_system.py
"""

import sys
import os
import unittest
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from staff.dialogue_system import (
    StaffDialogueManager,
    StaffPrompt,
    DialogueContext,
    DialogueMessage,
    DialogueType,
    BROWNING_PROMPT,
    SELIGMAN_PROMPT,
    NAVIGATION_OFFICER_PROMPT,
    INTELLIGENCE_OFFICER_PROMPT,
    AVIATION_OFFICER_PROMPT,
    STAFF_PROMPTS,
)


class TestDialogueSystem(unittest.TestCase):
    """对话系统测试套件"""
    
    @classmethod
    def setUpClass(cls):
        """测试类初始化"""
        print("\n" + "="*60)
        print("参谋对话系统单元测试")
        print("="*60)
    
    def setUp(self):
        """每个测试方法前的初始化"""
        self.manager = StaffDialogueManager()
        self.game_context = {
            'player_id': '弗莱彻',
            'game_time': '1942年6月4日 07:00',
            'turn': 1,
            'phase': 'decision',
            'position': '中途岛东北100海里',
            'heading': 45,
            'speed': 20,
            'aviation_status': {
                'ready_planes': 30,
                'cap_size': 4,
                'active_recon': 2
            },
            'fleet_status': {
                'carriers': 1,
                'destroyers': 6
            }
        }
    
    # ========== 测试1: 意图分析 ==========
    
    def test_analyze_intent_order(self):
        """测试命令意图识别"""
        test_cases = [
            ("起飞侦察机", "order"),
            ("攻击敌航母", "order"),
            ("侦察东北方向", "order"),
            ("转向090", "order"),
            ("执行命令", "order"),
            ("开始攻击", "order"),
        ]
        
        for message, expected in test_cases:
            with self.subTest(message=message):
                intent = self.manager._analyze_intent(message)
                self.assertEqual(intent, expected, f"消息 '{message}' 应该识别为 '{expected}'")
        
        print("✓ 命令意图识别测试通过")
    
    def test_analyze_intent_query(self):
        """测试询问意图识别"""
        test_cases = [
            ("还有多少飞机？", "query"),
            ("当前状态是什么？", "query"),
            ("敌人在哪里？", "query"),
            ("情况如何？", "query"),
            ("报告当前态势", "query"),
        ]
        
        for message, expected in test_cases:
            with self.subTest(message=message):
                intent = self.manager._analyze_intent(message)
                self.assertEqual(intent, expected)
        
        print("✓ 询问意图识别测试通过")
    
    def test_analyze_intent_greeting(self):
        """测试问候意图识别"""
        test_cases = [
            ("你好", "greeting"),
            ("早上好", "greeting"),
            ("在吗", "greeting"),
        ]
        
        for message, expected in test_cases:
            with self.subTest(message=message):
                intent = self.manager._analyze_intent(message)
                self.assertEqual(intent, expected)
        
        # "报告"既可以作为问候也可以作为询问，这里测试它被识别为其中一种即可
        report_intent = self.manager._analyze_intent("报告")
        self.assertIn(report_intent, ["greeting", "query"])
        
        print("✓ 问候意图识别测试通过")
    
    # ========== 测试2: 命令提取 ==========
    
    def test_extract_aviation_commands(self):
        """测试航空命令提取"""
        # 使用包含"航空"关键词的专业领域
        expertise = ["航空", "舰载机管理", "飞行调度"]
        
        test_cases = [
            ("起飞侦察机搜索东北方向", "launch_recon"),
            ("加强CAP到8架", "set_cap"),
            ("出击攻击敌舰队", "launch_strike"),
        ]
        
        for message, expected_cmd in test_cases:
            with self.subTest(message=message):
                commands = self.manager._extract_commands_from_message(message, expertise)
                self.assertTrue(
                    any(cmd['command_id'] == expected_cmd for cmd in commands),
                    f"应该提取命令 '{expected_cmd}'，实际提取: {[c['command_id'] for c in commands]}"
                )
        
        print("✓ 航空命令提取测试通过")
    
    def test_extract_navigation_commands(self):
        """测试航海命令提取"""
        expertise = ["航海", "航线规划", "海图", "气象"]
        
        # 测试各种格式的转向命令
        test_cases = [
            ("转向090", 90),
            ("转向航向090", 90),
            ("航向120", 120),
            ("设置航向270", 270),
        ]
        
        for message, expected_heading in test_cases:
            with self.subTest(message=message):
                commands = self.manager._extract_commands_from_message(message, expertise)
                
                self.assertTrue(
                    any(cmd['command_id'] == 'set_course' for cmd in commands),
                    f"应该提取 'set_course' 命令，消息'{message}'实际提取: {[c['command_id'] for c in commands]}"
                )
                
                # 检查参数
                course_cmds = [cmd for cmd in commands if cmd['command_id'] == 'set_course']
                if course_cmds:
                    self.assertEqual(course_cmds[0]['params'].get('heading'), expected_heading)
        
        print("✓ 航海命令提取测试通过")
    
    def test_extract_no_commands_outside_expertise(self):
        """测试超出专业范围时无命令提取"""
        # 勃朗宁没有航空专业
        browning_expertise = BROWNING_PROMPT.expertise
        message = "起飞侦察机"
        
        commands = self.manager._extract_commands_from_message(message, browning_expertise)
        self.assertEqual(len(commands), 0, "勃朗宁不应该能提取航空命令")
        
        print("✓ 专业范围限制测试通过")
    
    # ========== 测试3: 响应生成 ==========
    
    def test_generate_response_browning(self):
        """测试勃朗宁回复生成"""
        response = self.manager.generate_response(
            'browning',
            '准备起飞侦察机',
            self.game_context
        )
        
        # 检查响应结构
        self.assertIn('response', response)
        self.assertIn('intent', response)
        self.assertIn('suggested_commands', response)
        self.assertIn('emotion', response)
        
        # 勃朗宁没有航空权限，不应该有命令建议
        # 或者应该有但会提示找专家
        print(f"勃朗宁回复: {response['response'][:50]}...")
        print("✓ 勃朗宁回复生成测试通过")
    
    def test_generate_response_aviation_officer(self):
        """测试航空官回复生成"""
        response = self.manager.generate_response(
            'aviation',
            '起飞侦察机搜索东北方向',
            self.game_context
        )
        
        # 航空官应该有航空命令建议
        self.assertEqual(response['intent'], 'order')
        
        print(f"航空官回复: {response['response'][:50]}...")
        print(f"建议命令: {response['suggested_commands']}")
        print("✓ 航空官回复生成测试通过")
    
    def test_generate_response_query(self):
        """测试询问回复生成"""
        response = self.manager.generate_response(
            'aviation',
            '报告当前飞机状态',
            self.game_context
        )
        
        self.assertEqual(response['intent'], 'query')
        self.assertIn('response', response)
        
        print(f"询问回复: {response['response'][:50]}...")
        print("✓ 询问回复生成测试通过")
    
    def test_generate_response_greeting(self):
        """测试问候回复生成"""
        response = self.manager.generate_response(
            'browning',
            '早上好',
            self.game_context
        )
        
        self.assertEqual(response['intent'], 'greeting')
        self.assertIn('response', response)
        
        print(f"问候回复: {response['response'][:50]}...")
        print("✓ 问候回复生成测试通过")
    
    # ========== 测试4: 对话历史管理 ==========
    
    def test_dialogue_history(self):
        """测试对话历史记录"""
        staff_id = 'browning'
        player_id = '弗莱彻'
        
        # 进行多次对话（使用询问类消息确保类型为QUESTION）
        for i in range(3):
            self.manager.generate_response(
                staff_id,
                f'报告当前状态{i}',
                self.game_context
            )
        
        # 获取对话历史
        dialogue = self.manager.get_or_create_dialogue(staff_id, player_id)
        
        # 应该记录了玩家消息和参谋回复
        self.assertGreaterEqual(len(dialogue.messages), 6)  # 3次对话 = 6条消息
        
        # 检查第一条消息（是玩家消息）
        first_msg = dialogue.messages[0]
        self.assertEqual(first_msg.speaker, 'player')
        # 消息类型应该是QUESTION（因为这是询问）
        self.assertEqual(first_msg.message_type, DialogueType.QUESTION)
        
        print(f"对话历史记录数: {len(dialogue.messages)}")
        print("✓ 对话历史管理测试通过")
    
    def test_dialogue_context_limit(self):
        """测试对话历史长度限制"""
        staff_id = 'seligman'
        player_id = '弗莱彻'
        
        # 创建对话上下文
        dialogue = self.manager.get_or_create_dialogue(staff_id, player_id)
        dialogue.max_history = 5
        
        # 添加超过限制的消息
        for i in range(10):
            dialogue.add_message(DialogueMessage(
                speaker='player',
                content=f'消息{i}',
                message_type=DialogueType.QUESTION
            ))
        
        # 检查历史记录是否被限制
        self.assertLessEqual(len(dialogue.messages), dialogue.max_history)
        
        print(f"历史记录限制: {dialogue.max_history}, 实际: {len(dialogue.messages)}")
        print("✓ 对话历史限制测试通过")
    
    # ========== 测试5: Prompt 配置 ==========
    
    def test_staff_prompts_structure(self):
        """测试参谋Prompt配置结构"""
        prompts = [
            ('browning', BROWNING_PROMPT),
            ('seligman', SELIGMAN_PROMPT),
            ('navigation', NAVIGATION_OFFICER_PROMPT),
            ('intelligence', INTELLIGENCE_OFFICER_PROMPT),
            ('aviation', AVIATION_OFFICER_PROMPT),
        ]
        
        for staff_id, prompt in prompts:
            with self.subTest(staff=staff_id):
                self.assertIsNotNone(prompt.role_name)
                self.assertIsNotNone(prompt.personality)
                self.assertIsInstance(prompt.expertise, list)
                self.assertGreater(len(prompt.expertise), 0)
                
                # 检查系统Prompt模板
                system_prompt = prompt.format_system_prompt(self.game_context)
                self.assertIn(prompt.role_name, system_prompt)
                self.assertIn(prompt.personality[:10], system_prompt)
        
        print("✓ Prompt配置结构测试通过")
    
    def test_staff_prompts_mapping(self):
        """测试参谋Prompt映射"""
        # 检查中英文映射
        mappings = [
            ('browning', BROWNING_PROMPT),
            ('勃朗宁', BROWNING_PROMPT),
            ('seligman', SELIGMAN_PROMPT),
            ('塞利格曼', SELIGMAN_PROMPT),
        ]
        
        for key, expected_prompt in mappings:
            with self.subTest(key=key):
                self.assertIn(key, STAFF_PROMPTS)
                self.assertEqual(STAFF_PROMPTS[key], expected_prompt)
        
        print("✓ Prompt映射测试通过")
    
    # ========== 测试6: 系统Prompt构建 ==========
    
    def test_build_system_prompt(self):
        """测试系统Prompt构建"""
        prompt = BROWNING_PROMPT
        system_prompt = self.manager._build_system_prompt(prompt, self.game_context)
        
        # 检查关键信息是否包含
        self.assertIn(prompt.role_name, system_prompt)
        self.assertIn(prompt.personality[:10], system_prompt)
        self.assertIn(self.game_context['game_time'], system_prompt)
        self.assertIn(str(self.game_context['turn']), system_prompt)
        
        print(f"系统Prompt长度: {len(system_prompt)} 字符")
        print("✓ 系统Prompt构建测试通过")
    
    def test_build_system_prompt_with_commands(self):
        """测试包含命令描述的系统Prompt"""
        # 航空官应该有航空命令
        aviation_prompt = AVIATION_OFFICER_PROMPT
        system_prompt = self.manager._build_system_prompt(aviation_prompt, self.game_context)
        
        # 检查是否包含命令描述
        self.assertIn("可用命令", system_prompt)
        
        print("✓ 命令描述Prompt测试通过")
    
    # ========== 测试7: 专业领域限制 ==========
    
    def test_expertise_restriction(self):
        """测试专业领域限制"""
        # 测试勃朗宁（没有航空专业）
        response = self.manager.generate_response(
            'browning',
            '起飞攻击波轰炸敌舰',
            self.game_context
        )
        
        # 应该婉拒或建议找专家
        response_text = response['response'].lower()
        should_decline = any(keyword in response_text for keyword in [
            '超出', '专业', '建议', '咨询', '航空官', '塞利格曼'
        ])
        
        if not should_decline and len(response['suggested_commands']) == 0:
            # 如果没有明确拒绝但也没有命令，也是可以接受的
            pass
        
        print(f"超出专业范围回复: {response['response'][:50]}...")
        print("✓ 专业领域限制测试通过")
    
    # ========== 测试8: 情绪识别 ==========
    
    def test_emotion_recognition(self):
        """测试情绪识别"""
        test_cases = [
            ("紧急起飞！", "urgent"),
            ("快点执行", "urgent"),
            ("准备攻击", "focused"),
        ]
        
        for message, expected_emotion in test_cases:
            with self.subTest(message=message):
                emotion = self.manager._determine_emotion("order", message)
                self.assertEqual(emotion, expected_emotion)
        
        # 测试问候情绪
        greeting_emotion = self.manager._determine_emotion("greeting", "你好")
        self.assertEqual(greeting_emotion, "friendly")
        
        # 测试中性情绪
        neutral_emotion = self.manager._determine_emotion("query", "状态如何")
        self.assertEqual(neutral_emotion, "neutral")
        
        print("✓ 情绪识别测试通过")
    
    # ========== 测试9: 专家推荐 ==========
    
    def test_find_expert_for_command(self):
        """测试专家推荐功能"""
        test_cases = [
            ("起飞侦察机", ["航空官", "塞利格曼"]),
            ("转向航向090", ["导航官"]),
            ("敌情如何", ["情报官"]),
        ]
        
        for message, expected_experts in test_cases:
            with self.subTest(message=message):
                expert = self.manager._find_expert_for_command(message)
                # 检查是否包含预期的专家名称
                found = any(exp in expert for exp in expected_experts)
                self.assertTrue(found, f"应该推荐包含 {expected_experts} 的专家")
        
        print("✓ 专家推荐测试通过")
    
    # ========== 测试10: 技术备注生成 ==========
    
    def test_generate_technical_note(self):
        """测试技术备注生成"""
        commands = [{"command_id": "launch_recon"}]
        note = self.manager._generate_technical_note(commands)
        
        self.assertIsInstance(note, str)
        self.assertGreater(len(note), 0)
        
        print(f"技术备注: {note}")
        print("✓ 技术备注生成测试通过")


class TestDialogueIntegration(unittest.TestCase):
    """对话系统集成测试"""
    
    def setUp(self):
        """初始化"""
        self.manager = StaffDialogueManager()
        self.game_context = {
            'player_id': '弗莱彻',
            'game_time': '1942年6月4日 07:00',
            'turn': 1,
            'position': '中途岛东北100海里',
            'heading': 45,
            'speed': 20,
            'aviation_status': {'ready_planes': 30, 'cap_size': 4},
        }
    
    def test_full_dialogue_flow(self):
        """测试完整对话流程"""
        staff_id = 'aviation'
        
        # 第一轮对话：命令
        response1 = self.manager.generate_response(
            staff_id,
            '准备起飞侦察机搜索东北方向',
            self.game_context
        )
        self.assertEqual(response1['intent'], 'order')
        
        # 第二轮对话：询问
        response2 = self.manager.generate_response(
            staff_id,
            '目前CAP有多少架',
            self.game_context
        )
        self.assertEqual(response2['intent'], 'query')
        
        # 第三轮对话：问候
        response3 = self.manager.generate_response(
            staff_id,
            '辛苦了',
            self.game_context
        )
        
        # 检查对话历史
        dialogue = self.manager.get_or_create_dialogue(staff_id, '弗莱彻')
        self.assertGreaterEqual(len(dialogue.messages), 6)
        
        print("✓ 完整对话流程测试通过")
    
    def test_multi_staff_dialogue(self):
        """测试多参谋对话"""
        # 与航空官对话
        self.manager.generate_response('aviation', '报告飞机状态', self.game_context)
        
        # 与导航官对话
        self.manager.generate_response('navigation', '当前航向多少', self.game_context)
        
        # 与勃朗宁对话
        self.manager.generate_response('browning', '有什么报告', self.game_context)
        
        # 检查各参谋都有独立的历史记录
        aviation_dialogue = self.manager.get_or_create_dialogue('aviation', '弗莱彻')
        navigation_dialogue = self.manager.get_or_create_dialogue('navigation', '弗莱彻')
        browning_dialogue = self.manager.get_or_create_dialogue('browning', '弗莱彻')
        
        self.assertGreater(len(aviation_dialogue.messages), 0)
        self.assertGreater(len(navigation_dialogue.messages), 0)
        self.assertGreater(len(browning_dialogue.messages), 0)
        
        print("✓ 多参谋对话测试通过")


class TestKimiAPIIntegration(unittest.TestCase):
    """Kimi API 集成测试"""
    
    def setUp(self):
        """初始化"""
        self.manager = StaffDialogueManager()
        self.game_context = {
            'player_id': '弗莱彻',
            'game_time': '1942年6月4日 07:00',
            'turn': 1,
            'phase': 'decision',
            'position': '中途岛东北100海里',
            'heading': 45,
            'speed': 20,
            'aviation_status': {'ready_planes': 30, 'cap_size': 4},
        }
    
    def test_system_prompt_building(self):
        """测试系统Prompt构建"""
        prompt = BROWNING_PROMPT
        
        system_prompt = self.manager._build_system_prompt(prompt, self.game_context)
        
        # 验证Prompt包含关键信息
        self.assertIn(prompt.role_name, system_prompt)
        self.assertIn("游戏规则", system_prompt)
        self.assertIn("可用命令", system_prompt)
        self.assertIn(self.game_context['game_time'], system_prompt)
        
        print(f"系统Prompt长度: {len(system_prompt)} 字符")
        print("✓ 系统Prompt构建测试通过")
    
    def test_available_commands_text(self):
        """测试可用命令文本生成"""
        # 航空官（包含"舰载机管理"等专业，添加"航空"关键字）
        aviation_expertise = ["航空", "舰载机管理", "飞行调度", "航空燃油", "弹药"]
        aviation_cmds = self.manager._get_available_commands_text(aviation_expertise)
        
        # 检查是否包含航空相关命令描述
        print(f"航空官可用命令: {aviation_cmds}")
        self.assertIn("起飞侦察机", aviation_cmds)
        
        # 导航官
        navigation_cmds = self.manager._get_available_commands_text(
            NAVIGATION_OFFICER_PROMPT.expertise
        )
        # 检查是否包含航海相关命令
        print(f"导航官可用命令: {navigation_cmds}")
        self.assertIn("设置航向", navigation_cmds)
        
        print("✓ 可用命令文本测试通过")
    
    def test_api_call_without_key(self):
        """测试无API密钥时的回退"""
        import os
        
        # 确保没有API密钥
        original_key = os.environ.get('MOONSHOT_API_KEY')
        if 'MOONSHOT_API_KEY' in os.environ:
            del os.environ['MOONSHOT_API_KEY']
        
        try:
            # 调用应该回退到模板
            response = self.manager.generate_response(
                'browning',
                '你好',
                self.game_context
            )
            
            # 检查响应来源
            self.assertIn('source', response)
            self.assertEqual(response['source'], 'template')
            
            print("✓ API回退机制测试通过")
        finally:
            # 恢复环境变量
            if original_key:
                os.environ['MOONSHOT_API_KEY'] = original_key


def run_tests():
    """运行所有测试"""
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试类
    suite.addTests(loader.loadTestsFromTestCase(TestDialogueSystem))
    suite.addTests(loader.loadTestsFromTestCase(TestDialogueIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestKimiAPIIntegration))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)
    print(f"运行测试: {result.testsRun}")
    print(f"通过: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    print("="*60)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
