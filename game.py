# -*- coding: utf-8 -*-
"""
游戏主类 (Game Main Class) - 完整版

整合所有系统：
- 回合制游戏流程
- 地图系统
- 命令系统
- 通信系统（语言对话 + 电报）
- 参谋Prompt系统
"""

import time
import random
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from core.telegram_system import TelegramSystem, TelegramPriority
from core.game_clock import TurnClock, GamePhase
from core.event_system import EventSystem, EventType
from core.turn_manager import TurnManager
from core.map_system import TacticalMap, MapCoordinate
from core.command_system import CommandExecutor, create_default_registry
from core.communication_system import CommunicationManager, CommunicationType
from core.combat_integrator import CombatIntegrator
from core.strike_commander import StrikeCommander
from core.historical_events import HistoricalEventManager

from commanders.spruance import Spruance
from commanders.browning import Browning
from commanders.seligman import Seligman

from staff.staff_manager import StaffManager, StaffRole
from staff.naval_staff import NavigationOfficer, IntelligenceOfficer
from staff.aviation_staff import AviationOfficer, OrdnanceOfficer
from staff.dialogue_system import StaffDialogueManager
from staff.goal_driven_navigation import GoalDrivenNavigationOfficer

from aviation.aviation_manager import AviationManager

from fleet.fleet import Fleet
from fleet.resource_manager import ResourceManager
from fleet.ship import ShipType, ShipStatus

from scenarios.midway_scenario import MidwayScenario


