# -*- coding: utf-8 -*-
"""
命令系统 (Command System)

管理游戏中所有可执行的命令，支持自然语言解析和权限检查。
"""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, List, Callable, Optional, Any, Set
from datetime import datetime
import re


class CommandCategory(Enum):
    """命令类别"""
    NAVIGATION = auto()     # 航行
    AVIATION = auto()       # 航空
    COMBAT = auto()         # 战斗
    COMMUNICATION = auto()  # 通信
    INTELLIGENCE = auto()   # 情报
    GENERAL = auto()        # 通用


class CommandPermission(Enum):
    """命令执行权限"""
    PLAYER = auto()         # 玩家可直接执行
    STAFF = auto()          # 参谋可执行
    AI_COMMANDER = auto()   # AI指挥官可执行
    SYSTEM = auto()         # 系统命令


@dataclass
class CommandResult:
    """命令执行结果"""
    success: bool
    message: str
    data: Dict[str, Any] = field(default_factory=dict)
    command_id: str = ""
    executed_by: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'success': self.success,
            'message': self.message,
            'data': self.data,
            'command_id': self.command_id,
            'executed_by': self.executed_by,
            'timestamp': self.timestamp.isoformat()
        }


@dataclass
class Command:
    """命令定义"""
    id: str
    name: str
    description: str
    category: CommandCategory
    permission: CommandPermission
    
    # 命令模式（正则表达式列表，用于匹配自然语言）
    patterns: List[str] = field(default_factory=list)
    
    # 参数定义 {参数名: (描述, 是否必需)}
    parameters: Dict[str, tuple] = field(default_factory=dict)
    
    # 执行函数
    handler: Optional[Callable] = None
    
    # 元数据
    cooldown_turns: int = 0  # 冷却回合数
    last_executed: Optional[datetime] = None
    
    def match(self, text: str) -> Optional[Dict[str, str]]:
        """
        匹配自然语言命令
        
        Args:
            text: 输入文本
            
        Returns:
            提取的参数，如果未匹配则返回None
        """
        for pattern in self.patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.groupdict()
        return None
    
    def can_execute(self, turn_number: int) -> bool:
        """检查命令是否可以执行（冷却检查）"""
        if self.last_executed is None or self.cooldown_turns == 0:
            return True
        # 简化检查，实际应基于回合数
        return True


class CommandRegistry:
    """命令注册表"""
    
    def __init__(self):
        self._commands: Dict[str, Command] = {}
        self._category_map: Dict[CommandCategory, List[str]] = {
            cat: [] for cat in CommandCategory
        }
        
    def register(self, command: Command):
        """注册命令"""
        self._commands[command.id] = command
        self._category_map[command.category].append(command.id)
        
    def get(self, command_id: str) -> Optional[Command]:
        """获取命令"""
        return self._commands.get(command_id)
        
    def find_by_pattern(self, text: str) -> Optional[Command]:
        """通过自然语言模式查找命令"""
        for cmd in self._commands.values():
            if cmd.match(text):
                return cmd
        return None
        
    def find_by_category(self, category: CommandCategory) -> List[Command]:
        """按类别查找命令"""
        return [self._commands[cid] for cid in self._category_map.get(category, [])]
        
    def get_all(self) -> List[Command]:
        """获取所有命令"""
        return list(self._commands.values())
        
    def get_available_commands(self, permission: CommandPermission) -> List[Command]:
        """获取某权限等级可使用的命令"""
        return [cmd for cmd in self._commands.values() 
                if cmd.permission.value <= permission.value]


