# -*- coding: utf-8 -*-
"""
地图系统 (Map System)

管理游戏世界的地理信息和单位位置。
中途岛战役发生在太平洋中部，以中途岛为中心。
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum, auto
from datetime import datetime


class TerrainType(Enum):
    """地形类型"""
    OCEAN = auto()      # 海洋
    SHALLOW = auto()    # 浅海
    REEF = auto()       # 珊瑚礁
    LAND = auto()       # 陆地
    BASE = auto()       # 基地


@dataclass
class MapCoordinate:
    """地图坐标"""
    x: float  # 经度 (度)
    y: float  # 纬度 (度)
    
    def distance_to(self, other: 'MapCoordinate') -> float:
        """计算到另一个坐标的距离（海里）"""
        # 简化的距离计算（假设1度约60海里）
        dx = (other.x - self.x) * 60 * math.cos(math.radians(self.y))
        dy = (other.y - self.y) * 60
        return math.sqrt(dx * dx + dy * dy)
    
    def bearing_to(self, other: 'MapCoordinate') -> int:
        """计算到另一个坐标的方向（度，0-360）"""
        dx = (other.x - self.x) * 60 * math.cos(math.radians(self.y))
        dy = (other.y - self.y) * 60
        angle = math.degrees(math.atan2(dx, dy))
        return int((angle + 360) % 360)
    
    def move(self, distance_nautical: float, heading: int) -> 'MapCoordinate':
        """
        向指定方向移动指定距离
        
        Args:
            distance_nautical: 距离（海里）
            heading: 方向（度）
            
        Returns:
            新坐标
        """
        rad = math.radians(heading)
        # 1海里约等于1/60度
        dx = distance_nautical * math.sin(rad) / 60
        dy = distance_nautical * math.cos(rad) / 60
        
        return MapCoordinate(
            x=self.x + dx,
            y=self.y + dy
        )
    
    def to_grid(self, grid_size: float = 10.0) -> Tuple[int, int]:
        """
        转换为网格坐标
        
        Args:
            grid_size: 网格大小（海里）
            
        Returns:
            网格坐标 (grid_x, grid_y)
        """
        grid_x = int(self.x * 60 / grid_size)
        grid_y = int(self.y * 60 / grid_size)
        return (grid_x, grid_y)


@dataclass
class MapObject:
    """地图对象基类"""
    id: str
    name: str
    position: MapCoordinate
    
    # 可视属性
    visible: bool = True
    discovered_by: List[str] = field(default_factory=list)
    
    def get_position(self) -> MapCoordinate:
        """获取位置"""
        return self.position
    
    def is_visible_to(self, faction: str) -> bool:
        """检查对某阵营是否可见"""
        return self.visible or faction in self.discovered_by


@dataclass
class Waypoint:
    """航路点"""
    name: str
    position: MapCoordinate
    description: str = ""


class TacticalMap:
    """
    战术地图
    
    管理中途岛战役区域的地图信息。
    地图中心：中途岛（约28.2°N, 177.4°W）
    作战范围：以中途岛为中心，半径约200海里的区域
    """
    
    # 地图边界（经纬度）
    MIN_LAT = 26.0   # 最南
    MAX_LAT = 30.0   # 最北
    MIN_LON = -179.0 # 最东
    MAX_LON = -175.0 # 最西
    
    # 关键地点
    KEY_LOCATIONS = {
        'midway': ('中途岛', 28.2, -177.4),
        'kure_atoll': ('库雷环礁', 28.4, -178.3),
        'pearl_harbor': ('珍珠港', 21.3, -157.8),
    }
    
    def __init__(self):
        """初始化地图"""
        # 地图对象
        self.objects: Dict[str, MapObject] = {}
        
        # 航路点
        self.waypoints: Dict[str, Waypoint] = {}
        
        # 单位位置 {unit_id: MapCoordinate}
        self.unit_positions: Dict[str, MapCoordinate] = {}
        
        # 移动轨迹 {unit_id: [(time, position), ...]}
        self.unit_tracks: Dict[str, List[Tuple[datetime, MapCoordinate]]] = {}
        
        # 初始化关键地点
        self._init_waypoints()
        
        # 天气系统
        self.weather = {
            'visibility': 10.0,  # 能见度（海里）
            'cloud_cover': 0.3,  # 云量（0-1）
            'wind_speed': 15,    # 风速（节）
            'wind_direction': 90, # 风向（度）
            'sea_state': 2       # 海况（0-9）
        }
        
    def _init_waypoints(self):
        """初始化航路点"""
        # 中途岛
        self.waypoints['midway'] = Waypoint(
            name='中途岛',
            position=MapCoordinate(-177.4, 28.2),
            description='美军中途岛基地，战役核心区域'
        )
        
        # 搜索扇区中心点（以中途岛为原点，200海里为半径）
        for i, angle in enumerate(range(0, 360, 30)):
            rad = math.radians(angle)
            # 200海里处
            x = -177.4 + (200/60) * math.sin(rad) / math.cos(math.radians(28.2))
            y = 28.2 + (200/60) * math.cos(rad)
            
            directions = ['北', '北北东', '东北', '东东北', '东', '东东南', 
                         '东南', '南南东', '南', '南南西', '西南', '西西南']
            
            self.waypoints[f'sector_{i}'] = Waypoint(
                name=f'{directions[i]}扇区',
                position=MapCoordinate(x, y),
                description=f'第{i+1}搜索扇区中心（{angle}度方向）'
            )
    
    def add_unit(self, unit_id: str, position: MapCoordinate, track_history: bool = True):
        """
        添加单位到地图
        
        Args:
            unit_id: 单位ID
            position: 初始位置
            track_history: 是否记录轨迹
        """
        self.unit_positions[unit_id] = position
        
        if track_history:
            self.unit_tracks[unit_id] = [(datetime.now(), position)]
    
    def move_unit(self, unit_id: str, new_position: MapCoordinate, timestamp: Optional[datetime] = None):
        """
        移动单位
        
        Args:
            unit_id: 单位ID
            new_position: 新位置
            timestamp: 时间戳（默认当前时间）
        """
        if unit_id not in self.unit_positions:
            return
            
        self.unit_positions[unit_id] = new_position
        
        if unit_id in self.unit_tracks:
            ts = timestamp or datetime.now()
            self.unit_tracks[unit_id].append((ts, new_position))
    
    def get_unit_position(self, unit_id: str) -> Optional[MapCoordinate]:
        """获取单位位置"""
        return self.unit_positions.get(unit_id)
    
    def get_distance(self, unit1_id: str, unit2_id: str) -> Optional[float]:
        """
        获取两个单位之间的距离
        
        Returns:
            距离（海里），如果单位不存在则返回None
        """
        pos1 = self.unit_positions.get(unit1_id)
        pos2 = self.unit_positions.get(unit2_id)
        
        if not pos1 or not pos2:
            return None
            
        return pos1.distance_to(pos2)
    
    def get_units_in_range(self, center: MapCoordinate, range_nautical: float) -> List[str]:
        """
        获取范围内的所有单位
        
        Args:
            center: 中心点
            range_nautical: 范围（海里）
            
        Returns:
            单位ID列表
        """
        result = []
        for unit_id, position in self.unit_positions.items():
            if center.distance_to(position) <= range_nautical:
                result.append(unit_id)
        return result
    
    def get_detection_chance(self, observer: MapCoordinate, target: MapCoordinate,
                            observer_altitude: int = 0) -> float:
        """
        计算探测概率
        
        Args:
            observer: 观察者位置
            target: 目标位置
            observer_altitude: 观察者高度（英尺）
            
        Returns:
            探测概率（0-1）
        """
        distance = observer.distance_to(target)
        
        # 基础探测范围
        base_range = self.weather['visibility']
        
        # 高度增加探测范围（简化公式）
        if observer_altitude > 0:
            altitude_bonus = math.sqrt(observer_altitude) * 1.5
            base_range += altitude_bonus
        
        # 天气影响
        weather_factor = 1.0 - self.weather['cloud_cover'] * 0.5
        
        # 距离影响
        if distance > base_range:
            return 0.0
        
        detection = (1.0 - distance / base_range) * weather_factor
        return max(0.0, min(1.0, detection))
    
    def update_weather(self):
        """更新天气（随机变化）"""
        import random
        
        # 云量变化
        self.weather['cloud_cover'] += random.uniform(-0.1, 0.1)
        self.weather['cloud_cover'] = max(0.0, min(1.0, self.weather['cloud_cover']))
        
        # 能见度根据云量调整
        self.weather['visibility'] = 15.0 * (1.0 - self.weather['cloud_cover'] * 0.7)
        
        # 风速小幅变化
        self.weather['wind_speed'] += random.uniform(-2, 2)
        self.weather['wind_speed'] = max(5, min(35, self.weather['wind_speed']))
    
    def get_sector_description(self, position: MapCoordinate) -> str:
        """
        获取位置的扇区描述
        
        Args:
            position: 位置
            
        Returns:
            描述字符串
        """
        midway = self.waypoints['midway'].position
        distance = position.distance_to(midway)
        bearing = midway.bearing_to(position)
        
        # 方向描述
        directions = ['北', '北北东', '东北', '东东北', '东', '东东南',
                     '东南', '南南东', '南', '南南西', '西南', '西西南']
        dir_idx = round(bearing / 30) % 12
        direction = directions[dir_idx]
        
        return f"中途岛{direction}方向约{distance:.0f}海里处"
    
    def get_fleet_relative_position(self, fleet_id: str, reference_id: str) -> Dict[str, Any]:
        """
        获取舰队相对于参考点的位置
        
        Args:
            fleet_id: 舰队ID
            reference_id: 参考点ID（或'midway'）
            
        Returns:
            相对位置信息
        """
        fleet_pos = self.unit_positions.get(fleet_id)
        
        if reference_id == 'midway':
            ref_pos = self.waypoints['midway'].position
        else:
            ref_pos = self.unit_positions.get(reference_id)
        
        if not fleet_pos or not ref_pos:
            return {'error': '位置信息不可用'}
        
        distance = ref_pos.distance_to(fleet_pos)
        bearing = ref_pos.bearing_to(fleet_pos)
        
        return {
            'distance': round(distance, 1),
            'bearing': bearing,
            'description': self.get_sector_description(fleet_pos)
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（用于序列化）"""
        return {
            'boundaries': {
                'lat': [self.MIN_LAT, self.MAX_LAT],
                'lon': [self.MIN_LON, self.MAX_LON]
            },
            'waypoints': {
                k: {'name': v.name, 'x': v.position.x, 'y': v.position.y}
                for k, v in self.waypoints.items()
            },
            'unit_positions': {
                k: {'x': v.x, 'y': v.y}
                for k, v in self.unit_positions.items()
            },
            'weather': self.weather
        }
