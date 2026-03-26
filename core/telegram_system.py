# -*- coding: utf-8 -*-
"""
电报系统模块 (Telegram System Module)

模拟二战时期海军电报通信的特点：
- 发送和接收延迟
- 可能的编码/解码错误
- 信号干扰和信息损耗
- 优先级系统
"""

import random
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, List, Dict, Callable
from datetime import datetime, timedelta


class TelegramStatus(Enum):
    """电报状态枚举"""
    DRAFT = auto()          # 草稿
    SENDING = auto()        # 发送中
    TRANSMITTING = auto()   # 传输中（延迟阶段）
    RECEIVED = auto()       # 已接收
    DECODING = auto()       # 解码中
    READ = auto()           # 已阅读
    ERROR = auto()          # 传输错误
    LOST = auto()           # 丢失


class TelegramPriority(Enum):
    """电报优先级"""
    ROUTINE = 1      # 常规
    PRIORITY = 2     # 优先
    URGENT = 3       # 紧急
    FLASH = 4        # 特急（最高优先级）


@dataclass
class Telegram:
    """
    电报数据类
    
    Attributes:
        sender: 发送者ID
        recipient: 接收者ID
        content: 电报内容
        timestamp: 发送时间戳
        priority: 优先级
        status: 当前状态
        delay_seconds: 传输延迟（秒）
        error_rate: 错误率 (0-1)
        original_content: 原始内容（用于对比错误）
        decoded_content: 解码后的内容（可能有错误）
        id: 唯一标识符
    """
    sender: str
    recipient: str
    content: str
    timestamp: datetime
    priority: TelegramPriority = TelegramPriority.ROUTINE
    status: TelegramStatus = TelegramStatus.DRAFT
    delay_seconds: float = 0.0
    error_rate: float = 0.05  # 默认5%错误率
    original_content: str = ""
    decoded_content: str = ""
    id: str = field(default_factory=lambda: f"T{int(time.time()*1000)%100000}")
    
    def __post_init__(self):
        if not self.original_content:
            self.original_content = self.content