class CommandExecutor:
    """命令执行器"""
    
    def __init__(self, registry: CommandRegistry):
        self.registry = registry
        self.execution_history: List[CommandResult] = []
        
    def parse_and_execute(self, text: str, context: Dict[str, Any],
                         executor_id: str = "system") -> CommandResult:
        """
        解析并执行命令
        
        Args:
            text: 自然语言命令
            context: 执行上下文
            executor_id: 执行者ID
            
        Returns:
            执行结果
        """
        # 查找匹配的命令
        command = self.registry.find_by_pattern(text)
        
        if not command:
            return CommandResult(
                success=False,
                message=f"无法理解的命令: '{text}'",
                executed_by=executor_id
            )
        
        # 提取参数
        params = command.match(text) or {}
        
        # 检查权限
        required_perm = command.permission
        executor_perm = context.get('permission', CommandPermission.PLAYER)
        
        if executor_perm.value < required_perm.value:
            return CommandResult(
                success=False,
                message=f"权限不足，无法执行命令: {command.name}",
                command_id=command.id,
                executed_by=executor_id
            )
        
        # 检查冷却
        if not command.can_execute(context.get('turn', 0)):
            return CommandResult(
                success=False,
                message=f"命令正在冷却中: {command.name}",
                command_id=command.id,
                executed_by=executor_id
            )
        
        # 执行命令
        if command.handler:
            try:
                result = command.handler(context, **params)
                command.last_executed = datetime.now()
                
                cmd_result = CommandResult(
                    success=True,
                    message=result.get('message', '命令执行成功'),
                    data=result,
                    command_id=command.id,
                    executed_by=executor_id
                )
                self.execution_history.append(cmd_result)
                return cmd_result
                
            except Exception as e:
                return CommandResult(
                    success=False,
                    message=f"命令执行失败: {str(e)}",
                    command_id=command.id,
                    executed_by=executor_id
                )
        else:
            return CommandResult(
                success=False,
                message=f"命令未实现: {command.name}",
                command_id=command.id,
                executed_by=executor_id
            )
    
    def execute_direct(self, command_id: str, context: Dict[str, Any],
                      params: Dict[str, Any] = None,
                      executor_id: str = "system") -> CommandResult:
        """
        直接执行命令（通过ID）
        
        Args:
            command_id: 命令ID
            context: 执行上下文
            params: 命令参数
            executor_id: 执行者ID
            
        Returns:
            执行结果
        """
        command = self.registry.get(command_id)
        
        if not command:
            return CommandResult(
                success=False,
                message=f"未知命令ID: {command_id}",
                executed_by=executor_id
            )
        
        params = params or {}
        
        if command.handler:
            try:
                result = command.handler(context, **params)
                
                return CommandResult(
                    success=True,
                    message=result.get('message', '命令执行成功'),
                    data=result,
                    command_id=command.id,
                    executed_by=executor_id
                )
            except Exception as e:
                return CommandResult(
                    success=False,
                    message=f"命令执行失败: {str(e)}",
                    command_id=command.id,
                    executed_by=executor_id
                )
        else:
            return CommandResult(
                success=False,
                message=f"命令未实现: {command.name}",
                command_id=command.id,
                executed_by=executor_id
            )


# ============ 命令工厂函数 ============

def create_navigation_commands() -> List[Command]:
    """创建航行相关命令"""
    return [
        Command(
            id="set_course",
            name="设置航向",
            description="设置舰队航向",
            category=CommandCategory.NAVIGATION,
            permission=CommandPermission.STAFF,
            patterns=[
                r"转向\s*(?P<heading>\d+)",
                r"航向\s*(?P<heading>\d+)",
                r"设置航向\s*(?P<heading>\d+)",
                r"course\s*(?P<heading>\d+)"
            ],
            parameters={
                "heading": ("航向角度", True),
                "speed": ("速度（节）", False)
            }
        ),
        Command(
            id="set_speed",
            name="设置速度",
            description="设置舰队速度",
            category=CommandCategory.NAVIGATION,
            permission=CommandPermission.STAFF,
            patterns=[
                r"速度\s*(?P<speed>\d+)",
                r"加速到\s*(?P<speed>\d+)",
                r"减速到\s*(?P<speed>\d+)",
                r"speed\s*(?P<speed>\d+)"
            ],
            parameters={
                "speed": ("速度（节）", True)
            }
        ),
    ]


