# -*- coding: utf-8 -*-
"""
历史真实导航模块 (Historical Navigation Module)

模拟1942年美国海军航母特遣舰队的真实导航能力：
- 天文导航（主要）
- 无线电测向（有限使用，有暴露风险）
- 航位推测法（DR - Dead Reckoning）
- 海图作业（纸质海图，人工标绘）
- 气象分析（影响航行和航空作业）
"""

import math
import random
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto


class NavigationMethod(Enum):
    """导航方法"""
    CELESTIAL = auto()      # 天文导航（六分仪观测）
    RADIO_DF = auto()       # 无线电测向（有风险）
    DEAD_RECKONING = auto() # 航位推测法
    VISUAL = auto()         # 目视导航（近岸/岛屿）
    RADAR = auto()          # 雷达（1942年有限使用）


class WeatherCondition(Enum):
    """气象条件"""
    CLEAR = auto()          # 晴朗（天文导航理想）
    PARTLY_CLOUDY = auto()  # 多云（影响观测）
    OVERCAST = auto()       # 阴天（无法天文导航）
    RAIN = auto()           # 降雨（能见度低）
    FOG = auto()            # 雾（危险）
    STORM = auto()          # 风暴（危险，无法作业）


@dataclass
class CelestialFix:
    """天文定位结果"""
    timestamp: datetime
    latitude: float         # 纬度
    longitude: float        # 经度
    accuracy_nm: float      # 精度（海里）
    method: str             # 使用的天体（太阳/星星）
    confidence: float       # 置信度
    weather_limited: bool   # 是否受天气限制


@dataclass
class NavigationFix:
    """定位结果"""
    position: Tuple[float, float]  # (经度, 纬度)
    accuracy_nm: float             # 精度（海里）
    method: NavigationMethod       # 使用方法
    timestamp: datetime
    reliability: float             # 可靠性 0-1
    notes: str = ""                # 备注


@dataclass
class SeaState:
    """海况"""
    wave_height_ft: float   # 浪高（英尺）
    wave_direction: int     # 浪向（度）
    wind_speed_kts: int     # 风速（节）
    wind_direction: int     # 风向（度）
    visibility_nm: float    # 能见度（海里）
    condition: WeatherCondition
    
    def get_impact_on_navigation(self) -> Dict[str, float]:
        """获取对航行的影响"""
        impacts = {
            'speed_reduction': 0.0,      # 速度损失
            'fuel_consumption_increase': 1.0,  # 燃油消耗增加
            'seasickness_factor': 0.0,   # 晕船影响
            'deck_operable': True        # 甲板作业是否可行
        }
        
        # 浪高影响
        if self.wave_height_ft > 15:
            impacts['speed_reduction'] = 0.3
            impacts['fuel_consumption_increase'] = 1.3
            impacts['seasickness_factor'] = 0.8
            impacts['deck_operable'] = False
        elif self.wave_height_ft > 10:
            impacts['speed_reduction'] = 0.15
            impacts['fuel_consumption_increase'] = 1.15
            impacts['seasickness_factor'] = 0.5
            impacts['deck_operable'] = self.wind_speed_kts < 25
        elif self.wave_height_ft > 6:
            impacts['speed_reduction'] = 0.05
            impacts['fuel_consumption_increase'] = 1.05
            impacts['seasickness_factor'] = 0.2
        
        # 天气影响
        if self.condition == WeatherCondition.STORM:
            impacts['deck_operable'] = False
            impacts['speed_reduction'] = max(impacts['speed_reduction'], 0.5)
        
        return impacts
    
    def get_celestial_navigation_quality(self) -> str:
        """获取天文导航条件质量"""
        if self.condition in [WeatherCondition.CLEAR, WeatherCondition.PARTLY_CLOUDY]:
            if self.wind_speed_kts < 20:
                return "excellent"
            return "good"
        elif self.condition == WeatherCondition.OVERCAST:
            return "impossible"
        elif self.condition in [WeatherCondition.RAIN, WeatherCondition.FOG]:
            return "impossible"
        return "poor"


