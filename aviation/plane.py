# -*- coding: utf-8 -*-
"""
飞机类 (Plane Class)

定义舰载机的基础属性和状态。
"""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional, Dict, Any


class PlaneType(Enum):
    """飞机类型枚举"""
    SBD = auto()    # SBD无畏式俯冲轰炸机
    TBD = auto()    # TBD毁灭者鱼雷机
    F4F = auto()    # F4F野猫战斗机


class PlaneStatus(Enum):
    """飞机状态枚举"""
    READY = auto()          # 待命
    SPOTTED = auto()        # 已调度到甲板
    LAUNCHING = auto()      # 正在起飞
    AIRBORNE = auto()       # 空中
    IN_COMBAT = auto()      # 战斗中
    RETURNING = auto()      # 返航中
    LANDING = auto()        # 正在降落
    MAINTENANCE = auto()    # 维护中
    DAMAGED = auto()        # 受损
    DESTROYED = auto()      # 被摧毁


@dataclass
class Plane:
    """
    飞机数据类
    
    表示一架舰载机及其状态
    """
    id: str
    type: PlaneType
    squadron: str
    pilot_name: str
    pilot_skill: float = 0.5  # 飞行员技能 0-1
    
    # 状态
    status: PlaneStatus = PlaneStatus.READY
    fuel_percent: float = 100.0
    ammo_percent: float = 100.0
    damage_percent: float = 0.0
    
    # 位置
    altitude: int = 0  # 英尺
    position: Optional[tuple] = None  # (x, y) 相对位置
    
    # 任务
    current_mission: Optional[str] = None
    target: Optional[str] = None
    
    # 统计
    missions_flown: int = 0
    kills: int = 0
    
    def __post_init__(self):
        """初始化后设置飞机类型属性"""
        self._set_type_attributes()
        
    def _set_type_attributes(self):
        """根据飞机类型设置属性"""
        type_attributes = {
            PlaneType.SBD: {
                'name': 'SBD无畏式',
                'role': '俯冲轰炸机',
                'speed': 185,  # 节
                'range': 250,  # 海里
                'payload': '1000lb_bomb',
                'crew': 2
            },
            PlaneType.TBD: {
                'name': 'TBD毁灭者',
                'role': '鱼雷机',
                'speed': 130,
                'range': 200,
                'payload': 'torpedo',
                'crew': 3
            },
            PlaneType.F4F: {
                'name': 'F4F野猫',
                'role': '战斗机',
                'speed': 290,
                'range': 220,
                'payload': 'mg_ammo',
                'crew': 1
            }
        }
        
        attrs = type_attributes.get(self.type, {})
        self.type_name = attrs.get('name', '未知')
        self.role = attrs.get('role', '未知')
        self.max_speed = attrs.get('speed', 200)
        self.max_range = attrs.get('range', 200)
        self.payload_type = attrs.get('payload', 'none')
        self.crew_size = attrs.get('crew', 1)
        
    def launch(self) -> bool:
        """
        起飞
        
        Returns:
            是否成功起飞
        """
        if self.status not in [PlaneStatus.READY, PlaneStatus.SPOTTED]:
            return False
            
        if self.fuel_percent < 50:
            return False
            
        self.status = PlaneStatus.AIRBORNE
        self.altitude = 5000  # 初始高度
        self.missions_flown += 1
        return True
        
    def land(self) -> bool:
        """
        降落
        
        Returns:
            是否成功降落
        """
        if self.status != PlaneStatus.AIRBORNE:
            return False
            
        # 受损飞机降落可能失败
        if self.damage_percent > 50:
            if random.random() < 0.3:  # 30%失败率
                self.status = PlaneStatus.DESTROYED
                return False
                
        self.status = PlaneStatus.READY
        self.altitude = 0
        self.fuel_percent = 0  # 降落时燃油耗尽
        return True
        
    def take_damage(self, damage: float) -> bool:
        """
        受到伤害
        
        Args:
            damage: 伤害百分比
            
        Returns:
            是否被摧毁
        """
        self.damage_percent += damage
        
        if self.damage_percent >= 100:
            self.status = PlaneStatus.DESTROYED
            return True
        elif self.damage_percent > 50:
            self.status = PlaneStatus.DAMAGED
            
        return False
        
    def consume_fuel(self, amount: float):
        """
        消耗燃油
        
        Args:
            amount: 消耗百分比
        """
        self.fuel_percent = max(0, self.fuel_percent - amount)
        
        if self.fuel_percent < 20 and self.status == PlaneStatus.AIRBORNE:
            self.status = PlaneStatus.RETURNING
            
    def can_attack(self) -> bool:
        """
        检查是否可以攻击
        
        Returns:
            是否可以攻击
        """
        return (
            self.status == PlaneStatus.AIRBORNE and
            self.ammo_percent > 0 and
            self.fuel_percent > 20 and
            self.damage_percent < 50
        )
        
    def get_status_report(self) -> Dict[str, Any]:
        """
        获取状态报告
        
        Returns:
            状态字典
        """
        return {
            'id': self.id,
            'type': self.type_name,
            'pilot': self.pilot_name,
            'status': self.status.name,
            'fuel': f"{self.fuel_percent:.0f}%",
            'ammo': f"{self.ammo_percent:.0f}%",
            'damage': f"{self.damage_percent:.0f}%",
            'altitude': f"{self.altitude}英尺",
            'missions': self.missions_flown
        }
        
    def __str__(self) -> str:
        return f"{self.type_name} ({self.id}) - {self.pilot_name}"


import random