class MidwayCommanderGame:
    """
    中途岛战役电报指挥游戏主类 - 完整版
    
    核心玩法：通过自然语言与参谋沟通，影响游戏角色行为
    """
    
    def __init__(self):
        """初始化游戏"""
        print("=" * 60)
        print("中途岛战役电报指挥游戏 v0.3.0")
        print("Midway Telegram Commander - Natural Language Edition")
        print("=" * 60)
        
        # 核心系统
        self.telegram_system = TelegramSystem(base_delay=1.0)
        self.game_clock = TurnClock()
        self.event_system = EventSystem()
        self.turn_manager = TurnManager(self.game_clock, self.event_system)
        
        # 地图系统
        self.map = TacticalMap()
        
        # 命令系统
        self.command_registry = create_default_registry()
        self.command_executor = CommandExecutor(self.command_registry)
        
        # 场景
        self.scenario = MidwayScenario()
        
        # 玩家信息
        self.player_name = "法兰克·杰克·弗莱彻"
        self.player_rank = "少将"
        self.player_unit = "TF17"
        
        # 通信系统（整合语言对话和电报）
        self.communication = CommunicationManager(self.player_name, self.player_unit)
        
        # AI指挥官（外部单位）
        self.spruance = Spruance()
        self.browning_external = Browning()
        self.seligman_external = Seligman()
        
        # 参谋管理（同船参谋）
        self.staff_manager = StaffManager()
        self._setup_staff()
        
        # 航空管理
        self.aviation = AviationManager(carrier_name="USS Yorktown")
        
        # 资源管理
        self.resources = ResourceManager()
        
        # 舰队
        self.player_fleet = self.scenario.get_player_fleet()
        self.ally_fleet = self.scenario.get_ally_fleet()
        self.enemy_fleet = self.scenario.get_enemy_fleet()
        
        # 初始化舰队位置到地图
        self._init_fleet_positions()
        
        # 游戏状态
        self.is_running = False
        self.game_ended = False
        self.victory = None
        
        # 战斗系统
        self.combat = CombatIntegrator(self)
        
        # 攻击指挥系统
        self.strike_commander = StrikeCommander(self)
        
        # 历史事件系统
        self.historical_events = HistoricalEventManager(self)
        
        # 目标导向导航系统（新增）
        self.goal_navigation = GoalDrivenNavigationOfficer(self)
        
        # 注册回调
        self._setup_callbacks()
        self._setup_callbacks()
        
        # 历史记录
        self.command_history: List[Dict] = []
        
        # 回合内消息队列
        self.pending_messages: List[str] = []
        
    def _setup_staff(self):
        """设置参谋部"""
        # 航海参谋
        nav_officer = NavigationOfficer()
        nav_officer.set_game(self)
        self.staff_manager.register_staff(StaffRole.NAVIGATION, nav_officer)
        
        # 情报参谋
        intel_officer = IntelligenceOfficer()
        self.staff_manager.register_staff(StaffRole.INTELLIGENCE, intel_officer)
        
        # 航空参谋
        av_officer = AviationOfficer()
        self.staff_manager.register_staff(StaffRole.AVIATION, av_officer)
        
        # 枪炮官
        ord_officer = OrdnanceOfficer()
        self.staff_manager.register_staff(StaffRole.ORDNANCE, ord_officer)
        
        # 参谋长（同船）
        self.staff_manager.register_staff(StaffRole.CHIEF_OF_STAFF, Browning())
        
        # 作战参谋（同船）
        self.staff_manager.register_staff(StaffRole.OPERATIONS, Seligman())
    
    def _init_fleet_positions(self):
        """初始化舰队位置"""
        # 玩家舰队TF17初始位置（中途岛东北约100海里）
        midway = self.map.waypoints['midway'].position
        player_pos = midway.move(100, 45)  # 东北方向100海里
        self.map.add_unit('TF17', player_pos)
        self.player_fleet.position = (player_pos.x, player_pos.y)
        
        # 友军舰队TF16初始位置
        ally_pos = midway.move(120, 40)  # 东北偏北120海里
        self.map.add_unit('TF16', ally_pos)
        self.ally_fleet.position = (ally_pos.x, ally_pos.y)
        
        # 敌军舰队初始位置（东北约200海里）
        enemy_pos = midway.move(200, 45)
        self.map.add_unit('KIDO_BUTAI', enemy_pos)
        self.enemy_fleet.position = (enemy_pos.x, enemy_pos.y)
    
    def _setup_callbacks(self):
        """设置事件回调"""
        # 阶段回调
        self.turn_manager.register_phase_handler(GamePhase.INTEL, self._on_intel_phase)
        self.turn_manager.register_phase_handler(GamePhase.EXECUTION, self._on_execution_phase)
        
    def start_game(self) -> Dict[str, Any]:
        """开始游戏"""
        print("\n" + "=" * 60)
        print("游戏开始！")
        print(f"时间: {self.game_clock.get_formatted_time()}")
        print(f"身份: {self.player_rank} {self.player_name}")
        print(f"指挥: {self.player_unit}")
        print("=" * 60)
        
        # 显示初始简报
        self._show_initial_briefing()
        
        # 启动系统
        self.is_running = True
        self.game_clock.start()
        self.turn_manager.start_turn()
        
        # 发送初始通信
        self._send_initial_communications()
        
        return {
            'success': True,
            'message': '游戏开始',
            'time': self.game_clock.get_formatted_time(),
            'turn': self.game_clock.turn_number,
            'phase': self.game_clock.current_phase.value,
            'player': {
                'name': self.player_name,
                'rank': self.player_rank,
                'unit': self.player_unit
            }
        }
    
    def _show_initial_briefing(self):
        """显示初始简报"""
        info = self.scenario.get_scenario_info()
        tf17_pos = self.map.get_fleet_relative_position('TF17', 'midway')
        
        print("\n【作战简报】")
        print(f"战役: {info['name']}")
        print(f"日期: {info['date']} {info['start_time']}")
        print(f"你的角色: {info['player_role']}")
        print(f"作战目标: {info['objective']}")
        print(f"\n当前位置: {tf17_pos.get('description', '未知')}")
        print(f"距离中途岛: {tf17_pos.get('distance', '未知')}海里")
        
        print("\n【游戏机制】")
        print("本游戏采用回合制，每回合代表15分钟")
        print("\n通信方式:")
        print("  🗣️ 语言对话 - 与同船参谋直接对话")
        print("  📜 电报 - 与其他舰队、外部单位通信")
        print("\n对话方式:")
        print("  直接输入对参谋说的话，如：")
        print("    '勃朗宁，准备起飞侦察机'")
        print("    '塞利格曼，评估当前态势'")
        print("    '航空官，报告飞机状态'")
        print("\n命令方式:")
        print("  发给 [外部单位] [内容] - 发送电报")
        print("    例: '发给 斯普鲁恩斯 请求配合攻击'")
        print("\n使用 'next' 或 '下一步' 进入下一阶段")
        print("使用 'help' 查看所有命令")
        
    def _send_initial_communications(self):
        """发送初始通信"""
        # 勃朗宁的问候
        self.communication.communicate(
            'browning',
            '报告长官，参谋部已准备就绪。',
            self._get_game_context()
        )
        
        # 斯普鲁恩斯的电报（外部）
        self.communication.communicate(
            'spruance',
            'TF16已就位，等待作战指示。',
            self._get_game_context()
        )
    
    def _get_game_context(self) -> Dict[str, Any]:
        """获取当前游戏上下文"""
        tf17_pos = self.map.get_unit_position('TF17')
        
        return {
            'player_id': self.player_name,
            'game_time': self.game_clock.get_formatted_time(),
            'turn': self.game_clock.turn_number,
            'phase': self.game_clock.current_phase.value,
            'position': tf17_pos,
            'heading': self.player_fleet.heading,
            'speed': self.player_fleet.speed,
            'aviation_status': self.aviation.get_status_report(),
            'fleet_status': self.player_fleet.get_status_report(),
            'weather': self.map.weather
        }
    
    def process_player_command(self, command: str) -> Dict[str, Any]:
        """
        处理玩家命令/对话
        
        核心玩法：解析自然语言，区分对话和电报
        """
        command = command.strip()
        
        if not command:
            return {'success': False, 'message': "请输入命令或对话"}
        
        # 记录
        self.command_history.append({
            'time': self.game_clock.get_formatted_time(),
            'turn': self.game_clock.turn_number,
            'phase': self.game_clock.current_phase.value,
            'command': command
        })
        
        cmd_lower = command.lower()
        
        # ========== 系统命令 ==========
        if cmd_lower in ['next', '下一步', 'n']:
            return self.next_phase()
        if cmd_lower in ['end', '结束回合', 'e']:
            return self._end_turn_now()
        if cmd_lower in ['help', '帮助', '?']:
            return {'success': True, 'message': self._get_help_text()}
        if cmd_lower in ['status', '状态']:
            return {'success': True, 'message': self._get_status_report(), 'type': 'status'}
        if cmd_lower in ['time', '时间', 't']:
            return self._get_time_info()
        if cmd_lower in ['map', '地图']:
            return self._get_map_info()
        if cmd_lower in ['comm', '通信', '消息']:
            return self._get_communication_summary()
        if cmd_lower in ['telegrams', '电报']:
            return self._check_telegrams()
        if cmd_lower in ['attack', '攻击']:
            return self._handle_attack_command()
        if cmd_lower in ['battle', '战斗']:
            return self._get_battle_status()
        if cmd_lower in ['events', '事件']:
            return self._get_historical_events()
        if cmd_lower in ['strike', '出击']:
            return self._handle_strike_command()
        if cmd_lower in ['targets', '目标']:
            return self._get_available_targets()
        
        # ========== 目标导向导航命令（新增）==========
        if cmd_lower in ['mission', '任务', 'goal', '目标']:
            return self._handle_goal_navigation()
        
        # 检查是否为目标导向任务的执行或选择
        if cmd_lower.startswith('执行方案') or cmd_lower.startswith('选择方案'):
            return self._handle_mission_selection(command)
        
        # ========== 电报命令（发给外部）==========
        if command.startswith("发给") or command.startswith("to "):
            return self._handle_telegram_command(command)
        
        # ========== 自然语言对话（同船参谋）==========
        # 检查是否为目标导向导航任务描述（新增）
        if self._is_goal_navigation_request(command):
            return self.process_goal_command(command)
        
        # 尝试解析为对参谋的对话
        dialogue_result = self._handle_dialogue(command)
        if dialogue_result:
            return dialogue_result
        
        # ========== 命令系统 ==========
        # 尝试通过命令系统解析
        return self._execute_command(command)
    
    def _handle_dialogue(self, text: str) -> Optional[Dict[str, Any]]:
        """
        处理与参谋的自然语言对话
        
        解析玩家输入，判断是否在跟某个参谋对话
        """
        # 检查是否以参谋名称开头
        staff_mapping = {
            '勃朗宁': 'browning',
            '塞利格曼': 'seligman',
            '导航官': 'navigation',
            '情报官': 'intelligence',
            '航空官': 'aviation',
            '枪炮官': 'ordnance',
        }
        
        # 检查开头是否匹配参谋名称
        for name, staff_id in staff_mapping.items():
            if text.startswith(name) or text.startswith(f"{name}，") or text.startswith(f"{name},"):
                # 提取消息内容（去掉参谋名称）
                message = text
                for prefix in [f"{name}，", f"{name},", f"{name} ", name]:
                    if message.startswith(prefix):
                        message = message[len(prefix):].strip()
                        break
                
                # 特殊处理：航海参谋的自然语言命令
                if staff_id == 'navigation':
                    nav_officer = self.staff_manager.get_staff(StaffRole.NAVIGATION)
                    if nav_officer and hasattr(nav_officer, 'process_natural_command'):
                        result = nav_officer.process_natural_command(message)
                        # 无论成功失败都返回结果，不再尝试通用对话
                        if result['success']:
                            return {
                                'success': True,
                                'type': 'dialogue',
                                'staff': staff_id,
                                'player_message': message,
                                'response': result['message'],
                                'executed_commands': [result.get('action', 'command')],
                                'message': f"[{name}]\n{result['message']}"
                            }
                        else:
                            return {
                                'success': False,
                                'type': 'dialogue',
                                'staff': staff_id,
                                'player_message': message,
                                'response': result.get('message', '命令执行失败'),
                                'message': f"[{name}]\n{result.get('message', '命令执行失败')}"
                            }
                
                # 进行对话
                record = self.communication.communicate(
                    staff_id, message, self._get_game_context()
                )
                
                # 如果有建议的命令，执行它们
                suggested_commands = record.metadata.get('suggested_commands', [])
                executed_commands = []
                
                for cmd_info in suggested_commands:
                    result = self._execute_direct_command(
                        cmd_info['command_id'], 
                        cmd_info.get('params', {})
                    )
                    if result['success']:
                        executed_commands.append(cmd_info['command_id'])
                
                response_text = record.response
                if executed_commands:
                    response_text += f"\n[已执行: {', '.join(executed_commands)}]"
                
                return {
                    'success': True,
                    'type': 'dialogue',
                    'staff': staff_id,
                    'player_message': message,
                    'response': response_text,
                    'executed_commands': executed_commands,
                    'message': f"[{name}]\n{response_text}"
                }
        
        return None
    
    def _handle_telegram_command(self, command: str) -> Dict[str, Any]:
        """处理电报命令"""
        # 解析命令
        if command.startswith("发给"):
            parts = command[2:].strip().split(' ', 1)
        else:
            parts = command[3:].strip().split(' ', 1)
        
        if len(parts) < 2:
            return {'success': False, 'message': "格式错误。示例: 发给 斯普鲁恩斯 请配合我攻击"}
        
        recipient_name = parts[0].strip()
        content = parts[1].strip()
        
        # 发送电报
        record = self.communication.communicate(
            recipient_name, content, self._get_game_context()
        )
        
        # 外部单位回复
        if recipient_name.lower() in ['spruance', '斯普鲁恩斯']:
            response = self._generate_ai_response('spruance', content)
            return {
                'success': True,
                'type': 'telegram',
                'recipient': recipient_name,
                'content': content,
                'response': response,
                'message': f"📜 电报已发送至 {recipient_name}\n等待回复...\n\n[回复]\n{response}"
            }
        
        return {
            'success': True,
            'type': 'telegram',
            'recipient': recipient_name,
            'content': content,
            'message': f"📜 电报已发送至 {recipient_name}"
        }
    
    def _execute_command(self, command: str) -> Dict[str, Any]:
        """通过命令系统执行命令"""
        context = {
            **self._get_game_context(),
            'permission': 'player',
            'game': self
        }
        
        result = self.command_executor.parse_and_execute(
            command, context, self.player_name
        )
        
        return {
            'success': result.success,
            'message': result.message,
            'type': 'command',
            'data': result.data
        }
    
    def _execute_direct_command(self, command_id: str, params: Dict) -> Dict[str, Any]:
        """直接执行命令"""
        context = {
            **self._get_game_context(),
            'permission': 'player',
            'game': self
        }
        
        result = self.command_executor.execute_direct(
            command_id, context, params, self.player_name
        )
        
        return {
            'success': result.success,
            'message': result.message,
            'data': result.data
        }
    
    def _generate_ai_response(self, ai_id: str, message: str) -> str:
        """生成AI回复"""
        if ai_id == 'spruance':
            context = self._get_game_context()
            interpretation = self.spruance.interpret_order(message, context)
            
            if interpretation['will_comply']:
                return f"收到你的命令。{interpretation['modifications'][0] if interpretation['modifications'] else '将按指示执行。'}\nTF16准备就绪。"
            else:
                return f"收到命令，但有一些顾虑:\n{interpretation['questions'][0] if interpretation['questions'] else '建议重新评估当前态势。'}"
        
        return "收到，请等待回复。"
    
    def _get_help_text(self) -> str:
        """获取帮助文本"""
        lines = [
            "【可用命令】",
            "",
            "回合控制:",
            "  next/下一步/n - 进入下一阶段",
            "  end/结束回合/e - 立即结束当前回合",
            "",
            "信息查询:",
            "  help/帮助 - 显示此帮助",
            "  status/状态 - 显示整体状态",
            "  time/时间 - 显示当前回合和时间",
            "  map/地图 - 显示地图信息",
            "  comm/通信 - 显示通信摘要",
            "",
            "战斗命令:",
            "  attack/攻击 - 显示攻击选项",
            "  battle/战斗 - 显示战斗状态",
            "  targets/目标 - 显示可用攻击目标",
            "  events/事件 - 显示历史事件简报",
            "",
            "目标导向导航（新增）:",
            "  mission/任务/goal/目标 - 创建新的任务规划",
            "  例: '2日内抵达中途岛攻击范围'",
            "  执行方案1/2/3 - 选择并执行航线方案",
            "",
            "与参谋对话（直接输入）:",
            "  勃朗宁 [内容] - 与参谋长对话",
            "  塞利格曼 [内容] - 与作战参谋对话",
            "  导航官 [内容] - 与导航官对话",
            "  情报官 [内容] - 与情报官对话",
            "  航空官 [内容] - 与航空官对话",
            "  例: '航空官，准备起飞侦察机'",
            "",
            "发送电报（外部单位）:",
            "  发给 [单位] [内容]",
            "  单位: 斯普鲁恩斯 (TF16)",
            "  例: '发给 斯普鲁恩斯 请求配合攻击'",
        ]
        return "\n".join(lines)
    
    def _get_status_report(self) -> str:
        """获取状态报告"""
        tf17_pos = self.map.get_fleet_relative_position('TF17', 'midway')
        
        lines = [
            f"【当前状态】第{self.game_clock.turn_number}回合 - {self.game_clock.get_formatted_time()}",
            f"阶段: {self.game_clock.get_phase_name()}",
            f"位置: {tf17_pos.get('description', '未知')}",
            f"航向: {self.player_fleet.heading}度 速度: {self.player_fleet.speed}节",
            "",
            self.aviation.get_detailed_report(),
            "",
            f"CAP: {self.aviation.cap_size}架",
            f"侦察中: {len(self.aviation.active_recon)}架",
        ]
        
        # 添加战斗状态概要
        if hasattr(self, 'combat'):
            battle = self.combat.get_battle_status()
            enemy = battle['enemy']
            ships = battle['ships']
            
            lines.extend([
                "",
                "【战斗概要】",
                f"日军警戒: {enemy['alert_level']}",
            ])
            
            # 约克城状态
            yorktown = ships.get('yorktown', {})
            lines.append(f"约克城号: {yorktown.get('total_integrity', 0)*100:.0f}%")
            
            # 日军航母击沉情况
            sunk = enemy.get('losses', {}).get('carriers', 0)
            if sunk > 0:
                lines.append(f"已击沉日军航母: {sunk}艘")
        
        return "\n".join(lines)
    
    def _get_time_info(self) -> Dict[str, Any]:
        """获取时间信息"""
        return {
            'success': True,
            'message': f"第{self.game_clock.turn_number}回合 - {self.game_clock.get_formatted_time()}",
            'turn': self.game_clock.turn_number,
            'time': self.game_clock.get_formatted_time(),
            'phase': self.game_clock.current_phase.value,
            'phase_name': self.game_clock.get_phase_name()
        }
    
    def _get_map_info(self) -> Dict[str, Any]:
        """获取地图信息"""
        tf17_pos = self.map.get_unit_position('TF17')
        tf16_pos = self.map.get_unit_position('TF16')
        enemy_pos = self.map.get_unit_position('KIDO_BUTAI')
        
        lines = [
            "【战术地图】",
            f"天气: 能见度{self.map.weather['visibility']:.0f}海里, "
            f"云量{self.map.weather['cloud_cover']:.0%}, "
            f"风速{self.map.weather['wind_speed']}节",
            "",
            "【单位位置】",
        ]
        
        if tf17_pos:
            rel = self.map.get_fleet_relative_position('TF17', 'midway')
            lines.append(f"TF17 (你): {rel.get('description', '未知')}")
        
        if tf16_pos:
            dist_to_tf17 = tf17_pos.distance_to(tf16_pos) if tf17_pos else 0
            lines.append(f"TF16 (友军): 距离你约{dist_to_tf17:.0f}海里")
        
        if enemy_pos and tf17_pos:
            dist = tf17_pos.distance_to(enemy_pos)
            lines.append(f"敌军 (机动部队): 距离你约{dist:.0f}海里")
        
        return {
            'success': True,
            'message': "\n".join(lines),
            'type': 'map_info'
        }
    
    def _get_communication_summary(self) -> Dict[str, Any]:
        """获取通信摘要"""
        summary = self.communication.get_communication_summary()
        pending = self.communication.get_pending_messages()
        
        lines = [
            "【通信摘要】",
            f"待处理消息: {summary['pending_count']}条",
            f"  - 电报: {summary['pending_telegrams']}条",
            f"  - 无线电: {summary['pending_radio']}条",
            "",
            "【最近通信】",
        ]
        
        for record in summary['recent_communications'][-3:]:
            type_emoji = "🗣️" if record['type'] == 'DIALOGUE' else "📜"
            lines.append(f"{type_emoji} [{record['sender']}] {record['content'][:30]}...")
        
        return {
            'success': True,
            'message': "\n".join(lines),
            'pending_count': summary['pending_count'],
            'type': 'comm_summary'
        }
    
    def _handle_attack_command(self) -> Dict[str, Any]:
        """处理攻击命令"""
        if not hasattr(self, 'combat'):
            return {'success': False, 'message': '战斗系统未初始化'}
        
        # 获取可用的飞机
        ready = self.aviation.get_ready_planes()
        
        if ready['total'] < 12:
            return {
                'success': False, 
                'message': '可用飞机不足（至少需要12架），无法发动有效攻击'
            }
        
        # 获取目标状态
        battle_status = self.combat.get_battle_status()
        enemy_ships = battle_status['ships']
        
        lines = [
            "【发动攻击】",
            "",
            "可用兵力:",
            f"  SBD俯冲轰炸机: {ready['SBD']}架",
            f"  TBD鱼雷机: {ready['TBD']}架",
            f"  F4F战斗机: {ready['F4F']}架",
            "",
            "目标状态:",
        ]
        
        for name, status in enemy_ships.items():
            if name in ['赤城', '加贺', '苍龙', '飞龙']:
                integrity = status['total_integrity']
                sinking = "💀 正在沉没" if status['is_sinking'] else ""
                lines.append(f"  {name}: {integrity*100:.0f}% {sinking}")
        
        lines.extend([
            "",
            "使用方法:",
            "  与航空参谋对话：",
            "    '塞利格曼，组织攻击波次攻击赤城'",
            "    '航空官，起飞所有SBD攻击加贺'",
            "",
            "  或直接指定：",
            "    'attack akagi' 或 '攻击 赤城'",
        ])
        
        return {
            'success': True,
            'message': "\n".join(lines),
            'type': 'attack_info'
        }
    
    def _get_battle_status(self) -> Dict[str, Any]:
        """获取战斗状态"""
        if not hasattr(self, 'combat'):
            return {'success': False, 'message': '战斗系统未初始化'}
        
        battle_status = self.combat.get_battle_status()
        enemy = battle_status['enemy']
        ships = battle_status['ships']
        
        lines = [
            "【战斗状态】",
            "",
            f"日军警戒等级: {enemy['alert_level']}",
            f"当前意图: {enemy['current_intent']}",
            f"情报置信度: {enemy['intel_confidence']*100:.0f}%",
            "",
            "日军航空队:",
            f"  总计: {enemy['air_groups']['total']}个",
            f"  就绪: {enemy['air_groups']['ready']}个",
            f"  已出动: {enemy['air_groups']['launched']}个",
            f"  损失: {enemy['air_groups']['destroyed']}个",
            "",
            "舰船状态:",
        ]
        
        # 约克城
        yorktown = ships.get('yorktown', {})
        lines.append(f"  约克城号: {yorktown.get('total_integrity', 0)*100:.0f}%")
        if yorktown.get('is_sinking'):
            lines.append("    ⚠️ 正在沉没！")
        if yorktown.get('active_fires', 0) > 0:
            lines.append(f"    🔥 火灾: {yorktown['active_fires']}处")
        if yorktown.get('active_floodings', 0) > 0:
            lines.append(f"    💧 进水: {yorktown['active_floodings']}处")
        
        lines.append("")
        lines.append("日军航母:")
        for name in ['赤城', '加贺', '苍龙', '飞龙']:
            if name in ships:
                status = ships[name]
                integrity = status.get('total_integrity', 1.0)
                sinking = "💀 正在沉没" if status.get('is_sinking') else ""
                lines.append(f"  {name}: {integrity*100:.0f}% {sinking}")
        
        return {
            'success': True,
            'message': "\n".join(lines),
            'type': 'battle_status'
        }
    
    def _get_historical_events(self) -> Dict[str, Any]:
        """获取历史事件简报"""
        if not hasattr(self, 'historical_events'):
            return {'success': False, 'message': '历史事件系统未初始化'}
        
        briefing = self.historical_events.get_briefing(self.game_clock.current_time)
        
        return {
            'success': True,
            'message': briefing,
            'type': 'historical_events'
        }
    
    def _handle_strike_command(self) -> Dict[str, Any]:
        """处理出击命令"""
        if not hasattr(self, 'strike_commander'):
            return {'success': False, 'message': '攻击指挥系统未初始化'}
        
        return self._get_available_targets()
    
    def _get_available_targets(self) -> Dict[str, Any]:
        """获取可用攻击目标"""
        if not hasattr(self, 'strike_commander'):
            return {'success': False, 'message': '攻击指挥系统未初始化'}
        
        targets = self.strike_commander.get_available_targets()
        aircraft = self.strike_commander.get_available_aircraft()
        
        if not targets:
            return {
                'success': True,
                'message': '当前没有可用的攻击目标（所有日军航母已被击沉或未发现）'
            }
        
        lines = [
            "【攻击目标】",
            "",
            "可用兵力:",
            f"  SBD俯冲轰炸机: {aircraft['sbd']}架",
            f"  TBD鱼雷机: {aircraft['tbd']}架",
            f"  F4F战斗机: {aircraft['f4f']}架",
            "",
            "可选择的目标:",
        ]
        
        for i, target in enumerate(targets, 1):
            lines.append(f"  {i}. {target['name']} ({target['code']})")
            lines.append(f"     状态: {target['integrity']*100:.0f}%")
            lines.append(f"     距离: 约{target['distance']}海里")
            lines.append(f"     描述: {target['description']}")
            lines.append("")
        
        lines.extend([
            "使用方法:",
            "  与航空参谋对话组织攻击：",
            "    '塞利格曼，组织攻击波次攻击赤城'",
            "    '航空官，起飞所有SBD攻击加贺'",
        ])
        
        return {
            'success': True,
            'message': "\n".join(lines),
            'type': 'strike_targets',
            'targets': targets
        }
    
    def _check_telegrams(self) -> Dict[str, Any]:
        """检查电报"""
        pending = self.communication.get_pending_messages(CommunicationType.TELEGRAM)
        
        if not pending:
            return {'success': True, 'message': "没有未读电报", 'type': 'telegrams'}
        
        lines = [f"【未读电报】共{len(pending)}封"]
        
        for record in pending:
            lines.append(f"\n[{record.sender}]")
            lines.append(record.content)
            self.communication.mark_as_read(record.id)
        
        return {
            'success': True,
            'message': "\n".join(lines),
            'type': 'telegrams'
        }
    
    # ========== 回合管理 ==========
    
    def next_phase(self) -> Dict[str, Any]:
        """进入下一阶段"""
        result = self.turn_manager.advance_phase()
        
        if result.get('turn_ended'):
            self._update_systems_for_turn()
        
        return result
    
    def _end_turn_now(self) -> Dict[str, Any]:
        """立即结束当前回合"""
        result = self.turn_manager.skip_to_phase(GamePhase.RESOLUTION)
        if not result.get('turn_ended'):
            result = self.turn_manager.advance_phase()
        return result
    
    def _update_systems_for_turn(self):
        """为整个回合更新系统状态"""
        # 更新地图（移动舰队）
        self._update_fleet_movements()
        
        # 更新战斗系统
        if hasattr(self, 'combat'):
            self.combat.update(
                self.game_clock.turn_number,
                self.game_clock.current_time,
            )
        
        # 更新历史事件系统
        if hasattr(self, 'historical_events'):
            self.historical_events.update(self.game_clock.current_time)
            self.historical_events.check_conditional_events()
        
        # 更新电报系统
        self.communication.update(15)
        
        # 更新航空状态
        self.aviation.update(15)
        
        # 更新资源
        self.resources.update(0.25, self.player_fleet.speed)
        
        # 更新天气
        self.map.update_weather()
        
        # 检查随机事件
        self._check_random_events()
        
        # 更新目标导向导航任务进度（新增）
        if hasattr(self, 'goal_navigation') and self.goal_navigation.mission_plan:
            progress_report = self.goal_navigation.update_execution()
            if progress_report:
                self.pending_messages.append(f"\n🧭 {progress_report}")
        
        # 检查胜利条件
        self._check_victory_condition()
    
    def _update_fleet_movements(self):
        """更新舰队移动"""
        # 更新TF17位置
        if self.player_fleet.speed > 0:
            old_pos = self.map.get_unit_position('TF17')
            if old_pos:
                new_pos = old_pos.move(
                    self.player_fleet.speed * 0.25,  # 15分钟 = 0.25小时
                    self.player_fleet.heading
                )
                self.map.move_unit('TF17', new_pos)
                self.player_fleet.position = (new_pos.x, new_pos.y)
        
        # AI控制TF16移动
        self.ally_fleet.move(0.25)
        
        # 敌军移动（简化）
        self.enemy_fleet.move(0.25)
    
    def _on_intel_phase(self):
        """情报阶段处理"""
        self.pending_messages.append(f"\n=== 第{self.game_clock.turn_number}回合：{self.game_clock.get_phase_name()} ===")
        
        # 更新地图对象的发现状态
        # 检查是否有新的接触
        self._check_detection()
    
    def _check_detection(self):
        """检查单位间相互发现"""
        tf17_pos = self.map.get_unit_position('TF17')
        enemy_pos = self.map.get_unit_position('KIDO_BUTAI')
        
        if tf17_pos and enemy_pos:
            distance = tf17_pos.distance_to(enemy_pos)
            detection_chance = self.map.get_detection_chance(tf17_pos, enemy_pos, 0)
            
            # 侦察机增加发现概率
            if self.aviation.active_recon:
                recon_pos = tf17_pos.move(150, self.player_fleet.heading)  # 侦察机位置简化处理
                detection_chance = max(detection_chance, 
                                      self.map.get_detection_chance(recon_pos, enemy_pos, 5000))
            
            if random.random() < detection_chance:
                # 发现敌军
                self.pending_messages.append("⚠️ 发现敌舰队！")
                self.communication.send_radio(
                    "侦察机飞行员",
                    f"发现敌舰队！距离约{distance:.0f}海里！"
                )
    
    def _on_execution_phase(self):
        """执行阶段处理"""
        # AI指挥官行动
        pass
    
    def _check_random_events(self):
        """检查随机事件"""
        if random.random() < 0.15 and self.aviation.active_recon:
            self._generate_contact_report()
    
    def _generate_contact_report(self):
        """生成接触报告"""
        tf17_pos = self.map.get_unit_position('TF17')
        enemy_pos = self.map.get_unit_position('KIDO_BUTAI')
        
        if tf17_pos and enemy_pos:
            bearing = tf17_pos.bearing_to(enemy_pos)
            distance = tf17_pos.distance_to(enemy_pos)
            
            report = (
                f"【侦察报告】\n"
                f"发现敌舰队！\n"
                f"方位: {bearing}度\n"
                f"距离: 约{distance:.0f}海里\n"
                f"识别: 航母2艘，护航舰艇若干"
            )
            
            self.communication.send_radio("侦察机飞行员", report)
    
    def _check_victory_condition(self):
        """检查胜利条件"""
        enemy_carriers = [s for s in self.enemy_fleet.ships if s.ship_type == ShipType.CARRIER]
        sunk_enemy_carriers = [s for s in enemy_carriers if s.status == ShipStatus.SUNK]
        
        if len(sunk_enemy_carriers) >= 2:
            self.game_ended = True
            self.victory = True
            self.is_running = False
            self.pending_messages.append("\n🎉 胜利！日军机动部队遭受重创！")
        
        player_carriers = self.player_fleet.get_carriers()
        sunk_player_carriers = [s for s in player_carriers if s.status == ShipStatus.SUNK]
        
        if len(sunk_player_carriers) == len(player_carriers):
            self.game_ended = True
            self.victory = False
            self.is_running = False
            self.pending_messages.append("\n💀 失败... 舰队遭受重创")
    
    def _handle_goal_navigation(self) -> Dict[str, Any]:
        """处理目标导向导航任务"""
        if not hasattr(self, 'goal_navigation'):
            return {'success': False, 'message': '目标导向导航系统未初始化'}
        
        # 检查是否有正在进行的任务
        if self.goal_navigation.mission_plan and self.goal_navigation.mission_plan.status == "executing":
            return {
                'success': False,
                'message': '已有任务正在执行中。使用 "任务状态" 查看进度，或等待完成后再创建新任务。'
            }
        
        # 返回任务规划提示
        lines = [
            "【目标导向任务规划】",
            "",
            "请描述您的任务目标，例如：",
            "  • \"2日内抵达中途岛舰载机攻击范围\"",
            "  • \"48小时内到达中途岛附近，保持隐蔽\"",
            "  • \"尽快支援中途岛，避开日军侦察\"",
            "",
            "参谋将根据目标自动生成多个航线方案供您选择。",
        ]
        
        return {
            'success': True,
            'message': '\n'.join(lines),
            'type': 'goal_navigation_prompt'
        }
    
    def _handle_mission_selection(self, command: str) -> Dict[str, Any]:
        """处理任务方案选择"""
        if not hasattr(self, 'goal_navigation'):
            return {'success': False, 'message': '目标导向导航系统未初始化'}
        
        # 解析方案编号
        match = re.search(r'(?:执行|选择)方案\s*(\d+)', command.lower())
        if not match:
            return {'success': False, 'message': '请指定方案编号，如 "执行方案1"'}
        
        plan_index = int(match.group(1))
        
        result = self.goal_navigation.select_and_execute_plan(plan_index)
        return result
    
    def _is_goal_navigation_request(self, text: str) -> bool:
        """判断是否为目标导向导航请求"""
        # 检查是否包含时间约束
        time_keywords = ['日内', '小时', '天内', '日后', '之前', '以内']
        has_time_constraint = any(kw in text for kw in time_keywords)
        
        # 检查是否包含目标位置
        location_keywords = ['中途岛', '目标', '区域', '范围', '附近']
        has_location = any(kw in text for kw in location_keywords)
        
        # 检查是否包含行动意图
        action_keywords = ['抵达', '到达', '前往', '支援', '赶到', '进入']
        has_action = any(kw in text for kw in action_keywords)
        
        # 同时包含时间和地点，或明显的任务描述
        return (has_time_constraint and has_location) or (has_action and has_location)
    
    def process_goal_command(self, user_input: str) -> Dict[str, Any]:
        """处理目标导向导航命令（自然语言）"""
        if not hasattr(self, 'goal_navigation'):
            return {'success': False, 'message': '目标导向导航系统未初始化'}
        
        # 检查是否为任务选择
        if user_input.startswith('执行方案') or user_input.startswith('选择方案'):
            return self._handle_mission_selection(user_input)
        
        # 处理目标描述
        result = self.goal_navigation.process_goal(user_input)
        
        return result

    def run_interactive(self):
        """运行交互模式"""
        self.start_game()
        
        try:
            while self.is_running and not self.game_ended:
                # 显示待处理消息
                if self.pending_messages:
                    for msg in self.pending_messages:
                        print(msg)
                    self.pending_messages.clear()
                
                # 检查新通信
                pending = self.communication.get_pending_messages()
                for record in pending[:3]:  # 最多显示3条
                    if record.comm_type == CommunicationType.TELEGRAM:
                        print(f"\n📜 [新电报] 来自 {record.sender}")
                    elif record.comm_type == CommunicationType.RADIO:
                        print(f"\n📻 [无线电] {record.sender}: {record.content[:50]}...")
                    self.communication.mark_as_read(record.id)
                
                # 获取玩家输入
                try:
                    prompt = f"\n[回合{self.game_clock.turn_number} {self.game_clock.get_military_time()} {self.game_clock.get_phase_name()}] > "
                    command = input(prompt)
                    result = self.process_player_command(command)
                    
                    if 'message' in result:
                        print(result['message'])
                    
                    if self.game_ended:
                        break
                        
                except EOFError:
                    break
                    
        except KeyboardInterrupt:
            print("\n\n游戏已暂停")


# 用于直接运行的入口
def main():
    """主函数"""
    game = MidwayCommanderGame()
    game.run_interactive()


if __name__ == "__main__":
    main()
