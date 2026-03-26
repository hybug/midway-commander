# -*- coding: utf-8 -*-
"""
中队类 (Squadron Class)

管理一个飞行中队的飞机。
"""

from enum import Enum, auto
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from .plane import Plane, PlaneType, PlaneStatus


class SquadronType(Enum):
    """中队类型枚举"""
    BOMBER = auto()     # 轰炸机中队
    TORPEDO = auto()    # 鱼雷机中队
    FIGHTER = auto()    # 战斗机中队
    COMPOSITE = auto()  # 混合中队


@dataclass
class Squadron:
    """
    飞行中队类
    
    管理一组飞机
    """
    id: str
    name: str
    squadron_type: SquadronType
    base_carrier: str  # 所属航母
    
    planes: List[Plane] = field(default_factory=list)
    commander: str = ""
    
    # 状态
    is_active: bool = True
    current_mission: Optional[str] = None
    
    def __post_init__(self):
        """初始化后如果没有飞机则创建默认飞机"""
        if not self.planes:
            self._create_default_planes()
            
    def _create_default_planes(self):
        """创建默认飞机"""
        plane_counts = {
            SquadronType.BOMBER: (PlaneType.SBD, 18),
            SquadronType.TORPEDO: (PlaneType.TBD, 12),
            SquadronType.FIGHTER: (PlaneType.F4F, 18),
            SquadronType.COMPOSITE: None
        }
        
        config = plane_counts.get(self.squadron_type)
        if config:
            plane_type, count = config
            for i in range(count):
                plane = Plane(
                    id=f"{self.id}-{i+1:02d}",
                    type=plane_type,
                    squadron=self.name,
                    pilot_name=f"Pilot-{self.id}-{i+1}"
                )
                self.planes.append(plane)
                
    def get_ready_planes(self) -> List[Plane]:
        """
        获取待命的飞机
        
        Returns:
            待命飞机列表
        """
        return [p for p in self.planes if p.status == PlaneStatus.READY]
        
    def get_airborne_planes(self) -> List[Plane]:
        """
        获取空中的飞机
        
        Returns:
            空中飞机列表
        """
        return [p for p in self.planes if p.status == PlaneStatus.AIRBORNE]
        
    def get_available_for_mission(self) -> List[Plane]:
        """
        获取可执行任务的飞机
        
        Returns:
            可用飞机列表
        """
        return [
            p for p in self.planes 
            if p.status in [PlaneStatus.READY, PlaneStatus.SPOTTED]
            and p.fuel_percent >= 80
            and p.damage_percent < 20
        ]
        
    def launch_squadron(self, count: Optional[int] = None) -> List[Plane]:
        """
        起飞整个中队或部分飞机
        
        Args:
            count: 起飞数量，None表示全部可用
            
        Returns:
            成功起飞的飞机列表
        """
        ready = self.get_ready_planes()
        
        if count is None:
            to_launch = ready
        else:
            to_launch = ready[:count]
            
        launched = []
        for plane in to_launch:
            if plane.launch():
                launched.append(plane)
                
        return launched
        
    def recover_squadron(self) -> List[Plane]:
        """
        回收中队飞机
        
        Returns:
            成功降落的飞机列表
        """
        returning = [p for p in self.planes if p.status == PlaneStatus.RETURNING]
        
        landed = []
        for plane in returning:
            if plane.land():
                landed.append(plane)
                # 降落后需要加油装弹
                plane.fuel_percent = 100
                plane.ammo_percent = 100
                
        return landed
        
    def get_status(self) -> Dict[str, Any]:
        """
        获取中队状态
        
        Returns:
            状态字典
        """
        status_counts = {}
        for status in PlaneStatus:
            count = len([p for p in self.planes if p.status == status])
            if count > 0:
                status_counts[status.name] = count
                
        return {
            'id': self.id,
            'name': self.name,
            'type': self.squadron_type.name,
            'carrier': self.base_carrier,
            'total_planes': len(self.planes),
            'ready': len(self.get_ready_planes()),
            'airborne': len(self.get_airborne_planes()),
            'status_breakdown': status_counts,
            'active': self.is_active
        }
        
    def get_casualties(self) -> Dict[str, int]:
        """
        获取伤亡统计
        
        Returns:
            伤亡统计
        """
        return {
            'destroyed': len([p for p in self.planes if p.status == PlaneStatus.DESTROYED]),
            'damaged': len([p for p in self.planes if p.status == PlaneStatus.DAMAGED]),
            'total_losses': len([p for p in self.planes if p.status == PlaneStatus.DESTROYED])
        }
        
    def replenish(self, count: int):
        """
        补充飞机
        
        Args:
            count: 补充数量
        """
        # 补充损失的飞机
        destroyed = [p for p in self.planes if p.status == PlaneStatus.DESTROYED]
        
        for i, plane in enumerate(destroyed[:count]):
            # 创建新飞机替换
            new_plane = Plane(
                id=f"{self.id}-R{i+1:02d}",
                type=plane.type,
                squadron=self.name,
                pilot_name=f"Pilot-R-{self.id}-{i+1}"
            )
            self.planes.append(new_plane)
            
    def __str__(self) -> str:
        status = self.get_status()
        return f"{self.name} ({status['ready']}/{status['total_planes']} 可用)"