class HistoricalNavigationSystem:
    """
    历史真实导航系统
    
    模拟1942年约克城号航母特遣舰队的导航能力。
    """
    
    def __init__(self, game):
        self.game = game
        
        # 导航历史（用于航位推测法）
        self.navigation_log: List[NavigationFix] = []
        self.dr_position: Optional[Tuple[float, float]] = None  # 航位推测位置
        self.dr_accuracy_nm: float = 5.0  # 航位推测初始精度
        
        # 天文导航记录
        self.celestial_fixes: List[CelestialFix] = []
        self.last_celestial_fix: Optional[CelestialFix] = None
        
        # 导航误差（模拟人为误差和设备限制）
        self.compass_error: float = random.uniform(-2, 2)  # 罗经误差（度）
        self.log_error: float = random.uniform(0.95, 1.05)  # 计程仪误差
        
        # 当前海况
        self.current_sea_state: Optional[SeaState] = None
        self._update_sea_state()
    
    def _update_sea_state(self):
        """更新海况（随机变化）"""
        # 基于游戏地图的天气
        if hasattr(self.game, 'map') and hasattr(self.game.map, 'weather'):
            weather = self.game.map.weather
            
            # 转换天气条件
            cloud_cover = weather.get('cloud_cover', 0.3)
            wind_speed = weather.get('wind_speed', 15)
            
            if cloud_cover < 0.2:
                condition = WeatherCondition.CLEAR
            elif cloud_cover < 0.5:
                condition = WeatherCondition.PARTLY_CLOUDY
            elif cloud_cover < 0.8:
                condition = WeatherCondition.OVERCAST
            else:
                condition = WeatherCondition.RAIN
            
            # 计算浪高（基于风速，简化模型）
            wave_height = max(2, wind_speed * 0.3 + random.uniform(-1, 1))
            
            self.current_sea_state = SeaState(
                wave_height_ft=wave_height,
                wave_direction=weather.get('wind_direction', 90) + random.randint(-30, 30),
                wind_speed_kts=wind_speed,
                wind_direction=weather.get('wind_direction', 90),
                visibility_nm=weather.get('visibility', 10),
                condition=condition
            )
    
    def attempt_celestial_fix(self, officer_skill: float = 0.8) -> Optional[CelestialFix]:
        """
        尝试天文定位
        
        1942年标准做法：
        - 白天使用太阳观测（每2-4小时一次）
        - 黎明/黄昏使用星星观测（最准确）
        - 需要晴朗天气
        - 受舰船摇摆影响（海况）
        
        Args:
            officer_skill: 导航军官技能（0-1）
            
        Returns:
            定位结果，如果天气不允许则返回None
        """
        self._update_sea_state()
        
        if not self.current_sea_state:
            return None
        
        # 检查天气条件
        nav_quality = self.current_sea_state.get_celestial_navigation_quality()
        if nav_quality == "impossible":
            return None
        
        # 获取当前时间（判断是白天还是黄昏观测）
        game_time = self.game.game_clock.current_time
        hour = game_time.hour
        
        # 黄昏观测（最准确）vs 白天观测
        if 5 <= hour <= 7 or 17 <= hour <= 19:
            base_accuracy = 2.0  # 黄昏星星观测，2海里精度
            method = "黄昏星象观测"
        elif 7 < hour < 17:
            base_accuracy = 5.0  # 白天太阳观测，5海里精度
            method = "太阳观测"
        else:
            base_accuracy = 8.0  # 夜间，精度较差
            method = "夜间星象"
        
        # 海况影响精度
        if self.current_sea_state.wave_height_ft > 10:
            base_accuracy *= 1.5
        elif self.current_sea_state.wave_height_ft > 6:
            base_accuracy *= 1.2
        
        # 军官技能影响
        accuracy = base_accuracy * (1.5 - officer_skill)  # 技能越高，误差越小
        
        # 获取真实位置（模拟观测）
        true_pos = self._get_true_position()
        if not true_pos:
            return None
        
        # 添加观测误差
        error_lat = random.gauss(0, accuracy / 60)  # 转换为度
        error_lon = random.gauss(0, accuracy / 60 / math.cos(math.radians(true_pos[1])))
        
        fix = CelestialFix(
            timestamp=game_time,
            latitude=true_pos[1] + error_lat,
            longitude=true_pos[0] + error_lon,
            accuracy_nm=accuracy,
            method=method,
            confidence=max(0.5, officer_skill - accuracy/20),
            weather_limited=nav_quality == "poor"
        )
        
        self.celestial_fixes.append(fix)
        self.last_celestial_fix = fix
        
        # 更新航位推测基准
        self.dr_position = (fix.longitude, fix.latitude)
        self.dr_accuracy_nm = accuracy
        
        return fix
    
    def update_dead_reckoning(self, minutes: int):
        """
        更新航位推测（DR）
        
        1942年标准做法：
        - 每15-30分钟更新一次
        - 基于航向、速度、时间计算
        - 考虑海流、风压差
        - 精度随时间降低
        
        Args:
            minutes: 经过的分钟数
        """
        if not hasattr(self.game, 'player_fleet'):
            return
        
        fleet = self.game.player_fleet
        
        # 获取当前DR位置或使用真实位置初始化
        if self.dr_position is None:
            self.dr_position = self._get_true_position()
            if self.dr_position is None:
                return
        
        # 计算移动距离（海里）
        hours = minutes / 60
        distance_nm = fleet.speed * hours * self.log_error  # 考虑计程仪误差
        
        # 计算移动方向（考虑罗经误差）
        true_course = (fleet.heading + self.compass_error) % 360
        
        # 考虑风压差（简化模型）
        if self.current_sea_state:
            wind_effect = self._calculate_wind_leeway(true_course)
            true_course = (true_course + wind_effect) % 360
        
        # 计算新位置
        new_pos = self._move_position(self.dr_position, distance_nm, true_course)
        self.dr_position = new_pos
        
        # 精度随时间降低（DR漂移）
        drift_rate = 0.1  # 每分钟漂移0.1海里
        if self.current_sea_state and self.current_sea_state.wave_height_ft > 8:
            drift_rate = 0.2  # 恶劣海况漂移更快
        
        self.dr_accuracy_nm += drift_rate * minutes
        
        # 记录
        self.navigation_log.append(NavigationFix(
            position=new_pos,
            accuracy_nm=self.dr_accuracy_nm,
            method=NavigationMethod.DEAD_RECKONING,
            timestamp=self.game.game_clock.current_time,
            reliability=max(0.3, 1 - self.dr_accuracy_nm / 50),
            notes=f"DR更新，航向{true_course:.0f}度，距离{distance_nm:.1f}海里"
        ))
    
    def attempt_radio_direction_finding(self, target_bearing: int) -> Optional[NavigationFix]:
        """
        尝试无线电测向
        
        1942年限制：
        - 使用无线电会暴露位置（被敌方DF定位）
        - 只有在紧急情况下使用
        - 精度约10-20海里
        
        Args:
            target_bearing: 目标相对于我方的方位
            
        Returns:
            定位结果（使用会增加被发现风险）
        """
        # 增加被敌方发现的风险
        if hasattr(self.game, 'combat') and hasattr(self.game.combat, 'enemy_ai'):
            self.game.combat.enemy_ai.intel_confidence = min(
                1.0, 
                self.game.combat.enemy_ai.intel_confidence + 0.1
            )
        
        # 模拟无线电DF精度
        accuracy = random.uniform(10, 20)
        
        # 无线电警告
        if hasattr(self.game, 'pending_messages'):
            self.game.pending_messages.append(
                "⚠️ 警告：使用无线电测向可能暴露我方位！"
            )
        
        return NavigationFix(
            position=self.dr_position or self._get_true_position(),
            accuracy_nm=accuracy,
            method=NavigationMethod.RADIO_DF,
            timestamp=self.game.game_clock.current_time,
            reliability=0.6,
            notes="无线电测向，有暴露风险"
        )
    
    def get_current_position_estimate(self) -> Dict[str, Any]:
        """
        获取当前位置估算
        
        返回最可靠的位置信息（基于所有可用方法）
        """
        estimates = []
        
        # 1. 天文定位（最可靠，但有条件限制）
        if self.last_celestial_fix:
            time_diff = (self.game.game_clock.current_time - self.last_celestial_fix.timestamp).total_seconds() / 60
            if time_diff < 120:  # 2小时内
                estimates.append({
                    'source': '天文定位',
                    'position': (self.last_celestial_fix.longitude, self.last_celestial_fix.latitude),
                    'accuracy': self.last_celestial_fix.accuracy_nm + time_diff * 0.1,  # 随时间降低
                    'reliability': self.last_celestial_fix.confidence * max(0.5, 1 - time_diff/120),
                    'time': self.last_celestial_fix.timestamp.strftime('%H:%M'),
                    'method': self.last_celestial_fix.method
                })
        
        # 2. 航位推测
        if self.dr_position:
            estimates.append({
                'source': '航位推测',
                'position': self.dr_position,
                'accuracy': self.dr_accuracy_nm,
                'reliability': max(0.3, 1 - self.dr_accuracy_nm / 100),
                'time': '当前',
                'method': 'DR'
            })
        
        # 3. 海图位置（游戏引擎真实位置，玩家不应该直接知道）
        # 只在非常准确的情况下作为参考
        
        if not estimates:
            return {
                'status': 'unknown',
                'message': '位置未知 - 需要进行天文定位',
                'recommendation': '建议进行太阳或星象观测'
            }
        
        # 选择最可靠的估算
        best = max(estimates, key=lambda x: x['reliability'])
        
        return {
            'status': 'estimated',
            'position': best['position'],
            'accuracy_nm': best['accuracy'],
            'reliability': best['reliability'],
            'source': best['source'],
            'method': best['method'],
            'time': best['time'],
            'all_estimates': estimates
        }
    
    def get_navigation_assessment(self) -> str:
        """获取导航评估报告"""
        pos = self.get_current_position_estimate()
        sea = self.current_sea_state
        
        lines = [
            "【导航评估报告】",
            "",
            f"时间: {self.game.game_clock.get_formatted_time()}",
        ]
        
        if pos['status'] == 'estimated':
            lines.extend([
                f"估算位置: {self._format_position(pos['position'])}",
                f"定位方法: {pos['source']} ({pos['method']})",
                f"精度: ±{pos['accuracy_nm']:.1f}海里",
                f"可靠性: {pos['reliability']*100:.0f}%",
                f"最后更新: {pos['time']}",
            ])
            
            # 如果有多个估算，显示差异
            if len(pos.get('all_estimates', [])) > 1:
                lines.append("")
                lines.append("其他估算:")
                for est in pos['all_estimates'][1:]:
                    lines.append(f"  - {est['source']}: ±{est['accuracy']:.1f}海里")
        else:
            lines.append("⚠️ 当前位置未知")
            lines.append(pos.get('recommendation', ''))
        
        if sea:
            lines.extend([
                "",
                "【海况】",
                f"浪高: {sea.wave_height_ft:.1f}英尺",
                f"风速: {sea.wind_speed_kts}节（来自{sea.wind_direction}°）",
                f"能见度: {sea.visibility_nm:.1f}海里",
                f"天气: {sea.condition.name}",
            ])
            
            # 天文导航条件
            celestial_quality = sea.get_celestial_navigation_quality()
            if celestial_quality == "excellent":
                lines.append("✅ 天文导航条件理想")
            elif celestial_quality == "good":
                lines.append("⚠️ 天文导航条件一般（受摇摆影响）")
            elif celestial_quality == "impossible":
                lines.append("❌ 无法进行天文导航（天气恶劣）")
        
        # 导航建议
        lines.extend([
            "",
            "【导航官建议】",
        ])
        
        if pos['status'] == 'estimated' and pos['accuracy_nm'] > 10:
            lines.append("建议尽快进行天文定位，当前DR误差较大")
        
        if sea and sea.wave_height_ft > 12:
            lines.append("⚠️ 恶劣海况，建议降低航速以减少摇摆")
        
        if not self.last_celestial_fix:
            lines.append("建议立即进行太阳观测以确定准确位置")
        
        return "\n".join(lines)
    
    def _get_true_position(self) -> Optional[Tuple[float, float]]:
        """获取真实位置（游戏引擎）"""
        if hasattr(self.game, 'map'):
            pos = self.game.map.get_unit_position('TF17')
            if pos:
                return (pos.x, pos.y)
        return None
    
    def _calculate_wind_leeway(self, course: int) -> float:
        """计算风压差（简化）"""
        if not self.current_sea_state:
            return 0
        
        # 风与航向的夹角
        wind_angle = abs(course - self.current_sea_state.wind_direction)
        
        # 简化模型：横风产生最大漂移
        if 60 < wind_angle < 120:
            return random.uniform(-5, 5)
        return random.uniform(-2, 2)
    
    def _move_position(self, pos: Tuple[float, float], distance_nm: float, course: int) -> Tuple[float, float]:
        """计算移动后的位置"""
        # 1海里约等于1/60度
        rad = math.radians(course)
        dx = distance_nm * math.sin(rad) / 60
        dy = distance_nm * math.cos(rad) / 60
        
        return (pos[0] + dx, pos[1] + dy)
    
    def _format_position(self, pos: Tuple[float, float]) -> str:
        """格式化坐标显示"""
        lon, lat = pos
        
        # 转换为度分格式（航海标准）
        lat_deg = int(abs(lat))
        lat_min = (abs(lat) - lat_deg) * 60
        lat_dir = 'N' if lat >= 0 else 'S'
        
        lon_deg = int(abs(lon))
        lon_min = (abs(lon) - lon_deg) * 60
        lon_dir = 'E' if lon >= 0 else 'W'
        
        return f"{lat_deg}°{lat_min:.1f}'{lat_dir}, {lon_deg}°{lon_min:.1f}'{lon_dir}"
