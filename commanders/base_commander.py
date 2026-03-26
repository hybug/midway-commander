# -*- coding: utf-8 -*-
"""
AI指挥官基础类 (Base Commander Class)

定义所有AI指挥官的通用接口和行为模式。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from enum import Enum, auto
import random


class PersonalityTrait(Enum):
    """性格特征枚举"""
    CAUTIOUS = auto()      # 谨慎
    AGGRESSIVE = auto()    # 激进
    LOYAL = auto()         # 忠诚
    INDEPENDENT = auto()   # 独立
    STUBBORN = auto()      # 固执
    ADAPTABLE = auto()     # 适应性强
    SUSPICIOUS = auto()    # 多疑
    OPTIMISTIC = auto()    # 乐观
    PESSIMISTIC = auto()   # 悲观
    METHODICAL = auto()    # 有条理


class AbilityType(Enum):
    """能力类型枚举"""
    NAVIGATION = auto()        # 航海
    GUNNERY = auto()           # 炮术
    AVIATION = auto()          # 航空
    RECONNAISSANCE = auto()    # 侦察
    INTELLIGENCE = auto()      # 情报
    COMMUNICATION = auto()     # 通信
    TACTICS = auto()           # 战术
    LEADERSHIP = auto()        # 领导力


class DecisionStyle(Enum):
    """决策风格枚举"""
    BY_THE_BOOK = auto()       # 按章办事
    PRAGMATIC = auto()         # 实用主义
    INTUITIVE = auto()         # 直觉型
    ANALYTICAL = auto()        # 分析型
    DEFERENTIAL = auto()       # 服从型
    AUTONOMOUS = auto()        # 自主型


@dataclass
class Personality:
    """
    性格配置类
    
    定义指挥官的性格特征和倾向
    """
    traits: List[PersonalityTrait] = field(default_factory=list)
    caution_level: float = 0.5      # 谨慎程度 (0-1)
    aggression_level: float = 0.5   # 激进程度 (0-1)
    loyalty_level: float = 0.5      # 忠诚度 (0-1)
    independence: float = 0.5       # 独立性 (0-1)
    stress_tolerance: float = 0.5   # 压力承受 (0-1)
    
    def get_trait_description(self) -> str:
        """获取性格描述"""
        descriptions = []
        if self.caution_level > 0.7:
            descriptions.append("极为谨慎")
        elif self.caution_level < 0.3:
            descriptions.append("敢于冒险")
            
        if self.aggression_level > 0.7:
            descriptions.append("极具攻击性")
        elif self.aggression_level < 0.3:
            descriptions.append("偏向防御")
            
        if self.loyalty_level > 0.7:
            descriptions.append("绝对忠诚")
        elif self.independence > 0.7:
            descriptions.append("独立思考")
            
        return "，".join(descriptions) if descriptions else "性格平衡"


@dataclass
class Ability:
    """
    能力配置类
    
    定义指挥官的各项能力值
    """
    navigation: float = 0.5      # 航海
    gunnery: float = 0.5         # 炮术
    aviation: float = 0.5        # 航空
    reconnaissance: float = 0.5  # 侦察
    intelligence: float = 0.5    # 情报
    communication: float = 0.5   # 通信
    tactics: float = 0.5         # 战术
    leadership: float = 0.5      # 领导力
    
    def get_best_ability(self) -> tuple:
        """获取最强能力"""
        abilities = {
            '航海': self.navigation,
            '炮术': self.gunnery,
            '航空': self.aviation,
            '侦察': self.reconnaissance,
            '情报': self.intelligence,
            '通信': self.communication,
            '战术': self.tactics,
            '领导力': self.leadership
        }
        return max(abilities.items(), key=lambda x: x[1])
    
    def get_worst_ability(self) -> tuple:
        """获取最弱能力"""
        abilities = {
            '航海': self.navigation,
            '炮术': self.gunnery,
            '航空': self.aviation,
            '侦察': self.reconnaissance,
            '情报': self.intelligence,
            '通信': self.communication,
            '战术': self.tactics,
            '领导力': self.leadership
        }
        return min(abilities.items(), key=lambda x: x[1])


@dataclass
class CommanderState:
    """
    指挥官状态类
    
    追踪指挥官的当前状态
    """
    stress_level: float = 0.0       # 压力水平 (0-1)
    morale: float = 1.0             # 士气 (0-1)
    fatigue: float = 0.0            # 疲劳 (0-1)
    confidence: float = 0.5         # 信心 (0-1)
    last_orders: List[str] = field(default_factory=list)  # 最近接收的命令
    situation_awareness: float = 0.5  # 态势感知 (0-1)


class BaseCommander(ABC):
    """
    AI指挥官基础类
    
    所有AI指挥官的抽象基类，定义通用接口和行为。
    """
    
    def __init__(self, 
                 name: str,
                 rank: str,
                 unit: str,
                 personality: Personality,
                 ability: Ability,
                 decision_style: DecisionStyle):
        """
        初始化指挥官
        
        Args:
            name: 姓名
            rank: 军衔
            unit: 所属单位
            personality: 性格配置
            ability: 能力配置
            decision_style: 决策风格
        """
        self.name = name
        self.rank = rank
        self.unit = unit
        self.personality = personality
        self.ability = ability
        self.decision_style = decision_style
        self.state = CommanderState()
        self.received_telegrams: List[Dict] = []
        self.pending_actions: List[Dict] = []
        
    @abstractmethod
    def interpret_order(self, order: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        解读命令
        
        根据指挥官的性格和能力，对玩家命令进行解读。
        可能产生误解、补充或修改。
        
        Args:
            order: 玩家下达的命令文本
            context: 当前战场情境
            
        Returns:
            解读后的命令结构
        """
        pass
    
    @abstractmethod
    def make_decision(self, situation: Dict[str, Any]) -> Dict[str, Any]:
        """
        做出决策
        
        在没有明确命令时，根据自身判断做出决策。
        
        Args:
            situation: 当前战场态势
            
        Returns:
            决策结果
        """
        pass
    
    @abstractmethod
    def generate_report(self, report_type: str, data: Dict[str, Any]) -> str:
        """
        生成报告
        
        向玩家发送电报报告。
        
        Args:
            report_type: 报告类型
            data: 报告数据
            
        Returns:
            报告文本
        """
        pass
    
    def receive_telegram(self, telegram: Dict[str, Any]):
        """
        接收电报
        
        Args:
            telegram: 电报内容
        """
        self.received_telegrams.append(telegram)
        
        # 如果是命令，增加压力
        if telegram.get('type') == 'order':
            self.state.stress_level = min(1.0, self.state.stress_level + 0.1)
            
    def update_state(self, delta_time: float, situation: Dict[str, Any]):
        """
        更新指挥官状态
        
        Args:
            delta_time: 经过的时间
            situation: 当前态势
        """
        # 疲劳累积
        self.state.fatigue = min(1.0, self.state.fatigue + delta_time * 0.001)
        
        # 压力衰减
        self.state.stress_level = max(0.0, self.state.stress_level - delta_time * 0.01)
        
        # 根据态势更新信心
        if 'friendly_losses' in situation:
            self.state.confidence -= situation['friendly_losses'] * 0.1
        if 'enemy_losses' in situation:
            self.state.confidence += situation['enemy_losses'] * 0.05
        self.state.confidence = max(0.1, min(0.9, self.state.confidence))
        
    def get_stress_factor(self) -> float:
        """
        获取压力影响因子
        
        高压力会影响决策质量
        
        Returns:
            压力因子 (0-1, 越高越差)
        """
        base_tolerance = self.personality.stress_tolerance
        current_stress = self.state.stress_level
        
        # 压力超过承受阈值时产生负面影响
        if current_stress > base_tolerance:
            return (current_stress - base_tolerance) / (1 - base_tolerance)
        return 0.0
    
    def should_follow_order_exactly(self) -> bool:
        """
        判断是否严格遵循命令
        
        基于忠诚度和独立性判断
        
        Returns:
            是否严格遵循
        """
        loyalty = self.personality.loyalty_level
        independence = self.personality.independence
        stress = self.get_stress_factor()
        
        # 高压力下更容易按命令行事（寻求安全感）
        threshold = 0.5 + stress * 0.2
        return loyalty * (1 - independence * 0.5) > threshold
    
    def add_variation_to_order(self, order: str, variation_type: str) -> str:
        """
        给命令添加变化（模拟误解或自主发挥）
        
        Args:
            order: 原始命令
            variation_type: 变化类型 ('cautious', 'aggressive', 'independent')
            
        Returns:
            变化后的命令
        """
        variations = {
            'cautious': ['谨慎执行', '在确保安全的前提下', '如情况允许则'],
            'aggressive': ['立即全力', '不惜代价', '果断'],
            'independent': ['根据现场判断', '灵活', '视情况而定']
        }
        
        prefix = random.choice(variations.get(variation_type, ['']))
        return f"{prefix}{order}" if prefix else order
    
    def get_profile(self) -> str:
        """
        获取指挥官档案
        
        Returns:
            格式化的档案字符串
        """
        best = self.ability.get_best_ability()
        worst = self.ability.get_worst_ability()
        
        lines = [
            f"{'='*40}",
            f"【{self.rank} {self.name}】",
            f"单位: {self.unit}",
            f"性格: {self.personality.get_trait_description()}",
            f"决策风格: {self.decision_style.name}",
            f"优势能力: {best[0]} ({best[1]:.1%})",
            f"短板能力: {worst[0]} ({worst[1]:.1%})",
            f"{'='*40}"
        ]
        return "\n".join(lines)
