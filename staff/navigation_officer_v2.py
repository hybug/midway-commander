# -*- coding: utf-8 -*-
"""
航海参谋AI - 历史真实版

1942年美国海军航母导航部门的真实工作流程：
- 负责舰队导航和定位
- 维护海图和航行日志
- 进行天文观测定位
- 提供航线建议（考虑气象、敌情、燃料）
- 向舰长汇报位置和风险

特点：
- 专业、精确、谨慎
- 会主动提供建议和风险评估
- 受1942年技术条件限制
- 可以被玩家决策影响（信任度、工作方式）
"""

import re
import math
import random
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto

from core.historical_navigation import (
    HistoricalNavigationSystem, NavigationMethod, 
    WeatherCondition, SeaState
)


class NavigatorPersonality(Enum):
    """导航官性格特征"""
    CONSERVATIVE = auto()   # 保守谨慎（优先安全）
    BALANCED = auto()       # 平衡（安全与效率并重）
    AGGRESSIVE = auto()     # 激进（优先速度）


@dataclass
class NavigatorDecision:
    """导航官决策"""
    decision_type: str
    description: str
    reasoning: List[str]      # 决策理由
    risks: List[str]          # 风险评估
    alternatives: List[str]   # 替代方案
    recommendation: str       # 最终建议
    confidence: float         # 置信度


