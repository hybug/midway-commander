# 部署说明

## 本地开发环境

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行开发服务器

```bash
python run.py
```

或

```bash
python app.py
```

访问: http://localhost:5000

## 生产环境部署

### 使用 Gunicorn

```bash
# 安装gunicorn
pip install gunicorn

# 运行
 gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### 使用 Docker

创建 `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

构建并运行:

```bash
docker build -t midway-commander .
docker run -p 5000:5000 midway-commander
```

### 使用 Nginx 反向代理

Nginx配置示例:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /api/events/stream {
        proxy_pass http://127.0.0.1:5000;
        proxy_http_version 1.1;
        proxy_set_header Connection '';
        proxy_buffering off;
        cache_control no-cache;
    }
}
```

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `FLASK_ENV` | 运行环境 | `production` |
| `FLASK_DEBUG` | 调试模式 | `False` |
| `PORT` | 服务端口 | `5000` |

## 文件说明

- `app.py` - Flask应用主文件
- `run.py` - 开发环境启动脚本
- `main.py` - 命令行版本入口
- `test_api.py` - API测试脚本

## 目录结构

```
midway_commander/
├── app.py              # Flask后端
├── run.py              # 启动脚本
├── main.py             # 命令行版本
├── test_api.py         # API测试
├── requirements.txt    # 依赖列表
├── README.md           # 项目说明
├── DEPLOY.md           # 部署说明
│
├── core/               # 核心系统
├── commanders/         # AI指挥官
├── staff/              # 参谋系统
├── aviation/           # 航空管理
├── fleet/              # 舰队管理
├── scenarios/          # 战役场景
├── utils/              # 工具模块
│
├── templates/          # HTML模板
│   └── index.html
├── static/             # 静态文件
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── game.js
```

## 注意事项

1. 生产环境请使用Gunicorn或uWSGI，不要使用Flask开发服务器
2. SSE（Server-Sent Events）需要Nginx特殊配置
3. 建议启用HTTPS以支持音频播放等功能
