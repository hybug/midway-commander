# -*- coding: utf-8 -*-
"""
舰队类 (Fleet Class)

管理一支舰队的舰船和编队。
"""

from enum import Enum, auto
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from .ship import Ship, ShipType, ShipStatus


class FormationType(Enum):
    """编队类型枚举"""
    CIRCULAR = auto()       # 环形防空编队
    LINE_AHEAD = auto()     # 单纵队
    LINE_ABREAST = auto()   # 单横队
    WEDGE = auto()          # 楔形编队
    SCREEN = auto()         # 反潜屏护编队
    DISPERSED = auto()      # 分散编队


@dataclass
class Fleet:
    """
    舰队类
    
    管理一支舰队的所有舰船
    """
    id: str
    name: str
    commander: str = ""
    
    ships: List[Ship] = field(default_factory=list)
    formation: FormationType = FormationType.CIRCULAR
    
    # 位置
    position: Optional[tuple] = None
    heading: int = 0
    speed: int = 15
    
    # 状态
    is_detected: bool = False
    detection_chance: float = 0.1  # 被发现的概率
    
    def add_ship(self, ship: Ship):
        """
        添加舰船
        
        Args:
            ship: 要添加的舰船
        """
        self.ships.append(ship)
        
    def remove_ship(self, ship_id: str) -> bool:
        """
        移除舰船
        
        Args:
            ship_id: 舰船ID
            
        Returns:
            是否成功移除
        """
        for ship in self.ships:
            if ship.id == ship_id:
                self.ships.remove(ship)
                return True
        return False
        
    def get_carriers(self) -> List[Ship]:
        """
        获取航母
        
        Returns:
            航母列表
        """
        return [s for s in self.ships if s.ship_type == ShipType.CARRIER]
        
    def get_combat_ships(self) -> List[Ship]:
        """
        获取作战舰船（非航母）
        
        Returns:
            作战舰船列表
        """
        return [s for s in self.ships if s.ship_type != ShipType.CARRIER]
        
    def get_operational_ships(self) -> List[Ship]:
        """
        获取可运作舰船
        
        Returns:
            可运作舰船列表
        """
        return [s for s in self.ships if s.status in [
            ShipStatus.OPERATIONAL, ShipStatus.DAMAGED
        ]]
        
    def set_formation(self, formation: FormationType):
        """
        设置编队
        
        Args:
            formation: 编队类型
        """
        self.formation = formation
        
        # 编队影响被探测概率
        formation_detection = {
            FormationType.CIRCULAR: 0.1,
            FormationType.LINE_AHEAD: 0.15,
            FormationType.LINE_ABREAST: 0.2,
            FormationType.WEDGE: 0.12,
            FormationType.SCREEN: 0.08,
            FormationType.DISPERSED: 0.25
        }
        
        self.detection_chance = formation_detection.get(formation, 0.1)
        
    def set_speed(self, speed: int):
        """
        设置速度
        
        Args:
            speed: 速度（节）
        """
        self.speed = max(0, min(35, speed))  # 限制在0-35节
        
        # 更新所有舰船
        for ship in self.ships:
            if ship.can_move():
                ship.current_speed = min(self.speed, ship.max_speed)
        
    def set_course(self, heading: int, speed: Optional[int] = None):
        """
        设置航向和速度
        
        Args:
            heading: 航向（度）
            speed: 速度（节），None表示保持当前速度
        """
        self.heading = heading % 360
        
        if speed is not None:
            # 修复：先限制在0-35范围内
            speed = max(0, min(35, speed))
            # 再限制为舰队中最慢舰船的最大速度
            if self.ships:
                max_fleet_speed = min(s.max_speed for s in self.ships)
                self.speed = min(speed, max_fleet_speed)
            else:
                self.speed = speed
            
        # 更新所有舰船
        for ship in self.ships:
            ship.heading = self.heading
            if ship.can_move():
                ship.current_speed = min(self.speed, ship.max_speed)
                
    def move(self, delta_hours: float):
        """
        移动舰队
        
        Args:
            delta_hours: 经过的小时数
        """
        if not self.position:
            return
            
        # 计算移动距离
        distance = self.speed * delta_hours  # 海里
        
        # 简化计算：假设每海里约等于1/60度
        import math
        rad = math.radians(self.heading)
        dx = distance * math.sin(rad) / 60
        dy = distance * math.cos(rad) / 60
        
        self.position = (self.position[0] + dx, self.position[1] + dy)
        
        # 更新所有舰船位置
        for ship in self.ships:
            if ship.can_move():
                ship.position = self.position
                # 消耗燃油
                ship.consume_fuel(distance * 0.01)
                
    def get_fleet_strength(self) -> Dict[str, Any]:
        """
        获取舰队实力
        
        Returns:
            实力统计
        """
        counts = {
            'carriers': 0,
            'battleships': 0,
            'cruisers': 0,
            'destroyers': 0,
            'total': len(self.ships)
        }
        
        for ship in self.ships:
            if ship.ship_type == ShipType.CARRIER:
                counts['carriers'] += 1
            elif ship.ship_type == ShipType.BATTLESHIP:
                counts['battleships'] += 1
            elif ship.ship_type == ShipType.CRUISER:
                counts['cruisers'] += 1
            elif ship.ship_type == ShipType.DESTROYER:
                counts['destroyers'] += 1
                
        operational = len(self.get_operational_ships())
        
        return {
            'counts': counts,
            'operational': operational,
            'damaged': counts['total'] - operational,
            'combat_effectiveness': operational / counts['total'] if counts['total'] > 0 else 0
        }
        
    def get_status_report(self) -> Dict[str, Any]:
        """
        获取舰队状态报告
        
        Returns:
            状态字典
        """
        strength = self.get_fleet_strength()
        
        return {
            'name': self.name,
            'commander': self.commander,
            'formation': self.formation.name,
            'position': self.position,
            'heading': self.heading,
            'speed': self.speed,
            'strength': strength,
            'carriers': [s.name for s in self.get_carriers()],
            'detected': self.is_detected
        }
        
    def get_detailed_report(self) -> str:
        """
        获取详细报告
        
        Returns:
            格式化报告
        """
        status = self.get_status_report()
        strength = status['strength']
        
        lines = [
            f"【{self.name} 状态报告】",
            f"指挥官: {status['commander']}",
            f"编队: {status['formation']}",
            f"航向: {status['heading']}度 速度: {status['speed']}节",
            f"",
            f"舰队编成:",
            f"  航母: {strength['counts']['carriers']}艘",
            f"  战列舰: {strength['counts']['battleships']}艘",
            f"  巡洋舰: {strength['counts']['cruisers']}艘",
            f"  驱逐舰: {strength['counts']['destroyers']}艘",
            f"  总计: {strength['counts']['total']}艘",
            f"",
            f"运作状态: {strength['operational']}/{strength['counts']['total']}艘可运作",
            f"战斗力: {strength['combat_effectiveness']:.0%}",
            f"被探测状态: {'已被发现' if status['detected'] else '未被发现'}"
        ]
        
        return "\n".join(lines)
        
    def __str__(self) -> str:
        strength = self.get_fleet_strength()
        return f"{self.name} ({strength['counts']['total']}艘舰船)"
