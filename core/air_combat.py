# -*- coding: utf-8 -*-
"""
空中战斗系统 (Air Combat System)

模拟中途岛战役中的空中战斗，包括：
- 战斗机空战
- CAP（战斗空中巡逻）拦截
- 舰队防空火力
- 投弹命中率计算
"""

import random
import math
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto


class CombatPhase(Enum):
    """战斗阶段"""
    APPROACH = auto()      # 接近
    INTERCEPT = auto()     # 拦截
    ATTACK_RUN = auto()    # 攻击
    WITHDRAW = auto()      # 撤退


class AttackType(Enum):
    """攻击类型"""
    DIVE_BOMB = auto()     # 俯冲轰炸
    TORPEDO = auto()       # 鱼雷攻击
    STRAFING = auto()      # 扫射


@dataclass
class AirCombatResult:
    """空战结果"""
    success: bool
    description: str
    
    # 攻击方损失
    attacker_losses: int = 0
    attacker_damaged: int = 0
    
    # 防御方损失
    defender_losses: int = 0
    defender_damaged: int = 0
    
    # 命中情况
    hits_scored: int = 0
    damage_dealt: int = 0
    
    # 特殊事件
    events: List[str] = field(default_factory=list)


@dataclass
class CombatUnit:
    """战斗单位"""
    id: str
    name: str
    type: str  # fighter/bomber/torpedo
    count: int
    
    # 性能参数
    speed: int = 250          # 速度（节）
    maneuver: float = 0.5     # 机动性 (0-1)
    durability: float = 0.5   # 生存能力 (0-1)
    
    # 武器
    guns: bool = True
    bombs: int = 0
    torpedoes: int = 0
    
    # 状态
    ammo: int = 100           # 弹药 (%)
    fuel: int = 100           # 燃油 (%)
    morale: float = 1.0       # 士气 (0-1)
    
    # 经验
    pilot_skill: float = 0.6  # 飞行员技能 (0-1)


