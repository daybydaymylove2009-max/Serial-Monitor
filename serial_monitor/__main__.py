#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
串口数据通讯监控比较系统 - 包入口点
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from serial_monitor.main import main

if __name__ == "__main__":
    main()