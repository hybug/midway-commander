# -*- coding: utf-8 -*-
"""
约翰·塞利格曼 (John Seligman)

TF17作战参谋 - 空中作战计划专家
负责制定具体的空中作战计划
"""

from typing import Dict, Any, List, Optional
import random

from .base_commander import BaseCommander, Personality, Ability, DecisionStyle, PersonalityTrait, AbilityType


class Seligman(BaseCommander):
    """
    塞利格曼 - 空中作战专家
    
    性格特点：
    - 技术专家型，精通航空作战细节
    - 谨慎细致，注重计划
    - 对数据敏感，善于分析
    - 相对年轻，有创新思维
    
    职责：
    - 制定空中作战计划
    - 决定挂弹方案
    - 协调波次出击
    - 规划搜索扇区
    """
    
    def __init__(self):
        personality = Personality(
            traits=[PersonalityTrait.METHODICAL, PersonalityTrait.CAUTIOUS, PersonalityTrait.ADAPTABLE],
            caution_level=0.70,      # 谨慎
            aggression_level=0.50,   # 中等
            loyalty_level=0.80,      # 忠诚
            independence=0.50,       # 中等独立
            stress_tolerance=0.60    # 中等压力承受
        )
        
        ability = Ability(
            navigation=0.60,        # 一般航海
            gunnery=0.50,           # 一般炮术
            aviation=0.95,          # 卓越的航空专业知识
            reconnaissance=0.80,    # 良好的侦察规划
            intelligence=0.75,      # 良好的情报分析
            communication=0.70,     # 一般通信
            tactics=0.85,           # 优秀的战术规划
            leadership=0.55         # 一般领导力
        )
        
        super().__init__(
            name="约翰·塞利格曼",
            rank="中校",
            unit="TF17作战参谋部",
            personality=personality,
            ability=ability,
            decision_style=DecisionStyle.ANALYTICAL
        )
        
        # 专业状态
        self.current_air_plan: Optional[Dict] = None  # 当前空中计划
        self.strike_waves: List[Dict] = []  # 攻击波次
        self.recon_plan: Optional[Dict] = None  # 侦察计划
        self.bombs_vs_torpedo_preference = 0.5  # 炸弹vs鱼雷偏好
        
    def interpret_order(self, order: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        解读命令 - 塞利格曼风格
        
        特点：
        - 从技术和战术角度分析
        - 关注可行性和细节
        - 可能提出技术性问题
        - 注重计划的安全性
        """
        interpretation = {
            'original_order': order,
            'interpreted_action': None,
            'confidence': 1.0,
            'modifications': [],
            'technical_notes': [],
            'questions': [],
            'will_comply': True,
            'execution_delay': 45
        }
        
        # 分析空中作战相关命令
        if any(kw in order for kw in ['攻击', '轰炸', '空袭', '出击']):
            interpretation['interpreted_action'] = 'air_strike'
            
            # 分析挂弹方案
            if '鱼雷' in order:
                interpretation['technical_notes'].append("鱼雷攻击需要对海平面目标，风浪条件需考虑")
                self.bombs_vs_torpedo_preference = 0.2
            elif '炸弹' in order:
                interpretation['technical_notes'].append("炸弹攻击对机动目标命中率较低")
                self.bombsvs_torpedo_preference = 0.8
            else:
                interpretation['questions'].append("请指定挂载方案：鱼雷还是炸弹？")
                
            # 分析目标类型
            if '航母' in order:
                interpretation['technical_notes'].append("攻击航母建议混合挂载，先鱼雷后炸弹")
            elif '战列舰' in order:
                interpretation['technical_notes'].append("战列舰装甲厚重，建议1000磅炸弹")
                
        elif any(kw in order for kw in ['侦察', '搜索', '巡逻']):
            interpretation['interpreted_action'] = 'recon'
            interpretation['confidence'] = 0.90
            
            # 规划搜索扇区
            if '全面' in order:
                interpretation['technical_notes'].append("全面搜索需要至少12架侦察机，覆盖360度")
            elif '重点' in order:
                interpretation['technical_notes'].append("重点搜索效率更高但存在盲区风险")
                
        elif any(kw in order for kw in ['CAP', '战斗空中巡逻', '防空']):
            interpretation['interpreted_action'] = 'cap'
            interpretation['confidence'] = 0.95
            interpretation['technical_notes'].append("CAP需要保持燃油余量，建议轮换")
            
        elif any(kw in order for kw in ['回收', '降落', '返航']):
            interpretation['interpreted_action'] = 'recovery'
            interpretation['execution_delay'] = 30
            
        # 压力影响
        stress = self.get_stress_factor()
        if stress > 0.5:
            interpretation['technical_notes'].append("[注意：高压环境下计划可能有疏漏]")
            interpretation['confidence'] = max(0.5, interpretation['confidence'] - stress * 0.3)
            
        return interpretation
    
    def make_decision(self, situation: Dict[str, Any]) -> Dict[str, Any]:
        """
        自主决策 - 塞利格曼风格
        
        专注于空中作战的技术决策
        """
        decision = {
            'action': 'maintain_cap',
            'reasoning': '保持当前空中巡逻',
            'confidence': 0.7,
            'air_plan': None
        }
        
        enemy_detected = situation.get('enemy_detected', False)
        enemy_position = situation.get('enemy_position')
        available_planes = situation.get('available_planes', 0)
        
        if enemy_detected and enemy_position:
            # 制定攻击计划
            decision['action'] = 'prepare_strike'
            decision['air_plan'] = self._create_strike_plan(
                target_position=enemy_position,
                available_planes=available_planes,
                target_type=situation.get('target_type', 'unknown')
            )
            decision['confidence'] = 0.80
            decision['reasoning'] = "敌情明确，建议立即组织攻击"
            
        elif situation.get('under_attack'):
            # 优先防御
            decision['action'] = 'maximize_cap'
            decision['air_plan'] = {
                'cap_size': min(available_planes // 2, 20),
                'altitude': 'high',
                'position': 'fleet_combat_air_patrol'
            }
            decision['reasoning'] = "本舰受到威胁，优先防空"
            
        else:
            # 保持侦察
            decision['action'] = 'maintain_recon'
            decision['air_plan'] = self._create_recon_plan(
                priority_sectors=situation.get('priority_sectors', [])
            )
            
        return decision
    
    def generate_report(self, report_type: str, data: Dict[str, Any]) -> str:
        """
        生成报告 - 塞利格曼风格
        
        特点：技术性强，数据详实
        """
        reports = {
            'air_plan': self._generate_air_plan_report(data),
            'strike_result': self._generate_strike_report(data),
            'recon_result': self._generate_recon_report(data),
            'deck_status': self._generate_deck_report(data)
        }
        
        return reports.get(report_type, "计划制定中...")
    
    def _generate_air_plan_report(self, data: Dict[str, Any]) -> str:
        """生成空中计划报告"""
        plan = data.get('plan', {})
        
        return (
            f"【空中作战计划】\n"
            f"攻击波次: {plan.get('waves', 1)}波\n"
            f"SBD俯冲轰炸机: {plan.get('sbd', 0)}架\n"
            f"TBD鱼雷机: {plan.get('tbd', 0)}架\n"
            f"F4F战斗机: {plan.get('f4f', 0)}架\n"
            f"挂弹方案: {plan.get('armament', '待定')}\n"
            f"预计起飞时间: {plan.get('launch_time', '待定')}\n"
            f"集合高度: {plan.get('assembly_altitude', '待定')}英尺"
        )
    
    def _generate_strike_report(self, data: Dict[str, Any]) -> str:
        """生成攻击结果报告"""
        return (
            f"【攻击结果分析】\n"
            f"出击架次: {data.get('launched', 0)}\n"
            f"命中报告: {data.get('hits', '待确认')}\n"
            f"损失: {data.get('losses', 0)}架\n"
            f"燃油消耗: {data.get('fuel_consumption', '正常')}\n"
            f"评估: {data.get('assessment', '分析中')}"
        )
    
    def _generate_recon_report(self, data: Dict[str, Any]) -> str:
        """生成侦察结果报告"""
        return (
            f"【侦察结果】\n"
            f"搜索扇区: {data.get('sectors', '未知')}\n"
            f"发现目标: {data.get('contacts', '无')}\n"
            f"目标类型: {data.get('contact_type', 'N/A')}\n"
            f"位置: {data.get('position', 'N/A')}\n"
            f"建议: {data.get('recommendation', '继续搜索')}"
        )
    
    def _generate_deck_report(self, data: Dict[str, Any]) -> str:
        """生成甲板状态报告"""
        return (
            f"【甲板运作状态】\n"
            f"甲板周期: {data.get('deck_cycle', '正常')}\n"
            f"可用舰载机: {data.get('available', 0)}\n"
            f"正在维护: {data.get('maintenance', 0)}\n"
            f"弹药装载: {data.get('arming_status', '进行中')}\n"
            f"预计下次出击准备: {data.get('next_ready', '未知')}"
        )
    
    def _create_strike_plan(self, 
                           target_position: tuple,
                           available_planes: int,
                           target_type: str = 'unknown') -> Dict[str, Any]:
        """
        创建攻击计划
        
        Args:
            target_position: 目标位置
            available_planes: 可用飞机数量
            target_type: 目标类型
            
        Returns:
            攻击计划字典
        """
        # 根据目标类型决定兵力分配
        if target_type == 'carrier':
            sbd = min(available_planes // 3, 20)
            tbd = min(available_planes // 3, 15)
            f4f = min(available_planes // 3, 12)
            armament = "混合挂载：鱼雷+1000磅炸弹"
        elif target_type == 'battleship':
            sbd = min(available_planes // 2, 25)
            tbd = min(available_planes // 4, 10)
            f4f = min(available_planes // 4, 10)
            armament = "1000磅炸弹为主"
        else:
            sbd = available_planes // 3
            tbd = available_planes // 3
            f4f = available_planes // 3
            armament = "标准挂载"
            
        return {
            'waves': 1,
            'sbd': sbd,
            'tbd': tbd,
            'f4f': f4f,
            'armament': armament,
            'target_position': target_position,
            'assembly_altitude': 15000,
            'approach_direction': 'up_sun',
            'escort_plan': 'full'
        }
    
    def _create_recon_plan(self, priority_sectors: List[int] = None) -> Dict[str, Any]:
        """
        创建侦察计划
        
        Args:
            priority_sectors: 优先搜索扇区
            
        Returns:
            侦察计划字典
        """
        if priority_sectors:
            sectors = priority_sectors
        else:
            sectors = list(range(0, 360, 30))  # 默认12个扇区
            
        return {
            'search_sectors': sectors,
            'planes_per_sector': 1,
            'search_radius': 200,  # 海里
            'altitude': 3000,
            'report_interval': 30  # 分钟
        }
    
    def decide_armament(self, target_type: str, conditions: Dict[str, Any]) -> str:
        """
        决定挂弹方案
        
        Args:
            target_type: 目标类型
            conditions: 海况等条件
            
        Returns:
            挂弹方案建议
        """
        sea_state = conditions.get('sea_state', 3)
        
        if target_type == 'carrier':
            if sea_state <= 3:
                return "混合挂载：TBD鱼雷 + SBD 1000磅炸弹"
            else:
                return "炸弹为主：SBD 1000磅炸弹"
        elif target_type == 'battleship':
            return "重磅炸弹：SBD 1000磅炸弹"
        elif target_type == 'cruiser':
            return "标准挂载：500磅炸弹或鱼雷"
        else:
            return "通用挂载：500磅炸弹"
    
    def calculate_wave_timing(self, 
                            wave_size: int,
                            deck_cycle_time: float = 2.0) -> Dict[str, Any]:
        """
        计算波次出击时间
        
        Args:
            wave_size: 波次规模（飞机数）
            deck_cycle_time: 甲板周期时间（分钟/架）
            
        Returns:
            时间安排
        """
        launch_time = wave_size * deck_cycle_time
        assembly_time = 15  # 集结时间
        transit_time = 30   # 飞行时间（估算）
        
        return {
            'launch_duration': launch_time,
            'assembly_time': assembly_time,
            'transit_time': transit_time,
            'total_time': launch_time + assembly_time + transit_time
        }