class TelegramSystem:
    """
    电报系统核心类
    
    负责管理电报的发送、传输、接收全过程，模拟真实的海军电报通信。
    """
    
    # 常见电报错误替换（模拟编码错误）
    COMMON_ERRORS = {
        '0': 'O', '1': 'I', '5': 'S',
        '北': '南', '东': '西',
        '攻击': '侦察', '撤退': '前进',
        '发现': '未发现', '敌': '友',
        '航母': '战列舰', '潜艇': '驱逐舰'
    }
    
    def __init__(self, base_delay: float = 30.0):
        """
        初始化电报系统
        
        Args:
            base_delay: 基础传输延迟（秒），模拟电报编码/解码时间
        """
        self.base_delay = base_delay
        self.pending_telegrams: List[Telegram] = []  # 待发送队列
        self.transmitting_telegrams: List[Telegram] = []  # 传输中队列
        self.received_telegrams: Dict[str, List[Telegram]] = {}  # 已接收按接收者分类
        self.callbacks: Dict[str, List[Callable]] = {}  # 状态变更回调
        
    def send_telegram(self, 
                      sender: str, 
                      recipient: str, 
                      content: str,
                      priority: TelegramPriority = TelegramPriority.ROUTINE,
                      distance_nm: float = 0.0) -> Telegram:
        """
        发送电报
        
        Args:
            sender: 发送者ID
            recipient: 接收者ID
            content: 电报内容
            priority: 优先级
            distance_nm: 距离（海里），影响延迟
            
        Returns:
            创建的电报对象
        """
        # 计算延迟：基础延迟 + 距离因素 + 随机因素
        distance_delay = distance_nm * 0.1  # 每海里0.1秒延迟
        random_delay = random.uniform(0, self.base_delay * 0.3)
        
        # 优先级影响延迟（高优先级更快）
        priority_factor = 1.0 - (priority.value - 1) * 0.15
        
        total_delay = (self.base_delay + distance_delay + random_delay) * priority_factor
        
        telegram = Telegram(
            sender=sender,
            recipient=recipient,
            content=content,
            timestamp=datetime.now(),
            priority=priority,
            status=TelegramStatus.SENDING,
            delay_seconds=total_delay,
            original_content=content
        )
        
        self.pending_telegrams.append(telegram)
        self._trigger_callback('sending', telegram)
        
        return telegram
    
    def _apply_transmission_errors(self, content: str, error_rate: float) -> str:
        """
        模拟传输错误
        
        Args:
            content: 原始内容
            error_rate: 错误率
            
        Returns:
            可能包含错误的内容
        """
        if random.random() > error_rate:
            return content  # 无错误
        
        # 应用随机错误
        result = content
        for original, error in self.COMMON_ERRORS.items():
            if original in result and random.random() < error_rate:
                result = result.replace(original, error, 1)
                break  # 一次只应用一个错误
        
        return result
    
    def update(self, delta_time: float):
        """
        更新电报系统状态（每游戏tick调用）
        
        Args:
            delta_time: 经过的时间（秒）
        """
        # 处理待发送队列
        for telegram in self.pending_telegrams[:]:
            telegram.status = TelegramStatus.TRANSMITTING
            self.transmitting_telegrams.append(telegram)
            self.pending_telegrams.remove(telegram)
            self._trigger_callback('transmitting', telegram)
        
        # 处理传输中队列
        for telegram in self.transmitting_telegrams[:]:
            telegram.delay_seconds -= delta_time
            
            if telegram.delay_seconds <= 0:
                # 传输完成
                self.transmitting_telegrams.remove(telegram)
                
                # 模拟丢失（极低概率）
                if random.random() < 0.01:  # 1%丢失率
                    telegram.status = TelegramStatus.LOST
                    self._trigger_callback('lost', telegram)
                    continue
                
                # 模拟错误
                telegram.decoded_content = self._apply_transmission_errors(
                    telegram.original_content, 
                    telegram.error_rate
                )
                
                if telegram.decoded_content != telegram.original_content:
                    telegram.status = TelegramStatus.ERROR
                else:
                    telegram.status = TelegramStatus.RECEIVED
                
                # 添加到接收者队列
                if telegram.recipient not in self.received_telegrams:
                    self.received_telegrams[telegram.recipient] = []
                self.received_telegrams[telegram.recipient].append(telegram)
                
                self._trigger_callback('received', telegram)
    
    def get_unread_telegrams(self, recipient: str) -> List[Telegram]:
        """
        获取接收者的未读电报
        
        Args:
            recipient: 接收者ID
            
        Returns:
            未读电报列表
        """
        if recipient not in self.received_telegrams:
            return []
        
        return [t for t in self.received_telegrams[recipient] 
                if t.status in (TelegramStatus.RECEIVED, TelegramStatus.ERROR)]
    
    def mark_as_read(self, telegram_id: str, recipient: str):
        """
        标记电报为已读
        
        Args:
            telegram_id: 电报ID
            recipient: 接收者ID
        """
        if recipient in self.received_telegrams:
            for telegram in self.received_telegrams[recipient]:
                if telegram.id == telegram_id:
                    telegram.status = TelegramStatus.READ
                    break
    
    def register_callback(self, event: str, callback: Callable):
        """
        注册状态变更回调
        
        Args:
            event: 事件类型 ('sending', 'transmitting', 'received', 'lost', 'error')
            callback: 回调函数
        """
        if event not in self.callbacks:
            self.callbacks[event] = []
        self.callbacks[event].append(callback)
    
    def _trigger_callback(self, event: str, telegram: Telegram):
        """触发回调"""
        if event in self.callbacks:
            for callback in self.callbacks[event]:
                callback(telegram)
    
    def format_telegram_for_display(self, telegram: Telegram, show_errors: bool = True) -> str:
        """
        格式化电报用于显示
        
        Args:
            telegram: 电报对象
            show_errors: 是否显示错误标记
            
        Returns:
            格式化字符串
        """
        priority_mark = "⚡" * telegram.priority.value
        status_mark = {
            TelegramStatus.RECEIVED: "✓",
            TelegramStatus.ERROR: "⚠",
            TelegramStatus.READ: "✓✓",
            TelegramStatus.LOST: "✗"
        }.get(telegram.status, "?")
        
        content = telegram.decoded_content if telegram.decoded_content else telegram.content
        
        lines = [
            f"{'='*50}",
            f"[电报 {telegram.id}] {priority_mark} {status_mark}",
            f"发件人: {telegram.sender}",
            f"收件人: {telegram.recipient}",
            f"时间: {telegram.timestamp.strftime('%H:%M:%S')}",
            f"{'-'*50}",
            f"{content}",
            f"{'='*50}"
        ]
        
        if show_errors and telegram.status == TelegramStatus.ERROR:
            lines.insert(-1, f"[警告: 此电报可能包含传输错误]")
        
        return "\n".join(lines)
