# -*- coding: utf-8 -*-
"""
攻击指挥系统 (Strike Command System)

管理玩家发动攻击的完整流程：
- 攻击目标选择
- 兵力配置
- 攻击波次组织
- 战斗结果报告
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum, auto


class StrikeType(Enum):
    """攻击类型"""
    DIVE_BOMB = auto()      # 俯冲轰炸
    TORPEDO = auto()        # 鱼雷攻击
    MIXED = auto()          # 混合攻击
    CAP = auto()            # 战斗机护航


@dataclass
class StrikeConfiguration:
    """攻击配置"""
    target: str                    # 目标名称
    target_type: str               # 目标类型
    
    # 兵力配置
    sbd_count: int = 0            # SBD数量
    tbd_count: int = 0            # TBD数量
    f4f_count: int = 0            # F4F数量
    
    # 攻击参数
    approach_direction: int = 0    # 接敌方向
    altitude: str = "high"         # 攻击高度
    formation: str = "line"        # 编队形式
    
    # 预计
    estimated_time: int = 40       # 预计飞行时间（分钟）
    fuel_required: int = 0         # 所需燃料


class StrikeCommander:
    """
    攻击指挥官
    
    协助玩家组织和发动攻击。
    """
    
    def __init__(self, game):
        """
        初始化
        
        Args:
            game: 游戏实例
        """
        self.game = game
        self.active_strikes: List[Dict] = []
        self.strike_history: List[Dict] = []
        
    def get_available_targets(self) -> List[Dict[str, Any]]:
        """
        获取可用攻击目标
        
        Returns:
            目标列表
        """
        targets = []
        
        if not hasattr(self.game, 'combat') or not self.game.combat:
            return targets
        
        battle_status = self.game.combat.get_battle_status()
        ships = battle_status.get('ships', {})
        
        # 日军航母
        carrier_names = {
            '赤城': 'akagi',
            '加贺': 'kaga',
            '苍龙': 'soryu',
            '飞龙': 'hiryu'
        }
        
        for name, code in carrier_names.items():
            if name in ships:
                status = ships[name]
                if not status.get('is_sinking'):
                    targets.append({
                        'name': name,
                        'code': code,
                        'type': 'carrier',
                        'integrity': status.get('total_integrity', 1.0),
                        'distance': self._estimate_distance(),
                        'description': self._get_target_description(name, status)
                    })
        
        return targets
    
    def _estimate_distance(self) -> int:
        """估算距离（简化）"""
        tf17_pos = self.game.map.get_unit_position('TF17')
        enemy_pos = self.game.map.get_unit_position('KIDO_BUTAI')
        
        if tf17_pos and enemy_pos:
            return int(tf17_pos.distance_to(enemy_pos))
        return 200  # 默认200海里
    
    def _get_target_description(self, name: str, status: Dict) -> str:
        """获取目标描述"""
        integrity = status.get('total_integrity', 1.0)
        
        if integrity > 0.8:
            condition = "完好"
        elif integrity > 0.5:
            condition = "受损"
        elif integrity > 0.2:
            condition = "严重受损"
        else:
            condition = "即将沉没"
        
        descriptions = {
            '赤城': '日军旗舰，南云忠一中将座舰',
            '加贺': '大型航母，载机量大',
            '苍龙': '中型航母，机动性强',
            '飞龙': '中型航母，后期幸存'
        }
        
        return f"{descriptions.get(name, '日军航母')} - {condition}"
    
    def get_available_aircraft(self) -> Dict[str, Any]:
        """
        获取可用飞机
        
        Returns:
            飞机状态
        """
        if not hasattr(self.game, 'aviation'):
            return {'sbd': 0, 'tbd': 0, 'f4f': 0, 'total': 0}
        
        ready = self.game.aviation.get_ready_planes()
        return {
            'sbd': ready.get('SBD', 0),
            'tbd': ready.get('TBD', 0),
            'f4f': ready.get('F4F', 0),
            'total': ready.get('total', 0)
        }
    
    def recommend_strike_configuration(self, target: str) -> StrikeConfiguration:
        """
        推荐攻击配置
        
        Args:
            target: 目标名称
            
        Returns:
            推荐的攻击配置
        """
        available = self.get_available_aircraft()
        
        # 默认推荐：混合攻击
        # 18架SBD + 12架TBD + 12架F4F（历史参考）
        config = StrikeConfiguration(
            target=target,
            target_type='carrier',
            sbd_count=min(18, available['sbd']),
            tbd_count=min(12, available['tbd']),
            f4f_count=min(12, available['f4f']),
            approach_direction=45,  # 东北方向，迎着阳光
            altitude="high",
            formation="line"
        )
        
        return config
    
    def validate_strike_plan(self, config: StrikeConfiguration) -> Dict[str, Any]:
        """
        验证攻击计划
        
        Args:
            config: 攻击配置
            
        Returns:
            验证结果
        """
        available = self.get_available_aircraft()
        issues = []
        warnings = []
        
        # 检查飞机数量
        if config.sbd_count > available['sbd']:
            issues.append(f"SBD不足，需要{config.sbd_count}，仅有{available['sbd']}")
        
        if config.tbd_count > available['tbd']:
            issues.append(f"TBD不足，需要{config.tbd_count}，仅有{available['tbd']}")
        
        if config.f4f_count > available['f4f']:
            issues.append(f"F4F不足，需要{config.f4f_count}，仅有{available['f4f']}")
        
        # 检查护航
        total_attackers = config.sbd_count + config.tbd_count
        if total_attackers > 0 and config.f4f_count < total_attackers * 0.3:
            warnings.append("护航战斗机不足，攻击机可能遭受重大损失")
        
        # 检查攻击波次规模
        if total_attackers < 12:
            warnings.append("攻击波次规模较小，可能无法造成有效伤害")
        
        # 检查目标
        targets = self.get_available_targets()
        target_names = [t['name'] for t in targets]
        if config.target not in target_names and config.target.lower() not in [
            t['code'] for t in targets
        ]:
            issues.append(f"目标{config.target}不可用或已被击沉")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'estimated_effectiveness': self._estimate_effectiveness(config)
        }
    
    def _estimate_effectiveness(self, config: StrikeConfiguration) -> float:
        """估算攻击效果"""
        total_planes = config.sbd_count + config.tbd_count + config.f4f_count
        
        if total_planes == 0:
            return 0.0
        
        # 基于历史数据估算
        # 1942年美军攻击命中率约10-15%
        base_hit_rate = 0.12
        
        # 护航比例影响
        escort_ratio = config.f4f_count / (config.sbd_count + config.tbd_count + 1)
        escort_bonus = min(0.05, escort_ratio * 0.1)
        
        # 规模影响
        scale_bonus = min(0.05, (total_planes - 20) * 0.001)
        
        return min(0.25, base_hit_rate + escort_bonus + scale_bonus)
    
    def launch_strike(self, config: StrikeConfiguration) -> Dict[str, Any]:
        """
        发动攻击
        
        Args:
            config: 攻击配置
            
        Returns:
            攻击结果
        """
        # 验证
        validation = self.validate_strike_plan(config)
        if not validation['valid']:
            return {
                'success': False,
                'error': '攻击计划验证失败',
                'issues': validation['issues']
            }
        
        # 调用战斗系统执行攻击
        if hasattr(self.game, 'combat'):
            wave_config = {
                'sbd': config.sbd_count,
                'tbd': config.tbd_count,
                'f4f': config.f4f_count
            }
            
            result = self.game.combat.player_launch_strike(
                config.target,
                wave_config
            )
            
            # 记录攻击历史
            strike_record = {
                'time': self.game.game_clock.get_formatted_time(),
                'target': config.target,
                'configuration': {
                    'sbd': config.sbd_count,
                    'tbd': config.tbd_count,
                    'f4f': config.f4f_count
                },
                'result': result
            }
            self.strike_history.append(strike_record)
            
            return result
        
        return {
            'success': False,
            'error': '战斗系统未初始化'
        }
    
    def get_strike_report(self, strike_id: Optional[int] = None) -> str:
        """
        获取攻击报告
        
        Args:
            strike_id: 攻击ID，None表示最新一次
            
        Returns:
            报告文本
        """
        if not self.strike_history:
            return "暂无攻击记录"
        
        if strike_id is None:
            record = self.strike_history[-1]
        else:
            record = self.strike_history[strike_id]
        
        result = record['result']
        config = record['configuration']
        
        lines = [
            f"【攻击报告】",
            f"时间: {record['time']}",
            f"目标: {record['target']}",
            f"",
            f"出击兵力:",
            f"  SBD俯冲轰炸机: {config['sbd']}架",
            f"  TBD鱼雷机: {config['tbd']}架",
            f"  F4F战斗机: {config['f4f']}架",
            f"",
            f"攻击结果:",
        ]
        
        if result.get('success'):
            lines.extend([
                f"  命中: {result.get('hits', 0)}弹",
                f"  伤害: {result.get('damage', 0)}%",
                f"  状态: {'目标沉没！' if result.get('sunk') else '继续攻击'}",
            ])
        else:
            lines.append(f"  失败: {result.get('error', '未知错误')}")
        
        return "\n".join(lines)
    
    def get_help_text(self) -> str:
        """获取帮助文本"""
        return """
【攻击指挥系统帮助】

使用方式:
  1. 查询可用目标: attack 或 攻击
  2. 与航空参谋对话:
     - "塞利格曼，组织攻击波次攻击赤城"
     - "航空官，起飞所有SBD攻击加贺"
  3. 战斗状态: battle 或 战斗

攻击配置建议:
  - 标准攻击: 18架SBD + 12架TBD + 12架F4F
  - 轰炸机优先: 更多SBD，适合精确轰炸
  - 鱼雷攻击: 更多TBD，适合近距离攻击

注意事项:
  - 确保有足够的护航战斗机
  - 攻击波次至少12架以上才有效
  - 优先攻击完好或受损的航母
        """
