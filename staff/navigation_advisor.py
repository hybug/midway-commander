# -*- coding: utf-8 -*-
"""
参谋命令解析器 (Staff Command Parser)

解析玩家与参谋的自然语言对话，提取可执行命令。
支持：
- 航向调整（转向、航向设置）
- 速度调整（加速、减速、经济航速）
- 舰队编队调整
- 燃料管理建议
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum, auto


class CommandIntent(Enum):
    """命令意图"""
    SET_COURSE = auto()      # 设置航向
    SET_SPEED = auto()       # 设置速度
    QUERY_STATUS = auto()    # 查询状态
    QUERY_FUEL = auto()      # 查询燃料
    RECOMMEND_COURSE = auto()  # 请求建议
    EMERGENCY = auto()       # 紧急情况
    UNKNOWN = auto()         # 未知


@dataclass
class ParsedCommand:
    """解析后的命令"""
    intent: CommandIntent
    params: Dict[str, Any]
    confidence: float        # 置信度 (0-1)
    raw_text: str
    
    def is_executable(self) -> bool:
        """是否可执行"""
        return self.confidence > 0.6 and self.intent != CommandIntent.UNKNOWN


class NavigationCommandParser:
    """
    导航命令解析器
    
    从自然语言中提取导航命令。
    """
    
    # 方向关键词映射
    DIRECTION_MAP = {
        '北': 0, '正北': 0, 'north': 0, 'n': 0,
        '北北东': 22, 'nne': 22,
        '东北': 45, 'ne': 45, '东北方': 45, '向东北': 45, '东北方向': 45,
        '东北东': 67, 'ene': 67,
        '东': 90, '正东': 90, 'east': 90, 'e': 90, '向东': 90, '东方': 90,
        '东南东': 112, 'ese': 112,
        '东南': 135, 'se': 135, '东南方': 135, '向东南': 135, '东南方向': 135,
        '南南东': 157, 'sse': 157,
        '南': 180, '正南': 180, 'south': 180, 's': 180, '向南': 180, '南方': 180,
        '南南西': 202, 'ssw': 202,
        '西南': 225, 'sw': 225, '西南方': 225, '向西南': 225, '西南方向': 225,
        '西南西': 247, 'wsw': 247,
        '西': 270, '正西': 270, 'west': 270, 'w': 270, '向西': 270, '西方': 270,
        '西北西': 292, 'wnw': 292,
        '西北': 315, 'nw': 315, '西北方': 315, '向西北': 315, '西北方向': 315,
        '北北西': 337, 'nnw': 337,
    }
    
    # 速度关键词
    SPEED_PATTERNS = {
        r'全速|最高速度|maximum|flank': 30,
        r'巡航速度|巡航|cruise': 20,
        r'经济航速|经济|economy': 15,
        r'慢速|低速|slow': 10,
        r'停止|停车|stop|halt': 0,
    }
    
    def parse(self, text: str) -> ParsedCommand:
        """
        解析命令文本
        
        Args:
            text: 玩家输入
            
        Returns:
            解析后的命令
        """
        text_lower = text.lower()
        
        # 检查是否为导航相关
        if self._is_navigation_query(text_lower):
            return self._parse_navigation(text)
        
        # 检查是否为速度相关
        if self._is_speed_command(text_lower):
            return self._parse_speed(text)
        
        # 检查是否为状态查询
        if self._is_status_query(text_lower):
            return self._parse_status_query(text)
        
        # 检查是否为燃料查询
        if self._is_fuel_query(text_lower):
            return self._parse_fuel_query(text)
        
        return ParsedCommand(
            intent=CommandIntent.UNKNOWN,
            params={},
            confidence=0.0,
            raw_text=text
        )
    
    def _is_navigation_query(self, text: str) -> bool:
        """检查是否为导航查询"""
        keywords = ['航向', '转向', '方向', 'course', 'heading', 'turn', 
                   '转向', '调整方向', '改变航向', '转到', '航线', '建议', '推荐',
                   '航行']  # 添加航行关键词
        return any(kw in text for kw in keywords)
    
    def _is_speed_command(self, text: str) -> bool:
        """检查是否为速度命令"""
        keywords = ['速度', '航速', '加速', '减速', 'speed', 'slow', 'fast',
                   '全速', '巡航', '经济航速', '停止', '停车']  # 添加停止关键词
        return any(kw in text for kw in keywords)
    
    def _is_status_query(self, text: str) -> bool:
        """检查是否为状态查询"""
        keywords = ['状态', '报告', '情况', 'status', 'report', 'situation',
                   '在哪里', '位置', 'position']
        return any(kw in text for kw in keywords)
    
    def _is_fuel_query(self, text: str) -> bool:
        """检查是否为燃料查询"""
        keywords = ['燃料', '燃油', '油量', 'fuel', 'oil', '柴油',
                   '还能航行', '续航', '剩余油料']
        return any(kw in text for kw in keywords)
    
    def _parse_navigation(self, text: str) -> ParsedCommand:
        """解析导航命令"""
        params = {}
        confidence = 0.7
        has_valid_param = False
        
        # 尝试提取数字航向（如"航向270"、"转向090"）
        heading_pattern = r'(?:航向|转向|heading|course|转到)[\s:：]*(\d{1,3})[\s°度]*'
        match = re.search(heading_pattern, text, re.IGNORECASE)
        
        if match:
            heading = int(match.group(1))
            if 0 <= heading <= 360:
                params['heading'] = heading
                confidence = 0.95
                has_valid_param = True
            else:
                confidence = 0.3  # 航向超出范围
        
        # 尝试提取方向词（如"转向东北"）
        if 'heading' not in params:
            # 按长度降序排序，优先匹配更长的关键词
            sorted_directions = sorted(self.DIRECTION_MAP.items(), 
                                      key=lambda x: len(x[0]), reverse=True)
            for direction, degree in sorted_directions:
                if direction in text:
                    params['heading'] = degree
                    confidence = 0.85
                    has_valid_param = True
                    break
        
        # 检查是否为询问建议
        if any(kw in text for kw in ['建议', '推荐', '应该', 'suggest', 'recommend']):
            if has_valid_param:
                return ParsedCommand(
                    intent=CommandIntent.RECOMMEND_COURSE,
                    params=params,
                    confidence=confidence,
                    raw_text=text
                )
            else:
                # 纯建议请求，没有指定航向
                return ParsedCommand(
                    intent=CommandIntent.RECOMMEND_COURSE,
                    params={},
                    confidence=0.9,
                    raw_text=text
                )
        
        # 如果没有有效参数，降低置信度
        if not has_valid_param:
            confidence = 0.3
        
        return ParsedCommand(
            intent=CommandIntent.SET_COURSE,
            params=params,
            confidence=confidence,
            raw_text=text
        )
    
    def _parse_speed(self, text: str) -> ParsedCommand:
        """解析速度命令"""
        params = {}
        confidence = 0.7

        # 尝试提取数字速度（如"速度25节"），支持负数
        speed_pattern = r'(?:速度|航速|speed)[\s:：]*(-?\d{1,2})[\s节]*'
        match = re.search(speed_pattern, text, re.IGNORECASE)

        if match:
            speed = int(match.group(1))
            # 限制速度在0-35节范围内
            speed = max(0, min(35, speed))
            params['speed'] = speed
            confidence = 0.95
        
        # 尝试匹配速度关键词
        if 'speed' not in params:
            for pattern, speed in self.SPEED_PATTERNS.items():
                if re.search(pattern, text, re.IGNORECASE):
                    params['speed'] = speed
                    confidence = 0.85
                    break
        
        return ParsedCommand(
            intent=CommandIntent.SET_SPEED,
            params=params,
            confidence=confidence,
            raw_text=text
        )
    
    def _parse_status_query(self, text: str) -> ParsedCommand:
        """解析状态查询"""
        return ParsedCommand(
            intent=CommandIntent.QUERY_STATUS,
            params={},
            confidence=0.8,
            raw_text=text
        )
    
    def _parse_fuel_query(self, text: str) -> ParsedCommand:
        """解析燃料查询"""
        return ParsedCommand(
            intent=CommandIntent.QUERY_FUEL,
            params={},
            confidence=0.8,
            raw_text=text
        )


class FleetCommandAdvisor:
    """
    舰队命令顾问
    
    根据当前状态提供专业建议。
    """
    
    def __init__(self, game):
        """
        初始化
        
        Args:
            game: 游戏实例
        """
        self.game = game
        self.parser = NavigationCommandParser()
    
    def process_command(self, text: str) -> Dict[str, Any]:
        """
        处理命令
        
        Args:
            text: 玩家输入
            
        Returns:
            处理结果
        """
        parsed = self.parser.parse(text)
        
        if not parsed.is_executable():
            return {
                'success': False,
                'message': '未能理解命令，请尝试：\n'
                          '  - "转向090度"或"航向正东"\n'
                          '  - "速度25节"或"全速前进"\n'
                          '  - "燃料状态"或"还能航行多久"',
                'parsed': None
            }
        
        # 执行相应操作
        if parsed.intent == CommandIntent.SET_COURSE:
            return self._execute_set_course(parsed)
        elif parsed.intent == CommandIntent.SET_SPEED:
            return self._execute_set_speed(parsed)
        elif parsed.intent == CommandIntent.QUERY_STATUS:
            return self._execute_status_query()
        elif parsed.intent == CommandIntent.QUERY_FUEL:
            return self._execute_fuel_query()
        elif parsed.intent == CommandIntent.RECOMMEND_COURSE:
            return self._execute_recommend_course()
        
        return {
            'success': False,
            'message': '命令类型暂不支持',
            'parsed': parsed
        }
    
    def _execute_set_course(self, parsed: ParsedCommand) -> Dict[str, Any]:
        """执行设置航向"""
        heading = parsed.params.get('heading')
        if heading is None:
            return {
                'success': False,
                'message': '请指定具体航向，例如："转向090度"或"航向东北"'
            }
        
        current_heading = self.game.player_fleet.heading
        
        # 计算转向角度
        turn_angle = (heading - current_heading) % 360
        if turn_angle > 180:
            turn_angle -= 360
        
        # 检查燃料影响
        fuel_impact = self._estimate_fuel_impact('turn', abs(turn_angle))
        
        # 执行转向
        self.game.player_fleet.set_course(heading)
        
        # 生成回复
        direction = self._heading_to_direction(heading)
        turn_word = "右" if turn_angle > 0 else "左"
        
        message = (
            f"收到。舰队正在转向{direction}（{heading}度）。\n"
            f"  当前航向: {current_heading}度 → 新航向: {heading}度\n"
            f"  转向角度: {turn_word}转{abs(turn_angle)}度\n"
        )
        
        if fuel_impact:
            message += f"  燃料影响: {fuel_impact}"
        
        return {
            'success': True,
            'message': message,
            'action': 'set_course',
            'old_heading': current_heading,
            'new_heading': heading,
            'turn_angle': turn_angle
        }
    
    def _execute_set_speed(self, parsed: ParsedCommand) -> Dict[str, Any]:
        """执行设置速度"""
        speed = parsed.params.get('speed')
        if speed is None:
            return {
                'success': False,
                'message': '请指定具体速度，例如："速度25节"、"全速前进"或"经济航速"'
            }
        
        current_speed = self.game.player_fleet.speed
        
        # 检查速度限制（考虑舰船损伤）
        max_speed = self._get_max_speed()
        actual_speed = min(speed, max_speed)  # 自动调整到最大允许速度
        
        # 计算燃料影响
        fuel_info = self._estimate_fuel_impact('speed', actual_speed)
        
        # 执行调速
        self.game.player_fleet.set_speed(actual_speed)
        
        # 生成回复
        speed_desc = self._speed_to_description(actual_speed)
        message = (
            f"收到。舰队调整速度至{actual_speed}节（{speed_desc}）。\n"
            f"  当前速度: {current_speed}节 → 新速度: {actual_speed}节\n"
        )
        
        # 如果请求速度超过最大速度，添加提示
        if speed > max_speed:
            message += f"  ⚠️ 注意：约克城号最大速度为{max_speed}节，已自动调整。\n"
        
        if fuel_info:
            message += f"  {fuel_info}"
        
        # 战术建议
        if actual_speed >= 28:
            message += "\n  💡 战术提示：高速航行会增加被发现概率，但有利于快速接敌或规避。"
        elif actual_speed <= 12:
            message += "\n  💡 战术提示：低速航行节省燃料，但机动性受限。"
        
        return {
            'success': True,
            'message': message,
            'action': 'set_speed',
            'old_speed': current_speed,
            'new_speed': actual_speed
        }
    
    def _execute_status_query(self) -> Dict[str, Any]:
        """执行状态查询"""
        fleet = self.game.player_fleet
        tf17_pos = self.game.map.get_fleet_relative_position('TF17', 'midway')
        
        # 获取燃料状态
        fuel = self.game.resources.get_fuel_status()
        
        message = (
            f"【舰队状态报告】\n"
            f"\n"
            f"位置: {tf17_pos.get('description', '未知')}\n"
            f"航向: {fleet.heading}度（{self._heading_to_direction(fleet.heading)}）\n"
            f"速度: {fleet.speed}节（{self._speed_to_description(fleet.speed)}）\n"
            f"\n"
            f"燃料状态: {fuel['remaining']:.0f}/{fuel['total']:.0f}吨 "
            f"({fuel['percent']:.1f}%)\n"
            f"预计续航: 约{self._estimate_range(fleet.speed):.0f}海里\n"
            f"\n"
            f"编队: {fleet.formation.name if fleet.formation else '未指定'}\n"
            f"舰船数量: {len(fleet.ships)}艘\n"
            f"  - 航母: {len([s for s in fleet.ships if s.ship_type.name == 'CARRIER'])}艘\n"
            f"  - 巡洋舰: {len([s for s in fleet.ships if s.ship_type.name == 'CRUISER'])}艘\n"
            f"  - 驱逐舰: {len([s for s in fleet.ships if s.ship_type.name == 'DESTROYER'])}艘\n"
        )
        
        return {
            'success': True,
            'message': message,
            'action': 'status_report'
        }
    
    def _execute_fuel_query(self) -> Dict[str, Any]:
        """执行燃料查询"""
        fuel = self.game.resources.get_fuel_status()
        current_speed = self.game.player_fleet.speed

        # 不同速度下的续航
        endurance_data = []
        for speed in [15, 20, 25, 30]:
            hours = self._calculate_endurance(speed)
            distance = speed * hours
            endurance_data.append({
                'speed': speed,
                'hours': hours,
                'distance': distance,
                'consumption': self._fuel_consumption_rate(speed)
            })

        message = (
            f"【燃料状况报告】\n"
            f"\n"
            f"当前燃料: {fuel['remaining']:.0f}/{fuel['total']:.0f}吨 "
            f"({fuel['percent']:.1f}%)\n"
            f"当前航速: {current_speed}节\n"
            f"\n"
            f"不同航速下的续航能力:\n"
        )

        for data in endurance_data:
            marker = " ← 当前" if data['speed'] == current_speed else ""
            message += (
                f"  {data['speed']}节: 约{data['hours']:.1f}小时 "
                f"({data['distance']:.0f}海里)"
                f" 油耗: {data['consumption']:.0f}吨/小时{marker}\n"
            )

        # 建议
        message += "\n💡 建议:\n"
        if fuel['percent'] < 30:
            message += "  ⚠️ 燃料不足30%，建议降低至经济航速（15节）并尽快补给。\n"
        elif fuel['percent'] < 50:
            message += "  燃料中等，建议保持巡航速度（20节）平衡速度与续航。\n"
        else:
            message += "  燃料充足，可按任务需求调整航速。\n"

        return {
            'success': True,
            'message': message,
            'action': 'fuel_report'
        }
    
    def _execute_recommend_course(self) -> Dict[str, Any]:
        """执行航线建议"""
        tf17_pos = self.game.map.get_unit_position('TF17')
        midway_pos = self.game.map.waypoints['midway'].position
        
        if not tf17_pos:
            return {
                'success': False,
                'message': '无法获取当前位置'
            }
        
        # 计算到中途岛的航向
        bearing_to_midway = tf17_pos.bearing_to(midway_pos)
        
        # 计算到预估敌舰位置的航向（东北方向）
        enemy_estimated = midway_pos.move(200, 45)  # 200海里东北
        bearing_to_enemy = tf17_pos.bearing_to(enemy_estimated)
        
        message = (
            f"【航线建议】\n"
            f"\n"
            f"当前位置: {self.game.map.get_sector_description(tf17_pos)}\n"
            f"\n"
            f"可选航线:\n"
            f"  1. 接近中途岛: 航向{bearing_to_midway}度\n"
            f"     目的: 提供空中支援，保护基地\n"
            f"\n"
            f"  2. 搜索东北方向: 航向{bearing_to_enemy}度\n"
            f"     目的: 主动寻找日军机动部队\n"
            f"\n"
            f"  3. 保持当前航向: 航向{self.game.player_fleet.heading}度\n"
            f"     目的: 继续当前任务\n"
            f"\n"
            f"历史参考: 1942年6月4日，弗莱彻将军选择向北搜索，"
            f"最终在东北方向发现日军航母。"
        )
        
        return {
            'success': True,
            'message': message,
            'action': 'recommend_course',
            'options': [
                {'heading': bearing_to_midway, 'purpose': '接近中途岛'},
                {'heading': bearing_to_enemy, 'purpose': '搜索敌军'},
                {'heading': self.game.player_fleet.heading, 'purpose': '保持航向'}
            ]
        }
    
    def _heading_to_direction(self, heading: int) -> str:
        """航向转方向描述"""
        directions = ['北', '北北东', '东北', '东东北', '东', '东东南',
                     '东南', '南南东', '南', '南南西', '西南', '西西南',
                     '西', '西西北', '西北', '北北西']
        index = round(heading / 22.5) % 16
        return directions[index]
    
    def _speed_to_description(self, speed: int) -> str:
        """速度转描述"""
        if speed >= 28:
            return "全速"
        elif speed >= 23:
            return "高速"
        elif speed >= 18:
            return "巡航"
        elif speed >= 10:
            return "经济航速"
        elif speed > 0:
            return "慢速"
        else:
            return "停止"
    
    def _get_max_speed(self) -> int:
        """获取当前最大速度（考虑损伤）"""
        base_max = 33  # 约克城号最大速度
        # TODO: 根据损伤调整
        return base_max
    
    def _estimate_fuel_impact(self, action: str, value: float) -> str:
        """估算燃料影响"""
        if action == 'speed':
            consumption = self._fuel_consumption_rate(value)
            return f"预计油耗: {consumption:.0f}吨/小时"
        elif action == 'turn':
            # 转向对燃料影响较小
            return ""
        return ""
    
    def _fuel_consumption_rate(self, speed: int) -> float:
        """计算油耗率（吨/小时）"""
        # 简化模型：油耗与速度立方成正比
        base_consumption = 10  # 10吨/小时 @ 15节
        return base_consumption * (speed / 15) ** 3
    
    def _calculate_endurance(self, speed: int) -> float:
        """计算续航时间（小时）"""
        fuel = self.game.resources.get_fuel_status()
        if speed <= 0:
            return float('inf')
        consumption = self._fuel_consumption_rate(speed)
        return fuel['remaining'] / consumption if consumption > 0 else 0
    
    def _estimate_range(self, speed: int) -> float:
        """估算航程（海里）"""
        hours = self._calculate_endurance(speed)
        return speed * hours
