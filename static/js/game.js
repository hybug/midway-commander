/**
 * 游戏主逻辑脚本
 * Midway Commander - Game Logic
 */

// 游戏状态
const GameState = {
    isRunning: false,
    currentTurn: 1,
    currentPhase: '',
    playerName: '弗莱彻少将',
    pendingMessages: [],
    lastPollTime: 0
};

// 初始化游戏
function initGame() {
    console.log('🎮 Initializing Midway Commander...');
    
    // 绑定事件
    bindEvents();
    
    // 开始游戏
    startGame();
    
    // 开始轮询
    startPolling();
    
    // 聚焦输入框
    document.getElementById('command-input').focus();
}

// 绑定事件
function bindEvents() {
    const input = document.getElementById('command-input');
    const sendBtn = document.getElementById('send-btn');
    const nextPhaseBtn = document.getElementById('next-phase-btn');
    
    // 发送命令
    input.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendCommand();
        }
    });
    
    sendBtn.addEventListener('click', sendCommand);
    
    // 下一阶段
    nextPhaseBtn.addEventListener('click', nextPhase);
}

// 开始游戏
async function startGame() {
    try {
        const response = await fetch('/api/game/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        
        const data = await response.json();
        
        if (data.success) {
            GameState.isRunning = true;
            updateDisplay(data);
            addSystemMessage('游戏开始！欢迎来到中途岛战役指挥终端。');
            addSystemMessage('你可以直接与参谋对话，如输入"勃朗宁，准备起飞侦察机"');
        }
    } catch (error) {
        console.error('Failed to start game:', error);
        addSystemMessage('连接失败，请刷新页面重试。');
    }
}

// 发送命令
async function sendCommand() {
    const input = document.getElementById('command-input');
    const command = input.value.trim();
    
    if (!command) return;
    
    input.value = '';
    
    // 显示玩家输入
    addPlayerMessage(command);
    
    try {
        const response = await fetch('/api/game/command', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ command: command })
        });
        
        const data = await response.json();
        
        if (data.success) {
            handleResponse(data);
        } else {
            addSystemMessage(data.message || '命令执行失败');
        }
    } catch (error) {
        console.error('Command failed:', error);
        addSystemMessage('通信故障，请重试。');
    }
}

// 处理响应
function handleResponse(data) {
    // 根据响应类型处理
    switch (data.type) {
        case 'dialogue':
            // 参谋对话响应
            addDialogueMessage(data.staff, data.response, data.player_message);
            break;
        case 'telegram':
            // 电报响应
            addTelegramMessage(data.recipient, data.content, data.response);
            break;
        case 'map_info':
            // 地图信息
            addSystemMessage(data.message);
            break;
        case 'status':
            // 状态报告
            addSystemMessage(data.message, true);
            break;
        default:
            // 默认文本响应
            if (data.message) {
                addSystemMessage(data.message);
            }
    }
    
    // 更新显示
    updateDisplay(data);
}

