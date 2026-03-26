# -*- coding: utf-8 -*-
"""
历史事件系统 (Historical Event System)

触发中途岛战役中的关键历史事件：
- 07:00 - 战役开始
- 07:28 - PBY发现日军舰队
- 08:20 - 日军第一波攻击中途岛
- 10:20 - 决定性时刻（美军攻击日军航母）
- 等等
"""

import random
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto


class EventPriority(Enum):
    """事件优先级"""
    CRITICAL = 5    # 决定性事件
    HIGH = 4        # 重要事件
    MEDIUM = 3      # 一般事件
    LOW = 2         # 次要事件
    INFO = 1        # 信息事件


@dataclass
class HistoricalEvent:
    """历史事件"""
    id: str
    name: str
    description: str
    
    # 触发条件
    trigger_time: Optional[datetime] = None      # 特定时间触发
    trigger_turn: Optional[int] = None           # 特定回合触发
    trigger_condition: Optional[str] = None      # 条件触发
    
    # 事件属性
    priority: EventPriority = EventPriority.MEDIUM
    once_only: bool = True                       # 是否只触发一次
    
    # 事件效果
    message: str = ""
    effects: Dict[str, Any] = field(default_factory=dict)
    
    # 状态
    triggered: bool = False
    trigger_count: int = 0


