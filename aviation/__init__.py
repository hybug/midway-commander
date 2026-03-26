# -*- coding: utf-8 -*-
"""
飞行队管理模块 (Aviation Management Module)

管理舰载机的所有方面：
- 飞机状态和资源
- 攻击波次组织
- 任务执行
- 损失统计
"""

from .plane import Plane, PlaneType, PlaneStatus
from .squadron import Squadron, SquadronType
from .strike_wave import StrikeWave, WaveStatus, TargetType
from .aviation_manager import AviationManager

__all__ = [
    'Plane', 'PlaneType', 'PlaneStatus',
    'Squadron', 'SquadronType',
    'StrikeWave', 'WaveStatus', 'TargetType',
    'AviationManager'
]
