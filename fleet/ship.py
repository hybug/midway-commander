# -*- coding: utf-8 -*-
"""
舰船类 (Ship Class)

定义舰船的基础属性和状态。
"""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional


class ShipType(Enum):
    """舰船类型枚举"""
    CARRIER = auto()        # 航空母舰
    BATTLESHIP = auto()     # 战列舰
    CRUISER = auto()        # 巡洋舰
    DESTROYER = auto()      # 驱逐舰
    SUBMARINE = auto()      # 潜艇
    TRANSPORT = auto()      # 运输船


class ShipStatus(Enum):
    """舰船状态枚举"""
    OPERATIONAL = auto()    # 完全运作
    DAMAGED = auto()        # 受损
    HEAVILY_DAMAGED = auto()  # 严重受损
    SINKING = auto()        # 正在沉没
    SUNK = auto()           # 已沉没
    ON_FIRE = auto()        # 起火
    DEAD_IN_WATER = auto()  # 失去动力


@dataclass
class Ship:
    """
    舰船数据类
    
    表示一艘舰船及其状态
    """
    id: str
    name: str
    ship_type: ShipType
    nation: str  # 国家
    
    # 基本属性
    displacement: int = 10000     # 排水量（吨）
    max_speed: int = 20           # 最大速度（节）
    crew_size: int = 1000         # 船员数量
    
    # 状态
    status: ShipStatus = ShipStatus.OPERATIONAL
    current_speed: int = 15
    heading: int = 0              # 航向（度）
    position: Optional[tuple] = None  # 位置 (x, y)
    
    # 损伤
    damage_percent: float = 0.0
    fire_onboard: bool = False
    flooding: bool = False
    engine_damaged: bool = False
    steering_damaged: bool = False
    flight_deck_damaged: bool = False  # 航母特有
    
    # 航空设施（航母）
    has_flight_deck: bool = False
    hangar_capacity: int = 0
    
    # 武器
    main_guns: int = 0            # 主炮数量
    secondary_guns: int = 0       # 副炮数量
    aa_guns: int = 0              # 防空炮数量
    torpedo_tubes: int = 0        # 鱼雷管数量
    
    # 资源
    fuel_percent: float = 100.0
    ammo_percent: float = 100.0
    
    def __post_init__(self):
        """初始化后设置舰船类型属性"""
        self._set_type_attributes()
        
    def _set_type_attributes(self):
        """根据舰船类型设置属性"""
        type_attributes = {
            ShipType.CARRIER: {
                'has_flight_deck': True,
                'hangar_capacity': 80,
                'main_guns': 8,
                'aa_guns': 40
            },
            ShipType.BATTLESHIP: {
                'main_guns': 9,
                'secondary_guns': 20,
                'aa_guns': 60
            },
            ShipType.CRUISER: {
                'main_guns': 9,
                'secondary_guns': 8,
                'aa_guns': 20,
                'torpedo_tubes': 8
            },
            ShipType.DESTROYER: {
                'main_guns': 5,
                'aa_guns': 10,
                'torpedo_tubes': 8
            }
        }
        
        attrs = type_attributes.get(self.ship_type, {})
        for key, value in attrs.items():
            setattr(self, key, value)
            
    def take_damage(self, damage: float, damage_type: str = "general") -> Dict[str, Any]:
        """
        受到伤害
        
        Args:
            damage: 伤害百分比
            damage_type: 伤害类型
            
        Returns:
            伤害结果
        """
        self.damage_percent += damage
        
        result = {
            'damage_taken': damage,
            'total_damage': self.damage_percent,
            'critical_hit': False,
            'effects': []
        }
        
        # 检查关键部位损伤
        import random
        
        if damage_type == "bomb" and random.random() < 0.3:
            if self.has_flight_deck:
                self.flight_deck_damaged = True
                result['effects'].append("飞行甲板受损")
                
        if damage > 30 and random.random() < 0.2:
            self.fire_onboard = True
            result['effects'].append("舰体起火")
            
        if damage > 40 and random.random() < 0.15:
            self.engine_damaged = True
            result['effects'].append("动力受损")
            
        if damage > 50 and random.random() < 0.1:
            self.steering_damaged = True
            result['effects'].append("舵机受损")
            
        # 更新状态
        if self.damage_percent >= 100:
            self.status = ShipStatus.SUNK
            result['effects'].append("舰船沉没")
        elif self.damage_percent >= 70:
            self.status = ShipStatus.SINKING
            result['effects'].append("正在沉没")
        elif self.damage_percent >= 50:
            self.status = ShipStatus.HEAVILY_DAMAGED
        elif self.damage_percent >= 25:
            self.status = ShipStatus.DAMAGED
            
        return result
        
    def repair(self, repair_amount: float) -> Dict[str, Any]:
        """
        进行维修
        
        Args:
            repair_amount: 修复百分比
            
        Returns:
            修复结果
        """
        old_damage = self.damage_percent
        self.damage_percent = max(0, self.damage_percent - repair_amount)
        
        # 修复状态
        if self.damage_percent < 25 and self.status in [
            ShipStatus.DAMAGED, ShipStatus.HEAVILY_DAMAGED
        ]:
            self.status = ShipStatus.OPERATIONAL
            
        # 灭火
        if self.fire_onboard and repair_amount > 10:
            self.fire_onboard = False
            
        return {
            'repaired': old_damage - self.damage_percent,
            'current_damage': self.damage_percent,
            'fire_extinguished': not self.fire_onboard
        }
        
    def can_launch_planes(self) -> bool:
        """
        检查是否可以起飞飞机（航母）
        
        Returns:
            是否可以起飞
        """
        if not self.has_flight_deck:
            return False
            
        return (
            self.status in [ShipStatus.OPERATIONAL, ShipStatus.DAMAGED] and
            not self.flight_deck_damaged and
            self.damage_percent < 50
        )
        
    def can_move(self) -> bool:
        """
        检查是否可以移动
        
        Returns:
            是否可以移动
        """
        return (
            self.status not in [ShipStatus.SUNK, ShipStatus.SINKING] and
            not self.engine_damaged
        )
        
    def consume_fuel(self, amount: float):
        """
        消耗燃油
        
        Args:
            amount: 消耗百分比
        """
        self.fuel_percent = max(0, self.fuel_percent - amount)
        
        if self.fuel_percent < 20:
            self.current_speed = min(self.current_speed, 10)  # 限速
            
    def get_status_report(self) -> Dict[str, Any]:
        """
        获取状态报告
        
        Returns:
            状态字典
        """
        return {
            'id': self.id,
            'name': self.name,
            'type': self.ship_type.name,
            'status': self.status.name,
            'damage': f"{self.damage_percent:.0f}%",
            'speed': self.current_speed,
            'heading': self.heading,
            'fuel': f"{self.fuel_percent:.0f}%",
            'ammo': f"{self.ammo_percent:.0f}%",
            'fire': self.fire_onboard,
            'can_launch': self.can_launch_planes(),
            'can_move': self.can_move()
        }
        
    def __str__(self) -> str:
        return f"{self.name} ({self.ship_type.name}) - {self.status.name}"


import random
