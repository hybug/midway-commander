# -*- coding: utf-8 -*-
"""
Flask后端应用 - 完整版

支持：
- 回合制游戏流程
- 自然语言对话（参谋）
- 电报系统（外部单位）
- 地图系统
- 命令系统
"""

import os
import sys
import json
import time
import threading
from datetime import datetime
from flask import Flask, render_template, jsonify, request, Response

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game import MidwayCommanderGame
from core.telegram_system import TelegramPriority
from core.game_clock import GamePhase
from core.communication_system import CommunicationType

app = Flask(__name__, 
    template_folder='templates',
    static_folder='static'
)

# 游戏实例（单例模式）
game_instance = None
game_lock = threading.Lock()

def get_game():
    """获取游戏实例（线程安全）"""
    global game_instance
    with game_lock:
        if game_instance is None:
            game_instance = MidwayCommanderGame()
        return game_instance

# ============== 页面路由 ==============

@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')

# ============== 游戏控制API ==============

@app.route('/api/game/start', methods=['POST'])
def start_game():
    """开始游戏"""
    game = get_game()
    result = game.start_game()
    return jsonify(result)

@app.route('/api/game/status', methods=['GET'])
def get_status():
    """获取游戏状态"""
    game = get_game()
    
    return jsonify({
        'success': True,
        'game_state': game.get_game_state() if hasattr(game, 'get_game_state') else {
            'is_running': game.is_running,
            'turn': game.game_clock.turn_number,
            'time': game.game_clock.get_formatted_time(),
            'phase': game.game_clock.current_phase.value,
            'fleet': game.player_fleet.get_status_report() if game.player_fleet else None,
            'aviation': game.aviation.get_status_report() if game.aviation else None,
        },
        'turn_info': game.game_clock.get_turn_summary()
    })

@app.route('/api/game/command', methods=['POST'])
def process_command():
    """处理玩家命令/对话"""
    game = get_game()
    data = request.get_json()
    command = data.get('command', '')
    
    if not command:
        return jsonify({'success': False, 'error': '命令不能为空'})
    
    result = game.process_player_command(command)
    
    return jsonify(result)

@app.route('/api/game/next-phase', methods=['POST'])
def next_phase():
    """进入下一阶段"""
    game = get_game()
    result = game.next_phase()
    return jsonify(result)

@app.route('/api/game/end-turn', methods=['POST'])
def end_turn():
    """立即结束当前回合"""
    game = get_game()
    result = game._end_turn_now()
    return jsonify(result)

# ============== 通信API ==============

@app.route('/api/communicate', methods=['POST'])
def communicate():
    """
    统一通信接口
    根据recipient自动判断是对话还是电报
    """
    game = get_game()
    data = request.get_json()
    
    recipient = data.get('recipient', '')
    message = data.get('message', '')
    
    if not recipient or not message:
        return jsonify({'success': False, 'error': '收件人和消息不能为空'})
    
    record = game.communication.communicate(
        recipient, message, game._get_game_context()
    )
    
    return jsonify({
        'success': True,
        'record': record.to_dict(),
        'type': record.comm_type.name
    })

@app.route('/api/communicate/pending', methods=['GET'])
def get_pending_messages():
    """获取待处理消息"""
    game = get_game()
    
    comm_type = request.args.get('type')
    if comm_type:
        comm_type = CommunicationType[comm_type.upper()]
    
    pending = game.communication.get_pending_messages(comm_type)
    
    return jsonify({
        'success': True,
        'count': len(pending),
        'messages': [p.to_dict() for p in pending]
    })

@app.route('/api/communicate/dialogue/<staff_id>', methods=['GET'])
def get_dialogue_history(staff_id):
    """获取与参谋的对话历史"""
    game = get_game()
    history = game.communication.get_dialogue_history(staff_id)
    
    return jsonify({
        'success': True,
        'staff_id': staff_id,
        'history': history
    })

# ============== 地图API ==============

@app.route('/api/map/status', methods=['GET'])
def get_map_status():
    """获取地图状态"""
    game = get_game()
    
    return jsonify({
        'success': True,
        'map': game.map.to_dict(),
        'weather': game.map.weather,
        'tf17_position': game.map.get_fleet_relative_position('TF17', 'midway'),
        'tf16_position': game.map.get_fleet_relative_position('TF16', 'midway') if 'TF16' in game.map.unit_positions else None
    })

@app.route('/api/map/fleet/<fleet_id>/position', methods=['GET'])
def get_fleet_position(fleet_id):
    """获取舰队位置"""
    game = get_game()
    
    position = game.map.get_fleet_relative_position(fleet_id, 'midway')
    
    return jsonify({
        'success': True,
        'fleet_id': fleet_id,
        'position': position
    })