def create_aviation_commands() -> List[Command]:
    """创建航空相关命令"""
    return [
        Command(
            id="launch_recon",
            name="发射侦察机",
            description="发射侦察机进行搜索",
            category=CommandCategory.AVIATION,
            permission=CommandPermission.STAFF,
            patterns=[
                r"侦察\s*(?P<direction>.*?)(?P<distance>\d+)?.*海里",
                r"搜索\s*(?P<direction>.*?)(?P<distance>\d+)?.*海里",
                r"起飞侦察机",
                r"launch recon"
            ],
            parameters={
                "direction": ("方向", False),
                "distance": ("距离（海里）", False)
            }
        ),
        Command(
            id="set_cap",
            name="设置CAP",
            description="设置战斗空中巡逻规模",
            category=CommandCategory.AVIATION,
            permission=CommandPermission.STAFF,
            patterns=[
                r"CAP\s*(?P<size>\d+)",
                r"防空\s*(?P<size>\d+)",
                r"加强CAP.*?(?P<size>\d+)",
            ],
            parameters={
                "size": ("CAP飞机数量", True)
            }
        ),
        Command(
            id="launch_strike",
            name="起飞攻击波",
            description="起飞攻击波次打击目标",
            category=CommandCategory.AVIATION,
            permission=CommandPermission.STAFF,
            patterns=[
                r"起飞攻击波",
                r"攻击.*?敌舰队",
                r"出击",
                r"launch strike"
            ],
            parameters={
                "target": ("目标描述", False)
            }
        ),
        Command(
            id="recover_planes",
            name="回收飞机",
            description="回收返航飞机",
            category=CommandCategory.AVIATION,
            permission=CommandPermission.STAFF,
            patterns=[
                r"回收飞机",
                r"准备降落",
                r"recover planes"
            ]
        ),
    ]


def create_communication_commands() -> List[Command]:
    """创建通信相关命令"""
    return [
        Command(
            id="send_telegram",
            name="发送电报",
            description="发送电报给其他单位",
            category=CommandCategory.COMMUNICATION,
            permission=CommandPermission.PLAYER,
            patterns=[
                r"发给\s*(?P<recipient>\S+)\s*(?P<content>.+)"
            ],
            parameters={
                "recipient": ("收件人", True),
                "content": ("内容", True)
            }
        ),
    ]


def create_general_commands() -> List[Command]:
    """创建通用命令"""
    return [
        Command(
            id="query_status",
            name="查询状态",
            description="查询各种状态信息",
            category=CommandCategory.GENERAL,
            permission=CommandPermission.PLAYER,
            patterns=[
                r"状态",
                r"status",
                r"情况"
            ]
        ),
        Command(
            id="query_time",
            name="查询时间",
            description="查询当前时间",
            category=CommandCategory.GENERAL,
            permission=CommandPermission.PLAYER,
            patterns=[
                r"时间",
                r"time",
                r"几点"
            ]
        ),
        Command(
            id="next_phase",
            name="下一阶段",
            description="进入游戏下一阶段",
            category=CommandCategory.GENERAL,
            permission=CommandPermission.PLAYER,
            patterns=[
                r"next",
                r"下一步",
                r"n$"
            ]
        ),
        Command(
            id="end_turn",
            name="结束回合",
            description="结束当前回合",
            category=CommandCategory.GENERAL,
            permission=CommandPermission.PLAYER,
            patterns=[
                r"end",
                r"结束回合",
                r"e$"
            ]
        ),
    ]


def create_default_registry() -> CommandRegistry:
    """创建默认命令注册表"""
    registry = CommandRegistry()
    
    # 注册所有命令
    for cmd in create_navigation_commands():
        registry.register(cmd)
    for cmd in create_aviation_commands():
        registry.register(cmd)
    for cmd in create_communication_commands():
        registry.register(cmd)
    for cmd in create_general_commands():
        registry.register(cmd)
        
    return registry