// 进入下一阶段
async function nextPhase() {
    try {
        const response = await fetch('/api/game/next-phase', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        
        const data = await response.json();
        
        if (data.success) {
            if (data.turn_ended) {
                addSystemMessage(`═══ 第${data.new_turn}回合开始 ═══`);
            } else {
                addSystemMessage(`→ 进入${data.phase_name}`);
            }
            updateDisplay(data);
        }
    } catch (error) {
        console.error('Next phase failed:', error);
    }
}

// 更新显示
function updateDisplay(data) {
    // 更新时间显示
    if (data.turn || data.turn_info) {
        const turn = data.turn || data.turn_info?.turn_number;
        const time = data.time || data.turn_info?.current_time;
        const phase = data.phase || data.turn_info?.current_phase;
        
        if (turn) document.getElementById('turn-display').textContent = turn;
        if (time) {
            // 提取时间部分
            const timeMatch = time.match(/(\d{2}:\d{2})/);
            document.getElementById('time-display').textContent = timeMatch ? timeMatch[1] : time;
        }
        if (phase) {
            const phaseNames = {
                'intelligence': '情报',
                'decision': '决策',
                'execution': '执行',
                'resolution': '结算'
            };
            document.getElementById('phase-display').textContent = phaseNames[phase] || phase;
        }
    }
    
    // 更新面板数据
    if (data.game_state) {
        updatePanels(data.game_state);
    }
}

// 更新面板
function updatePanels(state) {
    // 更新舰队面板
    if (state.fleet) {
        document.getElementById('fleet-position').textContent = 
            state.fleet.position ? '已定位' : '未知';
        document.getElementById('fleet-heading').textContent = state.fleet.heading || '--';
        document.getElementById('fleet-speed').textContent = state.fleet.speed || '--';
    }
    
    // 更新航空面板
    if (state.aviation) {
        const av = state.aviation;
        document.getElementById('ready-planes').textContent = av.ready_planes || '--';
        document.getElementById('cap-count').textContent = av.cap_size || '--';
    }
}

// 轮询更新
async function pollUpdates() {
    try {
        const response = await fetch('/api/game/poll');
        const data = await response.json();
        
        if (data.success) {
            // 更新显示
            updateDisplay(data);
            
            // 处理新消息
            if (data.new_telegrams > 0) {
                data.telegrams.forEach(tg => {
                    addTelegramMessage(tg.sender, tg.content);
                });
            }
            
            // 处理待处理消息
            if (data.pending_messages) {
                data.pending_messages.forEach(msg => {
                    addSystemMessage(msg);
                });
            }
        }
    } catch (error) {
        console.error('Poll failed:', error);
    }
}

// 开始轮询
function startPolling() {
    // 每3秒轮询一次
    setInterval(pollUpdates, 3000);
}

// ========== 消息显示函数 ==========

// 添加系统消息
function addSystemMessage(text, isDetailed = false) {
    const display = document.getElementById('comm-display');
    
    // 清除初始提示
    if (display.querySelector('.boot-line')) {
        display.innerHTML = '';
    }
    
    const msgDiv = document.createElement('div');
    msgDiv.className = 'comm-message comm-type-system';
    msgDiv.innerHTML = `
        <div class="comm-sender" style="color: #888;">[系统]</div>
        <div style="white-space: pre-wrap; font-size: ${isDetailed ? '11px' : '12px'};">${escapeHtml(text)}</div>
        <div style="color: #1a8c1a; font-size: 10px; margin-top: 3px;">${getTimestamp()}</div>
    `;
    
    display.appendChild(msgDiv);
    scrollToBottom();
}

// 添加玩家消息
function addPlayerMessage(text) {
    const display = document.getElementById('comm-display');
    
    const msgDiv = document.createElement('div');
    msgDiv.className = 'comm-message';
    msgDiv.style.borderLeftColor = '#33ffff';
    msgDiv.style.background = 'rgba(51, 255, 255, 0.05)';
    msgDiv.innerHTML = `
        <div class="comm-sender" style="color: #33ffff;">> ${escapeHtml(GameState.playerName)}</div>
        <div>${escapeHtml(text)}</div>
    `;
    
    display.appendChild(msgDiv);
    scrollToBottom();
}

// 添加参谋对话消息
function addDialogueMessage(staffName, response, playerMessage) {
    const display = document.getElementById('comm-display');
    
    const msgDiv = document.createElement('div');
    msgDiv.className = 'comm-message comm-type-dialogue';
    msgDiv.innerHTML = `
        <div class="comm-sender">🗣️ ${capitalizeFirst(staffName)}</div>
        <div style="white-space: pre-wrap;">${escapeHtml(response)}</div>
        <div style="color: #1a8c1a; font-size: 10px; margin-top: 3px;">${getTimestamp()}</div>
    `;
    
    display.appendChild(msgDiv);
    scrollToBottom();
}

// 添加电报消息
function addTelegramMessage(sender, content, response = null) {
    const display = document.getElementById('comm-display');
    
    const msgDiv = document.createElement('div');
    msgDiv.className = 'comm-message comm-type-telegram';
    msgDiv.innerHTML = `
        <div class="comm-sender">📜 电报 - ${escapeHtml(sender)}</div>
        <div style="font-family: monospace; font-size: 11px;">${escapeHtml(content)}</div>
        ${response ? `<div style="margin-top: 5px; padding-top: 5px; border-top: 1px dashed #666; color: #ff6;">回复: ${escapeHtml(response)}</div>` : ''}
        <div style="color: #888; font-size: 10px; margin-top: 3px;">${getTimestamp()}</div>
    `;
    
    display.appendChild(msgDiv);
    scrollToBottom();
}

// 添加无线电消息
function addRadioMessage(sender, content) {
    const display = document.getElementById('comm-display');
    
    const msgDiv = document.createElement('div');
    msgDiv.className = 'comm-message comm-type-radio';
    msgDiv.innerHTML = `
        <div class="comm-sender">📻 ${escapeHtml(sender)}</div>
        <div style="color: #ff6666;">${escapeHtml(content)}</div>
        <div style="color: #888; font-size: 10px; margin-top: 3px;">${getTimestamp()}</div>
    `;
    
    display.appendChild(msgDiv);
    scrollToBottom();
}

// ========== 工具函数 ==========

// HTML转义
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 获取时间戳
function getTimestamp() {
    const now = new Date();
    return now.toLocaleTimeString('zh-CN', { hour12: false });
}

// 首字母大写
function capitalizeFirst(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

// 滚动到底部
function scrollToBottom() {
    const display = document.getElementById('comm-display');
    display.scrollTop = display.scrollHeight;
}

// 导出函数供全局使用
window.initGame = initGame;
window.insertCommand = insertCommand;
