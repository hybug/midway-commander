# -*- coding: utf-8 -*-
"""
航空参谋类 (Aviation Staff Classes)

包括：
- 航空参谋：负责舰载机运作
- 枪炮/弹药官：负责弹药配给和挂载
"""

from typing import Dict, Any, List, Optional
from enum import Enum, auto


class DeckCyclePhase(Enum):
    """甲板周期阶段"""
    IDLE = auto()           # 空闲
    SPOTTING = auto()       # 飞机调度
            # 起飞
    RECOVERY = auto()       # 回收
    REARMING = auto()       # 重新装弹


class AviationStaff:
    """航空参谋基类"""
    
    def __init__(self, name: str, rank: str):
        self.name = name
        self.rank = rank
        
    def generate_report(self) -> str:
        """生成报告（子类实现）"""
        return ""


class AviationOfficer(AviationStaff):
    """
    航空参谋
    
    职责：
    - 管理甲板运作周期
    - 协调飞机起降
    - 监控舰载机状态
    - 管理飞行员状态
    """
    
    def __init__(self):
        super().__init__("航空参谋", "少校")
        self.deck_cycle = DeckCyclePhase.IDLE
        self.cycle_time_remaining = 0  # 当前周期剩余时间
        self.spotting_queue: List[str] = []  # 待调度飞机
        self.recovery_queue: List[str] = []  # 待回收飞机
        
        # 舰载机状态
        self.plane_status = {
            'flight_deck': [],      # 飞行甲板上的飞机
            'hangar': [],           # 机库中的飞机
            'airborne': [],         # 空中的飞机
            'maintenance': []       # 维护中的飞机
        }
        
        # 飞行员状态
        self.pilot_status: Dict[str, Any] = {
            'ready': 0,
            'flying': 0,
            'resting': 0,
            'fatigued': 0
        }
        
    def start_launch_cycle(self, 
                          planes_to_launch: List[str],
                          priority: str = "normal") -> Dict[str, Any]:
        """
        开始起飞周期
        
        Args:
            planes_to_launch: 待起飞飞机列表
            priority: 优先级
            
        Returns:
            起飞计划
        """
        self.deck_cycle = DeckCyclePhase.SPOTTING
        self.spotting_queue = planes_to_launch.copy()
        
        # 计算起飞时间
        launch_time_per_plane = 0.5 if priority == "urgent" else 1.0
        total_launch_time = len(planes_to_launch) * launch_time_per_plane
        
        launch_plan = {
            'planes': planes_to_launch,
            'estimated_launch_time': total_launch_time,
            'launch_sequence': self._generate_launch_sequence(planes_to_launch),
            'deck_status': 'preparing',
            'priority': priority
        }
        
        self.cycle_time_remaining = total_launch_time
        
        return launch_plan
    
    def _generate_launch_sequence(self, planes: List[str]) -> List[Dict]:
        """生成起飞顺序"""
        sequence = []
        
        # 战斗机先起飞（护航）
        fighters = [p for p in planes if 'F4F' in p or 'fighter' in p.lower()]
        bombers = [p for p in planes if 'SBD' in p or 'TBD' in p]
        
        # 战斗机先起飞
        for i, fighter in enumerate(fighters):
            sequence.append({
                'plane': fighter,
                'order': i + 1,
                'role': 'escort',
                'launch_time': i * 0.5
            })
            
        # 轰炸机随后
        for i, bomber in enumerate(bombers):
            sequence.append({
                'plane': bomber,
                'order': len(fighters) + i + 1,
                'role': 'strike',
                'launch_time': (len(fighters) + i) * 1.0
            })
            
        return sequence
    
    def start_recovery_cycle(self, 
                            planes_to_recover: List[str]) -> Dict[str, Any]:
        """
        开始回收周期
        
        Args:
            planes_to_recover: 待回收飞机列表
            
        Returns:
            回收计划
        """
        self.deck_cycle = DeckCyclePhase.RECOVERY
        self.recovery_queue = planes_to_recover.copy()
        
        recovery_time = len(planes_to_recover) * 1.5  # 回收较慢
        
        return {
            'planes_to_recover': planes_to_recover,
            'estimated_recovery_time': recovery_time,
            'fuel_urgency': self._assess_fuel_urgency(planes_to_recover),
            'deck_clear_required': True
        }
    
    def _assess_fuel_urgency(self, planes: List[str]) -> str:
        """评估燃油紧急程度"""
        # 简化逻辑
        if len(planes) > 10:
            return "high"  # 飞机多，燃油可能紧张
        return "normal"
    
    def update_deck_cycle(self, delta_time: float):
        """
        更新甲板周期
        
        Args:
            delta_time: 经过的时间
        """
        if self.cycle_time_remaining > 0:
            self.cycle_time_remaining -= delta_time
            
            if self.cycle_time_remaining <= 0:
                # 周期完成
                self.deck_cycle = DeckCyclePhase.IDLE
                self.cycle_time_remaining = 0
                
    def get_deck_status(self) -> Dict[str, Any]:
        """
        获取甲板状态
        
        Returns:
            甲板状态
        """
        return {
            'cycle_phase': self.deck_cycle.name,
            'time_remaining': self.cycle_time_remaining,
            'planes_on_deck': len(self.plane_status['flight_deck']),
            'planes_in_hangar': len(self.plane_status['hangar']),
            'planes_airborne': len(self.plane_status['airborne']),
            'ready_for_launch': self.deck_cycle == DeckCyclePhase.IDLE
        }
    
    def generate_report(self) -> str:
        """生成航空报告"""
        status = self.get_deck_status()
        
        return (
            f"【航空运作报告】\n"
            f"甲板状态: {status['cycle_phase']}\n"
            f"飞行甲板: {status['planes_on_deck']}架\n"
            f"机库: {status['planes_in_hangar']}架\n"
            f"空中: {status['planes_airborne']}架\n"
            f"可出击: {'是' if status['ready_for_launch'] else '否'}"
        )
    
    def get_execution_step(self, command: str, context: Dict) -> Dict:
        """获取执行步骤"""
        return {
            'action': 'deck_operations',
            'time': 10,
            'requires': ['flight_deck']
        }


