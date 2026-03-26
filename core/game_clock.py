# -*- coding: utf-8 -*-
"""
游戏时钟模块 (Game Clock Module) - 回合制版本

管理游戏内时间，采用回合制推进。
中途岛战役关键时间节点：
- 1942年6月4日 07:00 - 战役开始 (第1回合)
- 1942年6月4日 10:20 - 决定性时刻 (~第14回合)
- 1942年6月4日 12:00 - 战役结束 (第20回合)
"""

from datetime import datetime, timedelta
from typing import Callable, List, Optional, Dict, Any
from enum import Enum


class GamePhase(Enum):
    """游戏阶段"""
    INTEL = "intelligence"      # 情报阶段：接收电报、报告
    DECISION = "decision"       # 决策阶段：玩家下达命令
    EXECUTION = "execution"     # 执行阶段：执行命令、AI行动
    RESOLUTION = "resolution"   # 结算阶段：战斗结算、事件触发


class TurnClock:
    """
    回合制游戏时钟
    
    将战役时间划分为固定长度的回合，每个回合包含多个阶段。
    """
    
    # 中途岛战役起始时间 (1942年6月4日 07:00)
    BATTLE_START = datetime(1942, 6, 4, 7, 0, 0)
    
    # 战役结束时间
    BATTLE_END = datetime(1942, 6, 4, 12, 0, 0)
    
    # 每回合代表的游戏时间（分钟）
    TURN_DURATION_MINUTES = 15
    
    def __init__(self, start_time: Optional[datetime] = None):
        """
        初始化回合制时钟
        
        Args:
            start_time: 游戏开始时间，默认为战役开始时间
        """
        self.current_time = start_time or self.BATTLE_START
        self.turn_number = 1  # 当前回合数（从1开始）
        self.current_phase = GamePhase.INTEL  # 当前阶段
        self.is_running = False
        
        # 回调函数
        self._turn_callbacks: List[Callable[[int, datetime], None]] = []
        self._phase_callbacks: Dict[GamePhase, List[Callable]] = {
            phase: [] for phase in GamePhase
        }
        self._event_triggers: List[Dict[str, Any]] = []  # 时间触发事件
        
    @property
    def total_turns(self) -> int:
        """计算战役总回合数"""
        total_minutes = (self.BATTLE_END - self.BATTLE_START).total_seconds() / 60
        return int(total_minutes / self.TURN_DURATION_MINUTES)
    
    @property
    def is_battle_ended(self) -> bool:
        """检查战役是否结束"""
        return self.current_time >= self.BATTLE_END
    
    def start(self):
        """开始游戏"""
        self.is_running = True
        self.turn_number = 1
        self.current_phase = GamePhase.INTEL
        
    def pause(self):
        """暂停游戏"""
        self.is_running = False
        
    def next_phase(self) -> Optional[GamePhase]:
        """
        进入下一阶段
        
        Returns:
            新阶段，如果本回合结束则返回None
        """
        phases = list(GamePhase)
        current_idx = phases.index(self.current_phase)
        
        if current_idx < len(phases) - 1:
            # 进入同一回合的下一阶段
            self.current_phase = phases[current_idx + 1]
            self._trigger_phase_callbacks(self.current_phase)
            return self.current_phase
        else:
            # 本回合所有阶段完成
            return None
    
    def next_turn(self) -> Dict[str, Any]:
        """
        进入下一回合
        
        Returns:
            包含新回合信息的字典
        """
        # 推进时间
        self.current_time += timedelta(minutes=self.TURN_DURATION_MINUTES)
        self.turn_number += 1
        self.current_phase = GamePhase.INTEL
        
        # 检查战役结束
        if self.current_time >= self.BATTLE_END:
            self.is_running = False
        
        # 触发回合回调
        for callback in self._turn_callbacks:
            callback(self.turn_number, self.current_time)
        
        # 检查时间触发事件
        self._check_time_triggers()
        
        return {
            'turn': self.turn_number,
            'time': self.current_time,
            'phase': self.current_phase,
            'is_battle_ended': self.is_battle_ended
        }
    
    def advance_turn(self) -> Dict[str, Any]:
        """
        推进一个完整回合（完成所有阶段）
        
        Returns:
            新回合信息
        """
        # 快速完成剩余阶段
        while self.current_phase != GamePhase.RESOLUTION:
            self.next_phase()
        
        # 进入下一回合
        return self.next_turn()
    
    def _check_time_triggers(self):
        """检查并触发时间触发器"""
        triggered = []
        for trigger in self._event_triggers:
            trigger_time = trigger['time']
            if self.current_time >= trigger_time:
                trigger['callback'](self.current_time, self.turn_number)
                if not trigger.get('repeat', False):
                    triggered.append(trigger)
        
        # 移除已触发的一次性触发器
        for t in triggered:
            self._event_triggers.remove(t)
    
    def add_time_trigger(self, 
                        trigger_time: datetime, 
                        callback: Callable,
                        repeat: bool = False):
        """
        添加时间触发器
        
        Args:
            trigger_time: 触发时间
            callback: 回调函数，接收(time, turn_number)
            repeat: 是否重复触发
        """
        self._event_triggers.append({
            'time': trigger_time,
            'callback': callback,
            'repeat': repeat
        })
    
    def add_turn_trigger(self, 
                        turn: int, 
                        callback: Callable,
                        repeat_every: int = 0):
        """
        添加回合触发器
        
        Args:
            turn: 触发回合
            callback: 回调函数
            repeat_every: 每隔多少回合重复，0表示不重复
        """
        # 计算触发时间
        minutes_passed = (turn - 1) * self.TURN_DURATION_MINUTES
        trigger_time = self.BATTLE_START + timedelta(minutes=minutes_passed)
        
        self._event_triggers.append({
            'time': trigger_time,
            'callback': lambda t, n: callback(n),
            'repeat': repeat_every > 0,
            'repeat_every': repeat_every
        })
    
    def register_turn_callback(self, callback: Callable[[int, datetime], None]):
        """
        注册回合更新回调
        
        Args:
            callback: 每次进入新回合时调用的函数，接收(turn_number, current_time)
        """
        self._turn_callbacks.append(callback)
    
    def register_phase_callback(self, phase: GamePhase, callback: Callable):
        """
        注册阶段回调
        
        Args:
            phase: 游戏阶段
            callback: 进入该阶段时调用的函数
        """
        self._phase_callbacks[phase].append(callback)
    
    def _trigger_phase_callbacks(self, phase: GamePhase):
        """触发阶段回调"""
        for callback in self._phase_callbacks[phase]:
            callback(self.turn_number, self.current_time)
    
    def get_formatted_time(self) -> str:
        """
        获取格式化的时间字符串
        
        Returns:
            格式: "1942年6月4日 07:30"
        """
        return self.current_time.strftime("%Y年%m月%d日 %H:%M")
    
    def get_military_time(self) -> str:
        """
        获取军用时间格式
        
        Returns:
            格式: "0730"
        """
        return self.current_time.strftime("%H%M")
    
    def get_phase_name(self, phase: Optional[GamePhase] = None) -> str:
        """
        获取阶段名称
        
        Args:
            phase: 游戏阶段，默认为当前阶段
            
        Returns:
            阶段中文名称
        """
        phase_names = {
            GamePhase.INTEL: "情报阶段",
            GamePhase.DECISION: "决策阶段", 
            GamePhase.EXECUTION: "执行阶段",
            GamePhase.RESOLUTION: "结算阶段"
        }
        return phase_names.get(phase or self.current_phase, "未知阶段")
    
    def get_time_of_day(self) -> str:
        """
        获取时间段描述
        
        Returns:
            时间段描述
        """
        hour = self.current_time.hour
        if hour < 8:
            return "清晨"
        elif hour < 10:
            return "上午"
        elif hour < 12:
            return "中午"
        else:
            return "下午"
    
    def get_turn_summary(self) -> Dict[str, Any]:
        """
        获取当前回合摘要
        
        Returns:
            回合信息字典
        """
        return {
            'turn_number': self.turn_number,
            'total_turns': self.total_turns,
            'current_time': self.get_formatted_time(),
            'military_time': self.get_military_time(),
            'current_phase': self.current_phase.value,
            'phase_name': self.get_phase_name(),
            'time_of_day': self.get_time_of_day(),
            'is_running': self.is_running,
            'is_battle_ended': self.is_battle_ended,
            'progress_percent': (self.turn_number / self.total_turns) * 100
        }
    
    def reset(self):
        """重置时钟到开始"""
        self.current_time = self.BATTLE_START
        self.turn_number = 1
        self.current_phase = GamePhase.INTEL
        self._event_triggers.clear()
        self.is_running = False
