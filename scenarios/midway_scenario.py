# -*- coding: utf-8 -*-
"""
中途岛战役场景 (Midway Scenario)

设置1942年6月4日中途岛战役的初始状态。
"""

from typing import Dict, Any, List, Optional
from datetime import datetime

from fleet.ship import Ship, ShipType, ShipStatus
from fleet.fleet import Fleet, FormationType
from aviation.plane import Plane, PlaneType, PlaneStatus
from aviation.squadron import Squadron, SquadronType


class MidwayScenario:
    """
    中途岛战役场景
    
    设置战役初始状态，包括：
    - 美军舰队（TF16, TF17）
    - 日军舰队（机动部队）
    - 初始位置
    - 初始情报
    """
    
    # 战役开始时间
    BATTLE_START = datetime(1942, 6, 4, 7, 0, 0)
    
    def __init__(self):
        """初始化战役场景"""
        self.us_fleets: Dict[str, Fleet] = {}
        self.ijn_fleets: Dict[str, Fleet] = {}
        self.initial_intel: Dict[str, Any] = {}
        
        self._setup_us_fleets()
        self._setup_ijn_fleets()
        self._setup_initial_intel()
        
    def _setup_us_fleets(self):
        """设置美军舰队"""
        # TF16 - 斯普鲁恩斯
        tf16 = Fleet(
            id="TF16",
            name="第16特遣舰队",
            commander="雷蒙德·斯普鲁恩斯少将"
        )
        
        # 企业号
        enterprise = Ship(
            id="CV-6",
            name="企业号",
            ship_type=ShipType.CARRIER,
            nation="USN",
            displacement=25500,
            max_speed=33
        )
        tf16.add_ship(enterprise)
        
        # 大黄蜂号
        hornet = Ship(
            id="CV-8",
            name="大黄蜂号",
            ship_type=ShipType.CARRIER,
            nation="USN",
            displacement=25500,
            max_speed=33
        )
        tf16.add_ship(hornet)
        
        # 护航舰艇（简化）
        for i in range(2):  # 2艘巡洋舰
            cruiser = Ship(
                id=f"CA-TF16-{i+1}",
                name=f"巡洋舰{i+1}",
                ship_type=ShipType.CRUISER,
                nation="USN"
            )
            tf16.add_ship(cruiser)
            
        for i in range(4):  # 4艘驱逐舰
            destroyer = Ship(
                id=f"DD-TF16-{i+1}",
                name=f"驱逐舰{i+1}",
                ship_type=ShipType.DESTROYER,
                nation="USN"
            )
            tf16.add_ship(destroyer)
            
        tf16.position = (-166.0, 28.0)  # 大致位置
        tf16.set_formation(FormationType.CIRCULAR)
        self.us_fleets["TF16"] = tf16
        
        # TF17 - 弗莱彻（玩家）
        tf17 = Fleet(
            id="TF17",
            name="第17特遣舰队",
            commander="法兰克·杰克·弗莱彻少将"
        )
        
        # 约克城号
        yorktown = Ship(
            id="CV-5",
            name="约克城号",
            ship_type=ShipType.CARRIER,
            nation="USN",
            displacement=25500,
            max_speed=33
        )
        # 约克城号在珊瑚海受损，尚未完全修复
        yorktown.damage_percent = 10
        tf17.add_ship(yorktown)
        
        # 护航舰艇
        for i in range(2):
            cruiser = Ship(
                id=f"CA-TF17-{i+1}",
                name=f"巡洋舰{i+1}",
                ship_type=ShipType.CRUISER,
                nation="USN"
            )
            tf17.add_ship(cruiser)
            
        for i in range(3):
            destroyer = Ship(
                id=f"DD-TF17-{i+1}",
                name=f"驱逐舰{i+1}",
                ship_type=ShipType.DESTROYER,
                nation="USN"
            )
            tf17.add_ship(destroyer)
            
        tf17.position = (-166.5, 27.5)
        tf17.set_formation(FormationType.CIRCULAR)
        self.us_fleets["TF17"] = tf17
        
    def _setup_ijn_fleets(self):
        """设置日军舰队"""
        # 机动部队（Kido Butai）- 南云忠一
        kido_butai = Fleet(
            id="KB",
            name="第一机动部队",
            commander="南云忠一中将"
        )
        
        # 四艘航母
        carriers = [
            ("赤城", 36500),
            ("加贺", 36500),
            ("苍龙", 19500),
            ("飞龙", 19500)
        ]
        
        for i, (name, disp) in enumerate(carriers):
            carrier = Ship(
                id=f"CV-KB-{i+1}",
                name=name,
                ship_type=ShipType.CARRIER,
                nation="IJN",
                displacement=disp,
                max_speed=30
            )
            kido_butai.add_ship(carrier)
            
        # 护航舰艇
        for i in range(2):  # 2艘战列舰
            battleship = Ship(
                id=f"BB-KB-{i+1}",
                name=f"战列舰{i+1}",
                ship_type=ShipType.BATTLESHIP,
                nation="IJN"
            )
            kido_butai.add_ship(battleship)
            
        for i in range(3):  # 3艘巡洋舰
            cruiser = Ship(
                id=f"CA-KB-{i+1}",
                name=f"巡洋舰{i+1}",
                ship_type=ShipType.CRUISER,
                nation="IJN"
            )
            kido_butai.add_ship(cruiser)
            
        for i in range(8):  # 8艘驱逐舰
            destroyer = Ship(
                id=f"DD-KB-{i+1}",
                name=f"驱逐舰{i+1}",
                ship_type=ShipType.DESTROYER,
                nation="IJN"
            )
            kido_butai.add_ship(destroyer)
            
        # 机动部队初始位置（美军东北方向）
        kido_butai.position = (-165.0, 29.0)
        kido_butai.set_formation(FormationType.CIRCULAR)
        self.ijn_fleets["Kido_Butai"] = kido_butai
        
    def _setup_initial_intel(self):
        """设置初始情报"""
        self.initial_intel = {
            'us_knowledge': {
                'enemy_carrier_force': {
                    'known': True,
                    'estimated_position': (-165.0, 29.0),
                    'confidence': 0.3,  # 低置信度
                    'estimated_strength': '4艘航母'
                },
                'midway_status': {
                    'under_attack': False,
                    'last_contact': None
                }
            },
            'ijn_knowledge': {
                'us_carrier_force': {
                    'known': False,  # 日军不知道美军航母位置
                    'estimated_position': None,
                    'confidence': 0.0
                }
            },
            'historical_notes': [
                "07:00 - 战役开始",
                "美军已破译日军密码，知道日军计划",
                "日军尚未发现美军航母"
            ]
        }
        
    def get_scenario_info(self) -> Dict[str, Any]:
        """
        获取场景信息
        
        Returns:
            场景信息字典
        """
        return {
            'name': '中途岛战役',
            'date': '1942年6月4日',
            'start_time': '07:00',
            'player_role': 'TF17指挥官 弗莱彻少将',
            'objective': '发现并歼灭日军机动部队',
            'us_fleets': {k: v.get_status_report() for k, v in self.us_fleets.items()},
            'ijn_fleets': {k: '情报未确认' for k in self.ijn_fleets.keys()},
            'initial_intel': self.initial_intel['us_knowledge']
        }
        
    def get_player_fleet(self) -> Fleet:
        """
        获取玩家舰队
        
        Returns:
            玩家舰队（TF17）
        """
        return self.us_fleets.get("TF17")
        
    def get_ally_fleet(self) -> Optional[Fleet]:
        """
        获取友军舰队
        
        Returns:
            友军舰队（TF16）
        """
        return self.us_fleets.get("TF16")
        
    def get_enemy_fleet(self) -> Optional[Fleet]:
        """
        获取敌军舰队
        
        Returns:
            敌军舰队（机动部队）
        """
        return self.ijn_fleets.get("Kido_Butai")
