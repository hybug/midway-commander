# -*- coding: utf-8 -*-
"""
回合管理器 (Turn Manager)

管理回合制游戏的完整流程，包括阶段推进、事件触发和AI行动。
"""

from typing import Dict, Any, List, Optional, Callable
from datetime import datetime

from core.game_clock import TurnClock, GamePhase
from core.event_system import EventSystem, EventType


class TurnManager:
    """
    回合管理器
    
    管理回合的各个阶段，处理玩家行动、AI响应和事件触发。
    """
    
    def __init__(self, game_clock: TurnClock, event_system: EventSystem):
        """
        初始化回合管理器
        
        Args:
            game_clock: 游戏时钟
            event_system: 事件系统
        """
        self.clock = game_clock
        self.event_system = event_system
        
        # 回合历史记录
        self.turn_history: List[Dict[str, Any]] = []
        
        # 当前回合的玩家行动
        self.current_turn_actions: List[Dict[str, Any]] = []
        
        # 当前回合的事件
        self.current_turn_events: List[Dict[str, Any]] = []
        
        # 阶段处理器
        self._phase_handlers: Dict[GamePhase, Callable] = {}
        
        # 设置默认阶段处理器
        self._setup_default_handlers()
        
    def _setup_default_handlers(self):
        """设置默认的阶段处理器"""
        self._phase_handlers = {
            GamePhase.INTEL: self._handle_intel_phase,
            GamePhase.DECISION: self._handle_decision_phase,
            GamePhase.EXECUTION: self._handle_execution_phase,
            GamePhase.RESOLUTION: self._handle_resolution_phase,
        }
    
    def register_phase_handler(self, phase: GamePhase, handler: Callable):
        """
        注册阶段处理器
        
        Args:
            phase: 游戏阶段
            handler: 处理函数
        """
        self._phase_handlers[phase] = handler
    
    def start_turn(self) -> Dict[str, Any]:
        """
        开始新回合
        
        Returns:
            回合开始信息
        """
        self.current_turn_actions = []
        self.current_turn_events = []
        
        # 触发回合开始事件
        from core.event_system import GameEvent
        self.event_system.publish(GameEvent(
            event_type=EventType.TURN_START,
            source='turn_manager',
            data={'turn': self.clock.turn_number, 'time': self.clock.current_time}
        ))
        
        return {
            'turn': self.clock.turn_number,
            'time': self.clock.get_formatted_time(),
            'phase': self.clock.current_phase.value,
            'message': f"第{self.clock.turn_number}回合开始 - {self.clock.get_time_of_day()}"
        }
    
    def advance_phase(self) -> Dict[str, Any]:
        """
        推进到下一阶段
        
        Returns:
            阶段推进结果
        """
        # 执行当前阶段的处理
        current_phase = self.clock.current_phase
        if current_phase in self._phase_handlers:
            self._phase_handlers[current_phase]()
        
        # 推进到下一阶段
        next_phase = self.clock.next_phase()
        
        if next_phase is None:
            # 本回合结束，进入下一回合
            return self._end_turn()
        
        return {
            'success': True,
            'new_phase': next_phase.value,
            'phase_name': self.clock.get_phase_name(next_phase),
            'turn': self.clock.turn_number,
            'time': self.clock.get_formatted_time(),
            'message': f"进入{self.clock.get_phase_name(next_phase)}"
        }
    
    def _end_turn(self) -> Dict[str, Any]:
        """
        结束当前回合
        
        Returns:
            回合结束信息
        """
        # 保存回合历史
        turn_record = {
            'turn': self.clock.turn_number,
            'time': self.clock.get_formatted_time(),
            'actions': self.current_turn_actions.copy(),
            'events': self.current_turn_events.copy()
        }
        self.turn_history.append(turn_record)
        
        # 触发回合结束事件
        from core.event_system import GameEvent
        self.event_system.publish(GameEvent(
            event_type=EventType.TURN_END,
            source='turn_manager',
            data={
                'turn': self.clock.turn_number,
                'time': self.clock.current_time,
                'actions_count': len(self.current_turn_actions),
                'events_count': len(self.current_turn_events)
            }
        ))
        
        # 进入下一回合
        result = self.clock.next_turn()
        
        # 如果战役结束
        if result['is_battle_ended']:
            return {
                'success': True,
                'turn_ended': True,
                'battle_ended': True,
                'message': "战役结束！",
                'turn_summary': turn_record
            }
        
        # 开始新回合
        new_turn_info = self.start_turn()
        
        return {
            'success': True,
            'turn_ended': True,
            'new_turn': self.clock.turn_number,
            'new_phase': self.clock.current_phase.value,
            'phase_name': self.clock.get_phase_name(),
            'time': self.clock.get_formatted_time(),
            'message': f"第{self.clock.turn_number}回合开始",
            'previous_turn_summary': turn_record
        }
    
    def _handle_intel_phase(self):
        """处理情报阶段"""
        # 处理电报接收
        # 处理侦察报告
        # 处理情报更新
        from core.event_system import GameEvent
        self.event_system.publish(GameEvent(
            event_type=EventType.PHASE_INTEL,
            source='turn_manager',
            data={'turn': self.clock.turn_number, 'time': self.clock.current_time}
        ))
    
    def _handle_decision_phase(self):
        """处理决策阶段"""
        # 等待玩家输入命令
        from core.event_system import GameEvent
        self.event_system.publish(GameEvent(
            event_type=EventType.PHASE_DECISION,
            source='turn_manager',
            data={'turn': self.clock.turn_number, 'time': self.clock.current_time}
        ))
    
    def _handle_execution_phase(self):
        """处理执行阶段"""
        # 执行玩家命令
        # AI执行行动
        from core.event_system import GameEvent
        self.event_system.publish(GameEvent(
            event_type=EventType.PHASE_EXECUTION,
            source='turn_manager',
            data={
                'turn': self.clock.turn_number,
                'time': self.clock.current_time,
                'actions': self.current_turn_actions
            }
        ))
    
    def _handle_resolution_phase(self):
        """处理结算阶段"""
        # 战斗结算
        # 事件触发
        # 状态更新
        from core.event_system import GameEvent
        self.event_system.publish(GameEvent(
            event_type=EventType.PHASE_RESOLUTION,
            source='turn_manager',
            data={
                'turn': self.clock.turn_number,
                'time': self.clock.current_time,
                'events': self.current_turn_events
            }
        ))
    
    def add_player_action(self, action_type: str, action_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        添加玩家行动
        
        Args:
            action_type: 行动类型
            action_data: 行动数据
            
        Returns:
            行动记录
        """
        action = {
            'turn': self.clock.turn_number,
            'phase': self.clock.current_phase.value,
            'type': action_type,
            'data': action_data,
            'timestamp': datetime.now().isoformat()
        }
        self.current_turn_actions.append(action)
        
        # 发布行动事件
        from core.event_system import GameEvent
        self.event_system.publish(GameEvent(
            event_type=EventType.PLAYER_ACTION,
            source='player',
            data=action
        ))
        
        return action
    
    def add_event(self, event_type: str, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        添加回合事件
        
        Args:
            event_type: 事件类型
            event_data: 事件数据
            
        Returns:
            事件记录
        """
        event = {
            'turn': self.clock.turn_number,
            'type': event_type,
            'data': event_data,
            'timestamp': datetime.now().isoformat()
        }
        self.current_turn_events.append(event)
        
        return event
    
    def can_perform_action(self, action_type: str) -> bool:
        """
        检查是否可以在当前阶段执行某类行动
        
        Args:
            action_type: 行动类型
            
        Returns:
            是否允许执行
        """
        # 某些行动只能在特定阶段执行
        phase_action_map = {
            'send_telegram': [GamePhase.DECISION, GamePhase.EXECUTION],
            'launch_recon': [GamePhase.DECISION, GamePhase.EXECUTION],
            'launch_strike': [GamePhase.DECISION, GamePhase.EXECUTION],
            'set_cap': [GamePhase.DECISION, GamePhase.EXECUTION],
            'set_course': [GamePhase.DECISION, GamePhase.EXECUTION],
            'view_intel': [GamePhase.INTEL, GamePhase.DECISION],
            'view_telegrams': [GamePhase.INTEL, GamePhase.DECISION],
        }
        
        allowed_phases = phase_action_map.get(action_type, list(GamePhase))
        return self.clock.current_phase in allowed_phases
    
    def get_turn_summary(self) -> Dict[str, Any]:
        """
        获取当前回合摘要
        
        Returns:
            回合摘要
        """
        return {
            'turn': self.clock.turn_number,
            'time': self.clock.get_formatted_time(),
            'phase': self.clock.current_phase.value,
            'phase_name': self.clock.get_phase_name(),
            'actions_this_turn': len(self.current_turn_actions),
            'events_this_turn': len(self.current_turn_events),
            'actions': self.current_turn_actions,
            'events': self.current_turn_events
        }
    
    def get_history(self, turns: int = 5) -> List[Dict[str, Any]]:
        """
        获取最近的历史回合
        
        Args:
            turns: 返回最近多少个回合
            
        Returns:
            历史回合列表
        """
        return self.turn_history[-turns:] if self.turn_history else []
    
    def skip_to_phase(self, target_phase: GamePhase) -> Dict[str, Any]:
        """
        快速跳转到指定阶段
        
        Args:
            target_phase: 目标阶段
            
        Returns:
            跳转结果
        """
        phases = list(GamePhase)
        current_idx = phases.index(self.clock.current_phase)
        target_idx = phases.index(target_phase)
        
        if target_idx <= current_idx:
            # 目标阶段在当前阶段之前，需要进入下一回合
            return self._end_turn()
        
        # 依次推进到目标阶段
        while self.clock.current_phase != target_phase:
            result = self.advance_phase()
            if result.get('turn_ended'):
                return result
        
        return {
            'success': True,
            'current_phase': self.clock.current_phase.value,
            'phase_name': self.clock.get_phase_name(),
            'turn': self.clock.turn_number
        }
