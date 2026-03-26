# -*- coding: utf-8 -*-
"""
随机事件生成器 (Random Event Generator)

生成游戏中的随机事件，增加不确定性。
"""

import random
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum, auto


class EventCategory(Enum):
    """事件类别"""
    WEATHER = auto()        # 天气
    MECHANICAL = auto()     # 机械故障
    INTELLIGENCE = auto()   # 情报
    COMBAT = auto()         # 战斗
    MORALE = auto()         # 士气


@dataclass
class RandomEvent:
    """随机事件数据类"""
    id: str
    category: EventCategory
    title: str
    description: str
    probability: float  # 发生概率
    effects: Dict[str, Any]
    choices: List[Dict[str, Any]] = None  # 玩家选择


class RandomEventGenerator:
    """
    随机事件生成器
    
    生成各种随机事件，增加游戏的不确定性。
    """
    
    def __init__(self):
        """初始化事件生成器"""
        self.events: List[RandomEvent] = []
        self.event_history: List[str] = []
        self._setup_events()
        
    def _setup_events(self):
        """设置事件库"""
        self.events = [
            # 天气事件
            RandomEvent(
                id="weather_cloudy",
                category=EventCategory.WEATHER,
                title="云层覆盖",
                description="侦察区域上空出现厚云层，影响目视侦察效果。",
                probability=0.1,
                effects={
                    'recon_effectiveness': -0.3,
                    'attack_accuracy': -0.1
                }
            ),
            RandomEvent(
                id="weather_clear",
                category=EventCategory.WEATHER,
                title="天气晴朗",
                description="天气晴朗，能见度极佳。",
                probability=0.15,
                effects={
                    'recon_effectiveness': 0.2,
                    'attack_accuracy': 0.1
                }
            ),
            RandomEvent(
                id="weather_fog",
                category=EventCategory.WEATHER,
                title="海雾",
                description="海面出现浓雾，能见度降低。",
                probability=0.05,
                effects={
                    'recon_effectiveness': -0.5,
                    'detection_chance': -0.3
                }
            ),
            
            # 机械故障
            RandomEvent(
                id="mech_engine",
                category=EventCategory.MECHANICAL,
                title="引擎故障",
                description="一艘驱逐舰报告引擎故障，航速降低。",
                probability=0.03,
                effects={
                    'fleet_speed': -2
                }
            ),
            RandomEvent(
                id="mech_catapult",
                category=EventCategory.MECHANICAL,
                title="弹射器故障",
                description="航母弹射器出现故障，起飞速度降低。",
                probability=0.04,
                effects={
                    'launch_rate': -0.3
                }
            ),
            
            # 情报事件
            RandomEvent(
                id="intel_contact",
                category=EventCategory.INTELLIGENCE,
                title="接触报告",
                description="侦察机报告发现不明舰艇。",
                probability=0.08,
                effects={
                    'situation_awareness': 0.1
                }
            ),
            RandomEvent(
                id="intel_false",
                category=EventCategory.INTELLIGENCE,
                title="假情报",
                description="收到一份未经证实的情报，可能是假情报。",
                probability=0.05,
                effects={
                    'intel_confidence': -0.2
                }
            ),
            
            # 战斗事件
            RandomEvent(
                id="combat_submarine",
                category=EventCategory.COMBAT,
                title="潜艇接触",
                description="驱逐舰报告声纳接触，可能是敌方潜艇。",
                probability=0.06,
                effects={
                    'alert_level': 1
                }
            ),
            
            # 士气事件
            RandomEvent(
                id="morale_high",
                category=EventCategory.MORALE,
                title="士气高昂",
                description="舰队士气高昂，官兵斗志旺盛。",
                probability=0.1,
                effects={
                    'crew_efficiency': 0.1
                }
            ),
        ]
        
    def generate_event(self, context: Dict[str, Any]) -> Optional[RandomEvent]:
        """
        生成随机事件
        
        Args:
            context: 当前游戏情境
            
        Returns:
            生成的事件或None
        """
        # 根据情境调整概率
        for event in self.events:
            adjusted_prob = self._adjust_probability(event, context)
            
            if random.random() < adjusted_prob:
                self.event_history.append(event.id)
                return event
                
        return None
        
    def _adjust_probability(self, event: RandomEvent, 
                           context: Dict[str, Any]) -> float:
        """
        根据情境调整事件概率
        
        Args:
            event: 事件
            context: 情境
            
        Returns:
            调整后的概率
        """
        base_prob = event.probability
        
        # 根据情境调整
        if event.category == EventCategory.WEATHER:
            # 天气事件在特定时间更可能发生
            time = context.get('time', '')
            if 'morning' in time or 'evening' in time:
                base_prob *= 1.2
                
        elif event.category == EventCategory.INTELLIGENCE:
            # 情报事件在有侦察机时更可能发生
            if context.get('recon_active', False):
                base_prob *= 1.5
                
        elif event.category == EventCategory.COMBAT:
            # 战斗事件在接近敌人时更可能发生
            if context.get('enemy_proximity', 100) < 50:
                base_prob *= 2.0
                
        return min(1.0, base_prob)
        
    def get_event_by_id(self, event_id: str) -> Optional[RandomEvent]:
        """
        通过ID获取事件
        
        Args:
            event_id: 事件ID
            
        Returns:
            事件或None
        """
        for event in self.events:
            if event.id == event_id:
                return event
        return None
        
    def format_event(self, event: RandomEvent) -> str:
        """
        格式化事件显示
        
        Args:
            event: 事件
            
        Returns:
            格式化文本
        """
        lines = [
            f"【随机事件】{event.title}",
            f"类别: {event.category.name}",
            f"",
            event.description,
            f"",
            "影响:"
        ]
        
        for effect, value in event.effects.items():
            sign = "+" if value > 0 else ""
            lines.append(f"  {effect}: {sign}{value}")
            
        return "\n".join(lines)
        
    def get_history(self) -> List[str]:
        """
        获取事件历史
        
        Returns:
            事件ID列表
        """
        return self.event_history.copy()
