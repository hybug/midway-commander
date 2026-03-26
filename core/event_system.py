# -*- coding: utf-8 -*-
"""
事件系统模块 (Event System Module)

提供游戏内事件的发布/订阅机制，用于解耦各模块间的通信。
"""

from dataclasses import dataclass, field
from typing import Dict, List, Callable, Any, Optional
from enum import Enum, auto
from datetime import datetime
import uuid


class EventType(Enum):
    """事件类型枚举"""
    # 电报相关
    TELEGRAM_SENT = auto()
    TELEGRAM_RECEIVED = auto()
    TELEGRAM_ERROR = auto()
    
    # 战斗相关
    CONTACT_REPORT = auto()      # 接触报告
    ATTACK_STARTED = auto()      # 攻击开始
    ATTACK_COMPLETED = auto()    # 攻击完成
    DAMAGE_REPORT = auto()       # 损伤报告
    SHIP_SUNK = auto()           # 舰船沉没
    
    # 航空相关
    PLANE_LAUNCHED = auto()      # 飞机起飞
    PLANE_LANDED = auto()        # 飞机降落
    STRIKE_WAVE_ASSEMBLED = auto()  # 攻击波次集结完成
    
    # 舰队相关
    FLEET_MOVED = auto()         # 舰队移动
    FLEET_DETECTED = auto()      # 舰队被发现
    FLEET_REPOSITIONED = auto()  # 舰队重新部署
    
    # 情报相关
    INTELLIGENCE_UPDATE = auto() # 情报更新
    RECON_COMPLETED = auto()     # 侦察完成
    
    # 游戏相关
    GAME_STARTED = auto()
    GAME_PAUSED = auto()
    GAME_RESUMED = auto()
    GAME_ENDED = auto()
    TIME_ADVANCED = auto()
    
    # 回合制相关
    TURN_START = auto()          # 回合开始
    TURN_END = auto()            # 回合结束
    PHASE_INTEL = auto()         # 情报阶段
    PHASE_DECISION = auto()      # 决策阶段
    PHASE_EXECUTION = auto()     # 执行阶段
    PHASE_RESOLUTION = auto()    # 结算阶段
    PLAYER_ACTION = auto()       # 玩家行动


@dataclass
class GameEvent:
    """
    游戏事件数据类
    
    Attributes:
        event_type: 事件类型
        source: 事件源ID
        target: 目标ID（可选）
        data: 附加数据
        timestamp: 事件时间戳
        event_id: 唯一标识符
    """
    event_type: EventType
    source: str
    target: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])


class EventSystem:
    """
    事件系统核心类
    
    实现发布/订阅模式，允许模块间松散耦合的通信。
    """
    
    def __init__(self):
        """初始化事件系统"""
        self._subscribers: Dict[EventType, List[Callable]] = {}
        self._history: List[GameEvent] = []
        self._history_limit = 1000  # 历史记录上限
        
    def subscribe(self, event_type: EventType, callback: Callable[[GameEvent], None]):
        """
        订阅事件
        
        Args:
            event_type: 要订阅的事件类型
            callback: 事件触发时的回调函数
        """
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
        
    def unsubscribe(self, event_type: EventType, callback: Callable[[GameEvent], None]):
        """
        取消订阅事件
        
        Args:
            event_type: 要取消订阅的事件类型
            callback: 之前注册的回调函数
        """
        if event_type in self._subscribers:
            if callback in self._subscribers[event_type]:
                self._subscribers[event_type].remove(callback)
                
    def publish(self, event: GameEvent):
        """
        发布事件
        
        Args:
            event: 要发布的事件
        """
        # 记录历史
        self._history.append(event)
        if len(self._history) > self._history_limit:
            self._history = self._history[-self._history_limit:]
        
        # 通知订阅者
        if event.event_type in self._subscribers:
            for callback in self._subscribers[event.event_type]:
                try:
                    callback(event)
                except Exception as e:
                    print(f"[EventSystem] 回调执行错误: {e}")
                    
    def create_and_publish(self, 
                          event_type: EventType, 
                          source: str,
                          target: Optional[str] = None,
                          **data) -> GameEvent:
        """
        创建并发布事件（便捷方法）
        
        Args:
            event_type: 事件类型
            source: 事件源
            target: 目标
            **data: 附加数据
            
        Returns:
            创建的事件对象
        """
        event = GameEvent(
            event_type=event_type,
            source=source,
            target=target,
            data=data
        )
        self.publish(event)
        return event
        
    def get_history(self, 
                   event_type: Optional[EventType] = None,
                   source: Optional[str] = None,
                   limit: int = 100) -> List[GameEvent]:
        """
        获取事件历史
        
        Args:
            event_type: 筛选特定类型
            source: 筛选特定源
            limit: 返回数量限制
            
        Returns:
            事件列表
        """
        result = self._history
        
        if event_type:
            result = [e for e in result if e.event_type == event_type]
        if source:
            result = [e for e in result if e.source == source]
            
        return result[-limit:]
        
    def clear_history(self):
        """清空事件历史"""
        self._history.clear()
