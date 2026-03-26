# -*- coding: utf-8 -*-
"""
航空管理器 (Aviation Manager)

统一管理所有航空资源，包括：
- 所有舰载机
- 攻击波次
- 侦察任务
- 战斗空中巡逻(CAP)
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from .plane import Plane, PlaneType, PlaneStatus
from .squadron import Squadron, SquadronType
from .strike_wave import StrikeWave, WaveStatus, TargetType


class AviationManager:
    """
    航空管理器
    
    管理航母舰载机的所有方面
    """
    
    def __init__(self, carrier_name: str = "USS Yorktown"):
        """
        初始化航空管理器
        
        Args:
            carrier_name: 航母名称
        """
        self.carrier_name = carrier_name
        
        # 中队列表
        self.squadrons: List[Squadron] = []
        
        # 攻击波次
        self.strike_waves: List[StrikeWave] = []
        self.active_wave: Optional[StrikeWave] = None
        
        # CAP（战斗空中巡逻）
        self.cap_size: int = 0          # CAP飞机数量
        self.cap_max_size: int = 12     # 最大CAP
        self.cap_rotation_time: int = 30  # CAP轮换时间（分钟）
        
        # 侦察
        self.recon_planes: List[Plane] = []
        self.active_recon: List[Plane] = []
        
        # 统计
        self.total_sorties: int = 0
        self.total_losses: int = 0
        self.total_hits: int = 0
        
        # 初始化默认中队
        self._initialize_default_squadrons()
        
    def _initialize_default_squadrons(self):
        """初始化默认中队（约克城号配置）"""
        # VB-3 轰炸中队
        vb3 = Squadron(
            id="VB-3",
            name="VB-3轰炸中队",
            squadron_type=SquadronType.BOMBER,
            base_carrier=self.carrier_name
        )
        self.add_squadron(vb3)
        
        # VT-3 鱼雷中队
        vt3 = Squadron(
            id="VT-3",
            name="VT-3鱼雷中队",
            squadron_type=SquadronType.TORPEDO,
            base_carrier=self.carrier_name
        )
        self.add_squadron(vt3)
        
        # VF-3 战斗机中队
        vf3 = Squadron(
            id="VF-3",
            name="VF-3战斗机中队",
            squadron_type=SquadronType.FIGHTER,
            base_carrier=self.carrier_name
        )
        self.add_squadron(vf3)
        
    def add_squadron(self, squadron: Squadron):
        """
        添加中队
        
        Args:
            squadron: 要添加的中队
        """
        self.squadrons.append(squadron)
        
    def get_total_planes(self) -> Dict[str, int]:
        """
        获取飞机总数
        
        Returns:
            各类型飞机总数
        """
        total = {'SBD': 0, 'TBD': 0, 'F4F': 0, 'total': 0}
        
        for squadron in self.squadrons:
            breakdown = squadron.get_status()
            total['SBD'] += len([p for p in squadron.planes if p.type == PlaneType.SBD])
            total['TBD'] += len([p for p in squadron.planes if p.type == PlaneType.TBD])
            total['F4F'] += len([p for p in squadron.planes if p.type == PlaneType.F4F])
            
        total['total'] = total['SBD'] + total['TBD'] + total['F4F']
        return total
        
    def get_ready_planes(self) -> Dict[str, int]:
        """
        获取待命飞机数量
        
        Returns:
            各类型待命飞机数
        """
        ready = {'SBD': 0, 'TBD': 0, 'F4F': 0, 'total': 0}
        
        for squadron in self.squadrons:
            for plane in squadron.planes:
                if plane.status == PlaneStatus.READY:
                    if plane.type == PlaneType.SBD:
                        ready['SBD'] += 1
                    elif plane.type == PlaneType.TBD:
                        ready['TBD'] += 1
                    elif plane.type == PlaneType.F4F:
                        ready['F4F'] += 1
                        
        ready['total'] = ready['SBD'] + ready['TBD'] + ready['F4F']
        return ready
        
    def create_strike_wave(self, 
                          name: str,
                          target_type: TargetType,
                          target_position: tuple,
                          target_description: str = "",
                          sbd_count: int = 0,
                          tbd_count: int = 0,
                          f4f_count: int = 0) -> StrikeWave:
        """
        创建攻击波次
        
        Args:
            name: 波次名称
            target_type: 目标类型
            target_position: 目标位置
            target_description: 目标描述
            sbd_count: SBD数量
            tbd_count: TBD数量
            f4f_count: F4F数量
            
        Returns:
            创建的攻击波次
        """
        wave = StrikeWave(
            id=f"SW-{len(self.strike_waves)+1:02d}",
            name=name,
            launch_time=datetime.now(),
            target_type=target_type,
            target_position=target_position,
            target_description=target_description
        )
        
        # 从各中队分配飞机
        for squadron in self.squadrons:
            ready_planes = squadron.get_ready_planes()
            
            if squadron.squadron_type == SquadronType.BOMBER and sbd_count > 0:
                to_assign = min(sbd_count, len(ready_planes))
                for i in range(to_assign):
                    ready_planes[i].status = PlaneStatus.SPOTTED
                sbd_count -= to_assign
                
            elif squadron.squadron_type == SquadronType.TORPEDO and tbd_count > 0:
                to_assign = min(tbd_count, len(ready_planes))
                for i in range(to_assign):
                    ready_planes[i].status = PlaneStatus.SPOTTED
                tbd_count -= to_assign
                
            elif squadron.squadron_type == SquadronType.FIGHTER and f4f_count > 0:
                to_assign = min(f4f_count, len(ready_planes))
                for i in range(to_assign):
                    ready_planes[i].status = PlaneStatus.SPOTTED
                f4f_count -= to_assign
                
            # 将中队添加到波次
            if to_assign > 0:
                wave.add_squadron(squadron)
                
        self.strike_waves.append(wave)
        return wave
        
    def launch_strike_wave(self, wave_id: str) -> Dict[str, Any]:
        """
        起飞攻击波次
        
        Args:
            wave_id: 波次ID
            
        Returns:
            起飞结果
        """
        wave = self._get_wave_by_id(wave_id)
        if not wave:
            return {'success': False, 'error': '波次未找到'}
            
        result = wave.launch()
        
        if result['success']:
            self.active_wave = wave
            self.total_sorties += result['launched']
            
        return result
        
    def _get_wave_by_id(self, wave_id: str) -> Optional[StrikeWave]:
        """通过ID获取波次"""
        for wave in self.strike_waves:
            if wave.id == wave_id:
                return wave
        return None
        
    def set_cap(self, size: int) -> Dict[str, Any]:
        """
        设置CAP规模
        
        Args:
            size: CAP飞机数量
            
        Returns:
            设置结果
        """
        if size > self.cap_max_size:
            return {
                'success': False,
                'error': f'超过最大CAP规模 {self.cap_max_size}'
            }
            
        # 获取可用战斗机
        available_fighters = []
        for squadron in self.squadrons:
            if squadron.squadron_type == SquadronType.FIGHTER:
                available_fighters.extend(squadron.get_ready_planes())
                
        if len(available_fighters) < size:
            return {
                'success': False,
                'error': f'可用战斗机不足，仅有 {len(available_fighters)} 架'
            }
            
        # 起飞CAP
        launched = 0
        for i in range(size):
            if available_fighters[i].launch():
                launched += 1
                
        self.cap_size = launched
        
        return {
            'success': True,
            'cap_size': self.cap_size,
            'fighters_launched': launched
        }
        
    def launch_recon(self, 
                    sectors: List[int],
                    planes_per_sector: int = 1) -> Dict[str, Any]:
        """
        发射侦察机
        
        Args:
            sectors: 侦察扇区列表（角度）
            planes_per_sector: 每个扇区飞机数
            
        Returns:
            发射结果
        """
        total_needed = len(sectors) * planes_per_sector
        
        # 获取可用飞机（优先使用SBD）
        available = []
        for squadron in self.squadrons:
            if squadron.squadron_type == SquadronType.BOMBER:
                available.extend(squadron.get_ready_planes())
                
        if len(available) < total_needed:
            return {
                'success': False,
                'error': f'可用侦察机不足，需要 {total_needed}，仅有 {len(available)}'
            }
            
        # 发射侦察机
        launched = 0
        for i in range(total_needed):
            if available[i].launch():
                available[i].current_mission = 'recon'
                self.active_recon.append(available[i])
                launched += 1
                
        return {
            'success': True,
            'recon_launched': launched,
            'sectors_covered': sectors
        }
        
    def recover_all(self) -> Dict[str, Any]:
        """
        回收所有返航飞机
        
        Returns:
            回收结果
        """
        total_landed = 0
        total_crashed = 0
        
        for squadron in self.squadrons:
            landed = squadron.recover_squadron()
            total_landed += len(landed)
            
        # 回收CAP
        cap_planes = [p for p in self.active_recon if p.status == PlaneStatus.RETURNING]
        for plane in cap_planes:
            if plane.land():
                total_landed += 1
            else:
                total_crashed += 1
                
        return {
            'landed': total_landed,
            'crashed': total_crashed
        }
        
    def get_status_report(self) -> Dict[str, Any]:
        """
        获取航空状态报告
        
        Returns:
            状态报告
        """
        total = self.get_total_planes()
        ready = self.get_ready_planes()
        
        # 统计损失
        losses = {'SBD': 0, 'TBD': 0, 'F4F': 0}
        for squadron in self.squadrons:
            for plane in squadron.planes:
                if plane.status == PlaneStatus.DESTROYED:
                    if plane.type == PlaneType.SBD:
                        losses['SBD'] += 1
                    elif plane.type == PlaneType.TBD:
                        losses['TBD'] += 1
                    elif plane.type == PlaneType.F4F:
                        losses['F4F'] += 1
                        
        return {
            'carrier': self.carrier_name,
            'total_planes': total,
            'ready_planes': ready,
            'losses': losses,
            'cap_size': self.cap_size,
            'active_recon': len(self.active_recon),
            'active_strikes': len([w for w in self.strike_waves if w.status in [
                WaveStatus.LAUNCHING, WaveStatus.ASSEMBLY, 
                WaveStatus.IN_TRANSIT, WaveStatus.ATTACKING
            ]]),
            'total_sorties': self.total_sorties,
            'total_losses': self.total_losses
        }
        
    def get_detailed_report(self) -> str:
        """
        获取详细报告文本
        
        Returns:
            格式化报告
        """
        status = self.get_status_report()
        
        lines = [
            f"【{self.carrier_name} 航空状态】",
            f"",
            f"飞机总数:",
            f"  SBD: {status['total_planes']['SBD']}架",
            f"  TBD: {status['total_planes']['TBD']}架",
            f"  F4F: {status['total_planes']['F4F']}架",
            f"  总计: {status['total_planes']['total']}架",
            f"",
            f"待命飞机:",
            f"  SBD: {status['ready_planes']['SBD']}架",
            f"  TBD: {status['ready_planes']['TBD']}架",
            f"  F4F: {status['ready_planes']['F4F']}架",
            f"",
            f"损失统计:",
            f"  SBD: {status['losses']['SBD']}架",
            f"  TBD: {status['losses']['TBD']}架",
            f"  F4F: {status['losses']['F4F']}架",
            f"",
            f"CAP: {status['cap_size']}架",
            f"侦察中: {status['active_recon']}架",
            f"出击波次: {status['active_strikes']}波",
            f"总出击: {status['total_sorties']}架次"
        ]
        
        return "\n".join(lines)
        
    def update(self, delta_minutes: float):
        """
        更新航空状态
        
        Args:
            delta_minutes: 经过的分钟数
        """
        # 更新所有波次
        for wave in self.strike_waves:
            if wave.status == WaveStatus.ASSEMBLY:
                # 集结完成后转入飞行
                wave.status = WaveStatus.IN_TRANSIT
            elif wave.status == WaveStatus.IN_TRANSIT:
                # 到达目标后攻击
                wave.begin_attack()
            elif wave.status == WaveStatus.RETURNING:
                # 返航完成后回收
                wave.recover()
                
        # 更新燃油消耗
        for squadron in self.squadrons:
            for plane in squadron.planes:
                if plane.status == PlaneStatus.AIRBORNE:
                    plane.consume_fuel(delta_minutes * 0.5)  # 每分钟消耗0.5%
