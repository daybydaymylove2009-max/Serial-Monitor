#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
串口数据通讯监控比较系统 - 主程序入口
"""

import sys
import os
# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from serial_monitor.main_window import MainWindow

def main():
    # 创建应用程序实例
    app = QApplication(sys.argv)
    
    # 设置应用程序属性
    app.setApplicationName("串口数据通讯监控比较系统")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("SerialMonitor")
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()