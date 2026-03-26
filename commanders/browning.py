# -*- coding: utf-8 -*-
"""
迈尔斯·勃朗宁 (Miles Browning)

TF17参谋长
历史背景：弗莱彻的参谋长，以高效但性格急躁著称
"""

from typing import Dict, Any, List
import random

from .base_commander import BaseCommander, Personality, Ability, DecisionStyle, PersonalityTrait, AbilityType


class Browning(BaseCommander):
    """
    勃朗宁 - 高效但急躁的参谋长
    
    性格特点：
    - 工作效率极高，执行力强
    - 性格急躁，容易在压力下犯错
    - 对细节要求严格
    - 对弗莱彻忠诚，但有时会过度执行
    
    历史评价：勃朗宁是一位能干的参谋军官，
    但他的急躁性格有时会导致战术失误。
    """
    
    def __init__(self):
        personality = Personality(
            traits=[PersonalityTrait.METHODICAL, PersonalityTrait.STUBBORN, PersonalityTrait.LOYAL],
            caution_level=0.40,      # 偏激进
            aggression_level=0.70,   # 较激进
            loyalty_level=0.85,      # 非常忠诚
            independence=0.30,       # 低独立性，倾向于执行命令
            stress_tolerance=0.45    # 压力承受能力一般
        )
        
        ability = Ability(
            navigation=0.75,        # 良好的航海能力
            gunnery=0.65,           # 一般炮术
            aviation=0.70,          # 良好的航空知识
            reconnaissance=0.60,    # 一般侦察
            intelligence=0.65,      # 一般情报分析
            communication=0.80,     # 优秀的通信协调
            tactics=0.75,           # 良好的战术
            leadership=0.60         # 一般领导力（更适合参谋角色）
        )
        
        super().__init__(
            name="迈尔斯·勃朗宁",
            rank="大校",
            unit="TF17参谋部",
            personality=personality,
            ability=ability,
            decision_style=DecisionStyle.BY_THE_BOOK
        )
        
        # 特殊状态
        self.execution_efficiency = 1.0  # 执行效率
        self.errors_made = []  # 记录的错误
        self.pending_orders_queue = []  # 待处理命令队列
        
    def interpret_order(self, order: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        解读命令 - 勃朗宁风格
        
        特点：
        - 倾向于字面理解命令
        - 高压力下可能误解或过度执行
        - 执行速度快但可能出错
        - 很少质疑命令
        """
        interpretation = {
            'original_order': order,
            'interpreted_action': None,
            'confidence': 1.0,
            'modifications': [],
            'questions': [],
            'will_comply': True,
            'execution_delay': 30,  # 勃朗宁执行很快
            'execution_quality': 1.0
        }
        
        # 压力影响执行质量
        stress = self.get_stress_factor()
        if stress > 0.5:
            interpretation['execution_quality'] = max(0.3, 1.0 - stress * 0.5)
            interpretation['execution_delay'] = max(10, 30 - int(stress * 20))
        
        # 分析命令类型
        if '攻击' in order or '进攻' in order:
            interpretation['interpreted_action'] = 'attack'
            
            # 勃朗宁可能过度执行攻击命令
            if stress > 0.6:
                interpretation['modifications'].append("全力出击，不留预备队")
                interpretation['confidence'] = 0.7
                
        elif '侦察' in order:
            interpretation['interpreted_action'] = 'recon'
            
            # 可能分配过多侦察力量
            if '全面' in order or '全力' in order:
                interpretation['modifications'].append("部署所有可用侦察机")
                
        elif '撤退' in order:
            interpretation['interpreted_action'] = 'retreat'
            # 勃朗宁执行撤退命令时可能过于仓促
            interpretation['execution_delay'] = 20
            
        elif '防御' in order or '警戒' in order:
            interpretation['interpreted_action'] = 'defend'
            interpretation['confidence'] = 0.9
            
        # 检查可能的错误
        if stress > 0.7 and random.random() < 0.3:
            interpretation['modifications'].append("[警告：高压下可能出现执行错误]")
            
        return interpretation
    
    def make_decision(self, situation: Dict[str, Any]) -> Dict[str, Any]:
        """
        自主决策 - 勃朗宁风格
        
        作为参谋长，勃朗宁很少自主决策，
        更多是执行和协调
        """
        decision = {
            'action': 'coordinate',
            'reasoning': '等待弗莱彻将军命令',
            'confidence': 0.6,
            'resources_allocated': {},
            'recommendation': None
        }
        
        # 只有在紧急情况下才会提出建议
        if situation.get('urgency', 0) > 0.8:
            decision['action'] = 'emergency_response'
            decision['reasoning'] = '情况紧急，建议立即采取行动'
            decision['recommendation'] = self._emergency_recommendation(situation)
            
        return decision
    
    def generate_report(self, report_type: str, data: Dict[str, Any]) -> str:
        """
        生成报告 - 勃朗宁风格
        
        特点：简洁、直接、注重可操作性
        """
        reports = {
            'execution': self._generate_execution_report(data),
            'coordination': self._generate_coordination_report(data),
            'problem': self._generate_problem_report(data),
            'status': self._generate_status_report(data)
        }
        
        return reports.get(report_type, "执行中...")
    
    def _generate_execution_report(self, data: Dict[str, Any]) -> str:
        """生成执行报告"""
        order = data.get('order', '未知命令')
        status = data.get('status', '执行中')
        issues = data.get('issues', [])
        
        report = f"【执行报告】\n命令: {order}\n状态: {status}\n"
        
        if issues:
            report += f"遇到的问题: {', '.join(issues)}\n"
            
        report += "正在全力执行中。"
        return report
    
    def _generate_coordination_report(self, data: Dict[str, Any]) -> str:
        """生成协调报告"""
        return (
            f"【协调报告】\n"
            f"TF17各舰状态: 正常\n"
            f"通信状态: 良好\n"
            f"命令传达: 已完成\n"
            f"参谋部运作: 正常"
        )
    
    def _generate_problem_report(self, data: Dict[str, Any]) -> str:
        """生成问题报告"""
        problem = data.get('problem', '未知问题')
        severity = data.get('severity', '一般')
        
        return (
            f"【问题报告】\n"
            f"发现问题: {problem}\n"
            f"严重程度: {severity}\n"
            f"建议: 请将军指示处理方式"
        )
    
    def _generate_status_report(self, data: Dict[str, Any]) -> str:
        """生成状态报告"""
        return (
            f"【TF17参谋部报告】\n"
            f"舰队编队: 保持\n"
            f"战备状态: 一级\n"
            f"命令执行: 正常\n"
            f"等待进一步指示。"
        )
    
    def _emergency_recommendation(self, situation: Dict[str, Any]) -> str:
        """紧急情况建议"""
        if situation.get('enemy_detected'):
            return "建议立即起飞攻击波"
        elif situation.get('under_attack'):
            return "建议紧急规避并起飞战斗机"
        else:
            return "建议保持警戒，等待更多信息"
    
    def execute_order(self, order: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行命令 - 勃朗宁的核心功能
        
        作为参谋长，他负责将弗莱彻的命令转化为具体行动
        """
        result = {
            'success': True,
            'execution_time': 0,
            'issues': [],
            'details': {}
        }
        
        # 压力影响执行
        stress = self.get_stress_factor()
        
        if stress > 0.6:
            # 高压力下可能出错
            if random.random() < stress * 0.3:
                result['issues'].append("执行过程中出现协调问题")
                result['success'] = False
                
        # 计算执行时间
        base_time = order.get('complexity', 5) * 10  # 基础时间
        efficiency = max(0.5, 1.0 - stress * 0.3)
        result['execution_time'] = int(base_time / efficiency)
        
        return result
    
    def on_high_stress(self):
        """高压状态下的反应"""
        self.state.stress_level = min(1.0, self.state.stress_level + 0.2)
        # 勃朗宁在高压下更容易急躁
        return "情况紧急，需要立即行动！"
