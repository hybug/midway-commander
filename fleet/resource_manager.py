# -*- coding: utf-8 -*-
"""
资源管理器 (Resource Manager)

管理舰队的关键资源：
- 燃油
- 弹药
- 维修能力
"""

from typing import Dict, Any, List
from dataclasses import dataclass, field


@dataclass
class ResourceManager:
    """
    资源管理器
    
    管理舰队的所有资源
    """
    
    # 燃油
    fuel_total: float = 10000.0     # 总燃油量（吨）
    fuel_consumed: float = 0.0      # 已消耗燃油
    fuel_burn_rate: float = 50.0    # 每小时消耗（吨）- 基准消耗率@15节
    current_speed: int = 15         # 当前速度（节），用于计算实际油耗
    
    # 油耗计算参数：油耗与速度立方成正比
    BASE_SPEED: int = 15            # 基准速度（节）
    BASE_CONSUMPTION: float = 50.0  # 基准油耗（吨/小时）@15节
    
    # 弹药
    ammunition: Dict[str, int] = field(default_factory=lambda: {
        'main_shells': 1000,        # 主炮炮弹
        'secondary_shells': 2000,   # 副炮炮弹
        'aa_ammo': 5000,            # 防空弹药
        'torpedoes': 50             # 鱼雷
    })
    
    # 航空弹药（单独管理）
    aviation_ordnance: Dict[str, int] = field(default_factory=lambda: {
        '500lb_bombs': 200,
        '1000lb_bombs': 150,
        'torpedoes': 50
    })
    
    # 维修
    repair_capacity: int = 100      # 维修能力（每小时修复损伤百分比）
    repair_crews: int = 5           # 维修班组数量
    
    # 补给
    supply_level: float = 100.0     # 补给水平
    
    def _get_actual_consumption_rate(self, speed: int = None) -> float:
        """
        计算实际油耗率（吨/小时）
        
        物理模型：油耗与速度立方成正比
        - 15节: 50吨/小时
        - 30节: 50 * (30/15)^3 = 400吨/小时
        
        Args:
            speed: 速度（节），None则使用current_speed
            
        Returns:
            实际油耗率（吨/小时）
        """
        if speed is None:
            speed = self.current_speed
        
        if speed <= 0:
            return 0.0
        
        # 油耗与速度立方成正比
        return self.BASE_CONSUMPTION * (speed / self.BASE_SPEED) ** 3
    
    def set_speed(self, speed: int):
        """
        设置当前速度，用于油耗计算
        
        Args:
            speed: 速度（节）
        """
        self.current_speed = max(0, min(35, speed))
    
    def consume_fuel(self, amount: float = None, speed: int = None) -> Dict[str, Any]:
        """
        消耗燃油
        
        Args:
            amount: 消耗量，None则根据速度自动计算
            speed: 速度（节），用于计算消耗量
            
        Returns:
            消耗结果
        """
        # 如果未指定消耗量，根据速度计算
        if amount is None:
            if speed is not None:
                self.current_speed = max(0, min(35, speed))
            amount = self._get_actual_consumption_rate()
        
        available = self.fuel_total - self.fuel_consumed
        
        if amount > available:
            actual_consumed = available
            self.fuel_consumed = self.fuel_total
        else:
            actual_consumed = amount
            self.fuel_consumed += amount
            
        remaining = self.fuel_total - self.fuel_consumed
        percent_remaining = (remaining / self.fuel_total) * 100
        
        return {
            'consumed': actual_consumed,
            'remaining': remaining,
            'percent': percent_remaining,
            'critical': percent_remaining < 20
        }
        
    def get_fuel_status(self, speed: int = None) -> Dict[str, Any]:
        """
        获取燃油状态
        
        Args:
            speed: 速度（节），用于计算续航时间，None则使用current_speed
            
        Returns:
            燃油状态
        """
        if speed is None:
            speed = self.current_speed
            
        remaining = self.fuel_total - self.fuel_consumed
        percent = (remaining / self.fuel_total) * 100
        
        status = "正常"
        if percent < 20:
            status = "紧急"
        elif percent < 50:
            status = "偏低"
        
        # 使用实际油耗率计算续航时间
        consumption_rate = self._get_actual_consumption_rate(speed)
        hours_remaining = remaining / consumption_rate if consumption_rate > 0 else float('inf')
        
        return {
            'total': self.fuel_total,
            'consumed': self.fuel_consumed,
            'remaining': remaining,
            'percent': percent,
            'status': status,
            'current_speed': speed,
            'consumption_rate': consumption_rate,
            'hours_remaining': hours_remaining,
            'nautical_miles_remaining': speed * hours_remaining if speed > 0 else 0
        }
        
    def consume_ammunition(self, ammo_type: str, amount: int) -> Dict[str, Any]:
        """
        消耗弹药
        
        Args:
            ammo_type: 弹药类型
            amount: 消耗数量
            
        Returns:
            消耗结果
        """
        available = self.ammunition.get(ammo_type, 0)
        
        if amount > available:
            actual_consumed = available
            self.ammunition[ammo_type] = 0
        else:
            actual_consumed = amount
            self.ammunition[ammo_type] -= amount
            
        return {
            'consumed': actual_consumed,
            'remaining': self.ammunition.get(ammo_type, 0),
            'depleted': self.ammunition.get(ammo_type, 0) == 0
        }
        
    def get_ammunition_status(self) -> Dict[str, Any]:
        """
        获取弹药状态
        
        Returns:
            弹药状态
        """
        return {
            'ship_ammunition': self.ammunition.copy(),
            'aviation_ordnance': self.aviation_ordnance.copy()
        }
        
    def consume_aviation_ordnance(self, ordnance_type: str, amount: int) -> Dict[str, Any]:
        """
        消耗航空弹药
        
        Args:
            ordnance_type: 弹药类型
            amount: 消耗数量
            
        Returns:
            消耗结果
        """
        available = self.aviation_ordnance.get(ordnance_type, 0)
        
        if amount > available:
            actual_consumed = available
            self.aviation_ordnance[ordnance_type] = 0
        else:
            actual_consumed = amount
            self.aviation_ordnance[ordnance_type] -= amount
            
        return {
            'consumed': actual_consumed,
            'remaining': self.aviation_ordnance.get(ordnance_type, 0),
            'depleted': self.aviation_ordnance.get(ordnance_type, 0) == 0
        }
        
    def can_support_strike(self, 
                          bombs_500lb: int = 0,
                          bombs_1000lb: int = 0,
                          torpedoes: int = 0) -> Dict[str, Any]:
        """
        检查是否可以支持一次攻击
        
        Args:
            bombs_500lb: 500磅炸弹需求
            bombs_1000lb: 1000磅炸弹需求
            torpedoes: 鱼雷需求
            
        Returns:
            检查结果
        """
        can_support = True
        shortages = []
        
        if bombs_500lb > self.aviation_ordnance.get('500lb_bombs', 0):
            can_support = False
            shortages.append(f"500磅炸弹短缺 {bombs_500lb - self.aviation_ordnance.get('500lb_bombs', 0)}枚")
            
        if bombs_1000lb > self.aviation_ordnance.get('1000lb_bombs', 0):
            can_support = False
            shortages.append(f"1000磅炸弹短缺 {bombs_1000lb - self.aviation_ordnance.get('1000lb_bombs', 0)}枚")
            
        if torpedoes > self.aviation_ordnance.get('torpedoes', 0):
            can_support = False
            shortages.append(f"鱼雷短缺 {torpedoes - self.aviation_ordnance.get('torpedoes', 0)}枚")
            
        return {
            'can_support': can_support,
            'shortages': shortages
        }
        
    def perform_repairs(self, 
                       damage_amount: float,
                       hours: float = 1.0) -> Dict[str, Any]:
        """
        执行维修
        
        Args:
            damage_amount: 需要修复的损伤量
            hours: 维修时间
            
        Returns:
            维修结果
        """
        repair_capability = self.repair_capacity * self.repair_crews * hours
        actual_repair = min(damage_amount, repair_capability)
        
        return {
            'requested': damage_amount,
            'repaired': actual_repair,
            'remaining': max(0, damage_amount - actual_repair),
            'crew_utilization': min(1.0, damage_amount / repair_capability) if repair_capability > 0 else 0
        }
        
    def get_resource_report(self, speed: int = None) -> str:
        """
        获取资源报告
        
        Args:
            speed: 速度（节），用于计算续航
            
        Returns:
            格式化报告
        """
        fuel = self.get_fuel_status(speed)
        ammo = self.get_ammunition_status()
        
        lines = [
            f"【资源状态报告】",
            f"",
            f"燃油状态:",
            f"  总量: {fuel['total']:.0f}吨",
            f"  剩余: {fuel['remaining']:.0f}吨 ({fuel['percent']:.0f}%)",
            f"  状态: {fuel['status']}",
            f"  当前航速: {fuel['current_speed']}节",
            f"  油耗率: {fuel['consumption_rate']:.1f}吨/小时",
            f"  预计续航: {fuel['hours_remaining']:.1f}小时",
            f"  预计航程: {fuel['nautical_miles_remaining']:.0f}海里",
            f"",
            f"航空弹药:",
            f"  500磅炸弹: {ammo['aviation_ordnance'].get('500lb_bombs', 0)}枚",
            f"  1000磅炸弹: {ammo['aviation_ordnance'].get('1000lb_bombs', 0)}枚",
            f"  鱼雷: {ammo['aviation_ordnance'].get('torpedoes', 0)}枚",
            f"",
            f"维修能力:",
            f"  维修班组: {self.repair_crews}组",
            f"  每小时修复: {self.repair_capacity * self.repair_crews}%"
        ]
        
        return "\n".join(lines)
        
    def update(self, delta_hours: float, speed: int = None):
        """
        更新资源状态
        
        Args:
            delta_hours: 经过的小时数
            speed: 速度（节），None则使用current_speed
        """
        if speed is not None:
            self.current_speed = max(0, min(35, speed))
        
        # 根据当前速度计算并消耗燃油
        actual_consumption = self._get_actual_consumption_rate() * delta_hours
        self.consume_fuel(actual_consumption)
        
        # 消耗补给
        self.supply_level = max(0, self.supply_level - delta_hours * 0.5)
