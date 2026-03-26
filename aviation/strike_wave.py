# -*- coding: utf-8 -*-
"""
攻击波次类 (Strike Wave Class)

管理一次攻击波次的组织和执行。
"""

from enum import Enum, auto
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .plane import Plane, PlaneType, PlaneStatus
from .squadron import Squadron


class WaveStatus(Enum):
    """波次状态枚举"""
    PLANNING = auto()       # 计划阶段
    SPOTTING = auto()       # 飞机调度
    LAUNCHING = auto()      # 正在起飞
    ASSEMBLY = auto()       # 集结中
    IN_TRANSIT = auto()     # 飞行途中
    ATTACKING = auto()      # 攻击中
    RETURNING = auto()      # 返航中
    RECOVERING = auto()     # 回收中
    COMPLETED = auto()      # 完成
    ABORTED = auto()        # 中止


class TargetType(Enum):
    """目标类型枚举"""
    CARRIER = auto()        # 航母
    BATTLESHIP = auto()     # 战列舰
    CRUISER = auto()        # 巡洋舰
    DESTROYER = auto()      # 驱逐舰
    TRANSPORT = auto()      # 运输船
    LAND_BASE = auto()      # 陆地基地
    UNKNOWN = auto()        # 未知


@dataclass
class StrikeWave:
    """
    攻击波次类
    
    管理一次完整的攻击行动
    """
    id: str
    name: str
    launch_time: datetime
    
    # 组成
    squadrons: List[Squadron] = field(default_factory=list)
    planes: List[Plane] = field(default_factory=list)
    
    # 目标
    target_position: Optional[tuple] = None
    target_type: TargetType = TargetType.UNKNOWN
    target_description: str = ""
    
    # 状态
    status: WaveStatus = WaveStatus.PLANNING
    
    # 配置
    assembly_altitude: int = 15000  # 集结高度（英尺）
    attack_altitude: int = 12000    # 攻击高度
    approach_direction: str = "up_sun"  # 接敌方向
    escort_plan: str = "full"       # 护航计划
    
    # 统计
    planes_launched: int = 0
    planes_lost: int = 0
    planes_damaged: int = 0
    hits_claimed: int = 0
    
    def __post_init__(self):
        """初始化后收集所有飞机"""
        self._collect_planes()
        
    def _collect_planes(self):
        """从中队收集飞机"""
        for squadron in self.squadrons:
            self.planes.extend(squadron.planes)
            
    def add_squadron(self, squadron: Squadron):
        """
        添加中队到波次
        
        Args:
            squadron: 要添加的中队
        """
        self.squadrons.append(squadron)
        self.planes.extend(squadron.planes)
        
    def get_plane_breakdown(self) -> Dict[str, int]:
        """
        获取飞机构成
        
        Returns:
            各类型飞机数量
        """
        breakdown = {'SBD': 0, 'TBD': 0, 'F4F': 0}
        
        for plane in self.planes:
            if plane.type == PlaneType.SBD:
                breakdown['SBD'] += 1
            elif plane.type == PlaneType.TBD:
                breakdown['TBD'] += 1
            elif plane.type == PlaneType.F4F:
                breakdown['F4F'] += 1
                
        return breakdown
        
    def get_ready_count(self) -> int:
        """
        获取就绪飞机数量
        
        Returns:
            就绪飞机数
        """
        return len([p for p in self.planes if p.status == PlaneStatus.READY])
        
    def launch(self) -> Dict[str, Any]:
        """
        执行起飞
        
        Returns:
            起飞结果
        """
        if self.status not in [WaveStatus.PLANNING, WaveStatus.SPOTTING]:
            return {'success': False, 'error': '波次状态不允许起飞'}
            
        self.status = WaveStatus.LAUNCHING
        
        launched = 0
        failed = 0
        
        # 按类型顺序起飞：战斗机先起飞
        launch_order = [PlaneType.F4F, PlaneType.SBD, PlaneType.TBD]
        
        for plane_type in launch_order:
            type_planes = [p for p in self.planes if p.type == plane_type]
            for plane in type_planes:
                if plane.launch():
                    launched += 1
                else:
                    failed += 1
                    
        self.planes_launched = launched
        
        if launched > 0:
            self.status = WaveStatus.ASSEMBLY
            
        return {
            'success': launched > 0,
            'launched': launched,
            'failed': failed,
            'next_phase': 'assembly'
        }
        
    def begin_attack(self) -> Dict[str, Any]:
        """
        开始攻击
        
        Returns:
            攻击结果
        """
        if self.status != WaveStatus.IN_TRANSIT:
            return {'success': False, 'error': '波次不在飞行途中'}
            
        self.status = WaveStatus.ATTACKING
        
        # 模拟攻击结果
        attack_result = self._simulate_attack()
        
        return attack_result
        
    def _simulate_attack(self) -> Dict[str, Any]:
        """
        模拟攻击过程
        
        Returns:
            攻击结果
        """
        # 获取各类型飞机
        bombers = [p for p in self.planes if p.type == PlaneType.SBD and p.status == PlaneStatus.AIRBORNE]
        torpedo_planes = [p for p in self.planes if p.type == PlaneType.TBD and p.status == PlaneStatus.AIRBORNE]
        fighters = [p for p in self.planes if p.type == PlaneType.F4F and p.status == PlaneStatus.AIRBORNE]
        
        # 模拟损失（简化）
        import random
        
        # 鱼雷机损失率最高
        torpedo_losses = int(len(torpedo_planes) * random.uniform(0.3, 0.6))
        bomber_losses = int(len(bombers) * random.uniform(0.1, 0.3))
        fighter_losses = int(len(fighters) * random.uniform(0.05, 0.15))
        
        # 应用损失
        for plane in torpedo_planes[:torpedo_losses]:
            plane.status = PlaneStatus.DESTROYED
        for plane in bombers[:bomber_losses]:
            plane.status = PlaneStatus.DESTROYED
        for plane in fighters[:fighter_losses]:
            plane.status = PlaneStatus.DESTROYED
            
        # 模拟命中
        hits = int(len(bombers) * random.uniform(0.05, 0.15))
        
        self.planes_lost = torpedo_losses + bomber_losses + fighter_losses
        self.hits_claimed = hits
        
        # 剩余飞机返航
        for plane in self.planes:
            if plane.status == PlaneStatus.AIRBORNE:
                plane.status = PlaneStatus.RETURNING
                
        self.status = WaveStatus.RETURNING
        
        return {
            'success': hits > 0,
            'hits': hits,
            'losses': self.planes_lost,
            'bombers_attacked': len(bombers),
            'torpedo_attacked': len(torpedo_planes)
        }
        
    def recover(self) -> Dict[str, Any]:
        """
        回收飞机
        
        Returns:
            回收结果
        """
        self.status = WaveStatus.RECOVERING
        
        returning = [p for p in self.planes if p.status == PlaneStatus.RETURNING]
        landed = 0
        crashed = 0
        
        for plane in returning:
            if plane.land():
                landed += 1
                # 恢复状态
                plane.fuel_percent = 100
                plane.ammo_percent = 100
            else:
                crashed += 1
                
        self.status = WaveStatus.COMPLETED
        
        return {
            'success': True,
            'landed': landed,
            'crashed': crashed,
            'total_losses': self.planes_lost + crashed
        }
        
    def abort(self):
        """中止任务"""
        self.status = WaveStatus.ABORTED
        
        # 召回所有飞机
        for plane in self.planes:
            if plane.status in [PlaneStatus.AIRBORNE, PlaneStatus.IN_COMBAT]:
                plane.status = PlaneStatus.RETURNING
                
    def get_status_report(self) -> Dict[str, Any]:
        """
        获取状态报告
        
        Returns:
            状态字典
        """
        return {
            'id': self.id,
            'name': self.name,
            'status': self.status.name,
            'target': self.target_description,
            'planes': self.get_plane_breakdown(),
            'ready': self.get_ready_count(),
            'launched': self.planes_launched,
            'losses': self.planes_lost,
            'hits': self.hits_claimed
        }
        
    def __str__(self) -> str:
        breakdown = self.get_plane_breakdown()
        return f"{self.name}: {breakdown['SBD']}SBD/{breakdown['TBD']}TBD/{breakdown['F4F']}F4F"
