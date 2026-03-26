# -*- coding: utf-8 -*-
"""
舰船伤害系统 (Ship Damage System)

模拟航母和舰船的损伤与修复，包括：
- 部位伤害（飞行甲板、机库、动力、舵机）
- 火灾与进水
- 损管修复
- 航母作战能力损失
"""

import random
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum, auto


class DamageType(Enum):
    """伤害类型"""
    BOMB_HIT = auto()        # 炸弹命中
    TORPEDO_HIT = auto()     # 鱼雷命中
    STRAFING = auto()        # 扫射
    FIRE = auto()            # 火灾
    FLOODING = auto()        # 进水
    ENGINE_DAMAGE = auto()   # 引擎损伤
    STEERING_DAMAGE = auto() # 舵机损伤


class ShipSystem(Enum):
    """舰船系统"""
    FLIGHT_DECK = "flight_deck"      # 飞行甲板
    HANGAR = "hangar"                # 机库
    ENGINE = "engine"                # 动力
    STEERING = "steering"            # 舵机
    FUEL_STORAGE = "fuel_storage"    # 燃油舱
    AMMO_STORAGE = "ammo_storage"    # 弹药舱
    RADAR = "radar"                  # 雷达
    COMMUNICATION = "communication"  # 通信


@dataclass
class SystemStatus:
    """系统状态"""
    name: str
    integrity: float = 1.0    # 完整性 (0-1)
    functional: bool = True   # 是否可用
    repair_priority: int = 1  # 修复优先级
    
    def take_damage(self, amount: float):
        """受到伤害"""
        self.integrity = max(0.0, self.integrity - amount)
        if self.integrity < 0.3:
            self.functional = False
    
    def repair(self, amount: float):
        """修复"""
        self.integrity = min(1.0, self.integrity + amount)
        if self.integrity >= 0.5:
            self.functional = True


@dataclass
class DamageReport:
    """伤害报告"""
    damage_type: DamageType
    system: ShipSystem
    severity: float           # 严重程度 (0-1)
    description: str
    
    # 效果
    flight_deck_blocked: bool = False  # 飞行甲板被封锁
    fire_started: bool = False
    flooding_started: bool = False
    
    # 修复时间（分钟）
    estimated_repair_time: int = 0


@dataclass
class ContinuousDamage:
    """持续伤害（火灾/进水）"""
    damage_type: DamageType
    severity: float           # 当前严重程度
    spread_rate: float        # 蔓延速度
    
    # 损管响应
    damage_control_assigned: int = 0  # 分配的损管人数
    containment_progress: float = 0.0  # 控制进度
    
    def update(self, delta_minutes: int):
        """更新持续伤害"""
        # 如果没有损管，伤害蔓延
        if self.damage_control_assigned == 0:
            self.severity = min(1.0, self.severity + self.spread_rate * delta_minutes)
        else:
            # 损管控制
            control_effectiveness = self.damage_control_assigned * 0.05
            self.containment_progress += control_effectiveness * delta_minutes
            
            if self.containment_progress >= 1.0:
                self.severity = max(0.0, self.severity - 0.1 * delta_minutes)
            else:
                self.severity = min(1.0, self.severity + self.spread_rate * 0.5 * delta_minutes)