class OrdnanceOfficer(AviationStaff):
    """
    枪炮/弹药官
    
    职责：
    - 管理弹药库存
    - 决定挂弹方案
    - 协调弹药补给
    - 监控武器状态
    """
    
    def __init__(self):
        super().__init__("航空枪炮官", "上尉")
        
        # 弹药库存
        self.ordnance_inventory = {
            '500lb_bomb': 200,      # 500磅炸弹
            '1000lb_bomb': 150,     # 1000磅炸弹
            'torpedo': 50,          # 鱼雷
            'depth_charge': 100,    # 深水炸弹
            'mg_ammo': 10000        # 机枪弹药（发）
        }
        
        # 挂载配置
        self.loadout_presets = {
            'anti_carrier': {
                'SBD': '1000lb_bomb',
                'TBD': 'torpedo',
                'F4F': 'mg_only'
            },
            'anti_ship': {
                'SBD': '1000lb_bomb',
                'TBD': 'torpedo',
                'F4F': 'mg_only'
            },
            'ground_attack': {
                'SBD': '500lb_bomb',
                'TBD': '500lb_bomb',
                'F4F': 'mg_only'
            },
            'cap': {
                'SBD': 'none',
                'TBD': 'none',
                'F4F': 'mg_full'
            },
            'recon': {
                'SBD': 'none',
                'TBD': 'none',
                'F4F': 'mg_light'
            }
        }
        
        self.current_loadout: Dict[str, str] = {}
        
    def design_loadout(self, 
                      mission_type: str,
                      target_type: str = None,
                      available_planes: Dict[str, int] = None) -> Dict[str, Any]:
        """
        设计挂弹方案
        
        Args:
            mission_type: 任务类型
            target_type: 目标类型
            available_planes: 可用飞机
            
        Returns:
            挂弹方案
        """
        if available_planes is None:
            available_planes = {'SBD': 20, 'TBD': 15, 'F4F': 12}
            
        # 选择预设配置
        preset = self.loadout_presets.get(mission_type, self.loadout_presets['anti_carrier'])
        
        loadout_plan = {
            'mission_type': mission_type,
            'target_type': target_type,
            'planes': {},
            'ordnance_required': {},
            'arming_time': 0
        }
        
        # 为每种飞机分配弹药
        for plane_type, count in available_planes.items():
            if plane_type in preset:
                ordnance = preset[plane_type]
                loadout_plan['planes'][plane_type] = {
                    'count': count,
                    'ordnance': ordnance
                }
                
                # 计算所需弹药
                if ordnance != 'none' and ordnance != 'mg_only':
                    if ordnance not in loadout_plan['ordnance_required']:
                        loadout_plan['ordnance_required'][ordnance] = 0
                    loadout_plan['ordnance_required'][ordnance] += count
                    
        # 计算装弹时间
        total_planes = sum(available_planes.values())
        loadout_plan['arming_time'] = total_planes * 2  # 每架2分钟
        
        # 检查库存
        loadout_plan['can_execute'] = self._check_inventory(
            loadout_plan['ordnance_required']
        )
        
        self.current_loadout = loadout_plan
        return loadout_plan
    
    def _check_inventory(self, requirements: Dict[str, int]) -> bool:
        """检查库存是否满足需求"""
        for ordnance, required in requirements.items():
            available = self.ordnance_inventory.get(ordnance, 0)
            if available < required:
                return False
        return True
    
    def execute_loadout(self, loadout_plan: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行挂弹方案
        
        Args:
            loadout_plan: 挂弹计划
            
        Returns:
            执行结果
        """
        result = {
            'success': True,
            'planes_armed': 0,
            'ordnance_used': {},
            'time_taken': 0,
            'issues': []
        }
        
        if not loadout_plan.get('can_execute', False):
            result['success'] = False
            result['issues'].append("弹药库存不足")
            return result
        
        # 消耗弹药
        for ordnance, count in loadout_plan.get('ordnance_required', {}).items():
            self.ordnance_inventory[ordnance] -= count
            result['ordnance_used'][ordnance] = count
            
        # 统计装弹飞机数
        for plane_type, info in loadout_plan.get('planes', {}).items():
            result['planes_armed'] += info['count']
            
        result['time_taken'] = loadout_plan.get('arming_time', 0)
        
        return result
    
    def get_inventory_status(self) -> Dict[str, Any]:
        """
        获取弹药库存状态
        
        Returns:
            库存状态
        """
        return {
            'inventory': self.ordnance_inventory.copy(),
            'critical_levels': self._check_critical_levels(),
            'can_support_strikes': self._estimate_remaining_strikes()
        }
    
    def _check_critical_levels(self) -> List[str]:
        """检查哪些弹药处于临界水平"""
        critical = []
        thresholds = {
            'torpedo': 10,
            '1000lb_bomb': 30,
            '500lb_bomb': 50
        }
        
        for ordnance, threshold in thresholds.items():
            if self.ordnance_inventory.get(ordnance, 0) < threshold:
                critical.append(ordnance)
                
        return critical
    
    def _estimate_remaining_strikes(self) -> int:
        """估算剩余可支持的攻击波次"""
        # 简化计算：以鱼雷为限制因素
        torpedoes = self.ordnance_inventory.get('torpedo', 0)
        return torpedoes // 15  # 假设每波需要15枚鱼雷
    
    def generate_report(self) -> str:
        """生成弹药报告"""
        status = self.get_inventory_status()
        critical = status['critical_levels']
        
        report = (
            f"【弹药状态报告】\n"
            f"500磅炸弹: {self.ordnance_inventory['500lb_bomb']}枚\n"
            f"1000磅炸弹: {self.ordnance_inventory['1000lb_bomb']}枚\n"
            f"鱼雷: {self.ordnance_inventory['torpedo']}枚\n"
            f"预计可支持攻击: 约{status['can_support_strikes']}波\n"
        )
        
        if critical:
            report += f"⚠ 警告: {', '.join(critical)} 库存偏低"
            
        return report
    
    def get_execution_step(self, command: str, context: Dict) -> Dict:
        """获取执行步骤"""
        return {
            'action': 'ordnance_loading',
            'time': 15,
            'requires': ['flight_deck', 'ordnance_bay']
        }
