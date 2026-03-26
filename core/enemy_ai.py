# -*- coding: utf-8 -*-
"""
敌方AI系统 (Enemy AI System)

管理日军机动部队（Kido Butai）的智能行为，包括：
- 侦察巡逻
- 攻击波次规划
- 舰队移动策略
- 战术决策

基于1942年6月4日中途岛战役的历史行为模式。
"""

import random
import math
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto
from datetime import datetime


class EnemyIntent(Enum):
    """敌方意图"""
    RECON = auto()           # 侦察搜索
    STRIKE_MIDWAY = auto()   # 攻击中途岛
    STRIKE_CARRIERS = auto() # 攻击航母
    EVADE = auto()           # 规避
    RECOVER = auto()         # 回收飞机
    ESCAPE = auto()          # 撤退


class EnemyAlertLevel(Enum):
    """警戒等级"""
    NORMAL = 1       # 正常 - 按计划攻击中途岛
    CAUTIOUS = 2     # 警惕 - 发现异常情况
    HIGH = 3         # 高度警戒 - 确认美军存在
    CRITICAL = 4     # 危急 - 受到攻击


@dataclass
class EnemyAirGroup:
    """敌方航空队"""
    id: str
    name: str
    carrier: str           # 所属航母
    type: str              # 类型：fighter/dive_bomber/torpedo
    size: int              # 飞机数量
    status: str = "ready"  # ready/spotted/launched/returning/destroyed
    experience: float = 0.8  # 经验水平 (0-1)


@dataclass
class EnemyStrikeWave:
    """敌方攻击波次"""
    id: str
    name: str
    launch_time: datetime
    target: str            # 目标
    target_position: Optional[Tuple[float, float]] = None
    
    # 组成
    fighters: int = 0
    dive_bombers: int = 0  # 九九式舰爆
    torpedo_planes: int = 0  # 九七式舰攻
    
    # 状态
    status: str = "planning"  # planning/launching/in_transit/attacking/returning
    detected: bool = False    # 是否被美军发现
    
    # 结果
    hits_scored: int = 0
    losses: int = 0


