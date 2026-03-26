# -*- coding: utf-8 -*-
"""
通信系统 (Communication System)

整合语言对话和电报系统：
- 同船参谋 → 语言对话（自然语言）
- 不同船/外部单位 → 电报
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum, auto

from core.telegram_system import TelegramSystem, TelegramPriority
from staff.dialogue_system import StaffDialogueManager, DialogueMessage, DialogueType


class CommunicationType(Enum):
    """通信类型"""
    DIALOGUE = auto()   # 语言对话（同船）
    TELEGRAM = auto()   # 电报（不同船/外部）
    RADIO = auto()      # 无线电（飞行员等）


@dataclass
class CommunicationRecord:
    """通信记录"""
    id: str
    comm_type: CommunicationType
    sender: str
    recipient: str
    content: str
    timestamp: datetime
    
    # 额外信息
    response: str = ""                    # 回复内容
    is_read: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'type': self.comm_type.name,
            'sender': self.sender,
            'recipient': self.recipient,
            'content': self.content,
            'response': self.response,
            'timestamp': self.timestamp.isoformat(),
            'is_read': self.is_read,
            'metadata': self.metadata
        }


class CommunicationManager:
    """
    通信管理器
    
    统一管理所有通信方式：
    - 玩家与参谋的对话
    - 与其他舰队的电报
    - 与飞行员的无线电
    """
    
    # 同船单位（可以通过语言直接对话）
    ONBOARD_STAFF = {
        'browning': '勃朗宁大校',
        'seligman': '塞利格曼中校',
        'navigation': '导航官',
        'intelligence': '情报官',
        'aviation': '航空官',
        'ordnance': '枪炮官',
        # 中文名映射
        '勃朗宁': 'browning',
        '塞利格曼': 'seligman',
        '导航官': 'navigation',
        '情报官': 'intelligence',
        '航空官': 'aviation',
        '枪炮官': 'ordnance',
    }
    
    # 外部单位（需要通过电报）
    EXTERNAL_UNITS = {
        'spruance': '斯普鲁恩斯少将 (TF16)',
        'browning_external': '勃朗宁大校（外部）',
        'seligman_external': '塞利格曼中校（外部）',
        'pilot': '飞行员',
        'recon_pilot': '侦察机飞行员',
    }
    
    def __init__(self, player_name: str, player_unit: str):
        """
        初始化通信管理器
        
        Args:
            player_name: 玩家名称
            player_unit: 玩家单位（如TF17）
        """
        self.player_name = player_name
        self.player_unit = player_unit
        
        # 电报系统（用于外部通信）
        self.telegram_system = TelegramSystem(base_delay=1.0)
        
        # 参谋对话系统（用于同船通信）
        self.dialogue_manager = StaffDialogueManager()
        
        # 通信记录
        self.records: List[CommunicationRecord] = []
        self.record_id_counter = 0
        
        # 无线电通信（飞行员等）
        self.radio_messages: List[CommunicationRecord] = []
        
    def _generate_id(self) -> str:
        """生成记录ID"""
        self.record_id_counter += 1
        return f"COMM_{self.record_id_counter:04d}"
    
    def communicate(self, recipient: str, message: str, 
                   game_context: Dict[str, Any]) -> CommunicationRecord:
        """
        统一的通信接口
        
        Args:
            recipient: 收件人ID或名称
            message: 消息内容
            game_context: 游戏上下文
            
        Returns:
            通信记录
        """
        # 规范化收件人ID
        recipient_id = self._normalize_recipient(recipient)
        
        # 判断通信类型
        if self._is_onboard_staff(recipient_id):
            # 同船参谋 → 语言对话
            return self._dialogue(recipient_id, message, game_context)
        else:
            # 外部单位 → 电报
            return self._send_telegram(recipient_id, message)
    
    def _normalize_recipient(self, recipient: str) -> str:
        """规范化收件人名称"""
        recipient = recipient.strip().lower()
        
        # 处理中文名
        if recipient in self.ONBOARD_STAFF:
            mapped = self.ONBOARD_STAFF[recipient]
            # 如果映射结果还是中文，说明已经是ID
            if mapped in self.ONBOARD_STAFF:
                return self.ONBOARD_STAFF[mapped]
            return mapped
            
        return recipient
    
    def _is_onboard_staff(self, recipient_id: str) -> bool:
        """判断是否为同船参谋"""
        return recipient_id in [
            'browning', 'seligman', 'navigation', 'intelligence', 'aviation', 'ordnance'
        ]
    
    def _dialogue(self, staff_id: str, message: str, 
                 game_context: Dict[str, Any]) -> CommunicationRecord:
        """
        与参谋进行语言对话
        
        Args:
            staff_id: 参谋ID
            message: 玩家消息
            game_context: 游戏上下文
            
        Returns:
            通信记录
        """
        # 生成回复
        response_data = self.dialogue_manager.generate_response(
            staff_id, message, game_context
        )
        
        # 创建记录
        record = CommunicationRecord(
            id=self._generate_id(),
            comm_type=CommunicationType.DIALOGUE,
            sender=self.player_name,
            recipient=staff_id,
            content=message,
            response=response_data["response"],
            timestamp=datetime.now(),
            metadata={
                "intent": response_data["intent"],
                "emotion": response_data["emotion"],
                "suggested_commands": response_data.get("suggested_commands", []),
                "expertise_matched": response_data.get("expertise_matched", False)
            }
        )
        
        self.records.append(record)
        
        # 执行建议的命令（如果有且匹配专业领域）
        if response_data.get("suggested_commands"):
            # 这里可以触发命令执行
            pass
        
        return record
    
    def _send_telegram(self, recipient_id: str, message: str) -> CommunicationRecord:
        """
        发送电报
        
        Args:
            recipient_id: 收件人ID
            message: 电报内容
            
        Returns:
            通信记录
        """
        # 获取收件人完整名称
        recipient_name = self.EXTERNAL_UNITS.get(
            recipient_id, 
            f"{recipient_id} (外部)"
        )
        
        # 发送电报
        telegram = self.telegram_system.send_telegram(
            sender=f"{self.player_name} ({self.player_unit})",
            recipient=recipient_name,
            content=message,
            priority=TelegramPriority.PRIORITY
        )
        
        # 创建记录
        record = CommunicationRecord(
            id=self._generate_id(),
            comm_type=CommunicationType.TELEGRAM,
            sender=self.player_name,
            recipient=recipient_id,
            content=message,
            timestamp=datetime.now(),
            metadata={
                "telegram_id": telegram.id,
                "priority": telegram.priority.name,
                "status": telegram.status.name
            }
        )
        
        self.records.append(record)
        return record
    
    def send_radio(self, sender: str, message: str, 
                  radio_type: str = "pilot") -> CommunicationRecord:
        """
        接收无线电消息（来自飞行员等）
        
        Args:
            sender: 发送者
            message: 消息内容
            radio_type: 无线电类型
            
        Returns:
            通信记录
        """
        record = CommunicationRecord(
            id=self._generate_id(),
            comm_type=CommunicationType.RADIO,
            sender=sender,
            recipient=self.player_name,
            content=message,
            timestamp=datetime.now(),
            metadata={
                "radio_type": radio_type
            }
        )
        
        self.radio_messages.append(record)
        return record
    
    def get_pending_messages(self, comm_type: Optional[CommunicationType] = None) -> List[CommunicationRecord]:
        """
        获取待处理的消息
        
        Args:
            comm_type: 通信类型筛选（None表示全部）
            
        Returns:
            未读消息列表
        """
        messages = []
        
        # 电报系统的新电报
        if comm_type is None or comm_type == CommunicationType.TELEGRAM:
            telegrams = self.telegram_system.get_unread_telegrams(self.player_name)
            for tg in telegrams:
                messages.append(CommunicationRecord(
                    id=f"TG_{tg.id}",
                    comm_type=CommunicationType.TELEGRAM,
                    sender=tg.sender,
                    recipient=self.player_name,
                    content=tg.decoded_content or tg.content,
                    timestamp=tg.timestamp,
                    metadata={"priority": tg.priority.name}
                ))
        
        # 无线电消息
        if comm_type is None or comm_type == CommunicationType.RADIO:
            for record in self.radio_messages:
                if not record.is_read:
                    messages.append(record)
        
        # 按时间排序
        messages.sort(key=lambda x: x.timestamp)
        return messages
    
    def mark_as_read(self, record_id: str):
        """标记消息为已读"""
        for record in self.records:
            if record.id == record_id:
                record.is_read = True
                break
        
        for record in self.radio_messages:
            if record.id == record_id:
                record.is_read = True
                break
    
    def get_dialogue_history(self, staff_id: str) -> List[Dict]:
        """
        获取与某参谋的对话历史
        
        Args:
            staff_id: 参谋ID
            
        Returns:
            对话历史
        """
        dialogue = self.dialogue_manager.get_or_create_dialogue(
            staff_id, self.player_name
        )
        
        return [
            {
                "speaker": msg.speaker,
                "content": msg.content,
                "type": msg.message_type.value,
                "timestamp": msg.timestamp.isoformat()
            }
            for msg in dialogue.messages
        ]
    
    def update(self, delta_seconds: float):
        """更新通信系统"""
        # 更新电报系统
        self.telegram_system.update(delta_seconds)
    
    def get_communication_summary(self) -> Dict[str, Any]:
        """获取通信摘要"""
        pending = self.get_pending_messages()
        
        return {
            "pending_count": len(pending),
            "pending_telegrams": len([p for p in pending if p.comm_type == CommunicationType.TELEGRAM]),
            "pending_radio": len([p for p in pending if p.comm_type == CommunicationType.RADIO]),
            "total_records": len(self.records),
            "recent_communications": [r.to_dict() for r in self.records[-5:]]
        }
