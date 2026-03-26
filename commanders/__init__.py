# -*- coding: utf-8 -*-
"""
AI指挥官模块 (AI Commanders Module)

包含游戏中所有AI控制的舰队指挥官，每位指挥官都有独特的：
- 性格特征
- 能力倾向
- 决策风格
- 与玩家互动的模式
"""

from .base_commander import BaseCommander, Personality, Ability, DecisionStyle
from .spruance import Spruance
from .browning import Browning
from .seligman import Seligman

__all__ = [
    'BaseCommander', 'Personality', 'Ability', 'DecisionStyle',
    'Spruance',
    'Browning',
    'Seligman'
]
