# AGENTS.md - 中途岛战役电报指挥游戏 (Midway Telegram Commander)

## 项目概述

**中途岛战役电报指挥游戏**是一款以二战太平洋战争中途岛战役为背景的策略游戏。玩家扮演美军第17特遣舰队（TF17）指挥官弗莱彻少将，通过自然语言与参谋沟通并指挥舰队作战。

- **版本**: 0.3.0 (自然语言对话版)
- **语言**: 中文（代码注释和文档均为中文）
- **游戏机制**: 回合制 + 自然语言对话
- **UI风格**: 二战电子管终端 / CRT绿屏风格

## 核心玩法

### 自然语言沟通

游戏的核心创新是**自然语言沟通机制**：

1. **与同船参谋对话** - 使用自然语言直接对话
   ```
   玩家: "勃朗宁，准备起飞侦察机"
   勃朗宁: "明白，立即执行。技术备注：预计需要15分钟完成起飞和编队。"
   [系统：已执行 launch_recon 命令]
   ```

2. **与外部单位电报** - 使用正式电报格式
   ```
   玩家: "发给 斯普鲁恩斯 请求配合攻击"
   系统: "📜 电报已发送至 斯普鲁恩斯"
   斯普鲁恩斯: "收到你的命令。将按指示执行。TF16准备就绪。"
   ```

3. **参谋行为模型**
   - 参谋回复 = Prompt设定 + 玩家输入 + 游戏环境信息
   - 每个参谋有自己的专业领域和性格特点
   - 参谋只能执行其专业领域内的命令
   - 超出权限时会婉拒并建议联系相关人员

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.x + Flask |
| 前端 | HTML5 + CSS3 + 原生JavaScript |
| 通信 | RESTful API + 轮询 |
| 地图 | 自定义坐标系统 |
| AI对话 | Prompt模板 + 模拟LLM（可接入真实大模型） |

## 项目结构

```
midway_commander/
├── app.py                       # Flask后端主文件
├── run.py                       # 开发环境启动脚本
├── main.py                      # 命令行版本入口
├── game.py                      # 游戏主类（整合版）
├── requirements.txt             # 依赖列表
├── README.md                    # 用户文档
├── AGENTS.md                    # 开发文档（本文件）
│
├── core/                        # 核心系统
│   ├── telegram_system.py       # 电报系统
│   ├── game_clock.py            # 回合制游戏时钟
│   ├── event_system.py          # 事件系统
│   ├── turn_manager.py          # 回合管理器
│   ├── map_system.py            # ⭐ 地图系统
│   ├── command_system.py        # ⭐ 命令系统
│   └── communication_system.py  # ⭐ 通信系统（对话+电报）
│
├── commanders/                  # AI指挥官
│   ├── base_commander.py        # 基础指挥官类
│   ├── spruance.py              # 斯普鲁恩斯（外部）
│   ├── browning.py              # 勃朗宁
│   ├── seligman.py              # 塞利格曼
│   └── __init__.py
│
├── staff/                       # 参谋系统
│   ├── staff_manager.py         # 参谋管理器
│   ├── naval_staff.py           # 海军参谋
│   ├── aviation_staff.py        # 航空参谋
│   └── dialogue_system.py       # ⭐ 参谋对话系统 + Prompt配置
│
├── aviation/                    # 航空管理
│   ├── plane.py                 # 飞机类
│   ├── squadron.py              # 中队类
│   ├── strike_wave.py           # 攻击波次
│   └── aviation_manager.py      # 航空管理器
│
├── fleet/                       # 舰队管理
│   ├── ship.py                  # 舰船类
│   ├── fleet.py                 # 舰队类
│   └── resource_manager.py      # 资源管理
│
├── scenarios/                   # 战役场景
│   └── midway_scenario.py       # 中途岛战役场景
│
├── utils/                       # 工具模块
│   ├── text_formatter.py        # 文本格式化
│   └── random_events.py         # 随机事件
│
├── templates/                   # HTML模板
│   └── index.html               # ⭐ 二战电子管风格主页面
│
└── static/                      # 静态文件
    └── css/
        └── retro_terminal.css   # ⭐ CRT绿屏风格样式
    └── js/
        └── game.js              # 前端脚本
```

## 核心系统详解

### 1. 地图系统 (`core/map_system.py`)

```python
class TacticalMap:
    """战术地图 - 中途岛战役区域"""
    
    # 关键特性
    - 经纬度坐标系统
    - 距离和方位计算
    - 探测概率计算（基于天气、高度）
    - 舰队位置跟踪
    - 搜索扇区管理
```

