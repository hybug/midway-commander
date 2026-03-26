# -*- coding: utf-8 -*-
"""
API测试脚本

测试Flask后端API功能
"""

import sys
import json
sys.path.insert(0, '/mnt/okcomputer/output/midway_commander')

from app import app, get_game

def test_api():
    """测试API"""
    client = app.test_client()
    
    print("=" * 60)
    print("API功能测试")
    print("=" * 60)
    
    # 1. 测试主页
    print("\n1. 测试主页...")
    response = client.get('/')
    print(f"   状态码: {response.status_code}")
    print(f"   内容长度: {len(response.data)} bytes")
    assert response.status_code == 200
    
    # 2. 测试游戏状态
    print("\n2. 测试游戏状态API...")
    response = client.get('/api/game/status')
    print(f"   状态码: {response.status_code}")
    data = response.get_json()
    print(f"   响应: {json.dumps(data, indent=2, ensure_ascii=False)[:200]}...")
    assert response.status_code == 200
    assert data['success'] == True
    
    # 3. 开始游戏
    print("\n3. 测试开始游戏API...")
    response = client.post('/api/game/start')
    print(f"   状态码: {response.status_code}")
    data = response.get_json()
    print(f"   响应: {json.dumps(data, indent=2, ensure_ascii=False)}")
    assert response.status_code == 200
    assert data['success'] == True
    
    # 4. 发送电报
    print("\n4. 测试发送电报API...")
    response = client.post('/api/telegrams/send',
                          json={
                              'recipient': 'spruance',
                              'content': '测试电报内容',
                              'priority': 'PRIORITY'
                          })
    print(f"   状态码: {response.status_code}")
    data = response.get_json()
    print(f"   响应: {json.dumps(data, indent=2, ensure_ascii=False)}")
    assert response.status_code == 200
    assert data['success'] == True
    
    # 5. 获取电报
    print("\n5. 测试获取电报API...")
    response = client.get('/api/telegrams')
    print(f"   状态码: {response.status_code}")
    data = response.get_json()
    print(f"   电报数量: {data['count']}")
    assert response.status_code == 200
    
    # 6. 执行命令
    print("\n6. 测试执行命令API...")
    response = client.post('/api/game/command',
                          json={'command': '状态'})
    print(f"   状态码: {response.status_code}")
    data = response.get_json()
    print(f"   响应: {json.dumps(data, indent=2, ensure_ascii=False)[:300]}...")
    assert response.status_code == 200
    assert data['success'] == True
    
    # 7. 获取航空状态
    print("\n7. 测试航空状态API...")
    response = client.get('/api/aviation/status')
    print(f"   状态码: {response.status_code}")
    data = response.get_json()
    print(f"   响应: {json.dumps(data, indent=2, ensure_ascii=False)[:300]}...")
    assert response.status_code == 200
    
    # 8. 获取舰队状态
    print("\n8. 测试舰队状态API...")
    response = client.get('/api/fleet/status')
    print(f"   状态码: {response.status_code}")
    data = response.get_json()
    print(f"   响应: {json.dumps(data, indent=2, ensure_ascii=False)[:300]}...")
    assert response.status_code == 200
    
    # 9. 设置时间流速
    print("\n9. 测试设置时间流速API...")
    response = client.post('/api/game/speed',
                          json={'speed': 'FAST'})
    print(f"   状态码: {response.status_code}")
    data = response.get_json()
    print(f"   响应: {json.dumps(data, indent=2, ensure_ascii=False)}")
    assert response.status_code == 200
    assert data['success'] == True
    
    print("\n" + "=" * 60)
    print("✓ 所有API测试通过！")
    print("=" * 60)

if __name__ == '__main__':
    test_api()