class EnemyAI:
    """
    敌方AI核心类
    
    管理日军第一机动部队的行为决策。
    """
    
    def __init__(self, scenario):
        """
        初始化敌方AI
        
        Args:
            scenario: 战役场景对象
        """
        self.scenario = scenario
        self.fleet = scenario.get_enemy_fleet()
        
        # 当前状态
        self.alert_level = EnemyAlertLevel.NORMAL
        self.current_intent = EnemyIntent.RECON
        self.intel_confidence = 0.0  # 对美军位置的情报置信度
        
        # 航空队（基于历史编制）
        self.air_groups: List[EnemyAirGroup] = []
        self._setup_air_groups()
        
        # 攻击波次历史
        self.strike_waves: List[EnemyStrikeWave] = []
        self.active_wave: Optional[EnemyStrikeWave] = None
        
        # 侦察状态
        self.search_sectors: List[int] = []  # 正在搜索的扇区
        self.recon_results: Dict[str, Any] = {}
        
        # 历史行为记录（用于决策）
        self.history = {
            'strikes_launched': 0,
            'recon_completed': 0,
            'us_contacts': [],
            'losses': {'carriers': 0, 'planes': 0}
        }
        
        # 决策参数
        self.last_decision_turn = 0
        self.decision_cooldown = 2  # 决策冷却回合数
        
    def _setup_air_groups(self):
        """初始化航空队编制（基于历史）"""
        carriers = ["赤城", "加贺", "苍龙", "飞龙"]
        
        for carrier in carriers:
            # 零式战斗机队
            self.air_groups.append(EnemyAirGroup(
                id=f"{carrier}_fighter",
                name=f"{carrier}战斗机队",
                carrier=carrier,
                type="fighter",
                size=21
            ))
            
            # 九九式舰爆队
            self.air_groups.append(EnemyAirGroup(
                id=f"{carrier}_dive",
                name=f"{carrier}舰爆队",
                carrier=carrier,
                type="dive_bomber",
                size=21
            ))
            
            # 九七式舰攻队
            self.air_groups.append(EnemyAirGroup(
                id=f"{carrier}_torpedo",
                name=f"{carrier}舰攻队",
                carrier=carrier,
                type="torpedo",
                size=21
            ))
    
    def update(self, turn_number: int, game_time: datetime, 
               player_fleet_pos: Optional[Tuple] = None):
        """
        每回合更新敌方AI状态
        
        Args:
            turn_number: 当前回合数
            game_time: 游戏时间
            player_fleet_pos: 玩家舰队位置（如果被探测到）
        """
        # 更新情报置信度
        if player_fleet_pos:
            self.intel_confidence = min(1.0, self.intel_confidence + 0.2)
        else:
            self.intel_confidence = max(0.0, self.intel_confidence - 0.1)
        
        # 更新警戒等级
        self._update_alert_level()
        
        # 决策（考虑冷却）
        if turn_number - self.last_decision_turn >= self.decision_cooldown:
            self._make_decision(turn_number, game_time)
            self.last_decision_turn = turn_number
        
        # 执行当前意图
        self._execute_intent(game_time)
        
        # 更新攻击波次状态
        self._update_strike_waves()
    
    def _update_alert_level(self):
        """更新警戒等级"""
        # 基于情报和损失调整警戒等级
        if self.history['losses']['carriers'] >= 2:
            self.alert_level = EnemyAlertLevel.CRITICAL
        elif self.history['losses']['carriers'] >= 1 or self.intel_confidence >= 0.6:
            self.alert_level = EnemyAlertLevel.HIGH
        elif self.intel_confidence >= 0.3 or len(self.history['us_contacts']) > 0:
            self.alert_level = EnemyAlertLevel.CAUTIOUS
        else:
            self.alert_level = EnemyAlertLevel.NORMAL
    
    def _make_decision(self, turn_number: int, game_time: datetime):
        """
        敌方决策逻辑
        
        基于历史行为模式：
        - 07:00-08:00: 首轮侦察 + 攻击中途岛
        - 08:00-09:00: 回收第一波 + 准备第二波
        - 09:00-10:00: 发现美军航母后的混乱
        - 10:00后: 反击或撤退
        """
        hour = game_time.hour
        minute = game_time.minute
        time_in_minutes = hour * 60 + minute
        
        # 基于时间和状态决定意图
        if self.alert_level == EnemyAlertLevel.CRITICAL:
            # 危急情况下考虑撤退
            if self.history['losses']['carriers'] >= 3:
                self.current_intent = EnemyIntent.ESCAPE
            else:
                self.current_intent = EnemyIntent.STRIKE_CARRIERS
                
        elif self.intel_confidence >= 0.5:
            # 发现美军航母，优先攻击
            if self._can_launch_strike():
                self.current_intent = EnemyIntent.STRIKE_CARRIERS
            else:
                self.current_intent = EnemyIntent.RECOVER
                
        elif time_in_minutes < 480:  # 08:00前
            # 按计划攻击中途岛
            if self.history['strikes_launched'] == 0 and self._can_launch_strike():
                self.current_intent = EnemyIntent.STRIKE_MIDWAY
            else:
                self.current_intent = EnemyIntent.RECON
                
        elif time_in_minutes < 600:  # 10:00前
            # 准备第二波或应对发现
            if self._has_unlaunched_strike():
                self.current_intent = EnemyIntent.STRIKE_MIDWAY
            else:
                self.current_intent = EnemyIntent.RECON
        else:
            # 后期阶段
            if self._can_launch_strike():
                self.current_intent = EnemyIntent.STRIKE_CARRIERS
            else:
                self.current_intent = EnemyIntent.RECOVER
    
    def _execute_intent(self, game_time: datetime):
        """执行当前意图"""
        if self.current_intent == EnemyIntent.RECON:
            self._execute_recon()
        elif self.current_intent == EnemyIntent.STRIKE_MIDWAY:
            self._execute_strike_midway(game_time)
        elif self.current_intent == EnemyIntent.STRIKE_CARRIERS:
            self._execute_strike_carriers(game_time)
        elif self.current_intent == EnemyIntent.RECOVER:
            self._execute_recover()
        elif self.current_intent == EnemyIntent.ESCAPE:
            self._execute_escape()
    
    def _execute_recon(self):
        """执行侦察任务"""
        # 如果已经在侦察，不再重复
        if self.search_sectors:
            return
            
        # 规划侦察扇区（优先搜索东南方向，历史上日军认为美军会从那里来）
        # 但我们知道这是错误的，历史中美军在东北方向
        priority_sectors = [2, 3, 4, 5, 6, 1, 0, 7, 8, 9, 10, 11]  # 东南到东北
        
        available_groups = [g for g in self.air_groups 
                           if g.type == "dive_bomber" and g.status == "ready"]
        
        for i, group in enumerate(available_groups[:4]):  # 最多4个侦察组
            if i < len(priority_sectors):
                self.search_sectors.append(priority_sectors[i])
                group.status = "launched"
    
    def _execute_strike_midway(self, game_time: datetime):
        """执行攻击中途岛"""
        if not self._can_launch_strike():
            return
            
        # 创建攻击中途岛的波次（历史第一波：36架九九舰爆 + 36架九七舰攻 + 36架零战）
        wave = EnemyStrikeWave(
            id=f"IJN_STRIKE_{len(self.strike_waves)+1:02d}",
            name=f"第{len(self.strike_waves)+1}攻击波（中途岛）",
            launch_time=game_time,
            target="中途岛基地"
        )
        
        # 分配飞机（简化：每艘航母出动1/3兵力）
        wave.fighters = 36
        wave.dive_bombers = 36
        wave.torpedo_planes = 36
        
        # 标记飞机状态
        for group in self.air_groups:
            if group.status == "ready":
                group.status = "launched"
        
        self.strike_waves.append(wave)
        self.active_wave = wave
        self.history['strikes_launched'] += 1
    
    def _execute_strike_carriers(self, game_time: datetime):
        """执行攻击美军航母"""
        if not self._can_launch_strike() or self.intel_confidence < 0.3:
            return
            
        # 创建攻击航母的波次
        wave = EnemyStrikeWave(
            id=f"IJN_STRIKE_{len(self.strike_waves)+1:02d}",
            name=f"第{len(self.strike_waves)+1}攻击波（航母）",
            launch_time=game_time,
            target="美军航母"
        )
        
        # 可用兵力（可能已经有损失）
        available_fighters = len([g for g in self.air_groups 
                                 if g.type == "fighter" and g.status == "ready"])
        available_dive = len([g for g in self.air_groups 
                             if g.type == "dive_bomber" and g.status == "ready"])
        available_torpedo = len([g for g in self.air_groups 
                                if g.type == "torpedo" and g.status == "ready"])
        
        wave.fighters = min(36, available_fighters * 21)
        wave.dive_bombers = min(36, available_dive * 21)
        wave.torpedo_planes = min(36, available_torpedo * 21)
        
        # 标记飞机状态
        launched = 0
        for group in self.air_groups:
            if group.status == "ready" and launched < 108:  # 最多108架
                group.status = "launched"
                launched += 21
        
        self.strike_waves.append(wave)
        self.active_wave = wave
        self.history['strikes_launched'] += 1
    
    def _execute_recover(self):
        """执行回收"""
        # 回收返航的飞机
        for group in self.air_groups:
            if group.status == "returning":
                group.status = "ready"
    
    def _execute_escape(self):
        """执行撤退"""
        # 召回所有飞机
        for group in self.air_groups:
            if group.status == "launched":
                group.status = "returning"
        
        # 舰队向西北撤退
        if self.fleet:
            current_pos = self.fleet.position
            # 向西北移动（315度）
            new_pos = (current_pos[0] - 0.5, current_pos[1] + 0.3)
            self.fleet.position = new_pos
    
    def _can_launch_strike(self) -> bool:
        """检查是否可以发动攻击"""
        ready_groups = [g for g in self.air_groups if g.status == "ready"]
        return len(ready_groups) >= 3  # 至少需要一个航空队的兵力
    
    def _has_unlaunched_strike(self) -> bool:
        """检查是否有未发动的攻击波次（第二波）"""
        # 历史上有第二波准备攻击中途岛，但被取消
        ready_count = len([g for g in self.air_groups if g.status == "ready"])
        return ready_count >= 6 and self.history['strikes_launched'] < 2
    
    def _update_strike_waves(self):
        """更新攻击波次状态"""
        for wave in self.strike_waves:
            if wave.status == "planning":
                wave.status = "in_transit"
            elif wave.status == "in_transit":
                # 模拟飞行时间（约30分钟到中途岛，40分钟到美军航母）
                wave.status = "attacking"
            elif wave.status == "attacking":
                # 执行攻击模拟
                self._simulate_enemy_attack(wave)
                wave.status = "returning"
            elif wave.status == "returning":
                # 模拟返航损失
                wave.status = "completed"
    
    def _simulate_enemy_attack(self, wave: EnemyStrikeWave):
        """模拟敌方攻击"""
        # 简化模拟：根据目标类型计算命中和损失
        if wave.target == "中途岛基地":
            # 攻击中途岛命中率较低（有防空火力）
            wave.hits_scored = int(wave.dive_bombers * random.uniform(0.05, 0.15))
            wave.losses = int((wave.fighters + wave.dive_bombers + wave.torpedo_planes) 
                             * random.uniform(0.1, 0.25))
        else:
            # 攻击航母（如果被发现，损失会更高）
            if wave.detected:
                wave.losses = int((wave.fighters + wave.dive_bombers + wave.torpedo_planes) 
                                 * random.uniform(0.3, 0.6))
            wave.hits_scored = int((wave.dive_bombers + wave.torpedo_planes) 
                                  * random.uniform(0.1, 0.2))
    
    def on_player_detected(self, position: Tuple[float, float], confidence: float):
        """
        当玩家被敌方发现时调用
        
        Args:
            position: 玩家位置
            confidence: 发现置信度
        """
        self.history['us_contacts'].append({
            'time': datetime.now(),
            'position': position,
            'confidence': confidence
        })
        self.intel_confidence = max(self.intel_confidence, confidence)
        
        # 立即提高警戒等级
        if confidence > 0.5:
            self.alert_level = EnemyAlertLevel.HIGH
            # 如果有第二波准备攻击中途岛，考虑召回重装备
            if self._has_unlaunched_strike():
                # 历史上南云面临这个困境
                pass
    
    def on_attacked(self, hits_taken: int, carrier_damaged: Optional[str] = None):
        """
        当受到攻击时调用
        
        Args:
            hits_taken: 受到的命中数
            carrier_damaged: 被击中的航母名称
        """
        self.alert_level = EnemyAlertLevel.CRITICAL
        
        if carrier_damaged:
            # 标记航母受损
            for group in self.air_groups:
                if group.carrier == carrier_damaged:
                    group.status = "destroyed"
            
            self.history['losses']['carriers'] += 1
            
            # 如果损失严重，考虑撤退
            if self.history['losses']['carriers'] >= 2:
                self.current_intent = EnemyIntent.ESCAPE
    
    def get_status_report(self) -> Dict[str, Any]:
        """获取状态报告"""
        return {
            'alert_level': self.alert_level.name,
            'current_intent': self.current_intent.name,
            'intel_confidence': round(self.intel_confidence, 2),
            'air_groups': {
                'total': len(self.air_groups),
                'ready': len([g for g in self.air_groups if g.status == "ready"]),
                'launched': len([g for g in self.air_groups if g.status == "launched"]),
                'destroyed': len([g for g in self.air_groups if g.status == "destroyed"])
            },
            'strike_waves': len(self.strike_waves),
            'losses': self.history['losses']
        }