**主要功能**:
- 单位位置管理
- 距离/方位计算
- 探测机制（基于天气条件）
- 战术位置描述（相对于中途岛）

### 2. 命令系统 (`core/command_system.py`)

```python
class Command:
    """命令定义"""
    id: str                    # 命令ID
    name: str                  # 显示名称
    category: CommandCategory  # 类别
    permission: CommandPermission  # 执行权限
    patterns: List[str]        # 自然语言匹配模式（正则）
    handler: Callable          # 执行函数
```

**命令类别**:
- NAVIGATION - 航行相关
- AVIATION - 航空相关
- COMBAT - 战斗相关
- COMMUNICATION - 通信相关
- GENERAL - 通用命令

**权限等级**:
- PLAYER - 玩家可直接执行
- STAFF - 参谋可执行
- AI_COMMANDER - AI指挥官可执行

### 3. 通信系统 (`core/communication_system.py`)

整合语言对话和电报的统一接口：

```python
class CommunicationManager:
    """通信管理器"""
    
    # 同船单位（语言对话）
    ONBOARD_STAFF = {
        'browning': '勃朗宁大校',
        'seligman': '塞利格曼中校',
        'navigation': '导航官',
        ...
    }
    
    # 外部单位（电报）
    EXTERNAL_UNITS = {
        'spruance': '斯普鲁恩斯少将 (TF16)',
        'pilot': '飞行员',
        ...
    }
    
    def communicate(recipient, message):
        # 自动判断使用对话还是电报
```

### 4. 参谋对话系统 (`staff/dialogue_system.py`)

**Prompt配置结构**:

```python
@dataclass
class StaffPrompt:
    role_name: str              # 角色名称
    role_title: str             # 角色头衔
    personality: str            # 性格特点
    expertise: List[str]        # 专业领域
    system_prompt: str          # 系统Prompt模板
    response_templates: dict    # 回复模板（模拟LLM多样性）
    
    # 回复风格
    tone_formality: float       # 正式程度
    tone_conciseness: float     # 简洁程度
```

**预设参谋配置**:

| 参谋 | 性格 | 专业领域 | 特点 |
|------|------|----------|------|
| 勃朗宁 | 高效、急躁、忠诚 | 通信协调、参谋管理 | 执行速度快，理解字面 |
| 塞利格曼 | 技术专家、谨慎 | 航空作战、攻击方案 | 关注技术细节，提专业建议 |
| 导航官 | 精确、冷静 | 航海、航线规划 | 快速计算最优航线 |
| 情报官 | 神秘、谨慎 | 情报分析、敌情评估 | 不透露情报来源 |
| 航空官 | 热情、专业 | 舰载机管理、飞行调度 | 关心飞行员和飞机状态 |

**对话处理流程**:

```
玩家输入
    ↓
意图分析（问候/询问/命令/确认）
    ↓
匹配专业领域
    ↓
生成回复（Prompt + 上下文 + 模板）
    ↓
提取命令建议
    ↓
执行匹配专业的命令
    ↓
返回回复 + 执行结果
```

## 游戏机制设计

### 角色行为模型

角色的行为由以下因素共同决定：

```
角色行为 = f(Prompt设定, 玩家沟通, 游戏环境信息)
```

**Prompt设定**: 角色的基础性格、专业领域、说话风格  
**玩家沟通**: 玩家的自然语言输入  
**游戏环境**: 当前时间、天气、舰队状态、敌情等

### 随机性设计

1. **探测随机性** - 基于距离、天气、高度的概率计算
2. **回复多样性** - 同一意图有多种回复模板
3. **参谋个性** - 不同参谋对同一命令反应不同
4. **事件触发** - 随机接触报告、情报更新

### 命令执行流程

```
玩家输入: "勃朗宁，准备起飞侦察机搜索东北方向"
    ↓
解析收件人: 勃朗宁
    ↓
语言对话处理
    ↓
意图分析: 命令
    ↓
提取命令: launch_recon (匹配勃朗宁专业领域)
    ↓
生成回复: "明白，立即执行..."
    ↓
执行命令: 发射侦察机
    ↓
返回: 回复 + 执行结果
```

## 回合制机制

```
回合结构: 每回合15分钟，共20回合（07:00-12:00）

第N回合
├── 情报阶段 (INTEL)
│   ├── 接收电报
│   ├── 处理侦察报告
│   └── 更新情报
├── 决策阶段 (DECISION) ⬅ 主要玩家操作阶段
│   ├── 与参谋对话
│   ├── 发送电报
│   └── 下达命令
├── 执行阶段 (EXECUTION)
│   ├── 执行玩家命令
│   ├── AI参谋行动
│   └── 舰队移动
└── 结算阶段 (RESOLUTION)
    ├── 战斗结算
    ├── 事件触发
    └── 状态更新
```

