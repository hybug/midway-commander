# -*- coding: utf-8 -*-
"""
中途岛战役电报指挥游戏 - 主入口
Midway Telegram Commander - Main Entry Point

运行方式:
    python main.py

游戏说明:
    本游戏是一款以二战太平洋战争中途岛战役为背景的策略游戏。
    玩家扮演美军第17特遣舰队（TF17）指挥官弗莱彻少将，
    通过电报接收信息并下达命令，指挥舰队作战。

    游戏特点:
    - 电报系统模拟真实的海军通信延迟和误读
    - AI指挥官具有独特的性格和能力
    - 参谋系统协助处理各种作战任务
    - 航空管理系统管理舰载机的出击和回收
"""

import sys
import os

# 添加项目目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game import MidwayCommanderGame


def print_banner():
    """打印游戏横幅"""
    banner = """
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║     ███╗   ███╗██╗██████╗ ██╗    ██╗ █████╗ ██╗   ██╗        ║
    ║     ████╗ ████║██║██╔══██╗██║    ██║██╔══██╗╚██╗ ██╔╝        ║
    ║     ██╔████╔██║██║██║  ██║██║ █╗ ██║███████║ ╚████╔╝         ║
    ║     ██║╚██╔╝██║██║██║  ██║██║███╗██║██╔══██║  ╚██╔╝          ║
    ║     ██║ ╚═╝ ██║██║██████╔╝╚███╔███╔╝██║  ██║   ██║           ║
    ║     ╚═╝     ╚═╝╚═╝╚═════╝  ╚══╝╚══╝ ╚═╝  ╚═╝   ╚═╝           ║
    ║                                                               ║
    ║              电 报 指 挥 游 戏                                  ║
    ║                                                               ║
    ║                    1942年6月4日                                ║
    ║                      中途岛战役                                 ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_instructions():
    """打印游戏说明"""
    instructions = """
【游戏背景】
1942年6月4日，太平洋战争的关键战役——中途岛战役爆发。
你是指挥美军第17特遣舰队（TF17）的弗莱彻少将。
你的旗舰是航空母舰"约克城"号。

【你的任务】
- 通过电报与友军和参谋沟通
- 指挥舰载机侦察和攻击
- 发现并歼灭日军机动部队

【通信对象】
- 斯普鲁恩斯少将（TF16）：友军舰队指挥官
- 勃朗宁大校（参谋长）：协助战术指挥
- 塞利格曼中校（作战参谋）：负责空中作战计划

【游戏提示】
- 输入 'help' 查看所有可用命令
- 电报通信有延迟，请耐心等待回复
- 情报可能不准确，需要多方验证
- 时间流逝可以调整（speed命令）

按 Enter 开始游戏...
"""
    print(instructions)
    input()


def main():
    """主函数"""
    print_banner()
    print_instructions()
    
    try:
        game = MidwayCommanderGame()
        game.run_interactive()
    except KeyboardInterrupt:
        print("\n\n游戏已退出")
    except Exception as e:
        print(f"\n游戏出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
