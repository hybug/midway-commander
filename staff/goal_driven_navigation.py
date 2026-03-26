# -*- coding: utf-8 -*-
"""
目标导向的航海参谋 - 高级任务规划系统

用户目标: "2日内抵达中途岛舰载机攻击范围"
    ↓
参谋解析: 
  - 目标位置: 中途岛周边(攻击范围=约200海里)
  - 时间约束: 48小时内
  - 隐含需求: 隐蔽、安全、燃油充足
    ↓
生成方案:
  方案A: 直接航线+高速 (风险高,时间短)
  方案B: 迂回航线+经济航速 (隐蔽,时间长)
  方案C: 混合策略 (平衡)
    ↓
用户选择方案B
    ↓
自动执行:
  - 分阶段航向调整
  - 速度动态控制
  - 定时更新进度
  - 异常情况告警
"""

import math
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum


class RouteStrategy(Enum):
    """航线策略"""
    DIRECT = "direct"           # 直接航线
    STEALTH = "stealth"         # 隐蔽航线
    BALANCED = "balanced"       # 平衡策略
    EMERGENCY = "emergency"     # 紧急航线


@dataclass
class MissionGoal:
    """任务目标"""
    target_location: str                    # 目标位置描述
    target_coords: Optional[Tuple] = None   # 目标坐标
    deadline_hours: Optional[float] = None  # 时间限制（小时）
    constraints: List[str] = field(default_factory=list)  # 约束条件
    preferences: Dict[str, Any] = field(default_factory=dict)  # 偏好


@dataclass
class RoutePlan:
    """航线方案"""
    name: str                               # 方案名称
    strategy: RouteStrategy                 # 策略类型
    waypoints: List[Dict]                   # 航路点列表
    total_distance_nm: float               # 总距离（海里）
    estimated_time_hours: float            # 预计时间（小时）
    avg_speed: int                          # 平均速度
    fuel_consumption: float                # 燃油消耗
    risk_level: str                         # 风险等级
    pros: List[str]                         # 优点
    cons: List[str]                         # 缺点
    is_feasible: bool                       # 是否可行


@dataclass
class MissionPlan:
    """完整任务规划"""
    mission_goal: MissionGoal               # 原始目标
    plans: List[RoutePlan]                  # 可选方案
    recommendation: str                     # 参谋推荐
    current_plan: Optional[RoutePlan] = None  # 当前执行方案
    status: str = "planning"               # 状态