## UI设计风格

### 二战电子管 / CRT绿屏风格

**颜色方案**:
```css
--phosphor-primary: #33ff33;    /* 荧光绿 */
--phosphor-dim: #1a8c1a;        /* 暗绿 */
--phosphor-bright: #66ff66;     /* 亮绿 */
--phosphor-glow: rgba(51, 255, 51, 0.6);  /* 发光效果 */
--screen-bg: #0a0f0a;           /* 屏幕背景 */
```

**视觉效果**:
- CRT扫描线 (`repeating-linear-gradient`)
- 屏幕发光 (`box-shadow`)
- 文字发光 (`text-shadow`)
- 玻璃反光效果
- 闪烁动画 (`@keyframes flicker`)
- 金属边框和螺丝细节

**字体**: Courier New (等宽字体，模拟终端)

## API接口

### 通信API

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/communicate` | POST | 统一通信接口（自动判断对话/电报） |
| `/api/communicate/pending` | GET | 获取待处理消息 |
| `/api/communicate/dialogue/<staff_id>` | GET | 获取对话历史 |

### 地图API

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/map/status` | GET | 获取地图状态 |
| `/api/map/fleet/<fleet_id>/position` | GET | 获取舰队位置 |

### 游戏控制API

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/game/start` | POST | 开始游戏 |
| `/api/game/command` | POST | 执行命令/对话 |
| `/api/game/next-phase` | POST | 进入下一阶段 |
| `/api/game/poll` | GET | 轮询更新 |

## 配置 Kimi API

参谋对话系统默认调用 **Kimi API (Moonshot)** 生成回复。

### 环境变量

```bash
export MOONSHOT_API_KEY="your-api-key-here"
```

### 模型配置

在 `_make_api_call` 方法中可以调整参数：

```python
data = {
    "model": "moonshot-v1-8k",  # 模型版本
    "messages": messages,
    "temperature": 0.7,         # 创造性程度
    "max_tokens": 200           # 回复长度限制
}
```

### API 回退机制

如果 API 调用失败（网络问题、密钥无效等），系统会自动回退到**模板生成模式**，确保游戏可正常运行。

## 扩展开发

### 添加新的参谋

1. 在 `staff/dialogue_system.py` 中创建Prompt配置:

```python
NEW_OFFICER_PROMPT = StaffPrompt(
    role_name="新参谋",
    role_title="上尉",
    personality="性格描述...",
    expertise=["专业领域1", "专业领域2"],
    response_templates={
        "greeting": ["问候语1", "问候语2"],
        "acknowledge": ["确认回复1", "确认回复2"],
        # ...
    }
)
```

2. 在 `STAFF_PROMPTS` 字典中注册

3. 在 `CommunicationManager.ONBOARD_STAFF` 中添加映射

### 添加新的命令

在 `core/command_system.py` 中:

```python
def create_custom_commands() -> List[Command]:
    return [
        Command(
            id="custom_command",
            name="自定义命令",
            description="命令描述",
            category=CommandCategory.GENERAL,
            permission=CommandPermission.PLAYER,
            patterns=[
                r"自定义模式(?P<param>\d+)",
            ],
            parameters={
                "param": ("参数说明", True),
            },
            handler=custom_handler
        )
    ]
```

### 接入真实大模型

修改 `staff/dialogue_system.py` 中的 `_generate_response_from_template` 方法:

```python
def _generate_response_from_template(self, prompt: StaffPrompt, ...):
    # 替换为真实LLM调用
    system_prompt = prompt.format_system_prompt(game_context)
    
    response = call_llm_api(
        system_prompt=system_prompt,
        user_message=player_message,
        history=dialogue.get_history()
    )
    
    return parse_llm_response(response)
```

## 注意事项

1. **Prompt工程** - 参谋的Prompt配置是游戏体验的关键
2. **命令匹配** - 自然语言到命令的匹配需要精心设计正则
3. **性能考虑** - LLM调用可能有延迟，考虑添加加载提示
4. **随机性平衡** - 确保随机事件不会破坏游戏平衡

## 版本历史

- **v0.3.0** - 自然语言对话版
  - 参谋Prompt系统
  - 自然语言命令解析
  - 地图系统
  - CRT终端UI风格
  
- **v0.2.0** - 回合制版本
  - 4阶段回合流程
  
- **v0.1.0** - 初始版本
  - 基础电报系统
  - 实时制时钟
