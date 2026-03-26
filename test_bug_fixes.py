# -*- coding: utf-8 -*-
"""
Bug修复测试

测试两个高优先级Bug的修复：
1. 燃料计算逻辑错误 - 油耗应与速度立方成正比
2. 速度边界值处理 - 速度应限制在0-35节范围内
"""

import sys
sys.path.insert(0, '/home/hanyu/workspace/midway_commander')

from fleet.resource_manager import ResourceManager
from fleet.fleet import Fleet
from fleet.ship import Ship, ShipType


def test_fuel_calculation():
    """测试燃料计算逻辑"""
    print("=" * 60)
    print("【Bug 1 测试】燃料计算逻辑")
    print("=" * 60)
    
    resources = ResourceManager(fuel_total=10000, fuel_consumed=0)
    
    print("\n不同速度下的油耗率（吨/小时）:")
    print("-" * 40)
    
    test_speeds = [0, 10, 15, 20, 25, 30, 35]
    base_consumption = None
    
    for speed in test_speeds:
        consumption = resources._get_actual_consumption_rate(speed)
        if speed == 15:
            base_consumption = consumption
            ratio = 1.0
        elif base_consumption and base_consumption > 0:
            ratio = consumption / base_consumption
        else:
            ratio = 0.0
        
        # 理论比例: (speed/15)^3
        theoretical_ratio = (speed / 15) ** 3 if speed > 0 else 0
        
        print(f"  {speed:2d}节: {consumption:6.1f}吨/小时 | 比例: {ratio:.2f}x | 理论: {theoretical_ratio:.2f}x")
    
    print("\n续航时间测试（假设燃油10000吨）:")
    print("-" * 40)
    
    for speed in [15, 30]:
        status = resources.get_fuel_status(speed)
        hours = status['hours_remaining']
        distance = status['nautical_miles_remaining']
        print(f"  {speed}节: 续航{hours:.1f}小时, 航程{distance:.0f}海里")
    
    # 验证：30节续航应为15节的1/8 (因为 (30/15)^3 = 8)
    status_15 = resources.get_fuel_status(15)
    status_30 = resources.get_fuel_status(30)
    
    ratio = status_15['hours_remaining'] / status_30['hours_remaining'] if status_30['hours_remaining'] > 0 else 0
    expected_ratio = (30 / 15) ** 3  # = 8
    
    print(f"\n验证：15节续航 / 30节续航 = {ratio:.1f}x (应约等于 {expected_ratio:.0f}x)")
    
    if abs(ratio - expected_ratio) < 0.1:
        print("✅ 燃料计算逻辑正确！")
        return True
    else:
        print("❌ 燃料计算逻辑错误！")
        return False


def test_speed_boundary():
    """测试速度边界值处理"""
    print("\n" + "=" * 60)
    print("【Bug 2 测试】速度边界值处理")
    print("=" * 60)
    
    # 创建测试舰队
    fleet = Fleet(
        id="TEST",
        name="测试舰队",
        ships=[
            Ship(id="ship1", name="测试舰1", ship_type=ShipType.CARRIER, nation="USA", max_speed=35),
        ]
    )
    
    test_cases = [
        # (输入速度, 期望速度, 描述)
        (15, 15, "正常速度"),
        (30, 30, "高速"),
        (35, 35, "最大速度"),
        (40, 35, "超出上限应截断为35"),
        (50, 35, "严重超出上限应截断为35"),
        (0, 0, "停止"),
        (-5, 0, "负速度应归零"),
        (-10, 0, "严重负速度应归零"),
    ]
    
    print("\n测试 set_speed 方法:")
    print("-" * 40)
    
    all_passed = True
    for input_speed, expected, description in test_cases:
        fleet.set_speed(input_speed)
        actual = fleet.speed
        passed = actual == expected
        status = "✅" if passed else "❌"
        print(f"  {status} {description}: 输入{input_speed:3d}节 -> 实际{actual:2d}节 (期望{expected:2d}节)")
        if not passed:
            all_passed = False
    
    print("\n测试 set_course 方法（含速度参数）:")
    print("-" * 40)
    
    for input_speed, expected, description in test_cases:
        fleet.set_course(90, input_speed)  # 航向东，指定速度
        actual = fleet.speed
        passed = actual == expected
        status = "✅" if passed else "❌"
        print(f"  {status} {description}: 输入{input_speed:3d}节 -> 实际{actual:2d}节 (期望{expected:2d}节)")
        if not passed:
            all_passed = False
    
    if all_passed:
        print("\n✅ 速度边界值处理正确！")
        return True
    else:
        print("\n❌ 速度边界值处理存在错误！")
        return False


def test_fuel_consumption_over_time():
    """测试随时间推移的燃油消耗"""
    print("\n" + "=" * 60)
    print("【附加测试】时间推移燃油消耗")
    print("=" * 60)
    
    resources = ResourceManager(fuel_total=10000, fuel_consumed=0)
    
    print("\n模拟15节航行4小时:")
    resources.set_speed(15)
    initial_fuel = resources.get_fuel_status()['remaining']
    
    for hour in range(1, 5):
        resources.update(1.0)  # 更新1小时
        status = resources.get_fuel_status()
        consumed = 10000 - status['remaining']
        print(f"  第{hour}小时: 已消耗 {consumed:.1f}吨, 剩余 {status['remaining']:.1f}吨")
    
    print("\n模拟30节航行4小时:")
    resources = ResourceManager(fuel_total=10000, fuel_consumed=0)
    resources.set_speed(30)
    
    for hour in range(1, 5):
        resources.update(1.0)  # 更新1小时
        status = resources.get_fuel_status()
        consumed = 10000 - status['remaining']
        print(f"  第{hour}小时: 已消耗 {consumed:.1f}吨, 剩余 {status['remaining']:.1f}吨")
    
    # 验证：30节的消耗应该是15节的8倍
    print("\n验证: 30节消耗速度应是15节的8倍 (实际比率: {:.1f}x)".format(
        resources._get_actual_consumption_rate(30) / resources._get_actual_consumption_rate(15)
    ))


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("中途岛指挥官 - Bug修复验证测试")
    print("=" * 60)
    
    results = []
    
    # 运行测试
    results.append(("燃料计算逻辑", test_fuel_calculation()))
    results.append(("速度边界值处理", test_speed_boundary()))
    test_fuel_consumption_over_time()
    
    # 汇总结果
    print("\n" + "=" * 60)
    print("【测试汇总】")
    print("=" * 60)
    
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"  {name}: {status}")
    
    all_passed = all(r[1] for r in results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 所有测试通过！Bug修复成功！")
    else:
        print("⚠️ 部分测试失败，请检查修复代码")
    print("=" * 60)
    
    sys.exit(0 if all_passed else 1)