class HistoricalEventManager:
    """
    历史事件管理器
    
    管理中途岛战役的历史事件触发。
    """
    
    # 关键历史时间点
    HISTORICAL_TIMES = {
        'battle_start': (7, 0),           # 07:00 - 战役开始
        'first_contact': (7, 28),         # 07:28 - PBY发现日军
        'japanese_first_wave': (7, 0),    # 07:00 - 日军第一波起飞
        'japanese_midway_attack': (7, 50), # 07:50 - 日军攻击中途岛
        'us_recon_reports': (8, 0),       # 08:00 - 美军侦察报告
        'japanese_spot_us': (8, 20),      # 08:20 - 日军发现美军航母
        'us_launch_strike': (10, 0),      # 10:00 - 美军发动攻击
        'akagi_hit': (10, 26),            # 10:26 - 赤城中弹
        'kaga_hit': (10, 28),             # 10:28 - 加贺中弹
        'soryu_hit': (10, 30),            # 10:30 - 苍龙中弹
        'hiryu_counter': (11, 0),         # 11:00 - 飞龙反击
        'yorktown_hit': (12, 0),          # 12:00 - 约克城中弹
        'hiryu_sunk': (17, 0),            # 17:00 - 飞龙沉没
    }
    
    def __init__(self, game):
        """
        初始化
        
        Args:
            game: 游戏实例
        """
        self.game = game
        self.events: Dict[str, HistoricalEvent] = {}
        self.triggered_events: List[HistoricalEvent] = []
        self._setup_events()
        
    def _setup_events(self):
        """设置历史事件"""
        base_date = datetime(1942, 6, 4)
        
        # 战役开始
        self.events['battle_start'] = HistoricalEvent(
            id='battle_start',
            name='战役开始',
            description='1942年6月4日07:00，中途岛战役正式开始',
            trigger_time=base_date.replace(hour=7, minute=0),
            priority=EventPriority.CRITICAL,
            message="📅 1942年6月4日07:00 - 中途岛战役正式开始"
        )
        
        # PBY发现日军舰队
        self.events['first_contact'] = HistoricalEvent(
            id='first_contact',
            name='发现敌舰队',
            description='PBY Catalina侦察机发现日军机动部队',
            trigger_time=base_date.replace(hour=7, minute=28),
            priority=EventPriority.CRITICAL,
            message="🛩️ 侦察报告：PBY在中途岛北北西方向发现日军机动部队！",
            effects={'reveal_enemy_position': True}
        )
        
        # 日军第一波攻击中途岛
        self.events['japanese_midway_attack'] = HistoricalEvent(
            id='japanese_midway_attack',
            name='日军攻击中途岛',
            description='日军第一波攻击波次攻击中途岛基地',
            trigger_time=base_date.replace(hour=7, minute=50),
            priority=EventPriority.HIGH,
            message="⚠️ 日军第一波攻击波次接近中途岛！约108架飞机！",
            effects={'midway_under_attack': True}
        )
        
        # 日军发现美军航母（历史转折点）
        self.events['japanese_spot_us'] = HistoricalEvent(
            id='japanese_spot_us',
            name='日军发现美军',
            description='日军侦察机发现美军航母，南云面临两难决策',
            trigger_time=base_date.replace(hour=8, minute=20),
            priority=EventPriority.CRITICAL,
            message="🔍 日军侦察机报告：发现美军航母！南云忠一面临艰难决策...",
            effects={'enemy_alert_level': 'HIGH'}
        )
        
        # 决定性时刻
        self.events['decisive_moment'] = HistoricalEvent(
            id='decisive_moment',
            name='决定性时刻',
            description='美军攻击波次同时命中日军三艘航母',
            trigger_time=base_date.replace(hour=10, minute=20),
            priority=EventPriority.CRITICAL,
            message="🎯 决定性时刻！美军攻击波次接近日军航母！",
            effects={'us_strike_launched': True}
        )
        
        # 赤城中弹
        self.events['akagi_hit'] = HistoricalEvent(
            id='akagi_hit',
            name='赤城中弹',
            description='赤城号被美军炸弹命中',
            trigger_time=base_date.replace(hour=10, minute=26),
            priority=EventPriority.CRITICAL,
            message="💥 赤城号中弹！炸弹穿透甲板在机库爆炸！"
        )
        
        # 加贺中弹
        self.events['kaga_hit'] = HistoricalEvent(
            id='kaga_hit',
            name='加贺中弹',
            description='加贺号被多枚炸弹命中',
            trigger_time=base_date.replace(hour=10, minute=28),
            priority=EventPriority.CRITICAL,
            message="💥 加贺号中弹！多枚炸弹命中飞行甲板！"
        )
        
        # 苍龙中弹
        self.events['soryu_hit'] = HistoricalEvent(
            id='soryu_hit',
            name='苍龙中弹',
            description='苍龙号被美军攻击',
            trigger_time=base_date.replace(hour=10, minute=30),
            priority=EventPriority.CRITICAL,
            message="💥 苍龙号中弹！机库起火！"
        )
        
        # 飞龙反击
        self.events['hiryu_counter'] = HistoricalEvent(
            id='hiryu_counter',
            name='飞龙反击',
            description='飞龙号发动反击，攻击美军航母',
            trigger_time=base_date.replace(hour=11, minute=0),
            priority=EventPriority.HIGH,
            message="⚠️ 飞龙号发动反击！日机正在接近！"
        )
        
        # 随机事件池
        self.random_events = [
            {
                'name': '设备故障',
                'description': '某架飞机发生机械故障',
                'probability': 0.1,
                'message': '🛠️ 报告：一架飞机发生机械故障，被迫返航。'
            },
            {
                'name': '侦察发现',
                'description': '侦察机发现不明船只',
                'probability': 0.15,
                'message': '👁️ 侦察报告：发现不明船只，正在识别...'
            },
            {
                'name': '通信中断',
                'description': '短时通信故障',
                'probability': 0.05,
                'message': '📡 通信故障：短时失去与侦察机的联系。'
            },
            {
                'name': '气象变化',
                'description': '天气突然变化',
                'probability': 0.1,
                'message': '🌤️ 气象报告：前方海域云量增加，可能影响能见度。'
            }
        ]
    
    def update(self, game_time: datetime):
        """
        更新事件系统
        
        Args:
            game_time: 当前游戏时间
        """
        # 检查时间触发事件
        for event in self.events.values():
            if event.once_only and event.triggered:
                continue
            
            if event.trigger_time and not event.triggered:
                if game_time >= event.trigger_time:
                    self._trigger_event(event)
        
        # 检查随机事件
        self._check_random_events()
    
    def _trigger_event(self, event: HistoricalEvent):
        """触发事件"""
        event.triggered = True
        event.trigger_count += 1
        self.triggered_events.append(event)
        
        # 发布到游戏消息系统
        if hasattr(self.game, 'pending_messages'):
            self.game.pending_messages.append(f"\n{event.message}")
        
        # 发布事件
        if hasattr(self.game, 'event_system'):
            try:
                from core.event_system import EventType
                self.game.event_system.create_and_publish(
                    EventType.INTELLIGENCE_UPDATE,  # 使用合适的事件类型
                    source='History',
                    event_id=event.id,
                    event_name=event.name,
                    message=event.message
                )
            except Exception as e:
                # 如果事件系统调用失败，不影响游戏继续
                pass
        
        print(f"[历史事件] {event.name}: {event.message}")
    
    def _check_random_events(self):
        """检查随机事件"""
        for event_data in self.random_events:
            if random.random() < event_data['probability']:
                if hasattr(self.game, 'pending_messages'):
                    self.game.pending_messages.append(f"\n{event_data['message']}")
    
    def check_conditional_events(self):
        """检查条件触发事件"""
        # 检查玩家是否发现了敌军
        if hasattr(self.game, 'combat'):
            enemy_intel = self.game.combat.enemy_ai.intel_confidence
            
            if enemy_intel > 0.5 and not self.events.get('player_spotted_enemy', {}).triggered:
                event = HistoricalEvent(
                    id='player_spotted_enemy',
                    name='发现敌军',
                    description='玩家舰队发现日军',
                    priority=EventPriority.HIGH,
                    message="🎯 发现日军舰队！距离约180海里！",
                    triggered=True
                )
                self._trigger_event(event)
    
    def get_upcoming_events(self, current_time: datetime, minutes_ahead: int = 30) -> List[HistoricalEvent]:
        """
        获取即将发生的事件
        
        Args:
            current_time: 当前时间
            minutes_ahead: 提前多少分钟
            
        Returns:
            即将发生的事件列表
        """
        upcoming = []
        time_limit = current_time + timedelta(minutes=minutes_ahead)
        
        for event in self.events.values():
            if event.triggered:
                continue
            
            if event.trigger_time:
                if current_time < event.trigger_time <= time_limit:
                    upcoming.append(event)
        
        return sorted(upcoming, key=lambda e: e.trigger_time or datetime.max)
    
    def get_event_history(self) -> List[str]:
        """获取已触发事件历史"""
        return [
            f"{e.trigger_time.strftime('%H:%M') if e.trigger_time else '??:??'} - {e.name}: {e.description}"
            for e in self.triggered_events
        ]
    
    def get_briefing(self, current_time: datetime) -> str:
        """
        获取当前简报
        
        Args:
            current_time: 当前时间
            
        Returns:
            简报文本
        """
        lines = [
            "【历史事件简报】",
            ""
        ]
        
        # 已发生的事件
        if self.triggered_events:
            lines.append("已发生的事件:")
            for event in self.triggered_events[-3:]:  # 最近3个
                lines.append(f"  ✓ {event.name}")
            lines.append("")
        
        # 即将发生的事件
        upcoming = self.get_upcoming_events(current_time, 60)
        if upcoming:
            lines.append("预计即将发生:")
            for event in upcoming[:3]:
                time_str = event.trigger_time.strftime('%H:%M') if event.trigger_time else '??:??'
                lines.append(f"  ⏰ {time_str} - {event.name}")
        else:
            lines.append("暂无明显历史节点")
        
        return "\n".join(lines)