class GoalDrivenNavigationOfficer:
    """
    目标导向的航海参谋
    
    处理复杂任务：理解目标 → 生成方案 → 用户选择 → 自动执行
    """
    
    def __init__(self, game):
        self.game = game
        self.mission_plan: Optional[MissionPlan] = None
        self.execution_state: Dict = {}
        
        # 导航系统集成
        from core.historical_navigation import HistoricalNavigationSystem
        self.nav_system = HistoricalNavigationSystem(game)
    
    def process_goal(self, user_input: str) -> Dict[str, Any]:
        """
        处理用户的目标性指令
        
        示例输入:
        - "我要在2日内抵达中途岛舰载机攻击范围"
        - "48小时内到达中途岛附近，保持隐蔽"
        - "尽快支援中途岛，但要避开日军"
        """
        # 1. 解析目标
        goal = self._parse_mission_goal(user_input)
        
        # 2. 生成航线方案
        plans = self._generate_route_plans(goal)
        
        # 3. 创建任务规划
        self.mission_plan = MissionPlan(
            mission_goal=goal,
            plans=plans,
            recommendation=self._generate_recommendation(plans, goal)
        )
        
        # 4. 返回方案给用户选择
        return self._format_plan_options()
    
    def _parse_mission_goal(self, text: str) -> MissionGoal:
        """解析用户的任务目标"""
        goal = MissionGoal(target_location="")
        
        text_lower = text.lower()
        
        # 识别目标位置
        if '中途岛' in text:
            goal.target_location = "中途岛"
            goal.target_coords = (-177.4, 28.2)  # 中途岛坐标
        
        # 识别时间约束
        if '2日' in text or '48小时' in text or '两天' in text:
            goal.deadline_hours = 48
        elif '3日' in text or '72小时' in text:
            goal.deadline_hours = 72
        elif '尽快' in text or '马上' in text:
            goal.deadline_hours = 24  # 尽快=24小时
        
        # 识别约束条件
        if any(kw in text for kw in ['隐蔽', '秘密', '不被发现']):
            goal.constraints.append("保持隐蔽")
        
        if any(kw in text for kw in ['避开', '绕过', '远离']):
            goal.constraints.append("避开敌军")
        
        if any(kw in text for kw in ['节省燃油', '经济']):
            goal.constraints.append("节省燃油")
        
        # 识别偏好
        if '攻击范围' in text or '作战范围' in text:
            goal.preferences['standoff_distance'] = 200  # 作战距离200海里
        
        return goal
    
    def _generate_route_plans(self, goal: MissionGoal) -> List[RoutePlan]:
        """基于目标生成多个航线方案"""
        plans = []
        
        if not goal.target_coords:
            return plans
        
        # 获取当前位置
        current_pos = self._get_current_position()
        if not current_pos:
            return plans
        
        target_pos = goal.target_coords
        
        # 计算距离
        distance = self._calculate_distance(current_pos, target_pos)
        
        # 方案A: 直接高速航线
        plan_a = self._create_direct_plan(distance, goal)
        plans.append(plan_a)
        
        # 方案B: 隐蔽迂回航线
        plan_b = self._create_stealth_plan(distance, goal)
        plans.append(plan_b)
        
        # 方案C: 平衡策略
        plan_c = self._create_balanced_plan(distance, goal)
        plans.append(plan_c)
        
        # 如果时间紧急，添加紧急方案
        if goal.deadline_hours and goal.deadline_hours <= 24:
            plan_d = self._create_emergency_plan(distance, goal)
            plans.append(plan_d)
        
        return plans
    
    def _create_direct_plan(self, distance_nm: float, goal: MissionGoal) -> RoutePlan:
        """创建直接高速方案"""
        # 速度30节（全速）
        speed = 30
        time_hours = distance_nm / speed
        
        # 计算燃油（立方关系）
        fuel = (speed / 15) ** 3 * time_hours * 10  # 简化计算
        
        # 可行性检查
        feasible = True
        if goal.deadline_hours and time_hours > goal.deadline_hours:
            feasible = False
        
        return RoutePlan(
            name="直接高速航线",
            strategy=RouteStrategy.DIRECT,
            waypoints=[
                {"name": "起点", "coords": self._get_current_position()},
                {"name": "中途岛目标区", "coords": goal.target_coords}
            ],
            total_distance_nm=distance_nm,
            estimated_time_hours=time_hours,
            avg_speed=speed,
            fuel_consumption=fuel,
            risk_level="高",
            pros=["时间最短", "简单直接"],
            cons=["容易被发现", "燃油消耗大", "舰队疲劳"],
            is_feasible=feasible
        )
    
    def _create_stealth_plan(self, distance_nm: float, goal: MissionGoal) -> RoutePlan:
        """创建隐蔽迂回方案"""
        # 速度15节（经济航速）
        speed = 15
        # 迂回增加30%距离
        actual_distance = distance_nm * 1.3
        time_hours = actual_distance / speed
        
        fuel = (speed / 15) ** 3 * time_hours * 10
        
        # 可行性检查
        feasible = True
        if goal.deadline_hours and time_hours > goal.deadline_hours:
            feasible = False
        
        return RoutePlan(
            name="隐蔽迂回航线",
            strategy=RouteStrategy.STEALTH,
            waypoints=[
                {"name": "起点", "coords": self._get_current_position()},
                {"name": "迂回点A", "coords": self._calculate_waypoint(-10, 5)},
                {"name": "迂回点B", "coords": self._calculate_waypoint(-5, 8)},
                {"name": "中途岛目标区", "coords": goal.target_coords}
            ],
            total_distance_nm=actual_distance,
            estimated_time_hours=time_hours,
            avg_speed=speed,
            fuel_consumption=fuel,
            risk_level="低",
            pros=["隐蔽性好", "燃油节省", "利于突然袭击"],
            cons=["时间较长", "航线复杂", f"{'超时限!' if not feasible else '可能超时限'}"],
            is_feasible=feasible
        )
    
    def _create_balanced_plan(self, distance_nm: float, goal: MissionGoal) -> RoutePlan:
        """创建平衡方案"""
        speed = 20  # 巡航速度
        time_hours = distance_nm / speed
        
        fuel = (speed / 15) ** 3 * time_hours * 10
        
        return RoutePlan(
            name="标准巡航航线",
            strategy=RouteStrategy.BALANCED,
            waypoints=[
                {"name": "起点", "coords": self._get_current_position()},
                {"name": "中途岛目标区", "coords": goal.target_coords}
            ],
            total_distance_nm=distance_nm,
            estimated_time_hours=time_hours,
            avg_speed=speed,
            fuel_consumption=fuel,
            risk_level="中",
            pros=["平衡速度与隐蔽", "燃油适中", "便于调整"],
            cons=["中规中矩", "无特别优势"],
            is_feasible=True
        )
    
    def _create_emergency_plan(self, distance_nm: float, goal: MissionGoal) -> RoutePlan:
        """创建紧急方案"""
        speed = 33  # 最大速度
        time_hours = distance_nm / speed
        
        fuel = (speed / 15) ** 3 * time_hours * 10
        
        return RoutePlan(
            name="紧急全速航线",
            strategy=RouteStrategy.EMERGENCY,
            waypoints=[
                {"name": "起点", "coords": self._get_current_position()},
                {"name": "中途岛目标区", "coords": goal.target_coords}
            ],
            total_distance_nm=distance_nm,
            estimated_time_hours=time_hours,
            avg_speed=speed,
            fuel_consumption=fuel,
            risk_level="极高",
            pros=["时间最短", "紧急支援"],
            cons=["极度危险", "必然被发现", "燃油巨量消耗", "机械故障风险"],
            is_feasible=True
        )
    
    def _generate_recommendation(self, plans: List[RoutePlan], goal: MissionGoal) -> str:
        """生成参谋推荐"""
        feasible_plans = [p for p in plans if p.is_feasible]
        
        if not feasible_plans:
            return "警告：所有方案均无法满足时间约束，建议重新评估任务或请求增援。"
        
        # 根据约束选择推荐
        if "保持隐蔽" in goal.constraints:
            for p in feasible_plans:
                if p.strategy == RouteStrategy.STEALTH:
                    return f"推荐方案：{p.name}。考虑到隐蔽要求，此方案风险最低。"
        
        if goal.deadline_hours and goal.deadline_hours <= 24:
            for p in feasible_plans:
                if p.estimated_time_hours <= goal.deadline_hours:
                    return f"推荐方案：{p.name}。可在时限内({p.estimated_time_hours:.1f}小时)抵达。"
        
        # 默认推荐平衡方案
        for p in feasible_plans:
            if p.strategy == RouteStrategy.BALANCED:
                return f"推荐方案：{p.name}。风险与效率的最佳平衡。"
        
        return f"推荐方案：{feasible_plans[0].name}"
    
    def _format_plan_options(self) -> Dict[str, Any]:
        """格式化方案选项供用户选择"""
        if not self.mission_plan:
            return {'success': False, 'error': '无任务规划'}
        
        lines = [
            f"【任务规划】{self.mission_plan.mission_goal.target_location}",
            "",
            f"目标: {self.mission_plan.mission_goal.target_location}",
        ]
        
        if self.mission_plan.mission_goal.deadline_hours:
            lines.append(f"时限: {self.mission_plan.mission_goal.deadline_hours}小时内")
        
        if self.mission_plan.mission_goal.constraints:
            lines.append(f"约束: {', '.join(self.mission_plan.mission_goal.constraints)}")
        
        lines.extend([
            "",
            "【参谋分析】",
            f"{self.mission_plan.recommendation}",
            "",
            "【可选方案】",
        ])
        
        for i, plan in enumerate(self.mission_plan.plans, 1):
            marker = " ← 推荐" if self.mission_plan.recommendation.startswith(f"推荐方案：{plan.name}") else ""
            status = "✓" if plan.is_feasible else "✗"
            
            lines.append(f"{i}. [{status}] {plan.name}{marker}")
            lines.append(f"   策略: {plan.strategy.value}")
            lines.append(f"   距离: {plan.total_distance_nm:.0f}海里")
            lines.append(f"   时间: {plan.estimated_time_hours:.1f}小时")
            lines.append(f"   速度: {plan.avg_speed}节")
            lines.append(f"   燃油: {plan.fuel_consumption:.0f}吨")
            lines.append(f"   风险: {plan.risk_level}")
            lines.append(f"   优点: {', '.join(plan.pros)}")
            lines.append(f"   缺点: {', '.join(plan.cons)}")
            if not plan.is_feasible:
                lines.append(f"   ⚠️ 不可行：超出时限")
            lines.append("")
        
        lines.extend([
            "【使用说明】",
            "请回复方案编号执行，或描述修改要求：",
            "  例: '执行方案2' 或 '用方案1但速度降到25节'",
        ])
        
        return {
            'success': True,
            'message': '\n'.join(lines),
            'mission_plan': self.mission_plan,
            'plan_count': len(self.mission_plan.plans)
        }
    
    def select_and_execute_plan(self, plan_index: int, modifications: Dict = None) -> Dict[str, Any]:
        """
        用户选择方案后自动执行
        
        Args:
            plan_index: 方案索引（从1开始）
            modifications: 用户修改参数，如 {'speed': 25}
        """
        if not self.mission_plan or plan_index < 1 or plan_index > len(self.mission_plan.plans):
            return {'success': False, 'error': '无效的方案编号'}
        
        selected_plan = self.mission_plan.plans[plan_index - 1]
        self.mission_plan.current_plan = selected_plan
        self.mission_plan.status = "executing"
        
        # 应用用户修改
        if modifications:
            if 'speed' in modifications:
                selected_plan.avg_speed = modifications['speed']
                # 重新计算时间
                selected_plan.estimated_time_hours = selected_plan.total_distance_nm / selected_plan.avg_speed
        
        # 开始执行
        self._start_execution(selected_plan)
        
        return {
            'success': True,
            'message': f"已选择并执行：{selected_plan.name}\n"
                      f"预计{selected_plan.estimated_time_hours:.1f}小时后抵达目标区域。\n"
                      f"我将持续监控航线并定时汇报进度。",
            'plan': selected_plan
        }
    
    def _start_execution(self, plan: RoutePlan):
        """开始执行航线方案"""
        # 设置初始航向
        if plan.waypoints:
            first_wp = plan.waypoints[0]
            # 计算到第一个航路点的航向
            # 简化：直接设置航向
            self.game.player_fleet.set_course(self._calculate_initial_heading(plan))
            self.game.player_fleet.set_speed(plan.avg_speed)
        
        # 记录执行状态
        self.execution_state = {
            'start_time': self.game.game_clock.current_time,
            'plan': plan,
            'current_waypoint_index': 0,
            'status': 'executing'
        }
    
    def update_execution(self) -> Optional[str]:
        """
        每回合更新执行状态
        
        返回进度报告或None
        """
        if not self.execution_state or self.execution_state.get('status') != 'executing':
            return None
        
        plan = self.execution_state['plan']
        
        # 计算进度
        elapsed = (self.game.game_clock.current_time - self.execution_state['start_time']).total_seconds() / 3600
        progress = min(100, (elapsed / plan.estimated_time_hours) * 100)
        
        # 检查是否到达
        if progress >= 100:
            self.execution_state['status'] = 'completed'
            return f"🎯 任务完成！已抵达{self.mission_plan.mission_goal.target_location}目标区域。"
        
        # 定期报告（每6小时或每25%进度）
        if int(progress) % 25 == 0 and progress > 0:
            remaining = plan.estimated_time_hours - elapsed
            return f"📍 任务进度: {progress:.0f}%，预计还剩{remaining:.1f}小时。"
        
        return None
    
    # 辅助方法
    def _get_current_position(self) -> Optional[Tuple]:
        """获取当前位置"""
        if hasattr(self.game, 'player_fleet') and self.game.player_fleet.position:
            return self.game.player_fleet.position
        return None
    
    def _calculate_distance(self, pos1: Tuple, pos2: Tuple) -> float:
        """计算两点距离（海里）"""
        # 简化计算
        dx = pos2[0] - pos1[0]
        dy = pos2[1] - pos1[1]
        return math.sqrt(dx**2 + dy**2) * 60  # 粗略转换
    
    def _calculate_initial_heading(self, plan: RoutePlan) -> int:
        """计算初始航向"""
        # 简化：假设目标在起点东北方向
        return 45  # 东北
    
    def _calculate_waypoint(self, offset_x: float, offset_y: float) -> Tuple:
        """计算航路点坐标（简化）"""
        current = self._get_current_position()
        if current:
            return (current[0] + offset_x, current[1] + offset_y)
        return (0, 0)
