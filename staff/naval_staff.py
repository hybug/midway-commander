# -*- coding: utf-8 -*-
"""
海军参谋类 (Naval Staff Classes)

包括：
- 航海参谋：负责舰队航线、编队
- 情报参谋：负责情报收集和分析
"""

from typing import Dict, Any, List, Optional, Tuple
import math


class NavalStaff:
    """海军参谋基类"""
    
    def __init__(self, name: str, rank: str):
        self.name = name
        self.rank = rank
        self.experience = 0.5  # 经验值 0-1
        
    def generate_report(self) -> str:
        """生成报告（子类实现）"""
        return ""
    
    def get_assessment(self) -> str:
        """获取评估（子类实现）"""
        return ""


class NavigationOfficer(NavalStaff):
    """
    航海参谋
    
    职责：
    - 规划舰队航线
    - 管理编队队形
    - 计算航行时间
    - 规避危险海域
    - 执行玩家通过自然语言下达的导航命令
    """
    
    def __init__(self):
        super().__init__("航海参谋", "少校")
        self.current_course = 0  # 当前航向
        self.current_speed = 15  # 当前速度（节）
        self.formation_type = "circular"  # 编队类型
        self.waypoints: List[Tuple[float, float]] = []  # 航路点
        self.advisor = None  # 将在set_game中设置
        
    def set_game(self, game):
        """设置游戏实例（用于命令执行）"""
        from staff.navigation_advisor import FleetCommandAdvisor
        self.advisor = FleetCommandAdvisor(game)
    
    def process_natural_command(self, text: str) -> Dict[str, Any]:
        """
        处理自然语言命令
        
        Args:
            text: 玩家输入的导航相关指令
            
        Returns:
            执行结果
        """
        if not self.advisor:
            return {
                'success': False,
                'message': '导航系统尚未初始化'
            }
        
        return self.advisor.process_command(text)
    
    def plot_course(self, 
                   start: Tuple[float, float],
                   destination: Tuple[float, float],
                   avoid_areas: List[Any] = None) -> Dict[str, Any]:
        """
        规划航线
        
        Args:
            start: 起始坐标 (经度, 纬度)
            destination: 目标坐标
            avoid_areas: 需要避开的区域
            
        Returns:
            航线计划
        """
        # 计算距离和航向
        distance = self._calculate_distance(start, destination)
        bearing = self._calculate_bearing(start, destination)
        
        # 估算航行时间（假设平均速度20节）
        travel_time = distance / 20 * 60  # 分钟
        
        course_plan = {
            'start': start,
            'destination': destination,
            'distance_nm': round(distance, 1),
            'bearing': round(bearing, 1),
            'estimated_time_min': round(travel_time),
            'waypoints': self._generate_waypoints(start, destination, avoid_areas),
            'recommended_speed': 20,
            'fuel_estimate': self._estimate_fuel(distance)
        }
        
        return course_plan
    
    def _calculate_distance(self, 
                           p1: Tuple[float, float], 
                           p2: Tuple[float, float]) -> float:
        """计算两点间距离（海里）"""
        # 简化的距离计算
        lat_diff = p2[1] - p1[1]
        lon_diff = p2[0] - p1[0]
        return math.sqrt(lat_diff**2 + lon_diff**2) * 60  # 转换为海里
    
    def _calculate_bearing(self, 
                          p1: Tuple[float, float], 
                          p2: Tuple[float, float]) -> float:
        """计算航向角度"""
        lat_diff = p2[1] - p1[1]
        lon_diff = p2[0] - p1[0]
        bearing = math.degrees(math.atan2(lon_diff, lat_diff))
        return (bearing + 360) % 360
    
    def _generate_waypoints(self, 
                           start: Tuple[float, float],
                           destination: Tuple[float, float],
                           avoid_areas: List[Any] = None) -> List[Tuple[float, float]]:
        """生成航路点"""
        # 简化的航路点生成（直接航线）
        waypoints = [start]
        
        # 添加中间点
        mid_lat = (start[1] + destination[1]) / 2
        mid_lon = (start[0] + destination[0]) / 2
        waypoints.append((mid_lon, mid_lat))
        
        waypoints.append(destination)
        return waypoints
    
    def _estimate_fuel(self, distance_nm: float) -> float:
        """估算燃油消耗"""
        # 简化计算：每海里消耗
        return distance_nm * 100  # 单位：吨
    
    def set_formation(self, formation_type: str, spacing_nm: float = 2.0):
        """
        设置编队
        
        Args:
            formation_type: 编队类型 ('circular', 'line', 'wedge')
            spacing_nm: 舰间距（海里）
        """
        self.formation_type = formation_type
        
        formations = {
            'circular': "环形防空编队",
            'line': "单纵队",
            'wedge': "楔形编队",
            'screen': "反潜屏护编队"
        }
        
        return {
            'formation': formations.get(formation_type, "未知编队"),
            'spacing': spacing_nm,
            'maneuver_time': 10  # 编队转换时间（分钟）
        }
    
    def generate_report(self) -> str:
        """生成航海报告"""
        return (
            f"【航海报告】\n"
            f"当前航向: {self.current_course}度\n"
            f"当前速度: {self.current_speed}节\n"
            f"编队形式: {self.formation_type}\n"
            f"航线状态: 正常"
        )
    
    def get_execution_step(self, command: str, context: Dict) -> Dict:
        """获取执行步骤"""
        return {
            'action': 'navigation_planning',
            'time': 5,
            'requires': ['chart_room']
        }