class HistoricalNavigationOfficer:
    """
    历史真实的航海参谋
    
    模拟1942年约克城号航母导航部门的工作。
    """
    
    def __init__(self, game):
        self.game = game
        
        # 身份
        self.name = "马克斯韦尔"
        self.rank = "少校"
        self.title = "航海参谋"
        
        # 专业背景
        self.expertise = [
            "天文导航", "航位推测法", "海图作业",
            "气象分析", "航线规划", "舰队编队"
        ]
        
        # 性格（可被玩家影响）
        self.personality = NavigatorPersonality.BALANCED
        self.caution_level = 0.5  # 谨慎程度（0-1）
        self.initiative_level = 0.6  # 主动性（0-1）
        
        # 历史真实导航系统
        self.nav_system = HistoricalNavigationSystem(game)
        
        # 工作记录
        self.observation_log: List[Dict] = []
        self.recommendation_history: List[Dict] = []
        
        # 与玩家的关系
        self.trust_level = 0.7  # 信任度（影响是否主动提供建议）
        self.last_interaction = None
        
        # 当前关注点
        self.current_concerns: List[str] = []
    
    def process_dialogue(self, player_input: str) -> Dict[str, Any]:
        """
        处理玩家对话
        
        核心功能：理解意图 → 获取情报 → 分析决策 → 回应建议
        """
        self.last_interaction = datetime.now()
        
        # 1. 理解玩家意图
        intent = self._parse_intent(player_input)
        
        # 2. 根据意图执行相应逻辑
        if intent['type'] == 'status_query':
            return self._handle_status_query(intent)
        
        elif intent['type'] == 'position_fix_request':
            return self._handle_position_fix_request(intent)
        
        elif intent['type'] == 'course_change':
            return self._handle_course_change(intent)
        
        elif intent['type'] == 'speed_change':
            return self._handle_speed_change(intent)
        
        elif intent['type'] == 'route_planning':
            return self._handle_route_planning(intent)
        
        elif intent['type'] == 'weather_concern':
            return self._handle_weather_concern(intent)
        
        elif intent['type'] == 'risk_assessment':
            return self._handle_risk_assessment(intent)
        
        else:
            return self._handle_general_dialogue(intent)
    
    def _parse_intent(self, text: str) -> Dict[str, Any]:
        """解析玩家意图"""
        text_lower = text.lower()
        
        # 位置查询
        if any(kw in text_lower for kw in ['位置', '在哪里', '定位', '经纬度', '坐标']):
            return {'type': 'status_query', 'detail': 'position'}
        
        # 请求天文定位
        if any(kw in text_lower for kw in ['观测', '定位', '六分仪', '天文', '测量']):
            return {'type': 'position_fix_request', 'method': 'celestial'}
        
        # 航向变更
        if any(kw in text_lower for kw in ['航向', '转向', '方向', 'heading', 'course']):
            # 提取目标航向
            heading_match = re.search(r'(\d{1,3})\s*[度°]', text)
            direction_match = self._match_direction(text)
            
            return {
                'type': 'course_change',
                'target_heading': int(heading_match.group(1)) if heading_match else None,
                'direction_word': direction_match,
                'text': text
            }
        
        # 速度变更
        if any(kw in text_lower for kw in ['速度', '航速', 'speed', '加速', '减速', '全速', '巡航', '经济']):
            speed_match = re.search(r'(\d{1,2})\s*节', text)
            
            # 解析描述性速度词
            target_speed = None
            if speed_match:
                target_speed = int(speed_match.group(1))
            elif '全速' in text or 'flank' in text_lower:
                target_speed = 30
            elif '巡航' in text or 'cruise' in text_lower:
                target_speed = 20
            elif '经济' in text or 'economy' in text_lower:
                target_speed = 15
            elif '停止' in text or 'stop' in text_lower:
                target_speed = 0
            
            return {
                'type': 'speed_change',
                'target_speed': target_speed,
                'text': text
            }
        
        # 航线规划
        if any(kw in text_lower for kw in ['航线', '路线', '怎么', '建议', '推荐', '规划']):
            return {'type': 'route_planning', 'text': text}
        
        # 天气/海况
        if any(kw in text_lower for kw in ['天气', '海况', '浪', '风', '气象', '能见度']):
            return {'type': 'weather_concern', 'text': text}
        
        # 风险评估
        if any(kw in text_lower for kw in ['风险', '危险', '安全', '威胁', '被发现']):
            return {'type': 'risk_assessment', 'text': text}
        
        return {'type': 'general', 'text': text}
    
    def _match_direction(self, text: str) -> Optional[str]:
        """匹配方向词"""
        directions = {
            '北': 0, '东北': 45, '东': 90, '东南': 135,
            '南': 180, '西南': 225, '西': 270, '西北': 315
        }
        for dir_name, heading in directions.items():
            if dir_name in text:
                return dir_name
        return None
    
    def _handle_position_fix_request(self, intent: Dict) -> Dict[str, Any]:
        """处理定位请求"""
        # 尝试天文定位
        fix = self.nav_system.attempt_celestial_fix(officer_skill=0.85)
        
        if fix:
            # 成功
            reliability = "可靠" if fix.confidence > 0.8 else "一般"
            
            decision = NavigatorDecision(
                decision_type="天文定位",
                description=f"通过{fix.method}确定位置",
                reasoning=[
                    f"使用{fix.method}观测",
                    f"精度约±{fix.accuracy_nm:.1f}海里",
                    f"定位可靠性{fix.confidence*100:.0f}%"
                ],
                risks=[],
                alternatives=["继续航位推测法"] if fix.accuracy_nm > 5 else [],
                recommendation=f"当前位置已确定，精度{reliability}",
                confidence=fix.confidence
            )
            
            return self._format_decision_response(decision)
        
        else:
            # 失败（天气原因）
            sea = self.nav_system.current_sea_state
            
            decision = NavigatorDecision(
                decision_type="定位失败",
                description="无法进行天文定位",
                reasoning=[
                    "天气条件不佳",
                    f"当前{sea.condition.name if sea else '天气恶劣'}"
                ],
                risks=[
                    "继续依赖航位推测法，误差会累积",
                    "长时间无准确位置可能导致迷航"
                ],
                alternatives=[
                    "等待天气好转",
                    "使用无线电测向（但会暴露位置）",
                    "降低航速减少DR误差"
                ],
                recommendation="建议等待2-3小时，或考虑使用无线电测向（有风险）",
                confidence=0.3
            )
            
            return self._format_decision_response(decision)
    
    def _handle_course_change(self, intent: Dict) -> Dict[str, Any]:
        """处理航向变更请求"""
        # 获取目标航向
        target_heading = intent.get('target_heading')
        direction_word = intent.get('direction_word')
        
        if target_heading is None and direction_word:
            direction_map = {'北': 0, '东北': 45, '东': 90, '东南': 135,
                           '南': 180, '西南': 225, '西': 270, '西北': 315}
            target_heading = direction_map.get(direction_word)
        
        if target_heading is None:
            return {
                'success': False,
                'message': '长官，请明确指定航向（如"航向090度"或"转向东北"）',
                'decision': None
            }
        
        # 分析变更的影响
        current_heading = self.game.player_fleet.heading
        turn_angle = (target_heading - current_heading) % 360
        if turn_angle > 180:
            turn_angle -= 360
        
        # 获取情报用于决策
        pos_info = self.nav_system.get_current_position_estimate()
        sea = self.nav_system.current_sea_state
        
        # 决策分析
        reasoning = []
        risks = []
        
        # 转向角度影响
        if abs(turn_angle) > 90:
            reasoning.append(f"大幅转向{abs(turn_angle):.0f}度，需要时间调整编队")
            risks.append("大幅转向期间舰队防空能力暂时下降")
        
        # 海况影响
        if sea and sea.wave_height_ft > 10:
            risks.append(f"恶劣海况（浪高{sea.wave_height_ft:.0f}英尺），转向会增加舰船横摇")
        
        # 位置不确定性
        if pos_info['status'] == 'estimated' and pos_info['accuracy_nm'] > 10:
            risks.append(f"当前位置不确定（误差±{pos_info['accuracy_nm']:.0f}海里），转向后可能偏离预定航线")
        
        # 燃油影响（如果转向增加了距离）
        # 简化：假设每次转向平均增加5%的距离
        fuel_impact = "预计增加5%的燃油消耗"
        
        decision = NavigatorDecision(
            decision_type="航向变更",
            description=f"从{current_heading}度转向{target_heading}度",
            reasoning=reasoning + [fuel_impact],
            risks=risks,
            alternatives=[f"保持当前航向{current_heading}度", "分步小角度转向"],
            recommendation=f"建议执行，但请注意{'；'.join(risks) if risks else '监控编队状态'}",
            confidence=0.8 if not risks else 0.6
        )
        
        # 执行转向
        self.game.player_fleet.set_course(target_heading)
        
        return self._format_decision_response(decision, executed=True)
    
    def _handle_speed_change(self, intent: Dict) -> Dict[str, Any]:
        """处理速度变更请求"""
        target_speed = intent.get('target_speed')
        text = intent.get('text', '')
        
        # 解析描述性速度
        if target_speed is None:
            if '全速' in text or 'flank' in text.lower():
                target_speed = 30
            elif '巡航' in text or 'cruise' in text.lower():
                target_speed = 20
            elif '经济' in text or 'economy' in text.lower():
                target_speed = 15
            elif '停止' in text or 'stop' in text.lower():
                target_speed = 0
        
        if target_speed is None:
            return {
                'success': False,
                'message': '长官，请明确指定速度（如"速度25节"、"全速"或"经济航速"）',
                'decision': None
            }
        
        current_speed = self.game.player_fleet.speed
        
        # 分析影响
        reasoning = []
        risks = []
        
        # 燃油影响（历史真实：油耗与速度立方成正比）
        if target_speed > 0:
            fuel_ratio = (target_speed / max(current_speed, 1)) ** 3
            fuel_change = (fuel_ratio - 1) * 100
            
            if fuel_change > 50:
                reasoning.append(f"高速将大幅增加燃油消耗（约{fuel_change:.0f}%）")
                risks.append("可能无法按计划到达目标区域（燃油不足）")
            elif fuel_change < -30:
                reasoning.append(f"降低速度可节省燃油（约{abs(fuel_change):.0f}%）")
        
        # 被发现风险
        if target_speed >= 28:
            risks.append("高速航行尾迹明显，增加被敌方发现概率")
        
        # 飞行甲板作业
        if target_speed >= 25:
            risks.append("高速航行时飞行甲板摇摆加剧，起降作业风险增加")
        
        # 当前海况影响
        sea = self.nav_system.current_sea_state
        if sea and sea.wave_height_ft > 8 and target_speed > 20:
            risks.append(f"当前海况恶劣，高速航行将加剧舰船摇摆")
        
        decision = NavigatorDecision(
            decision_type="速度变更",
            description=f"速度从{current_speed}节调整至{target_speed}节",
            reasoning=reasoning,
            risks=risks,
            alternatives=["保持当前速度", "使用更经济的速度"] if target_speed > 20 else [],
            recommendation=self._get_speed_recommendation(target_speed, risks),
            confidence=0.9 if not risks else 0.7
        )
        
        # 执行调速
        self.game.player_fleet.set_speed(target_speed)
        
        return self._format_decision_response(decision, executed=True)
    
    def _get_speed_recommendation(self, speed: int, risks: List[str]) -> str:
        """获取速度建议"""
        if speed == 0:
            return "舰队停止。注意：静止不动也是被发现的风险因素。"
        elif speed <= 15:
            return "经济航速，燃油效率高，但到达目的地时间较长。"
        elif speed <= 20:
            return "标准巡航速度，平衡了燃油效率和到达时间。"
        elif speed <= 25:
            return "高速巡航，可以快速到达，但燃油消耗显著增加。"
        else:
            if risks:
                return f"全速航行！{risks[0]}建议谨慎使用。"
            return "全速前进！注意监控燃油消耗。"
    
    def _handle_route_planning(self, intent: Dict) -> Dict[str, Any]:
        """处理航线规划请求"""
        # 获取当前情报
        pos_info = self.nav_system.get_current_position_estimate()
        sea = self.nav_system.current_sea_state
        
        # 可能的航线选项
        routes = []
        
        # 航线1：直接航线（最快但风险高）
        routes.append({
            'name': '直接航线',
            'description': '最短距离前往目标区域',
            'pros': ['时间最短', '燃油最少'],
            'cons': ['可能接近敌军', '被发现风险高'],
            'risk_level': 'high'
        })
        
        # 航线2：迂回航线（安全但慢）
        routes.append({
            'name': '迂回航线',
            'description': '绕道避开可能的敌军位置',
            'pros': ['被发现概率低', '可利用天气掩护'],
            'cons': ['时间增加30%', '燃油消耗增加'],
            'risk_level': 'low'
        })
        
        # 航线3：折中方案
        routes.append({
            'name': '标准航线',
            'description': '平衡速度和安全的航线',
            'pros': ['合理的到达时间', '适中的风险'],
            'cons': ['需要持续侦察'],
            'risk_level': 'medium'
        })
        
        # 根据当前态势推荐
        if sea and sea.condition in [WeatherCondition.OVERCAST, WeatherCondition.RAIN]:
            recommended = '直接航线'  # 天气掩护
            reason = "当前天气条件有利于隐蔽，建议利用机会快速接近"
        elif pos_info.get('accuracy_nm', 0) > 15:
            recommended = '标准航线'
            reason = "当前位置不确定，建议保持谨慎"
        else:
            recommended = '迂回航线'
            reason = "建议采取保守策略，优先确保舰队安全"
        
        # 根据性格调整
        if self.personality == NavigatorPersonality.AGGRESSIVE:
            recommended = '直接航线'
            reason = "时间关键，建议快速接敌"
        elif self.personality == NavigatorPersonality.CONSERVATIVE:
            recommended = '迂回航线'
            reason = "安全第一，建议最大隐蔽"
        
        response = [
            "【航线规划建议】",
            "",
            f"当前位置：{pos_info.get('source', '未知')}",
            f"定位精度：±{pos_info.get('accuracy_nm', 0):.0f}海里",
            "",
            "可选航线：",
        ]
        
        for i, route in enumerate(routes, 1):
            marker = " ← 推荐" if route['name'] == recommended else ""
            response.append(f"{i}. {route['name']}{marker}")
            response.append(f"   {route['description']}")
            response.append(f"   优点：{', '.join(route['pros'])}")
            response.append(f"   缺点：{', '.join(route['cons'])}")
            response.append("")
        
        response.append(f"导航官建议：{recommended}")
        response.append(f"理由：{reason}")
        
        return {
            'success': True,
            'message': '\n'.join(response),
            'decision': None,
            'routes': routes,
            'recommended': recommended
        }
    
    def _handle_status_query(self, intent: Dict) -> Dict[str, Any]:
        """处理状态查询"""
        detail = intent.get('detail', 'general')
        
        if detail == 'position':
            return self._get_detailed_position_report()
        
        # 默认返回导航评估
        report = self.nav_system.get_navigation_assessment()
        
        return {
            'success': True,
            'message': report,
            'decision': None
        }
    
    def _get_detailed_position_report(self) -> Dict[str, Any]:
        """获取详细位置报告"""
        pos_info = self.nav_system.get_current_position_estimate()
        
        # 如果位置未知，尝试进行一次天文定位
        if pos_info['status'] != 'estimated':
            fix = self.nav_system.attempt_celestial_fix(officer_skill=0.85)
            if fix:
                # 重新获取位置信息
                pos_info = self.nav_system.get_current_position_estimate()
            else:
                return {
                    'success': False,
                    'message': '⚠️ 当前位置未知。天气条件不佳，无法进行天文观测定位。建议等待天气好转或考虑使用无线电测向（有风险）。',
                    'decision': None
                }
        
        response = [
            "【位置报告】",
            "",
            f"估算位置：{self._format_lat_lon(pos_info['position'])}",
            f"定位方法：{pos_info['source']}",
            f"定位技术：{pos_info['method']}",
            f"精度：±{pos_info['accuracy_nm']:.1f}海里",
            f"可靠性：{pos_info['reliability']*100:.0f}%",
            f"最后更新：{pos_info['time']}",
        ]
        
        # 如果有多个估算，显示差异
        all_estimates = pos_info.get('all_estimates', [])
        if len(all_estimates) > 1:
            response.append("")
            response.append("【多重估算对比】")
            for est in all_estimates:
                response.append(f"  {est['source']}: ±{est['accuracy']:.1f}海里 "
                              f"(可信度{est['reliability']*100:.0f}%)")
        
        # 位置质量评估
        if pos_info['accuracy_nm'] < 5:
            quality = "优秀"
            recommendation = "位置准确，可以信任"
        elif pos_info['accuracy_nm'] < 10:
            quality = "良好"
            recommendation = "位置较为可靠，建议2-3小时内更新"
        elif pos_info['accuracy_nm'] < 20:
            quality = "一般"
            recommendation = "位置存在不确定性，建议尽快天文定位"
        else:
            quality = "差"
            recommendation = "⚠️ 警告：位置不可靠，必须立即进行天文观测！"
        
        response.extend([
            "",
            f"位置质量：{quality}",
            f"建议：{recommendation}",
        ])
        
        return {
            'success': True,
            'message': '\n'.join(response),
            'decision': None
        }
    
    def _format_decision_response(self, decision: NavigatorDecision, executed: bool = False) -> Dict[str, Any]:
        """格式化决策响应"""
        lines = [
            f"【{decision.decision_type}】",
            "",
            decision.description,
            "",
            "决策依据：",
        ]
        
        for reason in decision.reasoning:
            lines.append(f"  • {reason}")
        
        if decision.risks:
            lines.extend(["", "⚠️ 风险评估："])
            for risk in decision.risks:
                lines.append(f"  • {risk}")
        
        if decision.alternatives:
            lines.extend(["", "替代方案："])
            for alt in decision.alternatives:
                lines.append(f"  - {alt}")
        
        lines.extend(["", f"建议：{decision.recommendation}"])
        
        if executed:
            lines.append("✅ 命令已执行")
        
        return {
            'success': True,
            'message': '\n'.join(lines),
            'decision': decision,
            'executed': executed
        }
    
    def _format_lat_lon(self, pos: Tuple[float, float]) -> str:
        """格式化经纬度"""
        lon, lat = pos
        lat_deg = int(abs(lat))
        lat_min = (abs(lat) - lat_deg) * 60
        lat_dir = 'N' if lat >= 0 else 'S'
        
        lon_deg = int(abs(lon))
        lon_min = (abs(lon) - lon_deg) * 60
        lon_dir = 'W' if lon < 0 else 'E'
        
        return f"{lat_deg}°{lat_min:.1f}'{lat_dir}, {lon_deg}°{lon_min:.1f}'{lon_dir}"
    
    # 其他处理方法占位符
    def _handle_weather_concern(self, intent: Dict) -> Dict[str, Any]:
        sea = self.nav_system.current_sea_state
        if not sea:
            return {'success': False, 'message': '当前海况数据不可用'}
        
        return {
            'success': True,
            'message': f"当前海况：{sea.condition.name}，浪高{sea.wave_height_ft:.1f}英尺，"
                      f"能见度{sea.visibility_nm:.1f}海里",
            'decision': None
        }
    
    def _handle_risk_assessment(self, intent: Dict) -> Dict[str, Any]:
        return {
            'success': True,
            'message': '风险评估功能开发中...',
            'decision': None
        }
    
    def _handle_general_dialogue(self, intent: Dict) -> Dict[str, Any]:
        return {
            'success': True,
            'message': '长官，我是航海参谋，负责舰队导航。您可以询问位置、请求航线建议、'
                      '或下令改变航向和速度。',
            'decision': None
        }