class AirCombatSimulator:
    """
    空中战斗模拟器
    
    模拟中途岛战役时期的空战。
    """
    
    # 机型性能数据（历史参考）
    PLANE_STATS = {
        # 美军
        'F4F': {'speed': 280, 'maneuver': 0.5, 'durability': 0.7, 'guns': True},
        'SBD': {'speed': 220, 'maneuver': 0.4, 'durability': 0.6, 'guns': True, 'bombs': 1},
        'TBD': {'speed': 180, 'maneuver': 0.3, 'durability': 0.4, 'guns': True, 'torpedoes': 1},
        
        # 日军
        'A6M': {'speed': 310, 'maneuver': 0.8, 'durability': 0.4, 'guns': True},  # 零式
        'D3A': {'speed': 240, 'maneuver': 0.5, 'durability': 0.5, 'guns': True, 'bombs': 1},  # 九九舰爆
        'B5N': {'speed': 200, 'maneuver': 0.4, 'durability': 0.4, 'guns': False, 'torpedoes': 1},  # 九七舰攻
    }
    
    def __init__(self):
        """初始化空战模拟器"""
        self.combat_log: List[Dict] = []
        
    def simulate_dogfight(self, 
                         us_fighters: CombatUnit,
                         ijn_fighters: CombatUnit,
                         duration_minutes: int = 10) -> AirCombatResult:
        """
        模拟战斗机空战
        
        Args:
            us_fighters: 美军战斗机单位
            ijn_fighters: 日军战斗机单位
            duration_minutes: 战斗持续时间
            
        Returns:
            空战结果
        """
        result = AirCombatResult(
            success=False,
            description=""
        )
        
        us_stats = self.PLANE_STATS.get('F4F', {})
        ijn_stats = self.PLANE_STATS.get('A6M', {})
        
        # 计算双方优势
        us_advantage = (
            us_fighters.count * us_stats.get('durability', 0.5) * 
            us_fighters.pilot_skill
        )
        ijn_advantage = (
            ijn_fighters.count * ijn_stats.get('maneuver', 0.5) * 
            ijn_fighters.pilot_skill
        )
        
        # 零式在机动性上有优势，但F4F更坚固
        # 模拟多轮交战
        rounds = duration_minutes // 2
        
        for _ in range(rounds):
            if us_fighters.count <= 0 or ijn_fighters.count <= 0:
                break
                
            # 双方损失计算
            us_loss_rate = 0.05 + (ijn_advantage / (us_advantage + 1)) * 0.1
            ijn_loss_rate = 0.05 + (us_advantage / (ijn_advantage + 1)) * 0.08
            
            us_loss = max(0, int(ijn_fighters.count * random.uniform(0, us_loss_rate)))
            ijn_loss = max(0, int(us_fighters.count * random.uniform(0, ijn_loss_rate)))
            
            us_fighters.count -= us_loss
            ijn_fighters.count -= ijn_loss
            
            result.attacker_losses += us_loss
            result.defender_losses += ijn_loss
        
        # 判断胜负
        if result.defender_losses > result.attacker_losses * 1.5:
            result.success = True
            result.description = f"空战胜利！击落敌机{result.defender_losses}架，损失{result.attacker_losses}架"
        elif result.attacker_losses > result.defender_losses * 1.5:
            result.description = f"空战失利。损失{result.attacker_losses}架，击落敌机{result.defender_losses}架"
        else:
            result.description = f"空战僵持。损失{result.attacker_losses}架，击落敌机{result.defender_losses}架"
        
        return result
    
    def simulate_cap_intercept(self,
                              cap_fighters: CombatUnit,
                              incoming_strike: Dict[str, int],
                              cap_ammo_factor: float = 1.0) -> AirCombatResult:
        """
        模拟CAP拦截敌方攻击波次
        
        Args:
            cap_fighters: CAP战斗机
            incoming_strike: 来袭波次组成 {'fighters': x, 'bombers': y, 'torpedo': z}
            cap_ammo_factor: CAP弹药系数（连续拦截会下降）
            
        Returns:
            拦截结果
        """
        result = AirCombatResult(
            success=False,
            description=""
        )
        
        total_incoming = sum(incoming_strike.values())
        if total_incoming == 0:
            result.description = "无来袭敌机"
            return result
        
        # CAP效果计算
        cap_effectiveness = (
            cap_fighters.count * 
            cap_fighters.pilot_skill * 
            cap_ammo_factor *
            self.PLANE_STATS['F4F']['maneuver']
        )
        
        # 拦截率（基于历史数据：CAP通常能拦截20-40%的敌机）
        base_intercept_rate = 0.25
        intercept_rate = base_intercept_rate * (cap_effectiveness / (total_incoming + 5))
        intercept_rate = min(0.5, intercept_rate)  # 最高50%拦截率
        
        # 计算拦截结果
        intercepted_fighters = int(incoming_strike.get('fighters', 0) * intercept_rate * random.uniform(0.5, 1.0))
        intercepted_bombers = int(incoming_strike.get('bombers', 0) * intercept_rate * random.uniform(0.8, 1.2))
        intercepted_torpedo = int(incoming_strike.get('torpedo', 0) * intercept_rate * random.uniform(0.8, 1.2))
        
        total_intercepted = intercepted_fighters + intercepted_bombers + intercepted_torpedo
        
        # CAP损失（攻击轰炸机时风险较低，与敌战斗机交战时风险较高）
        cap_risk = (incoming_strike.get('fighters', 0) / max(total_incoming, 1)) * 0.3
        cap_loss = int(cap_fighters.count * cap_risk * random.uniform(0.1, 0.3))
        cap_damaged = int(cap_fighters.count * cap_risk * random.uniform(0.2, 0.4))
        
        result.attacker_losses = cap_loss
        result.attacker_damaged = cap_damaged
        result.defender_losses = total_intercepted
        
        # 剩余敌机
        remaining = {
            'fighters': incoming_strike.get('fighters', 0) - intercepted_fighters,
            'bombers': incoming_strike.get('bombers', 0) - intercepted_bombers,
            'torpedo': incoming_strike.get('torpedo', 0) - intercepted_torpedo
        }
        
        if total_intercepted > total_incoming * 0.3:
            result.success = True
            result.description = (f"CAP拦截成功！拦截{total_intercepted}架敌机，"
                                f"剩余{sum(remaining.values())}架接近中")
        else:
            result.description = (f"CAP拦截效果有限。拦截{total_intercepted}架，"
                                f"仍有{sum(remaining.values())}架接近")
        
        # 记录剩余敌机
        result.data = {'remaining': remaining}
        
        return result
    
    def simulate_anti_aircraft_fire(self,
                                   fleet_aa_rating: float,
                                   incoming_planes: int,
                                   target_size: str = "carrier") -> AirCombatResult:
        """
        模拟舰队防空火力
        
        Args:
            fleet_aa_rating: 舰队防空评级 (0-1)
            incoming_planes: 来袭飞机数量
            target_size: 目标大小（影响命中率）
            
        Returns:
            防空结果
        """
        result = AirCombatResult(
            success=False,
            description=""
        )
        
        # 不同舰型的防空能力
        aa_effectiveness = {
            'carrier': 0.6,
            'battleship': 0.8,
            'cruiser': 0.7,
            'destroyer': 0.5
        }
        
        base_effectiveness = aa_effectiveness.get(target_size, 0.5)
        
        # 防空命中率（历史参考：1942年防空效率较低）
        base_kill_rate = 0.02  # 基础击落率2%
        adjusted_kill_rate = base_kill_rate * fleet_aa_rating * base_effectiveness
        
        # 计算击落数
        shot_down = 0
        damaged = 0
        
        for _ in range(incoming_planes):
            roll = random.random()
            if roll < adjusted_kill_rate:
                shot_down += 1
            elif roll < adjusted_kill_rate * 3:  # 损伤率是击落率的3倍
                damaged += 1
        
        result.defender_losses = shot_down
        result.defender_damaged = damaged
        
        remaining = incoming_planes - shot_down
        
        if shot_down > incoming_planes * 0.1:
            result.success = True
            result.description = (f"防空火力密集！击落{shot_down}架，"
                                f"击伤{damaged}架，剩余{remaining}架")
        else:
            result.description = (f"敌机突破防空网。击落{shot_down}架，"
                                f"仍有{remaining}架准备投弹")
        
        return result
    
    def simulate_bombing_attack(self,
                               bombers: int,
                               target_evasion: float,
                               altitude: str = "high") -> AirCombatResult:
        """
        模拟俯冲轰炸攻击
        
        Args:
            bombers: 轰炸机数量
            target_evasion: 目标规避机动能力 (0-1)
            altitude: 投弹高度
            
        Returns:
            轰炸结果
        """
        result = AirCombatResult(
            success=False,
            description=""
        )
        
        # 俯冲轰炸命中率（基于历史数据）
        # 日军九九舰爆在中途岛战役中命中率约10-15%
        base_hit_rate = 0.12
        
        # 高度影响
        altitude_modifier = {
            'high': 0.8,
            'medium': 1.0,
            'low': 1.2
        }
        
        # 目标规避降低命中率
        evasion_penalty = target_evasion * 0.3
        
        hit_rate = base_hit_rate * altitude_modifier.get(altitude, 1.0) * (1 - evasion_penalty)
        hit_rate = max(0.02, min(0.25, hit_rate))  # 限制在2-25%
        
        # 计算命中
        hits = 0
        for _ in range(bombers):
            if random.random() < hit_rate:
                hits += 1
        
        result.hits_scored = hits
        
        # 伤害计算（SBD携带1000磅炸弹）
        if hits > 0:
            # 命中可能造成的伤害
            damage = hits * random.randint(5, 15)  # 5-15%伤害
            result.damage_dealt = damage
            result.success = True
            result.description = f"命中{hits}弹！造成{damage}%伤害"
            
            # 特殊事件
            if damage > 20:
                result.events.append("引发火灾！")
            if damage > 30:
                result.events.append("飞行甲板受损！")
        else:
            result.description = "全部投弹未命中"
        
        return result
    
    def simulate_torpedo_attack(self,
                               torpedo_planes: int,
                               target_speed: int,
                               target_evasion: float) -> AirCombatResult:
        """
        模拟鱼雷攻击
        
        Args:
            torpedo_planes: 鱼雷机数量
            target_speed: 目标航速（节）
            target_evasion: 目标规避能力
            
        Returns:
            鱼雷攻击结果
        """
        result = AirCombatResult(
            success=False,
            description=""
        )
        
        # 鱼雷攻击命中率（非常低）
        # 1942年鱼雷机攻击生还率很低，命中率约5-10%
        base_hit_rate = 0.08
        
        # 航速影响（高速更难命中）
        speed_penalty = min(0.3, (target_speed - 20) / 100)
        
        # 规避能力
        evasion_penalty = target_evasion * 0.2
        
        hit_rate = base_hit_rate * (1 - speed_penalty) * (1 - evasion_penalty)
        hit_rate = max(0.02, min(0.15, hit_rate))
        
        # 计算命中
        hits = 0
        for _ in range(torpedo_planes):
            if random.random() < hit_rate:
                hits += 1
        
        result.hits_scored = hits
        
        # 鱼雷伤害很高
        if hits > 0:
            damage = hits * random.randint(15, 30)  # 15-30%伤害
            result.damage_dealt = damage
            result.success = True
            result.description = f"鱼雷命中{hits}条！造成严重进水！"
            result.events.append("船体进水！")
            
            if damage > 25:
                result.events.append("动力系统受损！")
        else:
            result.description = f"{torpedo_planes}架鱼雷机攻击，全部脱靶"
        
        return result
    
    def simulate_full_attack(self,
                            attackers: Dict[str, int],
                            defenders: Dict[str, Any]) -> AirCombatResult:
        """
        模拟完整攻击流程（CAP拦截 -> 防空火力 -> 投弹）
        
        Args:
            attackers: {'fighters': x, 'bombers': y, 'torpedo': z}
            defenders: {
                'cap_fighters': CombatUnit,
                'aa_rating': float,
                'evasion': float,
                'speed': int
            }
            
        Returns:
            完整攻击结果
        """
        result = AirCombatResult(
            success=False,
            description="",
            events=[]
        )
        
        # Phase 1: CAP拦截
        cap_result = None
        if defenders.get('cap_fighters'):
            cap_result = self.simulate_cap_intercept(
                defenders['cap_fighters'],
                attackers
            )
            result.events.append(f"CAP拦截: {cap_result.description}")
            
            # 更新剩余攻击机
            if hasattr(cap_result, 'data') and 'remaining' in cap_result.data:
                attackers = cap_result.data['remaining']
        
        remaining_bombers = attackers.get('bombers', 0)
        remaining_torpedo = attackers.get('torpedo', 0)
        
        if remaining_bombers + remaining_torpedo == 0:
            result.description = "全部敌机被拦截！"
            result.success = True
            return result
        
        # Phase 2: 防空火力
        aa_result = self.simulate_anti_aircraft_fire(
            defenders.get('aa_rating', 0.5),
            remaining_bombers + remaining_torpedo
        )
        result.events.append(f"防空火力: {aa_result.description}")
        
        remaining_bombers -= aa_result.defender_losses // 2
        remaining_torpedo -= aa_result.defender_losses // 2
        
        # Phase 3: 投弹
        bomb_hits = 0
        torpedo_hits = 0
        
        if remaining_bombers > 0:
            bomb_result = self.simulate_bombing_attack(
                remaining_bombers,
                defenders.get('evasion', 0.3)
            )
            bomb_hits = bomb_result.hits_scored
            result.damage_dealt += bomb_result.damage_dealt
            result.events.append(f"轰炸: {bomb_result.description}")
        
        if remaining_torpedo > 0:
            torp_result = self.simulate_torpedo_attack(
                remaining_torpedo,
                defenders.get('speed', 25),
                defenders.get('evasion', 0.3)
            )
            torpedo_hits = torp_result.hits_scored
            result.damage_dealt += torp_result.damage_dealt
            result.events.append(f"鱼雷: {torp_result.description}")
        
        result.hits_scored = bomb_hits + torpedo_hits
        
        if result.hits_scored > 0:
            result.success = True
            result.description = f"攻击命中！共{result.hits_scored}弹，造成{result.damage_dealt}%伤害"
        else:
            result.description = "攻击未能命中目标"
        
        return result
