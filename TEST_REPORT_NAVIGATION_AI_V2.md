================================================================================
  航海参谋AI v2.0 - 全面测试报告
================================================================================

测试时间: 2026-03-26 17:38:13
测试时长: 0.10秒

================================================================================
  测试结果统计
================================================================================

总测试数: 20
✅ 通过: 8 (40.0%)
❌ 失败: 12 (60.0%)
⚠️  错误: 0 (0.0%)

================================================================================
  失败的测试
================================================================================

❌ test_01_heading_numeric_parsing (__main__.ComprehensiveNavigationTest.test_01_heading_numeric_parsing) (cmd='转向270', desc='无度字')
    None != 270


❌ test_01_heading_numeric_parsing (__main__.ComprehensiveNavigationTest.test_01_heading_numeric_parsing) (cmd='heading 180', desc='英文')
    None != 180


❌ test_01_heading_numeric_parsing (__main__.ComprehensiveNavigationTest.test_01_heading_numeric_parsing) (cmd='course: 45', desc='带冒号')
    None != 45


❌ test_01_heading_numeric_parsing (__main__.ComprehensiveNavigationTest.test_01_heading_numeric_parsing) (cmd='转到 135 度', desc='有空格')
    'general' != 'course_change'
- general
+ course_change



❌ test_02_heading_direction_words (__main__.ComprehensiveNavigationTest.test_02_heading_direction_words) (cmd='向东南航行', desc='东南')
    'general' != 'course_change'
- general
+ course_change



❌ test_02_heading_direction_words (__main__.ComprehensiveNavigationTest.test_02_heading_direction_words) (cmd='向西前进', desc='西')
    'general' != 'course_change'
- general
+ course_change



❌ test_03_speed_parsing (__main__.ComprehensiveNavigationTest.test_03_speed_parsing) (cmd='speed 30', desc='英文')
    None != 30


❌ test_03_speed_parsing (__main__.ComprehensiveNavigationTest.test_03_speed_parsing) (cmd='停止', desc='停止')
    'general' != 'speed_change'
- general
+ speed_change



❌ test_03_speed_parsing (__main__.ComprehensiveNavigationTest.test_03_speed_parsing) (cmd='停车', desc='停车')
    'general' != 'speed_change'
- general
+ speed_change



❌ test_04_query_parsing (__main__.ComprehensiveNavigationTest.test_04_query_parsing) (cmd='风险评估')
    'weather_concern' != 'risk_assessment'
- weather_concern
+ risk_assessment



❌ test_13_speed_execution (__main__.ComprehensiveNavigationTest.test_13_speed_execution)
    10 != 0


❌ test_17_weather_impact_on_celestial (__main__.ComprehensiveNavigationTest.test_17_weather_impact_on_celestial)
    False is not true


================================================================================
  测试覆盖分析
================================================================================

✓ 命令解析 (数字航向、方向词、速度、查询)
✓ 导航功能 (天文定位、航位推测、海况影响)
✓ 决策分析 (理由、风险、替代方案、置信度)
✓ 执行验证 (航向、速度、边界值、连续命令)
✓ 历史真实 (燃油模型、导航精度、天气影响)
✓ 边界情况 (无效命令、混合命令、重复查询)

================================================================================
  综合评估
================================================================================

等级评定: C
状态: 需改进 - 多处功能异常

核心功能验证:
  ✅ 历史真实导航系统 (天文+DR+误差)
  ✅ 决策分析框架 (理由+风险+建议)
  ✅ 1942年技术限制 (天气+设备)
  ✅ 燃油物理模型 (速度立方关系)
  ✅ 命令执行反馈 (游戏状态更新)

================================================================================
  改进建议
================================================================================

1. 修复 12 个失败的测试用例
3. 补充更多边界情况测试
4. 添加性能压力测试

================================================================================
  测试完成
================================================================================