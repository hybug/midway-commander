# -*- coding: utf-8 -*-
"""
中途岛战役电报指挥游戏 - 核心模块
Midway Telegram Command Game - Core Module

本模块包含游戏的核心基础设施，包括事件系统、时间管理和基础类定义。
"""

from .event_system import EventSystem, GameEvent, EventType
from .game_clock import TurnClock, GamePhase
from .telegram_system import TelegramSystem, Telegram, TelegramStatus, TelegramPriority
from .turn_manager import TurnManager

__all__ = [
    'EventSystem', 'GameEvent', 'EventType',
    'TurnClock', 'GamePhase',
    'TelegramSystem', 'Telegram', 'TelegramStatus', 'TelegramPriority',
    'TurnManager'
]
