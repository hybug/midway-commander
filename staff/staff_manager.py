# -*- coding: utf-8 -*-
"""
参谋管理器 (Staff Manager)

统一管理TF17参谋部的所有参谋人员，协调各参谋之间的工作。
"""

from enum import Enum, auto
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field


class StaffRole(Enum):
    """参谋职务枚举"""
    CHIEF_OF_STAFF = auto()      # 参谋长
    OPERATIONS = auto()          # 作战参谋
    AVIATION = auto()            # 航空参谋
    ORDNANCE = auto()            # 枪炮/弹药官
    NAVIGATION = auto()          # 航海参谋
    INTELLIGENCE = auto()        # 情报参谋
    COMMUNICATIONS = auto()      # 通信参谋
    ENGINEER = auto()            # 轮机/工程参谋


@dataclass
class StaffReport:
    """参谋报告数据结构"""
    role: StaffRole
    report_type: str
    content: str
    priority: int = 1  # 1-5, 5最高
    timestamp: str = ""
    requires_action: bool = False


class StaffManager:
    """
    参谋管理器
    
    负责：
    - 管理所有参谋人员
    - 协调参谋间的工作
    - 汇总各参谋的报告
    - 向指挥官提供综合建议
    """
    
    def __init__(self):
        """初始化参谋管理器"""
        self.staff_members: Dict[StaffRole, Any] = {}
        self.pending_reports: List[StaffReport] = []
        self.command_queue: List[Dict] = []  # 待执行的命令队列
        self.coordination_status: Dict[str, Any] = {
            'last_coordination': "",
            'pending_tasks': 0,
            'completed_tasks': 0
        }
        
    def register_staff(self, role: StaffRole, staff_member: Any):
        """
        注册参谋人员
        
        Args:
            role: 参谋职务
            staff_member: 参谋对象
        """
        self.staff_members[role] = staff_member
        print(f"[参谋部] {role.name} 已就位")
        
    def get_staff(self, role: StaffRole) -> Optional[Any]:
        """
        获取指定职务的参谋
        
        Args:
            role: 参谋职务
            
        Returns:
            参谋对象或None
        """
        return self.staff_members.get(role)
    
    def process_command(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理指挥官命令
        
        将命令分发给相关参谋执行
        
        Args:
            command: 命令文本
            context: 当前情境
            
        Returns:
            处理结果
        """
        result = {
            'command': command,
            'assigned_to': [],
            'execution_plan': {},
            'coordination_required': False,
            'estimated_time': 0
        }
        
        # 分析命令类型并分配给相应参谋
        if any(kw in command for kw in ['攻击', '轰炸', '空袭', '出击', 'CAP']):
            # 涉及航空作战
            if StaffRole.OPERATIONS in self.staff_members:
                result['assigned_to'].append(StaffRole.OPERATIONS)
            if StaffRole.AVIATION in self.staff_members:
                result['assigned_to'].append(StaffRole.AVIATION)
            if StaffRole.ORDNANCE in self.staff_members:
                result['assigned_to'].append(StaffRole.ORDNANCE)
                
        elif any(kw in command for kw in ['移动', '航线', '航向', '编队']):
            # 涉及航海
            if StaffRole.NAVIGATION in self.staff_members:
                result['assigned_to'].append(StaffRole.NAVIGATION)
            if StaffRole.OPERATIONS in self.staff_members:
                result['assigned_to'].append(StaffRole.OPERATIONS)
                
        elif any(kw in command for kw in ['侦察', '搜索', '情报']):
            # 涉及侦察/情报
            if StaffRole.INTELLIGENCE in self.staff_members:
                result['assigned_to'].append(StaffRole.INTELLIGENCE)
            if StaffRole.OPERATIONS in self.staff_members:
                result['assigned_to'].append(StaffRole.OPERATIONS)
                
        elif any(kw in command for kw in ['电报', '通信', '联系']):
            # 涉及通信
            if StaffRole.COMMUNICATIONS in self.staff_members:
                result['assigned_to'].append(StaffRole.COMMUNICATIONS)
                
        # 所有命令都需要参谋长协调
        if StaffRole.CHIEF_OF_STAFF in self.staff_members:
            result['assigned_to'].insert(0, StaffRole.CHIEF_OF_STAFF)
            result['coordination_required'] = True
            
        # 生成执行计划
        result['execution_plan'] = self._generate_execution_plan(
            result['assigned_to'], command, context
        )
        
        return result
    
    def _generate_execution_plan(self, 
                                roles: List[StaffRole], 
                                command: str,
                                context: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成执行计划
        
        Args:
            roles: 涉及的参谋角色
            command: 命令
            context: 情境
            
        Returns:
            执行计划
        """
        plan = {
            'steps': [],
            'estimated_time': 0,
            'dependencies': []
        }
        
        for role in roles:
            staff = self.staff_members.get(role)
            if staff and hasattr(staff, 'get_execution_step'):
                step = staff.get_execution_step(command, context)
                plan['steps'].append({
                    'role': role.name,
                    'action': step
                })
                plan['estimated_time'] += step.get('time', 5)
                
        return plan
    
    def coordinate_staff_work(self) -> List[StaffReport]:
        """
        协调各参谋工作
        
        定期调用，确保各参谋间的工作协调
        
        Returns:
            需要上报的报告列表
        """
        reports = []
        
        # 收集各参谋的报告
        for role, staff in self.staff_members.items():
            if hasattr(staff, 'generate_report'):
                report = staff.generate_report()
                if report:
                    reports.append(StaffReport(
                        role=role,
                        report_type='routine',
                        content=report,
                        priority=1
                    ))
                    
        # 检查需要协调的事项
        for report in reports:
            if report.requires_action:
                self._handle_action_required(report)
                
        self.pending_reports.extend(reports)
        return reports
    
    def _handle_action_required(self, report: StaffReport):
        """处理需要行动的报告"""
        # 通知参谋长
        chief = self.staff_members.get(StaffRole.CHIEF_OF_STAFF)
        if chief and hasattr(chief, 'handle_urgent_report'):
            chief.handle_urgent_report(report)
            
    def get_combined_assessment(self) -> str:
        """
        获取综合评估
        
        汇总各参谋的意见形成综合评估
        
        Returns:
            综合评估报告
        """
        assessments = []
        
        for role, staff in self.staff_members.items():
            if hasattr(staff, 'get_assessment'):
                assessment = staff.get_assessment()
                if assessment:
                    assessments.append(f"[{role.name}] {assessment}")
                    
        if not assessments:
            return "参谋部正在评估中..."
            
        return "\n".join(assessments)
    
    def get_staff_status(self) -> Dict[str, Any]:
        """
        获取参谋部状态
        
        Returns:
            状态字典
        """
        return {
            'staff_count': len(self.staff_members),
            'staff_list': [role.name for role in self.staff_members.keys()],
            'pending_reports': len(self.pending_reports),
            'coordination_status': self.coordination_status
        }
    
    def clear_old_reports(self, keep_count: int = 50):
        """
        清理旧报告
        
        Args:
            keep_count: 保留的最新报告数量
        """
        if len(self.pending_reports) > keep_count:
            self.pending_reports = self.pending_reports[-keep_count:]