# ============== 电报API（兼容旧版） ==============

@app.route('/api/telegrams', methods=['GET'])
def get_telegrams():
    """获取未读电报"""
    game = get_game()
    pending = game.communication.get_pending_messages(CommunicationType.TELEGRAM)
    
    # 标记为已读
    for record in pending:
        game.communication.mark_as_read(record.id)
    
    return jsonify({
        'success': True,
        'count': len(pending),
        'telegrams': [p.to_dict() for p in pending]
    })

@app.route('/api/telegrams/send', methods=['POST'])
def send_telegram():
    """发送电报"""
    game = get_game()
    data = request.get_json()
    
    recipient = data.get('recipient', '')
    content = data.get('content', '')
    
    if not recipient or not content:
        return jsonify({'success': False, 'error': '收件人和内容不能为空'})
    
    record = game.communication.communicate(
        recipient, content, game._get_game_context()
    )
    
    # 生成AI回复（如果是外部单位）
    if recipient.lower() in ['spruance', '斯普鲁恩斯']:
        response = game._generate_ai_response('spruance', content)
    else:
        response = "收到，请等待回复。"
    
    return jsonify({
        'success': True,
        'telegram_id': record.id,
        'recipient': recipient,
        'response': response
    })

# ============== 航空API ==============

@app.route('/api/aviation/status', methods=['GET'])
def get_aviation_status():
    """获取航空状态"""
    game = get_game()
    
    return jsonify({
        'success': True,
        'status': game.aviation.get_status_report()
    })

# ============== 舰队API ==============

@app.route('/api/fleet/status', methods=['GET'])
def get_fleet_status():
    """获取舰队状态"""
    game = get_game()
    
    return jsonify({
        'success': True,
        'fleet': game.player_fleet.get_status_report() if game.player_fleet else None,
        'position': game.map.get_fleet_relative_position('TF17', 'midway')
    })

@app.route('/api/fleet/course', methods=['POST'])
def set_course():
    """设置航向"""
    game = get_game()
    data = request.get_json()
    
    heading = data.get('heading', 0)
    speed = data.get('speed')
    
    game.player_fleet.set_course(heading, speed)
    
    return jsonify({
        'success': True,
        'heading': heading,
        'speed': speed or game.player_fleet.speed
    })

# ============== 轮询API ==============

@app.route('/api/game/poll', methods=['GET'])
def poll_updates():
    """轮询更新"""
    game = get_game()
    
    # 获取待处理消息
    pending = game.communication.get_pending_messages()
    
    # 获取游戏状态
    return jsonify({
        'success': True,
        'time': game.game_clock.get_formatted_time(),
        'turn': game.game_clock.turn_number,
        'phase': game.game_clock.current_phase.value,
        'phase_name': game.game_clock.get_phase_name(),
        'new_telegrams': len([p for p in pending if p.comm_type == CommunicationType.TELEGRAM]),
        'telegrams': [{
            'id': p.id,
            'sender': p.sender,
            'content': p.content
        } for p in pending if p.comm_type == CommunicationType.TELEGRAM],
        'pending_messages': game.pending_messages[-3:] if game.pending_messages else [],
        'fleet': game.player_fleet.get_status_report() if game.player_fleet else None,
        'aviation': game.aviation.get_status_report() if game.aviation else None,
        'game_ended': game.game_ended,
        'victory': game.victory
    })

# ============== 阶段信息API ==============

@app.route('/api/phase/info', methods=['GET'])
def get_phase_info():
    """获取当前阶段信息"""
    game = get_game()
    
    phases = [{
        'value': p.value,
        'name': game.game_clock.get_phase_name(p),
        'is_current': p == game.game_clock.current_phase
    } for p in GamePhase]
    
    return jsonify({
        'success': True,
        'current_phase': game.game_clock.current_phase.value,
        'phase_name': game.game_clock.get_phase_name(),
        'all_phases': phases
    })

# ============== 错误处理 ==============

@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

# ============== 主入口 ==============

if __name__ == '__main__':
    print("=" * 60)
    print("中途岛战役电报指挥游戏 - v0.3.0")
    print("Midway Telegram Commander - Natural Language Edition")
    print("访问: http://localhost:5005")
    print("=" * 60)
    
    # 初始化游戏
    game = get_game()
    
    app.run(
        host='0.0.0.0',
        port=5005,
        debug=True,
        threaded=True,
        use_reloader=False
    )
