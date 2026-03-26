# -*- coding: utf-8 -*-
"""
战斗系统集成器 (Combat System Integrator)

将敌方AI、空战模拟、伤害系统整合到主游戏中。
"""

import random
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

from core.enemy_ai import EnemyAI, EnemyAlertLevel
from core.air_combat import AirCombatSimulator, CombatUnit, AirCombatResult
from core.ship_damage import ShipDamageManager, DamageType, ShipSystem
from core.event_system import EventSystem, EventType


class CombatIntegrator:
    """
    战斗系统集成器
    
    管理所有战斗相关的交互。
    """
    
    def __init__(self, game):
        """
        初始化
        
        Args:
            game: 主游戏实例
        """
        self.game = game
        self.scenario = game.scenario
        self.event_system = game.event_system
        
        # 子系统
        self.enemy_ai: Optional[EnemyAI] = None
        self.air_combat = AirCombatSimulator()
        self.damage_managers: Dict[str, ShipDamageManager] = {}
        
        # 初始化
        self._init_systems()
        
    def _init_systems(self):
        """初始化各子系统"""
        # 敌方AI
        self.enemy_ai = EnemyAI(self.scenario)
        
        # 为每艘航母创建伤害管理器
        # 美军航母
        self.damage_managers['yorktown'] = ShipDamageManager("约克城号", "carrier")
        # 初始约克城在珊瑚海受损
        self.damage_managers['yorktown'].apply_damage(DamageType.BOMB_HIT, 0.1)
        
        # 日军航母
        for carrier in ["赤城", "加贺", "苍龙", "飞龙"]:
            self.damage_managers[carrier] = ShipDamageManager(carrier, "carrier")
    
    def update(self, turn_number: int, game_time: datetime):
        """
        每回合更新战斗系统
        
        Args:
            turn_number: 回合数
            game_time: 游戏时间
        """
        # 更新敌方AI
        player_pos = self.game.player_fleet.position if self.game.player_fleet else None
        self.enemy_ai.update(turn_number, game_time, player_pos)
        
        # 处理敌方攻击
        self._process_enemy_attacks(game_time)
        
        # 更新舰船伤害
        for manager in self.damage_managers.values():
            manager.update(15)  # 每回合15分钟
    
    def _process_enemy_attacks(self, game_time: datetime):
        """处理敌方攻击"""
        for wave in self.enemy_ai.strike_waves:
            if wave.status == "attacking" and not hasattr(wave, 'processed'):
                wave.processed = True
                
                # 确定攻击目标
                if wave.target == "中途岛基地":
                    # 攻击中途岛（简化处理）
                    self._simulate_midway_attack(wave)
                else:
                    # 攻击玩家舰队
                    self._simulate_attack_on_player(wave)
    
    def _simulate_midway_attack(self, wave):
        """模拟攻击中途岛"""
        # 触发事件
        self.event_system.create_and_publish(
            EventType.ATTACK_STARTED,
            source="Kido_Butai",
            target="Midway",
            wave_id=wave.id,
            wave_name=wave.name,
            description=f"日军{wave.name}攻击中途岛基地！"
        )
        
        # 简化：中途岛有一定的防空能力
        aa_rating = 0.4  # 中途岛防空评级
        
        attackers = {
            'fighters': wave.fighters,
            'bombers': wave.dive_bombers,
            'torpedo': 0  # 攻击陆地不用鱼雷
        }
        
        # 防空火力拦截
        aa_result = self.air_combat.simulate_anti_aircraft_fire(
            aa_rating,
            sum(attackers.values())
        )
        
        # 计算轰炸结果
        remaining_bombers = max(0, wave.dive_bombers - aa_result.defender_losses)
        bomb_result = self.air_combat.simulate_bombing_attack(
            remaining_bombers,
            target_evasion=0.1  # 固定目标难以规避
        )
        
        # 报告结果
        self.event_system.create_and_publish(
            EventType.ATTACK_COMPLETED,
            source="Kido_Butai",
            target="Midway",
            wave_id=wave.id,
            shot_down=aa_result.defender_losses,
            hits=bomb_result.hits_scored,
            description=(f"中途岛防空战：击落{aa_result.defender_losses}架，"
                        f"命中{bomb_result.hits_scored}弹")
        )
    
    def _simulate_attack_on_player(self, wave):
        """模拟攻击玩家舰队"""
        # 触发事件
        self.event_system.create_and_publish(
            EventType.ATTACK_STARTED,
            source="Kido_Butai",
            target="TF17",
            wave_id=wave.id,
            wave_name=wave.name,
            description=f"⚠️ 发现日军攻击波次接近！{wave.name}"
        )
        
        # 获取玩家防御配置
        cap_size = self.game.aviation.cap_size if hasattr(self.game, 'aviation') else 4
        
        # 构建防御配置
        cap_fighters = CombatUnit(
            id="CAP",
            name="CAP战斗机",
            type="fighter",
            count=cap_size,
            pilot_skill=0.7
        )
        
        defenders = {
            'cap_fighters': cap_fighters,
            'aa_rating': self._calculate_fleet_aa_rating(),
            'evasion': 0.3,  # 舰队规避能力
            'speed': self.game.player_fleet.speed if self.game.player_fleet else 25
        }
        
        attackers = {
            'fighters': wave.fighters,
            'bombers': wave.dive_bombers,
            'torpedo': wave.torpedo_planes
        }
        
        # 执行完整攻击模拟
        result = self.air_combat.simulate_full_attack(attackers, defenders)
        
        # 应用伤害到约克城
        if result.hits_scored > 0:
            for _ in range(result.hits_scored):
                # 随机决定是炸弹还是鱼雷命中
                if random.random() < 0.6:  # 60%是炸弹
                    damage_type = DamageType.BOMB_HIT
                else:
                    damage_type = DamageType.TORPEDO_HIT
                
                damage_report = self.damage_managers['yorktown'].apply_damage(
                    damage_type,
                    random.uniform(0.2, 0.5)
                )
        
        # 更新敌方波次状态
        wave.hits_scored = result.hits_scored
        wave.losses = result.defender_losses + aa_result.defender_losses if 'aa_result' in locals() else result.defender_losses
        
        # 报告结果
        self.event_system.create_and_publish(
            EventType.ATTACK_COMPLETED,
            source="Kido_Butai",
            target="TF17",
            wave_id=wave.id,
            hits=result.hits_scored,
            damage=result.damage_dealt,
            description=result.description,
            events=result.events
        )
        
        # 如果受到重创，通知敌方AI
        yorktown_status = self.damage_managers['yorktown'].get_status_report()
        if yorktown_status['total_integrity'] < 0.5:
            self.enemy_ai.on_attacked(result.hits_scored, "约克城号")
    
    def _calculate_fleet_aa_rating(self) -> float:
        """计算舰队防空评级"""
        # 基于护航舰艇数量
        if not self.game.player_fleet:
            return 0.3
        
        escorts = len([s for s in self.game.player_fleet.ships 
                      if s.ship_type.name in ['CRUISER', 'DESTROYER']])
        
        # 基础评级 + 护航舰艇加成
        base_rating = 0.3
        escort_bonus = min(0.4, escorts * 0.05)
        
        return base_rating + escort_bonus
    
    def player_launch_strike(self, target: str, wave_config: Dict[str, int]) -> Dict[str, Any]:
        """
        玩家发动攻击
        
        Args:
            target: 目标（"akagi"/"kaga"/"soryu"/"hiryu"）
            wave_config: {'sbd': x, 'tbd': y, 'f4f': z}
            
        Returns:
            攻击结果
        """
        # 获取目标航母
        carrier_map = {
            'akagi': '赤城',
            'kaga': '加贺',
            'soryu': '苍龙',
            'hiryu': '飞龙'
        }
        target_carrier = carrier_map.get(target.lower())
        
        if not target_carrier or target_carrier not in self.damage_managers:
            return {'success': False, 'error': '无效目标'}
        
        # 构建攻击单位
        attackers = {
            'fighters': wave_config.get('f4f', 0),
            'bombers': wave_config.get('sbd', 0),
            'torpedo': wave_config.get('tbd', 0)
        }
        
        # 获取敌方防御
        # 日军CAP（简化：根据警戒等级调整）
        cap_size = {
            EnemyAlertLevel.NORMAL: 12,
            EnemyAlertLevel.CAUTIOUS: 18,
            EnemyAlertLevel.HIGH: 24,
            EnemyAlertLevel.CRITICAL: 30
        }.get(self.enemy_ai.alert_level, 12)
        
        enemy_cap = CombatUnit(
            id="IJN_CAP",
            name="零式战斗机",
            type="fighter",
            count=cap_size,
            pilot_skill=0.8  # 日军飞行员经验丰富
        )
        
        defenders = {
            'cap_fighters': enemy_cap,
            'aa_rating': 0.6,  # 日军舰队防空较强
            'evasion': 0.4,
            'speed': 30
        }
        
        # 执行攻击模拟
        result = self.air_combat.simulate_full_attack(attackers, defenders)
        
        # 应用伤害到目标航母
        if result.hits_scored > 0:
            for _ in range(result.hits_scored):
                if random.random() < 0.6:
                    damage_type = DamageType.BOMB_HIT
                else:
                    damage_type = DamageType.TORPEDO_HIT
                
                damage_report = self.damage_managers[target_carrier].apply_damage(
                    damage_type,
                    random.uniform(0.3, 0.6)
                )
        
        # 通知敌方AI
        self.enemy_ai.on_attacked(result.hits_scored, target_carrier)
        
        # 发布事件
        self.event_system.create_and_publish(
            EventType.ATTACK_COMPLETED,
            source="TF17",
            target=target_carrier,
            hits=result.hits_scored,
            damage=result.damage_dealt,
            description=f"攻击{target_carrier}：{result.description}"
        )
        
        # 检查是否击沉
        target_status = self.damage_managers[target_carrier].get_status_report()
        if target_status['is_sinking']:
            self.event_system.create_and_publish(
                EventType.SHIP_SUNK,
                source="TF17",
                target=target_carrier,
                description=f"🎉 {target_carrier}正在沉没！"
            )
            self.enemy_ai.history['losses']['carriers'] += 1
        
        return {
            'success': True,
            'target': target_carrier,
            'hits': result.hits_scored,
            'damage': result.damage_dealt,
            'description': result.description,
            'events': result.events,
            'sunk': target_status['is_sinking']
        }
    
    def get_battle_status(self) -> Dict[str, Any]:
        """获取战斗状态总览"""
        return {
            'enemy': self.enemy_ai.get_status_report(),
            'ships': {
                name: manager.get_status_report()
                for name, manager in self.damage_managers.items()
            }
        }
    
    def assign_damage_control(self, ship: str, target: str, teams: int) -> Dict[str, Any]:
        """
        分配损管队
        
        Args:
            ship: 舰船名称（"yorktown"）
            target: 目标（"fire", "flooding", 系统名）
            teams: 队数
            
        Returns:
            分配结果
        """
        manager = self.damage_managers.get(ship)
        if not manager:
            return {'success': False, 'error': '舰船不存在'}
        
        return manager.assign_damage_control(target, teams)