class ShipDamageManager:
    """
    舰船伤害管理器
    
    管理舰船受到的伤害和损管修复。
    """
    
    # 各系统对伤害的脆弱性
    SYSTEM_VULNERABILITY = {
        ShipSystem.FLIGHT_DECK: {'bomb': 0.8, 'torpedo': 0.1},
        ShipSystem.HANGAR: {'bomb': 0.9, 'torpedo': 0.2},
        ShipSystem.ENGINE: {'bomb': 0.3, 'torpedo': 0.8},
        ShipSystem.STEERING: {'bomb': 0.2, 'torpedo': 0.6},
        ShipSystem.FUEL_STORAGE: {'bomb': 0.6, 'torpedo': 0.7},
        ShipSystem.AMMO_STORAGE: {'bomb': 0.9, 'torpedo': 0.8},
    }
    
    def __init__(self, ship_name: str, ship_type: str = "carrier"):
        """
        初始化伤害管理器
        
        Args:
            ship_name: 舰船名称
            ship_type: 舰船类型
        """
        self.ship_name = ship_name
        self.ship_type = ship_type
        
        # 整体状态
        self.total_integrity = 1.0  # 整体完整性
        self.is_sinking = False
        self.sink_progress = 0.0
        
        # 各系统状态
        self.systems: Dict[ShipSystem, SystemStatus] = {}
        self._init_systems()
        
        # 持续伤害
        self.fires: List[ContinuousDamage] = []
        self.floodings: List[ContinuousDamage] = []
        
        # 损管资源
        self.damage_control_teams = 10  # 损管队数量
        self.available_teams = 10
        
        # 历史记录
        self.damage_history: List[DamageReport] = []
        
    def _init_systems(self):
        """初始化各系统"""
        self.systems[ShipSystem.FLIGHT_DECK] = SystemStatus(
            name="飞行甲板", integrity=1.0, repair_priority=1
        )
        self.systems[ShipSystem.HANGAR] = SystemStatus(
            name="机库", integrity=1.0, repair_priority=2
        )
        self.systems[ShipSystem.ENGINE] = SystemStatus(
            name="动力系统", integrity=1.0, repair_priority=1
        )
        self.systems[ShipSystem.STEERING] = SystemStatus(
            name="舵机", integrity=1.0, repair_priority=2
        )
        self.systems[ShipSystem.FUEL_STORAGE] = SystemStatus(
            name="燃油舱", integrity=1.0, repair_priority=3
        )
        self.systems[ShipSystem.AMMO_STORAGE] = SystemStatus(
            name="弹药舱", integrity=1.0, repair_priority=3
        )
    
    def apply_damage(self, damage_type: DamageType, severity: float) -> DamageReport:
        """
        应用伤害
        
        Args:
            damage_type: 伤害类型
            severity: 严重程度 (0-1)
            
        Returns:
            伤害报告
        """
        # 确定受影响的系统
        system = self._determine_hit_system(damage_type)
        
        report = DamageReport(
            damage_type=damage_type,
            system=system,
            severity=severity,
            description=""
        )
        
        # 应用伤害到系统
        self.systems[system].take_damage(severity)
        
        # 特殊效果
        if damage_type == DamageType.BOMB_HIT:
            if system == ShipSystem.FLIGHT_DECK:
                report.flight_deck_blocked = True
                report.description = f"炸弹命中飞行甲板！甲板受损{severity*100:.0f}%"
                # 可能引发火灾
                if random.random() < severity * 0.5:
                    report.fire_started = True
                    self._start_fire(severity * 0.7)
                    
            elif system == ShipSystem.HANGAR:
                report.description = f"炸弹穿透机库！内部爆炸"
                report.fire_started = True
                self._start_fire(severity)
                # 弹药库殉爆风险
                if random.random() < severity * 0.3:
                    report.description += " 警告：弹药库可能殉爆！"
                    
            elif system == ShipSystem.AMMO_STORAGE:
                report.description = "命中弹药舱！发生殉爆！"
                self.total_integrity -= 0.3  # 严重伤害
                
        elif damage_type == DamageType.TORPEDO_HIT:
            report.description = f"鱼雷命中舰体！造成严重进水"
            report.flooding_started = True
            self._start_flooding(severity)
            
            # 动力系统受损
            if system == ShipSystem.ENGINE:
                self.systems[ShipSystem.ENGINE].functional = False
                report.description += " 动力系统失效！"
        
        # 更新整体完整性
        avg_integrity = sum(s.integrity for s in self.systems.values()) / len(self.systems)
        self.total_integrity = avg_integrity
        
        # 检查沉没
        if self.total_integrity < 0.2 or len(self.floodings) >= 3:
            self.is_sinking = True
        
        report.estimated_repair_time = int(severity * 60)  # 估算修复时间
        self.damage_history.append(report)
        
        return report
    
    def _determine_hit_system(self, damage_type: DamageType) -> ShipSystem:
        """确定命中系统"""
        if damage_type == DamageType.BOMB_HIT:
            # 炸弹更容易命中甲板区域
            weights = {
                ShipSystem.FLIGHT_DECK: 0.4,
                ShipSystem.HANGAR: 0.3,
                ShipSystem.AMMO_STORAGE: 0.1,
                ShipSystem.ENGINE: 0.1,
                ShipSystem.STEERING: 0.1,
            }
        else:  # TORPEDO_HIT
            # 鱼雷更容易命中水下区域
            weights = {
                ShipSystem.ENGINE: 0.3,
                ShipSystem.FUEL_STORAGE: 0.3,
                ShipSystem.STEERING: 0.2,
                ShipSystem.HANGAR: 0.2,
            }
        
        systems = list(weights.keys())
        weights_list = [weights[s] for s in systems]
        
        return random.choices(systems, weights=weights_list)[0]
    
    def _start_fire(self, severity: float):
        """开始火灾"""
        fire = ContinuousDamage(
            damage_type=DamageType.FIRE,
            severity=severity,
            spread_rate=0.02  # 每分钟蔓延2%
        )
        self.fires.append(fire)
    
    def _start_flooding(self, severity: float):
        """开始进水"""
        flooding = ContinuousDamage(
            damage_type=DamageType.FLOODING,
            severity=severity,
            spread_rate=0.015  # 每分钟蔓延1.5%
        )
        self.floodings.append(flooding)
    
    def assign_damage_control(self, target: str, teams: int) -> Dict[str, Any]:
        """
        分配损管队
        
        Args:
            target: 目标（"fire", "flooding", 或系统名称）
            teams: 分配的队数
            
        Returns:
            分配结果
        """
        if teams > self.available_teams:
            return {'success': False, 'error': '损管队不足'}
        
        self.available_teams -= teams
        
        if target == "fire" and self.fires:
            # 分配到火灾
            self.fires[0].damage_control_assigned += teams
            return {
                'success': True,
                'message': f'已分配{teams}个损管队控制火灾',
                'remaining_teams': self.available_teams
            }
        elif target == "flooding" and self.floodings:
            # 分配到进水
            self.floodings[0].damage_control_assigned += teams
            return {
                'success': True,
                'message': f'已分配{teams}个损管队控制进水',
                'remaining_teams': self.available_teams
            }
        else:
            # 分配到系统修复
            for system in self.systems.values():
                if system.name == target and not system.functional:
                    return {
                        'success': True,
                        'message': f'已分配{teams}个损管队修复{target}',
                        'remaining_teams': self.available_teams
                    }
        
        # 如果没有匹配，返还损管队
        self.available_teams += teams
        return {'success': False, 'error': '无效目标'}
    
    def update(self, delta_minutes: int):
        """
        更新伤害状态（每回合调用）
        
        Args:
            delta_minutes: 经过的分钟数
        """
        # 更新火灾
        for fire in self.fires[:]:
            fire.update(delta_minutes)
            if fire.severity <= 0.1:
                self.fires.remove(fire)
                self.available_teams += fire.damage_control_assigned
            elif fire.severity >= 1.0:
                # 火势失控，扩散到其他区域
                self.total_integrity -= 0.05 * delta_minutes
        
        # 更新进水
        for flooding in self.floodings[:]:
            flooding.update(delta_minutes)
            if flooding.severity <= 0.1:
                self.floodings.remove(flooding)
                self.available_teams += flooding.damage_control_assigned
            elif flooding.severity >= 1.0:
                # 进水严重，加速沉没
                self.sink_progress += 0.1 * delta_minutes
        
        # 自然修复（对可修复的系统）
        for system in self.systems.values():
            if not system.functional and system.integrity > 0:
                # 缓慢自我修复
                system.repair(0.001 * delta_minutes)
        
        # 检查沉没
        if self.sink_progress >= 100 or self.total_integrity <= 0:
            self.is_sinking = True
            self.total_integrity = 0
    
    def get_flight_deck_status(self) -> Dict[str, Any]:
        """获取飞行甲板状态"""
        deck = self.systems[ShipSystem.FLIGHT_DECK]
        
        # 检查是否被火灾或进水封锁
        blocked_by_fire = any(f.severity > 0.3 for f in self.fires)
        blocked_by_damage = deck.integrity < 0.5
        
        return {
            'available': deck.functional and not blocked_by_fire and not blocked_by_damage,
            'integrity': round(deck.integrity, 2),
            'blocked_by_fire': blocked_by_fire,
            'blocked_by_damage': blocked_by_damage,
            'launch_capacity': deck.integrity if deck.functional else 0
        }
    
    def get_status_report(self) -> Dict[str, Any]:
        """获取状态报告"""
        return {
            'ship_name': self.ship_name,
            'total_integrity': round(self.total_integrity, 2),
            'is_sinking': self.is_sinking,
            'systems': {
                name.value: {
                    'integrity': round(s.integrity, 2),
                    'functional': s.functional
                }
                for name, s in self.systems.items()
            },
            'active_fires': len(self.fires),
            'active_floodings': len(self.floodings),
            'damage_control': {
                'total': self.damage_control_teams,
                'available': self.available_teams
            },
            'flight_deck': self.get_flight_deck_status()
        }
    
    def get_detailed_report(self) -> str:
        """获取详细报告文本"""
        status = self.get_status_report()
        
        lines = [
            f"【{self.ship_name} 损管报告】",
            f"",
            f"整体状态: {status['total_integrity']*100:.0f}%",
        ]
        
        if status['is_sinking']:
            lines.append("⚠️ 警告：舰船正在沉没！")
        
        lines.extend([
            f"",
            f"各系统状态:",
            f"  飞行甲板: {status['systems']['flight_deck']['integrity']*100:.0f}% "
            f"({'可用' if status['systems']['flight_deck']['functional'] else '失效'})",
            f"  机库: {status['systems']['hangar']['integrity']*100:.0f}%",
            f"  动力系统: {status['systems']['engine']['integrity']*100:.0f}%",
            f"  舵机: {status['systems']['steering']['integrity']*100:.0f}%",
            f"",
            f"紧急情况:",
            f"  火灾: {status['active_fires']}处",
            f"  进水: {status['active_floodings']}处",
            f"",
            f"损管队: {status['damage_control']['available']}/"
            f"{status['damage_control']['total']} 可用"
        ])
        
        return "\n".join(lines)
