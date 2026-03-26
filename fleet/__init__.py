# -*- coding: utf-8 -*-
"""
舰队管理模块 (Fleet Management Module)

管理舰队的所有方面：
- 舰船状态
- 舰队编队
- 资源管理（燃油、弹药）
- 损伤管理
"""

from .ship import Ship, ShipType, ShipStatus
from .fleet import Fleet, FormationType
from .resource_manager import ResourceManager

__all__ = [
    'Ship', 'ShipType', 'ShipStatus',
    'Fleet', 'FormationType',
    'ResourceManager'
]
