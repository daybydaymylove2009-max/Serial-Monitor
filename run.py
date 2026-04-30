#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
串口数据通讯监控比较系统 - 启动脚本
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 直接运行主模块
if __name__ == "__main__":
    from serial_monitor.main import main
    main()