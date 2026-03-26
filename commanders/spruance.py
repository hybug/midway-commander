# -*- coding: utf-8 -*-
"""
雷蒙德·斯普鲁恩斯 (Raymond Spruance)

第16特遣舰队（TF16）指挥官
历史背景：在中途岛战役中接替哈尔西指挥，以冷静理智著称
"""

from typing import Dict, Any, List
import random

from .base_commander import BaseCommander, Personality, Ability, DecisionStyle, PersonalityTrait, AbilityType


class Spruance(BaseCommander):
    """
    斯普鲁恩斯 - 冷静的战略家
    
    性格特点：
    - 极度冷静理智，被称为"电子脑"
    - 谨慎但不失果断
    - 善于分析情报
    - 独立性强，会根据自己的判断调整命令
    
    历史评价：在中途岛战役中，他保持了冷静的判断，
    在关键时刻下令攻击，为美军胜利做出重大贡献。
    """
    
    def __init__(self):
        personality = Personality(
            traits=[PersonalityTrait.CAUTIOUS, PersonalityTrait.METHODICAL, PersonalityTrait.INDEPENDENT],
            caution_level=0.75,      # 非常谨慎
            aggression_level=0.45,   # 中等偏保守
            loyalty_level=0.70,      # 忠诚但会独立思考
            independence=0.80,       # 高度独立
            stress_tolerance=0.90    # 极强的压力承受能力
        )
        
        ability = Ability(
            navigation=0.85,        # 出色的航海能力
            gunnery=0.60,           # 一般炮术
            aviation=0.80,          # 优秀的航空指挥
            reconnaissance=0.85,    # 出色的侦察意识
            intelligence=0.90,      # 极强的情报分析能力
            communication=0.75,     # 良好的通信
            tactics=0.90,           # 卓越的战术素养
            leadership=0.85         # 出色的领导力
        )
        
        super().__init__(
            name="雷蒙德·斯普鲁恩斯",
            rank="少将",
            unit="第16特遣舰队 (TF16)",
            personality=personality,
            ability=ability,
            decision_style=DecisionStyle.ANALYTICAL
        )
        
        # 特殊状态
        self.intel_confidence = 0.5  # 对当前情报的信心
        self.has_confirmed_contact = False  # 是否确认接触
        self.preferred_engagement_range = "maximum"  # 偏好最大交战距离
        
    def interpret_order(self, order: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        解读命令 - 斯普鲁恩斯风格
        
        特点：
        - 仔细分析命令的合理性
        - 如果情报不足，会要求更多信息
        - 如果命令与情报矛盾，可能提出异议
        - 高压力下仍会保持冷静判断
        """
        interpretation = {
            'original_order': order,
            'interpreted_action': None,
            'confidence': 1.0,
            'modifications': [],
            'questions': [],
            'will_comply': True,
            'execution_delay': 0
        }
        
        # 分析命令类型
        if '攻击' in order or '进攻' in order:
            interpretation['interpreted_action'] = 'attack'
            
            # 斯普鲁恩斯会仔细评估攻击条件
            if not self.has_confirmed_contact:
                interpretation['confidence'] = 0.6
                interpretation['questions'].append("请确认目标位置和兵力")
                interpretation['modifications'].append("等待侦察确认后再全力攻击")
                
            # 如果情报显示敌强我弱，他会更加谨慎
            enemy_strength = context.get('enemy_strength', 'unknown')
            if enemy_strength == 'superior':
                interpretation['confidence'] = 0.4
                interpretation['modifications'].append("建议先进行试探性攻击")
                
        elif '侦察' in order or '搜索' in order:
            interpretation['interpreted_action'] = 'recon'
            interpretation['confidence'] = 0.95  # 对侦察命令信心高
            
        elif '撤退' in order or '撤离' in order:
            interpretation['interpreted_action'] = 'retreat'
            
            # 斯普鲁恩斯会评估撤退的必要性
            if context.get('situation') == 'favorable':
                interpretation['questions'].append("当前态势有利，确认要撤退吗？")
                interpretation['confidence'] = 0.5
                
        elif '会合' in order or '集结' in order:
            interpretation['interpreted_action'] = 'rendezvous'
            interpretation['confidence'] = 0.85
            
        # 应用压力影响
        stress = self.get_stress_factor()
        if stress > 0.3:
            # 高压力下斯普鲁恩斯会更快做出决定
            interpretation['execution_delay'] = max(0, 30 - int(stress * 60))
        else:
            # 正常情况下他会花时间分析
            interpretation['execution_delay'] = 60
            
        # 独立性影响
        if self.personality.independence > 0.7 and interpretation['confidence'] < 0.5:
            interpretation['will_comply'] = False
            interpretation['modifications'].append("建议修改命令：" + self._suggest_alternative(context))
            
        return interpretation
    
    def make_decision(self, situation: Dict[str, Any]) -> Dict[str, Any]:
        """
        自主决策 - 斯普鲁恩斯风格
        
        在没有明确命令时，基于情报和态势做出判断
        """
        decision = {
            'action': 'hold_position',
            'reasoning': '',
            'confidence': 0.5,
            'resources_allocated': {}
        }
        
        enemy_detected = situation.get('enemy_detected', False)
        enemy_position = situation.get('enemy_position')
        own_strength = situation.get('own_strength', 'equal')
        time_of_day = situation.get('time', 'day')
        
        if enemy_detected and enemy_position:
            self.has_confirmed_contact = True
            
            # 斯普鲁恩斯的经典决策模式
            if own_strength == 'superior':
                decision['action'] = 'immediate_attack'
                decision['reasoning'] = "我方优势明显，应抓住机会立即攻击"
                decision['confidence'] = 0.85
                decision['resources_allocated'] = {'strike_groups': 3, 'escort': 'full'}
                
            elif own_strength == 'equal':
                # 势均力敌时，他会选择谨慎攻击
                decision['action'] = 'cautious_attack'
                decision['reasoning'] = "敌我力量相当，需要谨慎但果断地行动"
                decision['confidence'] = 0.70
                decision['resources_allocated'] = {'strike_groups': 2, 'escort': 'standard'}
                
            else:  # inferior
                # 劣势时会选择防御并寻找机会
                decision['action'] = 'defensive_positioning'
                decision['reasoning'] = "敌强我弱，应避免正面交锋，等待支援或有利时机"
                decision['confidence'] = 0.75
                decision['resources_allocated'] = {'combat_air_patrol': 'maximum', 'recon': 'intensive'}
        else:
            # 没有发现敌人时加强侦察
            decision['action'] = 'intensive_recon'
            decision['reasoning'] = "敌情不明，应优先进行侦察"
            decision['confidence'] = 0.80
            decision['resources_allocated'] = {'recon_planes': 12, 'search_sectors': 'full'}
            
        return decision
    
    def generate_report(self, report_type: str, data: Dict[str, Any]) -> str:
        """
        生成报告 - 斯普鲁恩斯风格
        
        特点：简洁、准确、分析性强
        """
        reports = {
            'contact': self._generate_contact_report(data),
            'attack_result': self._generate_attack_report(data),
            'status': self._generate_status_report(data),
            'situation': self._generate_situation_report(data)
        }
        
        return reports.get(report_type, "报告生成中...")
    
    def _generate_contact_report(self, data: Dict[str, Any]) -> str:
        """生成接触报告"""
        enemy_type = data.get('enemy_type', '不明')
        position = data.get('position', '位置不明')
        confidence = data.get('confidence', 0.5)
        
        return (
            f"【接触报告】\n"
            f"发现敌{enemy_type}编队。\n"
            f"位置: {position}\n"
            f"情报可信度: {confidence:.0%}\n"
            f"建议: 立即组织攻击力量，同时保持警戒。"
        )
    
    def _generate_attack_report(self, data: Dict[str, Any]) -> str:
        """生成攻击结果报告"""
        result = data.get('result', '进行中')
        damage = data.get('damage_inflicted', '不明')
        losses = data.get('losses', 0)
        
        return (
            f"【攻击结果报告】\n"
            f"攻击结果: {result}\n"
            f"造成损伤: {damage}\n"
            f"我方损失: {losses}架\n"
            f"评估: {'攻击成功，建议继续施压' if result == 'success' else '需要补充攻击'}"
        )
    
    def _generate_status_report(self, data: Dict[str, Any]) -> str:
        """生成状态报告"""
        return (
            f"【TF16状态报告】\n"
            f"舰队状态: 正常\n"
            f"舰载机可用: {data.get('available_planes', '未知')}\n"
            f"燃油状态: 充足\n"
            f"士气: 高昂\n"
            f"准备执行进一步命令。"
        )
    
    def _generate_situation_report(self, data: Dict[str, Any]) -> str:
        """生成态势报告"""
        return (
            f"【态势评估】\n"
            f"当前敌情: {data.get('enemy_status', '不明')}\n"
            f"我方态势: {data.get('own_status', '正常')}\n"
            f"建议行动: {self._suggest_alternative(data)}"
        )
    
    def _suggest_alternative(self, context: Dict[str, Any]) -> str:
        """提出替代建议"""
        if not self.has_confirmed_contact:
            return "优先进行全方位侦察，确认敌舰队位置"
        elif context.get('enemy_strength') == 'superior':
            return "保持距离，利用航空优势进行远程打击"
        else:
            return "组织全力攻击，争取决定性战果"
    
    def on_intelligence_update(self, intel: Dict[str, Any]):
        """
        情报更新时的反应
        
        斯普鲁恩斯非常重视情报，会据此调整判断
        """
        reliability = intel.get('reliability', 0.5)
        self.intel_confidence = reliability
        
        if reliability > 0.8:
            self.state.confidence = min(0.95, self.state.confidence + 0.1)
        elif reliability < 0.3:
            self.state.confidence = max(0.3, self.state.confidence - 0.1)
            
        # 更新接触状态
        if intel.get('type') == 'contact':
            self.has_confirmed_contact = True
