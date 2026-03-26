# -*- coding: utf-8 -*-
"""
游戏启动脚本

运行方式:
    python run.py
    
或:
    python app.py
"""

import os
import sys

def check_dependencies():
    """检查依赖"""
    try:
        import flask
        print("✓ Flask已安装")
    except ImportError:
        print("✗ Flask未安装，正在安装...")
        os.system(f"{sys.executable} -m pip install flask flask-cors -q")
        print("✓ Flask安装完成")

def main():
    """主函数"""
    print("=" * 60)
    print("中途岛战役电报指挥游戏 - 启动器")
    print("=" * 60)
    
    # 检查依赖
    check_dependencies()
    
    # 导入并运行应用
    from app import app
    
    print("\n启动服务器...")
    print("访问地址: http://localhost:5000")
    print("按 Ctrl+C 停止服务器")
    print("=" * 60 + "\n")
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        use_reloader=False,
        threaded=True
    )

if __name__ == '__main__':
    main()
