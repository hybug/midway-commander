# -*- coding: utf-8 -*-
"""
参谋管理系统 (Staff Management Module)

管理TF17参谋部的各个职能参谋，包括：
- 参谋长 (Chief of Staff)
- 作战参谋 (Operations Officer)
- 航空参谋 (Aviation Officer)
- 航海参谋 (Navigation Officer)
- 情报参谋 (Intelligence Officer)
"""

from .staff_manager import StaffManager, StaffRole
from .naval_staff import NavalStaff, NavigationOfficer, IntelligenceOfficer
from .aviation_staff import AviationStaff, AviationOfficer, OrdnanceOfficer

__all__ = [
    'StaffManager', 'StaffRole',
    'NavalStaff', 'NavigationOfficer', 'IntelligenceOfficer',
    'AviationStaff', 'AviationOfficer', 'OrdnanceOfficer'
]