class IntelligenceOfficer(NavalStaff):
    """
    情报参谋
    
    职责：
    - 收集和分析情报
    - 评估敌情
    - 管理侦察信息
    - 识别假情报
    """
    
    def __init__(self):
        super().__init__("情报参谋", "中校")
        self.intelligence_database: Dict[str, Any] = {
            'enemy_fleet': {},
            'contacts': [],
            'reports': [],
            'assessments': {}
        }
        self.confidence_threshold = 0.6  # 情报可信度阈值
        self.known_enemy_units = {
            'kido_butai': {
                'name': '机动部队',
                'carriers': ['赤城', '加贺', '苍龙', '飞龙'],
                'estimated_position': None,
                'last_contact': None,
                'confidence': 0.0
            }
        }
        
    def process_contact_report(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理接触报告
        
        Args:
            report: 侦察报告
            
        Returns:
            分析结果
        """
        analysis = {
            'contact_id': report.get('id', 'unknown'),
            'position': report.get('position'),
            'contact_type': report.get('type', 'unknown'),
            'confidence': report.get('confidence', 0.5),
            'assessment': '',
            'recommendation': ''
        }
        
        # 分析接触类型
        contact_type = report.get('type', 'unknown')
        if 'carrier' in contact_type.lower():
            analysis['assessment'] = "发现敌方航母，高优先级目标"
            analysis['recommendation'] = "建议立即组织攻击"
            analysis['priority'] = 5
        elif 'battleship' in contact_type.lower():
            analysis['assessment'] = "发现敌方战列舰"
            analysis['recommendation'] = "建议攻击或监视"
            analysis['priority'] = 3
        elif 'unknown' in contact_type.lower():
            analysis['assessment'] = "目标类型不明，需要进一步侦察"
            analysis['recommendation'] = "建议派遣侦察机确认"
            analysis['priority'] = 2
            
        # 存储到数据库
        self.intelligence_database['contacts'].append({
            **analysis,
            'timestamp': report.get('timestamp')
        })
        
        return analysis
    
    def assess_enemy_strength(self, area: str = "all") -> Dict[str, Any]:
        """
        评估敌方兵力
        
        Args:
            area: 评估区域
            
        Returns:
            评估结果
        """
        assessment = {
            'area': area,
            'enemy_carriers': 0,
            'enemy_battleships': 0,
            'enemy_cruisers': 0,
            'enemy_destroyers': 0,
            'confidence': 0.0,
            'assessment_text': ''
        }
        
        # 基于已知情报评估
        kido_butai = self.known_enemy_units.get('kido_butai', {})
        if kido_butai.get('confidence', 0) > 0.5:
            assessment['enemy_carriers'] = len(kido_butai.get('carriers', []))
            assessment['confidence'] = kido_butai['confidence']
            
        # 生成评估文本
        if assessment['enemy_carriers'] > 0:
            assessment['assessment_text'] = (
                f"确认敌方机动部队在附近海域，"
                f"约{assessment['enemy_carriers']}艘航母"
            )
        else:
            assessment['assessment_text'] = "敌情不明，需要加强侦察"
            
        return assessment
    
    def evaluate_reliability(self, source: str, info_type: str) -> float:
        """
        评估情报来源可靠性
        
        Args:
            source: 情报来源
            info_type: 情报类型
            
        Returns:
            可靠性评分 0-1
        """
        # 不同来源的可靠性基线
        reliability_map = {
            'visual_recon': 0.8,
            'radar': 0.7,
            'submarine': 0.75,
            'signal_intel': 0.6,
            'pilot_report': 0.7,
            'second_hand': 0.4
        }
        
        base_reliability = reliability_map.get(source, 0.5)
        
        # 根据情报类型调整
        if info_type == 'position':
            return base_reliability
        elif info_type == 'strength':
            return base_reliability * 0.8
        elif info_type == 'intention':
            return base_reliability * 0.5
            
        return base_reliability
    
    def generate_report(self) -> str:
        """生成情报报告"""
        enemy = self.assess_enemy_strength()
        
        return (
            f"【情报摘要】\n"
            f"敌方航母: 约{enemy['enemy_carriers']}艘\n"
            f"情报可信度: {enemy['confidence']:.0%}\n"
            f"评估: {enemy['assessment_text']}\n"
            f"建议: 保持警戒，加强侦察"
        )
    
    def get_assessment(self) -> str:
        """获取当前评估"""
        enemy = self.assess_enemy_strength()
        if enemy['confidence'] > 0.6:
            return f"敌情相对明确，机动部队可能在{enemy['confidence']:.0%}可信度下位于附近"
        return "敌情不明，建议谨慎行动"
    
    def get_execution_step(self, command: str, context: Dict) -> Dict:
        """获取执行步骤"""
        return {
            'action': 'intelligence_analysis',
            'time': 3,
            'requires': ['intelligence_center']
        }
