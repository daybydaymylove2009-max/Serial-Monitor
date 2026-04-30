#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
主窗口类 - 实现串口数据通讯监控比较系统的用户界面
"""

import sys
import os
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QComboBox, QPushButton, QTextEdit, QGroupBox,
    QTabWidget, QSplitter, QFrame, QSizePolicy,
    QCheckBox, QSlider, QLineEdit, QDateEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QFileDialog, QMessageBox, QApplication, QButtonGroup, QRadioButton,
    QListWidget, QListWidgetItem, QMenuBar, QMenu, QAction
)
from PyQt5.QtCore import Qt, QTimer, QDate
from PyQt5.QtGui import QFont, QColor, QPalette, QTextCursor, QTextCharFormat
import serial
import serial.tools.list_ports
import json
import numpy as np
from datetime import datetime
import pyqtgraph as pg

import pyqtgraph as pg

import pyqtgraph as pg

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("串口数据通讯监控比较系统")
        
        # 设置窗口大小
        self.resize(1200, 800)
        
        # 将窗口居中显示
        self.center_window()
        
        # 初始化变量
        self.serial_port1 = None
        self.serial_port2 = None
        self.serial_ports = []  # 用于自动检测模式和手动模式
        self.is_connected = False
        self.is_simulating = False
        self.simulation_timer = QTimer()
        self.simulation_timer.timeout.connect(self.generate_simulated_data)
        
        # 数据存储
        self.chart_data = {
            'sensor1': [0] * 30,
            'sensor2': [0] * 30,
            'sensor3': [0] * 30,
            'sensor4': [0] * 30,
            'timestamps': [''] * 30
        }
        self.historical_data = []
        self.received_data_count = 0
        self.sent_data_count = 0
        self.data_rate = 0
        self.last_update_time = 0
        
        # 设置
        self.data_format = 'decimal'  # decimal, hex, binary
        self.chart_refresh_rate = 500  # ms
        self.auto_save = True
        self.anomaly_threshold = 20  # %
        
        # 创建UI
        self.init_ui()
        
        # 初始化图表
        self.init_charts()
        
        # 初始化串口列表
        self.refresh_available_ports()
        
        # 初始化自动检测
        self.auto_detect_ports()
        
    def init_ui(self):
        """初始化用户界面"""
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout(central_widget)
        
        # 创建左侧面板
        left_panel = self.create_left_panel()
        main_layout.addWidget(left_panel, 1)
        
        # 创建右侧主内容区
        right_panel = self.create_right_panel()
        main_layout.addWidget(right_panel, 3)
        
        # 创建状态栏
        self.create_status_bar()
        
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        # 退出动作
        exit_action = QAction('退出', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助')
        
        # 关于动作
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about_dialog)
        help_menu.addAction(about_action)
        
    def show_about_dialog(self):
        """显示关于对话框"""
        about_text = """
        <h2>串口数据通讯监控比较系统</h2>
        <p><b>版本:</b> 1.0.0</p>
        <p><b>功能描述:</b> 一个具有图形界面的串口数据通讯监控比较系统，支持实时数据监控、历史数据查看、数据比较分析等功能。</p>
        <p><b>功能特性:</b></p>
        <ul>
            <li>实时串口数据监控</li>
            <li>历史数据存储与查看</li>
            <li>多传感器数据比较分析</li>
            <li>数据异常检测与可视化</li>
            <li>模拟数据生成</li>
            <li>数据导出功能</li>
        </ul>
        <p><b>开发信息:</b></p>
        <p><b>版权声明:</b> © 2025 智博网络. 保留所有权利。</p>
        <p><b>程序制作:</b> 虚网人。</p>
        """
        
        msg_box = QMessageBox()
        msg_box.setWindowTitle("关于 串口数据通讯监控比较系统")
        msg_box.setTextFormat(Qt.RichText)
        msg_box.setText(about_text)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.exec_()

    def center_window(self):
        """将窗口居中显示"""
        # 获取屏幕几何信息
        screen = QApplication.primaryScreen()
        screen_geometry = screen.availableGeometry()
        
        # 计算窗口居中位置
        x = (screen_geometry.width() - self.width()) // 2
        y = (screen_geometry.height() - self.height()) // 2
        
        # 移动窗口到居中位置
        self.move(x, y)

    def create_left_panel(self):
        """创建左侧面板"""
        panel = QFrame()
        panel.setFrameStyle(QFrame.StyledPanel)
        layout = QVBoxLayout(panel)
        
        # 串口模式选择
        mode_group = QGroupBox("串口模式")
        mode_layout = QVBoxLayout(mode_group)
        
        # 移除原有的单选按钮，使用新的模式选择方式
        # 现在根据选择的串口数量自动判断是单COM口模式还是多COM口模式
        
        layout.addWidget(mode_group)
        
        # 串口配置组
        self.config_group = QGroupBox("串口配置")
        config_layout = QVBoxLayout()
        self.config_group.setLayout(config_layout)
        
        # 串口选择区域（整合了原来的自动和手动模式）
        port_selection_group = QGroupBox("选择串口")
        port_selection_layout = QVBoxLayout(port_selection_group)
        
        # 可用串口列表
        self.available_ports_list = QListWidget()
        self.available_ports_list.setSelectionMode(QListWidget.MultiSelection)
        self.available_ports_list.itemSelectionChanged.connect(self.on_port_selection_changed)
        port_selection_layout.addWidget(self.available_ports_list)
        
        # 刷新按钮
        self.refresh_ports_btn = QPushButton("刷新串口列表")
        self.refresh_ports_btn.clicked.connect(self.refresh_available_ports)
        port_selection_layout.addWidget(self.refresh_ports_btn)
        
        # 模式信息显示
        self.mode_info_label = QLabel("当前模式: 未选择串口")
        self.mode_info_label.setStyleSheet("QLabel { color: blue; font-weight: bold; }")
        port_selection_layout.addWidget(self.mode_info_label)
        
        config_layout.addWidget(port_selection_group)
        
        # 串口配置区域
        self.port_settings_area = QVBoxLayout()
        config_layout.addLayout(self.port_settings_area)
        
        # 初始化串口设置区域
        self.port_settings_widgets = []
        
        layout.addWidget(self.config_group)
        
        # 连接控制组
        control_group = QGroupBox("连接控制")
        control_layout = QVBoxLayout(control_group)
        
        self.connect_btn = QPushButton("连接")
        self.connect_btn.clicked.connect(self.toggle_connection)
        control_layout.addWidget(self.connect_btn)
        
        # 自动检测按钮
        self.detect_ports_btn = QPushButton("检测串口")
        self.detect_ports_btn.clicked.connect(self.refresh_available_ports)
        control_layout.addWidget(self.detect_ports_btn)
        
        layout.addWidget(control_group)
        
        # 模拟数据组
        simulate_group = QGroupBox("模拟数据生成")
        simulate_layout = QVBoxLayout(simulate_group)
        
        self.simulate_checkbox = QCheckBox("启用模拟数据")
        self.simulate_checkbox.stateChanged.connect(self.toggle_simulation)
        simulate_layout.addWidget(self.simulate_checkbox)
        
        # 模拟COM端口选项
        self.simulate_com_checkbox = QCheckBox("模拟COM端口行为")
        self.simulate_com_checkbox.setChecked(True)  # 默认启用
        simulate_layout.addWidget(self.simulate_com_checkbox)
        
        # 模拟数据控制按钮
        simulation_control_layout = QHBoxLayout()
        self.start_simulation_btn = QPushButton("开始模拟")
        self.start_simulation_btn.clicked.connect(self.start_simulation)
        self.start_simulation_btn.setEnabled(False)  # 默认禁用，需要启用模拟数据后才能使用
        
        self.pause_simulation_btn = QPushButton("暂停模拟")
        self.pause_simulation_btn.clicked.connect(self.pause_simulation)
        self.pause_simulation_btn.setEnabled(False)
        
        self.stop_simulation_btn = QPushButton("停止模拟")
        self.stop_simulation_btn.clicked.connect(self.stop_simulation)
        self.stop_simulation_btn.setEnabled(False)
        
        simulation_control_layout.addWidget(self.start_simulation_btn)
        simulation_control_layout.addWidget(self.pause_simulation_btn)
        simulation_control_layout.addWidget(self.stop_simulation_btn)
        simulate_layout.addLayout(simulation_control_layout)
        
        # 更新频率
        freq_layout = QHBoxLayout()
        freq_layout.addWidget(QLabel("更新频率:"))
        self.frequency_slider = QSlider(Qt.Horizontal)
        self.frequency_slider.setRange(100, 2000)
        self.frequency_slider.setValue(1000)
        self.frequency_slider.setTickPosition(QSlider.TicksBelow)
        self.frequency_slider.setTickInterval(100)
        self.frequency_slider.valueChanged.connect(self.update_frequency_label)
        freq_layout.addWidget(self.frequency_slider)
        simulate_layout.addLayout(freq_layout)
        
        self.frequency_label = QLabel("1000ms")
        simulate_layout.addWidget(self.frequency_label)
        
        # 异常概率
        anomaly_layout = QHBoxLayout()
        anomaly_layout.addWidget(QLabel("异常概率:"))
        self.anomaly_slider = QSlider(Qt.Horizontal)
        self.anomaly_slider.setRange(0, 30)
        self.anomaly_slider.setValue(5)
        self.anomaly_slider.setTickPosition(QSlider.TicksBelow)
        self.anomaly_slider.setTickInterval(5)
        self.anomaly_slider.valueChanged.connect(self.update_anomaly_label)
        anomaly_layout.addWidget(self.anomaly_slider)
        simulate_layout.addLayout(anomaly_layout)
        
        self.anomaly_label = QLabel("5%")
        simulate_layout.addWidget(self.anomaly_label)
        
        layout.addWidget(simulate_group)
        
        # 保存配置按钮
        save_config_btn = QPushButton("保存配置")
        save_config_btn.clicked.connect(self.save_config)
        layout.addWidget(save_config_btn)
        
        # 添加弹簧以填充空间
        layout.addStretch()
        
        # 连接模拟数据复选框的状态变化信号
        self.simulate_checkbox.stateChanged.connect(self.on_simulate_checkbox_changed)
        
        # 初始化串口列表
        self.refresh_available_ports()
        
        return panel
        
    def create_right_panel(self):
        """创建右侧主内容区"""
        panel = QFrame()
        layout = QVBoxLayout(panel)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        self.tab_widget.addTab(self.create_realtime_tab(), "实时监控")
        self.tab_widget.addTab(self.create_historical_tab(), "历史数据")
        self.tab_widget.addTab(self.create_comparison_tab(), "数据比较")
        self.tab_widget.addTab(self.create_analysis_tab(), "数据分析")
        
        layout.addWidget(self.tab_widget)
        
        return panel
        
    def create_realtime_tab(self):
        """创建实时监控选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 传感器图表区域
        charts_layout = QGridLayout()
        
        # 传感器1图表
        self.sensor1_group = QGroupBox("传感器1数据")
        sensor1_layout = QVBoxLayout(self.sensor1_group)
        self.sensor1_value_label = QLabel("0.00 mV")
        sensor1_layout.addWidget(self.sensor1_value_label)
        self.sensor1_plot = pg.PlotWidget()
        self.sensor1_plot.setFixedHeight(200)
        sensor1_layout.addWidget(self.sensor1_plot)
        charts_layout.addWidget(self.sensor1_group, 0, 0)
        
        # 传感器2图表
        self.sensor2_group = QGroupBox("传感器2数据")
        sensor2_layout = QVBoxLayout(self.sensor2_group)
        self.sensor2_value_label = QLabel("0.00 mV")
        sensor2_layout.addWidget(self.sensor2_value_label)
        self.sensor2_plot = pg.PlotWidget()
        self.sensor2_plot.setFixedHeight(200)
        sensor2_layout.addWidget(self.sensor2_plot)
        charts_layout.addWidget(self.sensor2_group, 0, 1)
        
        # 传感器3图表
        self.sensor3_group = QGroupBox("传感器3数据")
        sensor3_layout = QVBoxLayout(self.sensor3_group)
        self.sensor3_value_label = QLabel("0.00 mV")
        sensor3_layout.addWidget(self.sensor3_value_label)
        self.sensor3_plot = pg.PlotWidget()
        self.sensor3_plot.setFixedHeight(200)
        sensor3_layout.addWidget(self.sensor3_plot)
        charts_layout.addWidget(self.sensor3_group, 1, 0)
        
        # 传感器4图表
        self.sensor4_group = QGroupBox("传感器4数据")
        sensor4_layout = QVBoxLayout(self.sensor4_group)
        self.sensor4_value_label = QLabel("0.00 mV")
        sensor4_layout.addWidget(self.sensor4_value_label)
        self.sensor4_plot = pg.PlotWidget()
        self.sensor4_plot.setFixedHeight(200)
        sensor4_layout.addWidget(self.sensor4_plot)
        charts_layout.addWidget(self.sensor4_group, 1, 1)
        
        layout.addLayout(charts_layout)
        
        # 系统状态区域
        status_group = QGroupBox("系统状态")
        status_layout = QHBoxLayout(status_group)
        
        self.status_label = QLabel("正常")
        status_layout.addWidget(QLabel("状态:"))
        status_layout.addWidget(self.status_label)
        
        self.status_gauge = pg.PlotWidget()
        self.status_gauge.setFixedHeight(150)
        self.status_gauge.setFixedWidth(150)
        status_layout.addWidget(self.status_gauge)
        
        layout.addWidget(status_group)
        
        # 原始数据显示区域
        raw_data_group = QGroupBox("原始数据")
        raw_data_layout = QVBoxLayout(raw_data_group)
        
        raw_data_controls = QHBoxLayout()
        self.clear_data_btn = QPushButton("清空")
        self.clear_data_btn.clicked.connect(self.clear_raw_data)
        self.save_data_btn = QPushButton("保存")
        self.save_data_btn.clicked.connect(self.save_data)
        raw_data_controls.addWidget(self.clear_data_btn)
        raw_data_controls.addWidget(self.save_data_btn)
        raw_data_layout.addLayout(raw_data_controls)
        
        self.raw_data_text = QTextEdit()
        self.raw_data_text.setReadOnly(True)
        raw_data_layout.addWidget(self.raw_data_text)
        
        layout.addWidget(raw_data_group)
        
        return tab
        
    def create_historical_tab(self):
        """创建历史数据选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 历史数据控制区域
        control_group = QGroupBox("数据筛选")
        control_layout = QHBoxLayout(control_group)
        
        control_layout.addWidget(QLabel("日期范围:"))
        self.date_from = QDateEdit()
        self.date_from.setDate(QDate.currentDate().addDays(-7))
        self.date_from.setDisplayFormat("yyyy-MM-dd")
        control_layout.addWidget(self.date_from)
        
        control_layout.addWidget(QLabel("至"))
        self.date_to = QDateEdit()
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setDisplayFormat("yyyy-MM-dd")
        control_layout.addWidget(self.date_to)
        
        control_layout.addWidget(QLabel("传感器:"))
        self.history_sensor_combo = QComboBox()
        self.history_sensor_combo.addItems(["所有传感器", "传感器1", "传感器2", "传感器3", "传感器4"])
        control_layout.addWidget(self.history_sensor_combo)
        
        self.load_history_btn = QPushButton("加载数据")
        self.load_history_btn.clicked.connect(self.load_historical_data)
        control_layout.addWidget(self.load_history_btn)
        
        layout.addWidget(control_group)
        
        # 历史数据图表
        self.history_plot = pg.PlotWidget()
        self.history_plot.setFixedHeight(300)
        layout.addWidget(self.history_plot)
        
        # 历史数据表格
        table_group = QGroupBox("历史数据记录")
        table_layout = QVBoxLayout(table_group)
        
        table_controls = QHBoxLayout()
        self.export_csv_btn = QPushButton("导出CSV")
        self.export_csv_btn.clicked.connect(self.export_csv)
        self.export_excel_btn = QPushButton("导出Excel")
        self.export_excel_btn.clicked.connect(self.export_excel)
        table_controls.addWidget(self.export_csv_btn)
        table_controls.addWidget(self.export_excel_btn)
        table_layout.addLayout(table_controls)
        
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(6)
        self.history_table.setHorizontalHeaderLabels(["时间戳", "传感器1", "传感器2", "传感器3", "传感器4", "状态"])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table_layout.addWidget(self.history_table)
        
        layout.addWidget(table_group)
        
        return tab
        
    def create_comparison_tab(self):
        """创建数据比较选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 比较控制区域
        control_group = QGroupBox("比较设置")
        control_layout = QHBoxLayout(control_group)
        
        control_layout.addWidget(QLabel("比较类型:"))
        self.comparison_type_combo = QComboBox()
        self.comparison_type_combo.addItems(["传感器间比较", "时间序列比较", "阈值比较"])
        control_layout.addWidget(self.comparison_type_combo)
        
        control_layout.addWidget(QLabel("传感器:"))
        self.sensor1_compare_checkbox = QCheckBox("传感器1")
        self.sensor1_compare_checkbox.setChecked(True)
        self.sensor2_compare_checkbox = QCheckBox("传感器2")
        self.sensor2_compare_checkbox.setChecked(True)
        self.sensor3_compare_checkbox = QCheckBox("传感器3")
        self.sensor3_compare_checkbox.setChecked(True)
        self.sensor4_compare_checkbox = QCheckBox("传感器4")
        self.sensor4_compare_checkbox.setChecked(True)
        
        sensor_layout = QHBoxLayout()
        sensor_layout.addWidget(self.sensor1_compare_checkbox)
        sensor_layout.addWidget(self.sensor2_compare_checkbox)
        sensor_layout.addWidget(self.sensor3_compare_checkbox)
        sensor_layout.addWidget(self.sensor4_compare_checkbox)
        control_layout.addLayout(sensor_layout)
        
        self.compare_data_btn = QPushButton("比较数据")
        self.compare_data_btn.clicked.connect(self.compare_data)
        control_layout.addWidget(self.compare_data_btn)
        
        layout.addWidget(control_group)
        
        # 比较图表
        self.comparison_plot = pg.PlotWidget()
        self.comparison_plot.setFixedHeight(300)
        layout.addWidget(self.comparison_plot)
        
        # 比较结果
        result_group = QGroupBox("比较结果分析")
        result_layout = QVBoxLayout(result_group)
        self.comparison_result_text = QTextEdit()
        self.comparison_result_text.setReadOnly(True)
        self.comparison_result_text.setPlainText("请选择比较类型并点击\"比较数据\"按钮查看分析结果。")
        result_layout.addWidget(self.comparison_result_text)
        layout.addWidget(result_group)
        
        return tab
        
    def create_analysis_tab(self):
        """创建数据分析选项卡"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 数据统计区域
        stats_layout = QHBoxLayout()
        
        # 数据统计组
        stat_group = QGroupBox("数据统计")
        stat_layout = QVBoxLayout(stat_group)
        
        stat_grid = QGridLayout()
        
        stat_grid.addWidget(QLabel("平均值:"), 0, 0)
        self.stat_avg_label = QLabel("0.00")
        stat_grid.addWidget(self.stat_avg_label, 0, 1)
        
        stat_grid.addWidget(QLabel("最大值:"), 1, 0)
        self.stat_max_label = QLabel("0.00")
        stat_grid.addWidget(self.stat_max_label, 1, 1)
        
        stat_grid.addWidget(QLabel("最小值:"), 2, 0)
        self.stat_min_label = QLabel("0.00")
        stat_grid.addWidget(self.stat_min_label, 2, 1)
        
        stat_grid.addWidget(QLabel("标准差:"), 3, 0)
        self.stat_std_label = QLabel("0.00")
        stat_grid.addWidget(self.stat_std_label, 3, 1)
        
        stat_layout.addLayout(stat_grid)
        
        stat_sensor_layout = QHBoxLayout()
        stat_sensor_layout.addWidget(QLabel("选择传感器:"))
        self.stat_sensor_combo = QComboBox()
        self.stat_sensor_combo.addItems(["传感器1", "传感器2", "传感器3", "传感器4"])
        stat_sensor_layout.addWidget(self.stat_sensor_combo)
        stat_layout.addLayout(stat_sensor_layout)
        
        stats_layout.addWidget(stat_group)
        
        # 异常检测组
        anomaly_group = QGroupBox("异常检测")
        anomaly_layout = QVBoxLayout(anomaly_group)
        
        self.detect_anomalies_btn = QPushButton("检测异常")
        self.detect_anomalies_btn.clicked.connect(self.detect_anomalies)
        anomaly_layout.addWidget(self.detect_anomalies_btn)
        
        self.anomaly_plot = pg.PlotWidget()
        self.anomaly_plot.setFixedHeight(200)
        anomaly_layout.addWidget(self.anomaly_plot)
        
        anomaly_info_layout = QHBoxLayout()
        anomaly_info_layout.addWidget(QLabel("检测到"))
        self.anomaly_count_label = QLabel("0")
        anomaly_info_layout.addWidget(self.anomaly_count_label)
        anomaly_info_layout.addWidget(QLabel("个异常点"))
        anomaly_layout.addLayout(anomaly_info_layout)
        
        stats_layout.addWidget(anomaly_group)
        
        layout.addLayout(stats_layout)
        
        # 智能分析区域
        analysis_group = QGroupBox("智能分析")
        analysis_layout = QVBoxLayout(analysis_group)
        
        self.run_analysis_btn = QPushButton("运行分析")
        self.run_analysis_btn.clicked.connect(self.run_analysis)
        analysis_layout.addWidget(self.run_analysis_btn)
        
        self.analysis_result_text = QTextEdit()
        self.analysis_result_text.setReadOnly(True)
        self.analysis_result_text.setPlainText("点击\"运行分析\"按钮开始智能数据分析。")
        analysis_layout.addWidget(self.analysis_result_text)
        
        self.trend_plot = pg.PlotWidget()
        self.trend_plot.setFixedHeight(200)
        analysis_layout.addWidget(self.trend_plot)
        
        layout.addWidget(analysis_group)
        
        return tab
        
    def create_status_bar(self):
        """创建状态栏"""
        status_bar = self.statusBar()
        
        # 连接状态
        self.connection_status_label = QLabel("未连接")
        status_bar.addPermanentWidget(self.connection_status_label)
        
        # 数据速率
        self.data_rate_label = QLabel("0 B/s")
        status_bar.addPermanentWidget(self.data_rate_label)
        
        # 数据统计
        self.data_stats_label = QLabel("接收: 0 字节 | 发送: 0 字节")
        status_bar.addPermanentWidget(self.data_stats_label)
        
        # 系统时间
        self.system_time_label = QLabel()
        self.update_system_time()
        status_bar.addPermanentWidget(self.system_time_label)
        
        # 启动定时器更新系统时间
        self.time_timer = QTimer()
        self.time_timer.timeout.connect(self.update_system_time)
        self.time_timer.start(1000)
        
    def auto_detect_ports(self):
        """自动检测可用串口并生成对应配置"""
        # 获取所有可用串口
        available_ports = self.get_system_com_ports()
        
        # 清除现有的动态配置
        self.clear_dynamic_port_config()
        
        # 刷新可用串口列表
        self.refresh_available_ports()
        
        # 根据串口数量生成对应配置
        if len(available_ports) == 0:
            self.statusBar().showMessage("未检测到可用串口")
        else:
            self.statusBar().showMessage(f"检测到 {len(available_ports)} 个可用串口")
            
    def clear_dynamic_port_config(self):
        """清除动态生成的串口配置"""
        # 清除所有动态添加的控件
        for i in reversed(range(self.port_settings_area.count())):
            widget = self.port_settings_area.itemAt(i).widget()
            if widget:
                widget.setParent(None)
                
        # 清除串口对象列表
        if hasattr(self, 'dynamic_ports'):
            self.dynamic_ports = []
            
    def get_system_com_ports(self):
        """获取系统所有可用的COM端口"""
        try:
            ports = [port.device for port in serial.tools.list_ports.comports()]
            return ports
        except Exception as e:
            print(f"获取COM端口列表时出错: {e}")
            return []
            
    def refresh_available_ports(self):
        """刷新可用串口列表"""
        # 获取所有可用串口
        ports = self.get_system_com_ports()
        
        # 清空现有列表
        self.available_ports_list.clear()
        
        # 添加到列表
        for port in ports:
            item = QListWidgetItem(port)
            self.available_ports_list.addItem(item)
            
    def on_port_selection_changed(self):
        """串口选择变化处理"""
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        
        # 清除现有的端口设置控件
        for widget in self.port_settings_widgets:
            widget.setParent(None)
        self.port_settings_widgets.clear()
        
        # 根据选择的串口数量更新模式信息
        if len(selected_ports) == 0:
            self.mode_info_label.setText("当前模式: 未选择串口")
        elif len(selected_ports) == 1:
            self.mode_info_label.setText("当前模式: 单COM口模式")
        else:
            self.mode_info_label.setText("当前模式: 多COM口模式")
        
        # 为每个选中的端口创建设置控件
        for i, port in enumerate(selected_ports):
            port_config_widget = self.create_port_config_widget(port, i)
            self.port_settings_area.addWidget(port_config_widget)
            self.port_settings_widgets.append(port_config_widget)
            
        # 更新传感器命名
        self.update_sensor_names()
            
    def create_port_config_widget(self, port_name, index):
        """创建端口配置控件"""
        widget = QGroupBox(f"串口 {index+1} 配置 - {port_name}")
        layout = QVBoxLayout(widget)
        
        # 波特率设置
        baud_layout = QHBoxLayout()
        baud_layout.addWidget(QLabel("波特率:"))
        baud_combo = QComboBox()
        baud_combo.addItems(["9600", "19200", "38400", "57600", "115200"])
        baud_combo.setCurrentText("115200")
        baud_layout.addWidget(baud_combo)
        layout.addLayout(baud_layout)
        
        # 保存控件引用
        widget.baud_combo = baud_combo
        widget.port_name = port_name
        
        return widget
        
    def toggle_connection(self):
        """切换连接状态"""
        if self.is_connected:
            # 断开连接
            self.disconnect_serial()
        else:
            # 连接
            self.connect_serial()
            
    def connect_serial(self):
        """连接串口"""
        try:
            # 获取选中的串口
            selected_items = self.available_ports_list.selectedItems()
            if not selected_items:
                QMessageBox.warning(self, "连接错误", "请至少选择一个串口")
                return
                
            # 连接选中的串口
            self.serial_ports = []
            connection_info = []
            
            for i, item in enumerate(selected_items):
                port_name = item.text()
                # 获取对应端口的波特率设置
                if i < len(self.port_settings_widgets):
                    baudrate = int(self.port_settings_widgets[i].baud_combo.currentText())
                else:
                    baudrate = 115200  # 默认波特率
                
                # 创建串口对象
                serial_port = serial.Serial(
                    port=port_name,
                    baudrate=baudrate,
                    bytesize=8,
                    stopbits=1,
                    parity='N',
                    timeout=1
                )
                
                self.serial_ports.append(serial_port)
                connection_info.append(f"{port_name} ({baudrate} bps)")
            
            self.is_connected = True
            self.connect_btn.setText("断开")
            self.connection_status_label.setText(f"已连接到: {', '.join(connection_info)}")
            
            # 根据连接的串口数量更新模式信息
            if len(self.serial_ports) == 1:
                self.mode_info_label.setText("当前模式: 单COM口模式 (已连接)")
            else:
                self.mode_info_label.setText("当前模式: 多COM口模式 (已连接)")
            
            # 更新传感器命名
            self.update_sensor_names()
            
            # 如果启用了模拟数据，则开始生成
            if self.simulate_checkbox.isChecked():
                self.toggle_simulation()
                
            # 启动数据读取定时器
            self.read_timer = QTimer()
            self.read_timer.timeout.connect(self.read_serial_data)
            self.read_timer.start(100)  # 每100ms读取一次
            
        except Exception as e:
            QMessageBox.critical(self, "连接错误", f"无法连接到串口: {str(e)}")
            
    def disconnect_serial(self):
        """断开串口"""
        try:
            if hasattr(self, 'serial_ports'):
                for serial_port in self.serial_ports:
                    if serial_port.is_open:
                        serial_port.close()
                self.serial_ports = []
                
            self.is_connected = False
            self.statusBar().showMessage("串口已断开")
            self.connect_button.setText("连接")
            
        except Exception as e:
            QMessageBox.critical(self, "断开错误", f"断开串口时出错: {str(e)}")
            
    def read_serial_data(self):
        """读取串口数据"""
        try:
            # 检查是否启用模拟数据且选择了模拟COM端口行为
            if self.simulate_checkbox.isChecked() and self.simulate_com_checkbox.isChecked():
                # 生成模拟数据进行演示
                self.generate_simulated_data()
                return
                
            # 读取所有连接的串口数据
            if hasattr(self, 'serial_ports'):
                # 获取选中的串口数量
                selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
                
                if len(selected_ports) == 1:
                    # 单COM口模式
                    self.read_single_port_data()
                else:
                    # 多COM口模式
                    self.read_multiple_ports_data()
                    
        except Exception as e:
            QMessageBox.critical(self, "读取错误", f"读取串口数据时出错: {str(e)}")
            
    def read_single_port_data(self):
        """读取单个串口数据"""
        if self.serial_ports and self.serial_ports[0].is_open and self.serial_ports[0].in_waiting > 0:
            # 读取数据
            data = self.serial_ports[0].read(self.serial_ports[0].in_waiting)
            self.received_data_count += len(data)
            
            # 解析真实串口数据
            self.parse_serial_data(data, 0)
            
    def read_multiple_ports_data(self):
        """读取多个串口数据"""
        # 读取所有连接的串口数据
        for i, serial_port in enumerate(self.serial_ports):
            if serial_port and serial_port.is_open and serial_port.in_waiting > 0:
                # 读取数据
                data = serial_port.read(serial_port.in_waiting)
                self.received_data_count += len(data)
                
                # 解析真实串口数据
                self.parse_serial_data(data, i)
                
                # 处理完一个端口的数据后返回，避免重复处理
                return
                
        # 如果启用了模拟数据但没有实际串口连接，则生成模拟数据
        if self.simulate_checkbox.isChecked() and (not hasattr(self, 'serial_ports') or len(self.serial_ports) == 0):
            self.generate_simulated_data()
        
    def generate_simulated_data(self):
        """生成模拟数据"""
        # 注意：模拟数据生成不需要连接到实际串口
        # 移除对 self.is_connected 的检查，因为模拟数据可以在未连接时生成
        
        # 获取选中的端口数量
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        num_ports = len(selected_ports)
        
        # 如果没有选择端口，则默认生成1个端口的数据
        if num_ports == 0:
            num_ports = 1
        
        # 生成基础数据（带有小的随机波动）
        now = datetime.now()
        timestamp = now.isoformat()
        
        # 生成更真实的传感器数据，模拟实际环境下的变化
        # 使用更复杂的函数来模拟真实传感器的行为
        time_sec = now.timestamp()
        
        # 初始化所有传感器值为0
        value1 = value2 = value3 = value4 = 0
        is_anomaly1 = is_anomaly2 = is_anomaly3 = is_anomaly4 = False
        anomaly_type1 = anomaly_type2 = anomaly_type3 = anomaly_type4 = None
        
        # 根据选择的端口数量生成相应数量的传感器数据
        if num_ports >= 1:
            # 传感器1：温度传感器，缓慢变化
            base_value1 = 25 + 5 * np.sin(time_sec / 300) + 2 * np.cos(time_sec / 180)
            value1 = base_value1 + (np.random.random() * 2 - 1)  # 小幅随机波动
            
            # 可能添加异常值（模拟设备故障或环境突变）
            anomaly_prob = self.anomaly_slider.value() / 100
            is_anomaly1 = np.random.random() < anomaly_prob
            anomaly_type1 = np.random.choice(['spike', 'offset', 'noise', 'loss'], p=[0.4, 0.3, 0.2, 0.1]) if is_anomaly1 else None
            
            # 应用异常
            if anomaly_type1 == 'spike':
                # 突增或突降
                value1 = value1 * (1 + (np.random.random() * 0.5 + 0.3) * (1 if np.random.random() > 0.5 else -1))
            elif anomaly_type1 == 'offset':
                # 持续偏移
                value1 += np.random.random() * 10 - 5
            elif anomaly_type1 == 'noise':
                # 噪声增加
                value1 += np.random.random() * 5 - 2.5
            elif anomaly_type1 == 'loss':
                # 数据丢失（设置为0或极值）
                value1 = 0 if np.random.random() > 0.5 else value1 * 2
        
        if num_ports >= 2:
            # 传感器2：压力传感器，中等变化
            base_value2 = 100 + 10 * np.sin(time_sec / 200) + 5 * np.cos(time_sec / 120)
            value2 = base_value2 + (np.random.random() * 4 - 2)  # 中等随机波动
            
            # 可能添加异常值（模拟设备故障或环境突变）
            anomaly_prob = self.anomaly_slider.value() / 100
            is_anomaly2 = np.random.random() < anomaly_prob
            anomaly_type2 = np.random.choice(['spike', 'offset', 'noise', 'loss'], p=[0.4, 0.3, 0.2, 0.1]) if is_anomaly2 else None
            
            # 应用异常
            if anomaly_type2 == 'spike':
                # 突增或突降
                value2 = value2 * (1 + (np.random.random() * 0.5 + 0.3) * (1 if np.random.random() > 0.5 else -1))
            elif anomaly_type2 == 'offset':
                # 持续偏移
                value2 += np.random.random() * 20 - 10
            elif anomaly_type2 == 'noise':
                # 噪声增加
                value2 += np.random.random() * 10 - 5
            elif anomaly_type2 == 'loss':
                # 数据丢失（设置为0或极值）
                value2 = 0 if np.random.random() > 0.5 else value2 * 2
            
        if num_ports >= 3:
            # 传感器3：湿度传感器，缓慢变化但有趋势
            base_value3 = 60 + 3 * np.sin(time_sec / 400) + 1 * np.cos(time_sec / 240)
            value3 = base_value3 + (np.random.random() * 1.5 - 0.75)  # 小幅随机波动
            
            # 可能添加异常值（模拟设备故障或环境突变）
            anomaly_prob = self.anomaly_slider.value() / 100
            is_anomaly3 = np.random.random() < anomaly_prob
            anomaly_type3 = np.random.choice(['spike', 'offset', 'noise', 'loss'], p=[0.4, 0.3, 0.2, 0.1]) if is_anomaly3 else None
            
            # 应用异常
            if anomaly_type3 == 'spike':
                # 突增或突降
                value3 = value3 * (1 + (np.random.random() * 0.5 + 0.3) * (1 if np.random.random() > 0.5 else -1))
            elif anomaly_type3 == 'offset':
                # 持续偏移
                value3 += np.random.random() * 5 - 2.5
            elif anomaly_type3 == 'noise':
                # 噪声增加
                value3 += np.random.random() * 3 - 1.5
            elif anomaly_type3 == 'loss':
                # 数据丢失（设置为0或极值）
                value3 = 0 if np.random.random() > 0.5 else value3 * 2
            
        if num_ports >= 4:
            # 传感器4：电压传感器，相对稳定但有小幅波动
            base_value4 = 5.0 + 0.2 * np.sin(time_sec / 150) + 0.1 * np.cos(time_sec / 90)
            value4 = base_value4 + (np.random.random() * 0.1 - 0.05)  # 微小随机波动
            
            # 可能添加异常值（模拟设备故障或环境突变）
            anomaly_prob = self.anomaly_slider.value() / 100
            is_anomaly4 = np.random.random() < anomaly_prob
            anomaly_type4 = np.random.choice(['spike', 'offset', 'noise', 'loss'], p=[0.4, 0.3, 0.2, 0.1]) if is_anomaly4 else None
            
            # 应用异常
            if anomaly_type4 == 'spike':
                # 突增或突降
                value4 = value4 * (1 + (np.random.random() * 0.5 + 0.3) * (1 if np.random.random() > 0.5 else -1))
            elif anomaly_type4 == 'offset':
                # 持续偏移
                value4 += np.random.random() * 1 - 0.5
            elif anomaly_type4 == 'noise':
                # 噪声增加
                value4 += np.random.random() * 0.5 - 0.25
            elif anomaly_type4 == 'loss':
                # 数据丢失（设置为0或极值）
                value4 = 0 if np.random.random() > 0.5 else value4 * 2
        
        # 确定系统状态
        status = "正常"
        
        # 检查是否超出正常范围（警告状态）
        if (num_ports >= 1 and (value1 < 15 or value1 > 40)) or \
           (num_ports >= 2 and (value2 < 80 or value2 > 120)) or \
           (num_ports >= 3 and (value3 < 50 or value3 > 70)) or \
           (num_ports >= 4 and (value4 < 4.0 or value4 > 6.0)):
            status = "警告"
        # 检查是否有严重异常（异常状态）
        elif (num_ports >= 1 and (value1 < 10 or value1 > 45)) or \
             (num_ports >= 2 and (value2 < 70 or value2 > 130)) or \
             (num_ports >= 3 and (value3 < 45 or value3 > 75)) or \
             (num_ports >= 4 and (value4 < 3.5 or value4 > 6.5)):
            status = "异常"
        # 检查是否有异常值
        elif is_anomaly1 or is_anomaly2 or is_anomaly3 or is_anomaly4:
            # 根据异常类型确定状态
            severe_anomalies = [t for t in [anomaly_type1, anomaly_type2, anomaly_type3, anomaly_type4] if t in ['spike', 'loss']]
            if len(severe_anomalies) > 1:
                status = "异常"
            else:
                status = "警告"
        # 随机生成一些正常状态的数据，即使数值在边界上
        elif np.random.random() < 0.1:  # 10%概率生成边界值但仍为正常状态的数据
            # 生成一些边界值但仍在正常范围内的数据
            if num_ports >= 1:
                value1 = np.clip(value1, 20, 35)
            if num_ports >= 2:
                value2 = np.clip(value2, 90, 115)
            if num_ports >= 3:
                value3 = np.clip(value3, 55, 65)
            if num_ports >= 4:
                value4 = np.clip(value4, 4.5, 5.5)
            
        # 创建数据对象
        data = {
            'timestamp': timestamp,
            'sensor1': value1,
            'sensor2': value2,
            'sensor3': value3,
            'sensor4': value4,
            'status': status,
            'is_anomaly': is_anomaly1 or is_anomaly2 or is_anomaly3 or is_anomaly4
        }
        
        print(f"生成模拟数据: {data}")  # 调试信息
        
        # 更新图表数据
        self.update_charts(data)
        
        # 更新原始数据显示
        self.update_raw_data_display(data)
        
        # 保存到历史数据
        if self.auto_save:
            self.save_to_history(data)
            
        # 更新数据统计
        self.update_data_stats(data)
        
    def update_charts(self, data):
        """更新图表"""
        print(f"更新图表数据: {data}")  # 调试信息
        
        # 获取选中的端口
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        
        # 移除最旧的数据点
        self.chart_data['sensor1'].pop(0)
        self.chart_data['sensor2'].pop(0)
        self.chart_data['sensor3'].pop(0)
        self.chart_data['sensor4'].pop(0)
        self.chart_data['timestamps'].pop(0)
        
        # 添加新的数据点，只更新实际存在的传感器数据
        self.chart_data['sensor1'].append(data.get('sensor1', 0))
        self.chart_data['sensor2'].append(data.get('sensor2', 0))
        self.chart_data['sensor3'].append(data.get('sensor3', 0))
        self.chart_data['sensor4'].append(data.get('sensor4', 0))
        
        now = datetime.now()
        time_str = now.strftime("%H:%M:%S")
        self.chart_data['timestamps'].append(time_str)
        
        # 获取选中的端口
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        
        # 更新传感器数值显示
        # 只更新当前端口对应的数据
        if 'port_name' in data:
            port_name = data['port_name']
            # 根据端口名称更新对应的标签
            if hasattr(self, 'sensor1_group') and self.sensor1_group.title().startswith(port_name):
                if 'sensor1' in data:
                    self.sensor1_value_label.setText(f"{self.format_value(data['sensor1'])} mV")
                else:
                    self.sensor1_value_label.setText("无数据")
                # 根据状态设置传感器数值标签颜色
                if data['status'] == "正常":
                    style = "QLabel { color: white; background-color: green; }"
                elif data['status'] == "警告":
                    style = "QLabel { color: black; background-color: yellow; }"
                else:  # 异常
                    style = "QLabel { color: white; background-color: red; }"
                self.sensor1_value_label.setStyleSheet(style)
            elif hasattr(self, 'sensor2_group') and self.sensor2_group.title().startswith(port_name):
                if 'sensor2' in data:
                    self.sensor2_value_label.setText(f"{self.format_value(data['sensor2'])} mV")
                else:
                    self.sensor2_value_label.setText("无数据")
                # 根据状态设置传感器数值标签颜色
                if data['status'] == "正常":
                    style = "QLabel { color: white; background-color: green; }"
                elif data['status'] == "警告":
                    style = "QLabel { color: black; background-color: yellow; }"
                else:  # 异常
                    style = "QLabel { color: white; background-color: red; }"
                self.sensor2_value_label.setStyleSheet(style)
            elif hasattr(self, 'sensor3_group') and self.sensor3_group.title().startswith(port_name):
                if 'sensor3' in data:
                    self.sensor3_value_label.setText(f"{self.format_value(data['sensor3'])} mV")
                else:
                    self.sensor3_value_label.setText("无数据")
                # 根据状态设置传感器数值标签颜色
                if data['status'] == "正常":
                    style = "QLabel { color: white; background-color: green; }"
                elif data['status'] == "警告":
                    style = "QLabel { color: black; background-color: yellow; }"
                else:  # 异常
                    style = "QLabel { color: white; background-color: red; }"
                self.sensor3_value_label.setStyleSheet(style)
            elif hasattr(self, 'sensor4_group') and self.sensor4_group.title().startswith(port_name):
                if 'sensor4' in data:
                    self.sensor4_value_label.setText(f"{self.format_value(data['sensor4'])} mV")
                else:
                    self.sensor4_value_label.setText("无数据")
                # 根据状态设置传感器数值标签颜色
                if data['status'] == "正常":
                    style = "QLabel { color: white; background-color: green; }"
                elif data['status'] == "警告":
                    style = "QLabel { color: black; background-color: yellow; }"
                else:  # 异常
                    style = "QLabel { color: white; background-color: red; }"
                self.sensor4_value_label.setStyleSheet(style)
        else:
            # 默认更新所有传感器数值显示
            # 只显示选中端口的数据，未选中的端口显示"无数据"
            if len(selected_ports) > 0 and 'sensor1' in data:
                self.sensor1_value_label.setText(f"{self.format_value(data['sensor1'])} mV")
            else:
                self.sensor1_value_label.setText("无数据")
                
            if len(selected_ports) > 1 and 'sensor2' in data:
                self.sensor2_value_label.setText(f"{self.format_value(data['sensor2'])} mV")
            else:
                self.sensor2_value_label.setText("无数据")
                
            if len(selected_ports) > 2 and 'sensor3' in data:
                self.sensor3_value_label.setText(f"{self.format_value(data['sensor3'])} mV")
            else:
                self.sensor3_value_label.setText("无数据")
                
            if len(selected_ports) > 3 and 'sensor4' in data:
                self.sensor4_value_label.setText(f"{self.format_value(data['sensor4'])} mV")
            else:
                self.sensor4_value_label.setText("无数据")
            
            # 根据状态设置传感器数值标签颜色
            if data['status'] == "正常":
                style = "QLabel { color: white; background-color: green; }"
            elif data['status'] == "警告":
                style = "QLabel { color: black; background-color: yellow; }"
            else:  # 异常
                style = "QLabel { color: white; background-color: red; }"
                
            self.sensor1_value_label.setStyleSheet(style)
            self.sensor2_value_label.setStyleSheet(style)
            self.sensor3_value_label.setStyleSheet(style)
            self.sensor4_value_label.setStyleSheet(style)
        
        # 更新系统状态显示
        self.status_label.setText(data['status'])
        
        # 根据状态设置颜色
        if data['status'] == "正常":
            self.status_label.setStyleSheet("QLabel { color: white; background-color: green; }")
        elif data['status'] == "警告":
            self.status_label.setStyleSheet("QLabel { color: black; background-color: yellow; }")
        else:  # 异常
            self.status_label.setStyleSheet("QLabel { color: white; background-color: red; }")
        
        # 更新图表
        self.update_sensor_plots()
        
        # 强制刷新界面
        self.sensor1_value_label.repaint()
        self.sensor2_value_label.repaint()
        self.sensor3_value_label.repaint()
        self.sensor4_value_label.repaint()
        self.status_label.repaint()
        
        # 处理事件队列，确保界面更新
        QApplication.processEvents()
        
    def update_sensor_plots(self):
        """更新传感器图表"""
        print("更新传感器图表")  # 调试信息
        
        # 获取选中的端口
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        
        # 更新传感器1图表
        self.sensor1_plot.clear()
        if len(selected_ports) > 0:
            self.sensor1_plot.plot(self.chart_data['sensor1'], pen='b')
        else:
            # 未配置的端口显示"无数据"提示
            self.sensor1_plot.plot([0] * len(self.chart_data['sensor1']), pen='b')
            # 可以在这里添加文本提示，但pyqtgraph添加文本比较复杂，暂时只显示0值线
        
        # 更新传感器2图表
        self.sensor2_plot.clear()
        if len(selected_ports) > 1:
            self.sensor2_plot.plot(self.chart_data['sensor2'], pen='g')
        else:
            # 未配置的端口显示"无数据"提示
            self.sensor2_plot.plot([0] * len(self.chart_data['sensor2']), pen='g')
            # 可以在这里添加文本提示，但pyqtgraph添加文本比较复杂，暂时只显示0值线
        
        # 更新传感器3图表
        self.sensor3_plot.clear()
        if len(selected_ports) > 2:
            self.sensor3_plot.plot(self.chart_data['sensor3'], pen='y')
        else:
            # 未配置的端口显示"无数据"提示
            self.sensor3_plot.plot([0] * len(self.chart_data['sensor3']), pen='y')
            # 可以在这里添加文本提示，但pyqtgraph添加文本比较复杂，暂时只显示0值线
        
        # 更新传感器4图表
        self.sensor4_plot.clear()
        if len(selected_ports) > 3:
            self.sensor4_plot.plot(self.chart_data['sensor4'], pen='r')
        else:
            # 未配置的端口显示"无数据"提示
            self.sensor4_plot.plot([0] * len(self.chart_data['sensor4']), pen='r')
            # 可以在这里添加文本提示，但pyqtgraph添加文本比较复杂，暂时只显示0值线
        
        # 强制刷新图表
        self.sensor1_plot.repaint()
        self.sensor2_plot.repaint()
        self.sensor3_plot.repaint()
        self.sensor4_plot.repaint()
        
    def init_charts(self):
        """初始化图表"""
        # 设置图表样式
        pg.setConfigOptions(antialias=True)
        
        # 初始化传感器图表
        self.sensor1_plot.setBackground('w')
        self.sensor2_plot.setBackground('w')
        self.sensor3_plot.setBackground('w')
        self.sensor4_plot.setBackground('w')
        
        # 初始化历史数据图表
        self.history_plot.setBackground('w')
        
        # 初始化比较图表
        self.comparison_plot.setBackground('w')
        
        # 初始化异常检测图表
        self.anomaly_plot.setBackground('w')
        
        # 初始化趋势分析图表
        self.trend_plot.setBackground('w')
        
    def format_value(self, value):
        """格式化数值"""
        if self.data_format == 'hex':
            return f"0x{int(value):X}"
        elif self.data_format == 'binary':
            return f"0b{int(value):b}"
        else:  # decimal
            return f"{value:.2f}"
            
    def update_frequency_label(self, value):
        """更新频率标签"""
        self.frequency_label.setText(f"{value}ms")
        
        # 如果正在模拟，重新启动定时器
        if self.is_simulating:
            self.simulation_timer.stop()
            self.simulation_timer.start(value)
            
    def update_anomaly_label(self, value):
        """更新异常概率标签"""
        self.anomaly_label.setText(f"{value}%")
        
    def update_system_time(self):
        """更新系统时间"""
        now = datetime.now()
        self.system_time_label.setText(now.strftime("%Y-%m-%d %H:%M:%S"))
        
    def clear_raw_data(self):
        """清空原始数据显示"""
        self.raw_data_text.clear()
        
    def save_data(self):
        """保存数据"""
        data = self.raw_data_text.toPlainText()
        if not data:
            QMessageBox.warning(self, "保存数据", "没有可保存的数据")
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存数据", "", "文本文件 (*.txt);;所有文件 (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(data)
                QMessageBox.information(self, "保存数据", "数据已保存")
            except Exception as e:
                QMessageBox.critical(self, "保存错误", f"保存数据时出错: {str(e)}")
                
    def save_config(self):
        """保存配置"""
        config = {
            'mode': 'auto' if self.auto_detect_radio.isChecked() else 'manual',
            'selected_ports': [item.text() for item in self.available_ports_list.selectedItems()] if self.manual_mode_radio.isChecked() else [],
        }
        
        # 保存到文件
        try:
            with open('serial_config.json', 'w') as f:
                json.dump(config, f)
            QMessageBox.information(self, "保存配置", "串口配置已保存")
        except Exception as e:
            QMessageBox.critical(self, "保存错误", f"保存配置时出错: {str(e)}")
            
    def update_raw_data_display(self, data):
        """更新原始数据显示"""
        # 格式化数据，对于无数据的传感器显示"无数据"
        sensor1_val = self.format_value(data['sensor1']) if 'sensor1' in data else "无数据"
        sensor2_val = self.format_value(data['sensor2']) if 'sensor2' in data else "无数据"
        sensor3_val = self.format_value(data['sensor3']) if 'sensor3' in data else "无数据"
        sensor4_val = self.format_value(data['sensor4']) if 'sensor4' in data else "无数据"
        
        formatted_data = f"{data['timestamp']},{sensor1_val},{sensor2_val},{sensor3_val},{sensor4_val},{data['status']}"
        
        # 添加到显示区域
        self.raw_data_text.append(formatted_data)
        
        # 如果是异常数据，高亮显示整行
        if data.get('is_anomaly', False):
            # 获取文档
            doc = self.raw_data_text.document()
            # 获取最后一行（刚添加的行）
            block = doc.findBlockByLineNumber(doc.blockCount() - 1)
            if block.isValid():
                # 创建光标并定位到该行
                cursor = QTextCursor(block)
                # 选择整行
                cursor.select(QTextCursor.LineUnderCursor)
                # 设置格式
                format = QTextCharFormat()
                format.setForeground(QColor("red"))
                format.setFontWeight(QFont.Bold)
                cursor.setCharFormat(format)
        
        # 滚动到底部
        self.raw_data_text.moveCursor(QTextCursor.End)
        
        # 更新数据统计
        self.received_data_count += len(formatted_data)
        self.data_stats_label.setText(f"接收: {self.received_data_count} 字节 | 发送: {self.sent_data_count} 字节")
        
        # 计算数据速率
        now = datetime.now().timestamp()
        if self.last_update_time > 0:
            time_diff = now - self.last_update_time
            if time_diff > 1:  # 每秒更新一次
                self.data_rate = int(self.received_data_count / time_diff)
                self.data_rate_label.setText(f"{self.data_rate} B/s")
                self.last_update_time = now
        else:
            self.last_update_time = now
            
    def save_to_history(self, data):
        """保存到历史数据"""
        self.historical_data.insert(0, data)
        
        # 限制历史数据大小
        if len(self.historical_data) > 1000:
            self.historical_data.pop()
            
    def load_historical_data(self):
        """加载历史数据"""
        # 获取日期范围
        date_from = self.date_from.date().toPyDate()
        date_to = self.date_to.date().toPyDate()
        
        # 获取传感器选择
        sensor_select = self.history_sensor_combo.currentText()
        
        # 筛选数据
        filtered_data = [
            data for data in self.historical_data
            if date_from <= datetime.fromisoformat(data['timestamp']).date() <= date_to
        ]
        
        # 更新历史数据图表
        self.update_history_chart(filtered_data, sensor_select)
        
        # 更新历史数据表格
        self.update_history_table(filtered_data)
        
    def update_history_chart(self, data, sensor_select):
        """更新历史数据图表"""
        # 准备数据
        timestamps = [
            datetime.fromisoformat(item['timestamp']).strftime("%H:%M:%S")
            for item in data
        ]
        
        sensor1_data = [item['sensor1'] for item in data]
        sensor2_data = [item['sensor2'] for item in data]
        sensor3_data = [item['sensor3'] for item in data]
        sensor4_data = [item['sensor4'] for item in data]
        
        # 更新图表数据
        self.history_plot.clear()
        
        if sensor_select == "所有传感器":
            self.history_plot.plot(sensor1_data, pen='b', name='传感器1')
            self.history_plot.plot(sensor2_data, pen='g', name='传感器2')
            self.history_plot.plot(sensor3_data, pen='y', name='传感器3')
            self.history_plot.plot(sensor4_data, pen='r', name='传感器4')
        else:
            sensor_map = {
                "传感器1": sensor1_data,
                "传感器2": sensor2_data,
                "传感器3": sensor3_data,
                "传感器4": sensor4_data
            }
            if sensor_select in sensor_map:
                color_map = {"传感器1": 'b', "传感器2": 'g', "传感器3": 'y', "传感器4": 'r'}
                self.history_plot.plot(
                    sensor_map[sensor_select], 
                    pen=color_map[sensor_select], 
                    name=sensor_select
                )
                
    def update_history_table(self, data):
        """更新历史数据表格"""
        self.history_table.setRowCount(len(data))
        
        for i, item in enumerate(data):
            # 格式化时间戳
            timestamp = datetime.fromisoformat(item['timestamp']).strftime("%Y-%m-%d %H:%M:%S")
            
            # 创建表格项
            self.history_table.setItem(i, 0, QTableWidgetItem(timestamp))
            self.history_table.setItem(i, 1, QTableWidgetItem(self.format_value(item['sensor1'])))
            self.history_table.setItem(i, 2, QTableWidgetItem(self.format_value(item['sensor2'])))
            self.history_table.setItem(i, 3, QTableWidgetItem(self.format_value(item['sensor3'])))
            self.history_table.setItem(i, 4, QTableWidgetItem(self.format_value(item['sensor4'])))
            
            # 状态项
            status_item = QTableWidgetItem(item['status'])
            if item['status'] == "正常":
                status_item.setForeground(QColor("green"))
            elif item['status'] == "警告":
                status_item.setForeground(QColor("orange"))
            else:  # 异常
                status_item.setForeground(QColor("red"))
            self.history_table.setItem(i, 5, QTableWidgetItem(status_item))
            
    def export_csv(self):
        """导出CSV"""
        if not self.historical_data:
            QMessageBox.warning(self, "导出CSV", "没有可导出的历史数据")
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出CSV", "", "CSV文件 (*.csv);;所有文件 (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    # 写入表头
                    f.write("时间戳,传感器1,传感器2,传感器3,传感器4,状态\n")
                    
                    # 写入数据
                    for item in self.historical_data:
                        f.write(
                            f"{item['timestamp']},"
                            f"{item['sensor1']:.2f},"
                            f"{item['sensor2']:.2f},"
                            f"{item['sensor3']:.2f},"
                            f"{item['sensor4']:.2f},"
                            f"{item['status']}\n"
                        )
                        
                QMessageBox.information(self, "导出CSV", "CSV文件已导出")
            except Exception as e:
                QMessageBox.critical(self, "导出错误", f"导出CSV时出错: {str(e)}")
                
    def export_excel(self):
        """导出Excel"""
        QMessageBox.information(self, "导出Excel", "Excel导出功能正在开发中")
        
    def compare_data(self):
        """比较数据"""
        # 获取比较类型
        comparison_type = self.comparison_type_combo.currentText()
        
        # 获取选中的传感器
        selected_sensors = []
        if self.sensor1_compare_checkbox.isChecked():
            selected_sensors.append('sensor1')
        if self.sensor2_compare_checkbox.isChecked():
            selected_sensors.append('sensor2')
        if self.sensor3_compare_checkbox.isChecked():
            selected_sensors.append('sensor3')
        if self.sensor4_compare_checkbox.isChecked():
            selected_sensors.append('sensor4')
            
        if not selected_sensors:
            QMessageBox.warning(self, "数据比较", "请至少选择一个传感器进行比较")
            return
            
        if not self.historical_data:
            QMessageBox.warning(self, "数据比较", "没有可比较的历史数据")
            return
            
        # 根据比较类型进行处理
        if "传感器间比较" in comparison_type:
            self.compare_sensors(selected_sensors)
        elif "时间序列比较" in comparison_type:
            self.compare_time_series(selected_sensors)
        elif "阈值比较" in comparison_type:
            self.compare_threshold(selected_sensors)
            
    def compare_sensors(self, selected_sensors):
        """传感器间比较"""
        # 准备数据
        data = self.historical_data[:30]  # 最近30个数据点
        
        # 更新图表
        self.comparison_plot.clear()
        
        # 为每个选中的传感器绘制数据
        colors = {'sensor1': 'b', 'sensor2': 'g', 'sensor3': 'y', 'sensor4': 'r'}
        names = {'sensor1': '传感器1', 'sensor2': '传感器2', 'sensor3': '传感器3', 'sensor4': '传感器4'}
        
        # 获取选中的端口名称
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        port_names = {}
        if len(selected_ports) > 0:
            port_names['sensor1'] = selected_ports[0]
        if len(selected_ports) > 1:
            port_names['sensor2'] = selected_ports[1]
        if len(selected_ports) > 2:
            port_names['sensor3'] = selected_ports[2]
        if len(selected_ports) > 3:
            port_names['sensor4'] = selected_ports[3]
        
        for sensor in selected_sensors:
            values = [item[sensor] for item in data]
            # 使用端口名称作为图例
            legend_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
            self.comparison_plot.plot(values, pen=colors[sensor], name=legend_name)
            
        # 生成专业级比较结果
        result_text = "传感器间专业比较分析报告\n"
        result_text += "=" * 60 + "\n"
        result_text += f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        result_text += f"数据样本: 最近30个数据点\n"
        result_text += f"参与比较传感器数量: {len(selected_sensors)}\n\n"
        
        # 计算每个传感器的详细统计数据
        stats = {}
        for sensor in selected_sensors:
            values = [item[sensor] for item in data]
            avg = np.mean(values)
            max_val = np.max(values)
            min_val = np.min(values)
            std_dev = np.std(values)
            median_val = np.median(values)
            q1 = np.percentile(values, 25)
            q3 = np.percentile(values, 75)
            iqr = q3 - q1  # 四分位距
            skewness = self.calculate_skewness(values)  # 偏度
            kurtosis = self.calculate_kurtosis(values)  # 峰度
            
            # 计算变化率
            if len(values) > 1:
                changes = [abs(values[i] - values[i-1]) for i in range(1, len(values))]
                avg_change = np.mean(changes)
                max_change = np.max(changes)
            else:
                avg_change = 0
                max_change = 0
                
            stats[sensor] = {
                'avg': avg, 
                'max': max_val, 
                'min': min_val, 
                'std': std_dev,
                'median': median_val,
                'q1': q1,
                'q3': q3,
                'iqr': iqr,
                'skewness': skewness,
                'kurtosis': kurtosis,
                'avg_change': avg_change,
                'max_change': max_change,
                'values': values
            }
            
        # 添加详细统计数据表
        result_text += "1. 传感器基础统计指标\n"
        result_text += "-" * 30 + "\n"
        result_text += f"{'传感器':<15} {'平均值':<10} {'中位数':<10} {'最大值':<10} {'最小值':<10} {'标准差':<10} {'变异系数':<10}\n"
        result_text += "-" * 85 + "\n"
        
        for sensor in selected_sensors:
            sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
            stat = stats[sensor]
            cv = (stat['std'] / stat['avg'] * 100) if stat['avg'] != 0 else 0
            result_text += f"{sensor_name:<15} {stat['avg']:<10.2f} {stat['median']:<10.2f} {stat['max']:<10.2f} {stat['min']:<10.2f} {stat['std']:<10.2f} {cv:<10.2f}%\n"
        
        result_text += "\n"
        
        # 添加高级统计指标
        result_text += "2. 传感器高级统计指标\n"
        result_text += "-" * 30 + "\n"
        result_text += f"{'传感器':<15} {'四分位距':<10} {'偏度':<10} {'峰度':<10} {'平均变化率':<12} {'最大变化率':<12}\n"
        result_text += "-" * 87 + "\n"
        
        for sensor in selected_sensors:
            sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
            stat = stats[sensor]
            result_text += f"{sensor_name:<15} {stat['iqr']:<10.2f} {stat['skewness']:<10.2f} {stat['kurtosis']:<10.2f} {stat['avg_change']:<12.2f} {stat['max_change']:<12.2f}\n"
        
        result_text += "\n"
        
        # 添加多维度比较分析
        if len(selected_sensors) > 1:
            result_text += "3. 多维度综合比较分析\n"
            result_text += "-" * 30 + "\n"
            
            # 3.1 平均值比较（性能排名）
            result_text += "3.1 性能排名 (按平均值排序):\n"
            sorted_sensors = sorted(selected_sensors, key=lambda s: stats[s]['avg'], reverse=True)
            for i, sensor in enumerate(sorted_sensors):
                sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
                result_text += f"   第{i+1}名: {sensor_name} (平均值: {stats[sensor]['avg']:.2f})\n"
            
            # 3.2 稳定性比较（标准差排名）
            result_text += "\n3.2 稳定性排名 (标准差越小越稳定):\n"
            sorted_by_stability = sorted(selected_sensors, key=lambda s: stats[s]['std'])
            for i, sensor in enumerate(sorted_by_stability):
                sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
                result_text += f"   第{i+1}名: {sensor_name} (标准差: {stats[sensor]['std']:.2f})\n"
            
            # 3.3 数据分布比较（四分位距排名）
            result_text += "\n3.3 数据分布离散度排名 (四分位距越小越集中):\n"
            sorted_by_iqr = sorted(selected_sensors, key=lambda s: stats[s]['iqr'])
            for i, sensor in enumerate(sorted_by_iqr):
                sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
                result_text += f"   第{i+1}名: {sensor_name} (四分位距: {stats[sensor]['iqr']:.2f})\n"
            
            # 3.4 详细两两比较
            result_text += "\n3.4 传感器两两详细比较:\n"
            for i in range(len(selected_sensors)):
                for j in range(i+1, len(selected_sensors)):
                    sensor1 = selected_sensors[i]
                    sensor2 = selected_sensors[j]
                    
                    sensor1_name = f"{port_names.get(sensor1, names[sensor1])}传感器" if sensor1 in port_names else names[sensor1]
                    sensor2_name = f"{port_names.get(sensor2, names[sensor2])}传感器" if sensor2 in port_names else names[sensor2]
                    
                    result_text += f"\n{sensor1_name} vs {sensor2_name}:\n"
                    
                    # 平均值差异
                    diff = abs(stats[sensor1]['avg'] - stats[sensor2]['avg'])
                    diff_percent = (diff / ((stats[sensor1]['avg'] + stats[sensor2]['avg']) / 2)) * 100
                    result_text += f"  平均值差异: {diff:.2f} ({diff_percent:.2f}%)\n"
                    
                    # 相关性分析
                    correlation = np.corrcoef(stats[sensor1]['values'], stats[sensor2]['values'])[0, 1]
                    result_text += f"  数据相关性: {correlation:.4f}\n"
                    
                    # 稳定性比较
                    std_diff = abs(stats[sensor1]['std'] - stats[sensor2]['std'])
                    std_diff_percent = (std_diff / ((stats[sensor1]['std'] + stats[sensor2]['std']) / 2)) * 100
                    result_text += f"  稳定性差异: {std_diff:.2f} ({std_diff_percent:.2f}%)\n"
                    
                    # 一致性评估
                    if diff_percent < 3 and abs(correlation) > 0.95:
                        result_text += "  评估: 数据高度一致，传感器工作状态优秀\n"
                    elif diff_percent < 5 and abs(correlation) > 0.9:
                        result_text += "  评估: 数据非常一致，传感器工作正常\n"
                    elif diff_percent < 10 and abs(correlation) > 0.7:
                        result_text += "  评估: 数据基本一致，传感器工作正常\n"
                    elif diff_percent < 20 or abs(correlation) > 0.5:
                        result_text += "  评估: 数据存在一定差异，建议检查校准情况\n"
                    else:
                        result_text += "  评估: 数据差异较大，可能存在故障或需要重新校准\n"
            
            # 3.5 异常值检测
            result_text += "\n3.5 异常值检测分析:\n"
            for sensor in selected_sensors:
                values = stats[sensor]['values']
                q1 = np.percentile(values, 25)
                q3 = np.percentile(values, 75)
                iqr = q3 - q1
                lower_bound = q1 - 1.5 * iqr
                upper_bound = q3 + 1.5 * iqr
                outliers = [v for v in values if v < lower_bound or v > upper_bound]
                
                sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
                result_text += f"  {sensor_name}: 检测到 {len(outliers)} 个异常值 "
                if outliers:
                    result_text += f"(最小异常值: {min(outliers):.2f}, 最大异常值: {max(outliers):.2f})\n"
                else:
                    result_text += "\n"
            
            # 3.6 综合评估与评分
            result_text += "\n3.6 综合评估与评分:\n"
            # 计算综合得分（基于稳定性、一致性等）
            scores = {}
            for sensor in selected_sensors:
                # 稳定性得分（标准差越小得分越高）
                max_std = max(stats[s]['std'] for s in selected_sensors) if max(stats[s]['std'] for s in selected_sensors) > 0 else 1
                stability_score = (max_std - stats[sensor]['std']) / max_std * 100 if max_std > 0 else 100
                
                # 一致性得分（变异系数越小得分越高）
                cv = (stats[sensor]['std'] / stats[sensor]['avg'] * 100) if stats[sensor]['avg'] != 0 else 0
                consistency_score = max(0, 100 - cv) if cv <= 100 else 0
                
                # 异常值得分（异常值越少得分越高）
                q1 = np.percentile(stats[sensor]['values'], 25)
                q3 = np.percentile(stats[sensor]['values'], 75)
                iqr = q3 - q1
                lower_bound = q1 - 1.5 * iqr
                upper_bound = q3 + 1.5 * iqr
                outliers = [v for v in stats[sensor]['values'] if v < lower_bound or v > upper_bound]
                outlier_ratio = len(outliers) / len(stats[sensor]['values']) if len(stats[sensor]['values']) > 0 else 0
                outlier_score = max(0, 100 - outlier_ratio * 1000)  # 异常值比例越高，得分越低
                
                scores[sensor] = {
                    'stability': stability_score,
                    'consistency': consistency_score,
                    'outlier': outlier_score,
                    'overall': (stability_score + consistency_score + outlier_score) / 3
                }
            
            # 输出综合评估
            result_text += f"{'传感器':<15} {'稳定性得分':<12} {'一致性得分':<12} {'异常值得分':<12} {'综合得分':<10} {'等级':<10}\n"
            result_text += "-" * 81 + "\n"
            
            # 按综合得分排序
            sorted_by_score = sorted(selected_sensors, key=lambda s: scores[s]['overall'], reverse=True)
            for sensor in sorted_by_score:
                sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
                score = scores[sensor]
                # 确定等级
                if score['overall'] >= 90:
                    grade = "优秀"
                elif score['overall'] >= 80:
                    grade = "良好"
                elif score['overall'] >= 70:
                    grade = "一般"
                elif score['overall'] >= 60:
                    grade = "较差"
                else:
                    grade = "很差"
                result_text += f"{sensor_name:<15} {score['stability']:<12.1f} {score['consistency']:<12.1f} {score['outlier']:<12.1f} {score['overall']:<10.1f} {grade:<10}\n"
            
            # 3.7 专业建议
            result_text += "\n3.7 专业建议:\n"
            best_sensor = sorted_by_score[0]
            worst_sensor = sorted_by_score[-1]
            best_name = f"{port_names.get(best_sensor, names[best_sensor])}传感器" if best_sensor in port_names else names[best_sensor]
            worst_name = f"{port_names.get(worst_sensor, names[worst_sensor])}传感器" if worst_sensor in port_names else names[worst_sensor]
            
            result_text += f"  推荐标杆传感器: {best_name} (综合得分最高)\n"
            result_text += f"  需关注传感器: {worst_name} (综合得分最低)\n"
            
            # 如果最差传感器得分过低，给出具体建议
            if scores[worst_sensor]['overall'] < 70:
                result_text += f"  对{worst_name}的具体建议:\n"
                if scores[worst_sensor]['stability'] < 70:
                    result_text += "    - 稳定性不足，建议检查传感器安装环境是否稳定\n"
                if scores[worst_sensor]['consistency'] < 70:
                    result_text += "    - 数据一致性差，建议重新校准传感器\n"
                if scores[worst_sensor]['outlier'] < 70:
                    result_text += "    - 异常值较多，建议检查传感器是否存在故障\n"
        else:
            result_text += "请选择至少两个传感器进行比较分析。\n"
            
        self.comparison_result_text.setPlainText(result_text)
        
    def calculate_skewness(self, data):
        """计算偏度"""
        if len(data) < 3:
            return 0
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0
        n = len(data)
        skewness = (sum((x - mean)**3 for x in data) / n) / (std**3)
        return skewness
        
    def calculate_kurtosis(self, data):
        """计算峰度"""
        if len(data) < 4:
            return 0
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0
        n = len(data)
        kurtosis = (sum((x - mean)**4 for x in data) / n) / (std**4) - 3
        return kurtosis
        
    def compare_time_series(self, selected_sensors):
        """时间序列比较"""
        # 准备数据 - 比较最近30个数据点和之前30个数据点
        recent_data = self.historical_data[:30]
        previous_data = self.historical_data[30:60]
        
        if not previous_data:
            QMessageBox.warning(self, "时间序列比较", "没有足够的历史数据进行时间序列比较")
            return
            
        # 更新图表
        self.comparison_plot.clear()
        
        # 获取选中的端口名称
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        port_names = {}
        if len(selected_ports) > 0:
            port_names['sensor1'] = selected_ports[0]
        if len(selected_ports) > 1:
            port_names['sensor2'] = selected_ports[1]
        if len(selected_ports) > 2:
            port_names['sensor3'] = selected_ports[2]
        if len(selected_ports) > 3:
            port_names['sensor4'] = selected_ports[3]
        
        names = {'sensor1': '传感器1', 'sensor2': '传感器2', 'sensor3': '传感器3', 'sensor4': '传感器4'}
        colors = {'sensor1': 'b', 'sensor2': 'g', 'sensor3': 'y', 'sensor4': 'r'}
        
        # 只显示第一个选中的传感器
        if selected_sensors:
            main_sensor = selected_sensors[0]
            sensor_name = f"{port_names.get(main_sensor, names[main_sensor])}传感器" if main_sensor in port_names else names[main_sensor]
            
            # 当前数据
            recent_values = [item[main_sensor] for item in recent_data]
            self.comparison_plot.plot(recent_values, pen=colors[main_sensor], name=f"{sensor_name} (当前)")
            
            # 历史数据
            previous_values = [item[main_sensor] for item in previous_data]
            self.comparison_plot.plot(
                previous_values, 
                pen=pg.mkPen(color=colors[main_sensor], style=Qt.DashLine), 
                name=f"{sensor_name} (之前)"
            )
            
        # 生成专业级时间序列比较结果
        result_text = "时间序列专业比较分析报告\n"
        result_text += "=" * 60 + "\n"
        result_text += f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        result_text += f"数据样本: 当前30个点 vs 之前30个点\n"
        
        # 初始化传感器名称
        sensor_name = "未选择"
        if selected_sensors:
            main_sensor = selected_sensors[0]
            sensor_name = f"{port_names.get(main_sensor, names[main_sensor])}传感器" if main_sensor in port_names else names[main_sensor]
        
        result_text += f"分析传感器: {sensor_name}\n\n"
        
        if selected_sensors and recent_data and previous_data:
            main_sensor = selected_sensors[0]
            sensor_name = f"{port_names.get(main_sensor, names[main_sensor])}传感器" if main_sensor in port_names else names[main_sensor]
            
            # 计算统计数据
            recent_values = [item[main_sensor] for item in recent_data]
            previous_values = [item[main_sensor] for item in previous_data]
            
            # 基础统计指标
            recent_stats = {
                'avg': np.mean(recent_values),
                'max': np.max(recent_values),
                'min': np.min(recent_values),
                'std': np.std(recent_values),
                'median': np.median(recent_values)
            }
            
            previous_stats = {
                'avg': np.mean(previous_values),
                'max': np.max(previous_values),
                'min': np.min(previous_values),
                'std': np.std(previous_values),
                'median': np.median(previous_values)
            }
            
            # 添加详细统计表
            result_text += "1. 基础统计指标对比\n"
            result_text += "-" * 40 + "\n"
            result_text += f"{'指标':<12} {'当前期':<12} {'前期':<12} {'变化量':<12} {'变化率':<12}\n"
            result_text += "-" * 60 + "\n"
            
            metrics = ['avg', 'max', 'min', 'std', 'median']
            metric_names = ['平均值', '最大值', '最小值', '标准差', '中位数']
            
            for i, metric in enumerate(metrics):
                current_val = recent_stats[metric]
                previous_val = previous_stats[metric]
                diff = current_val - previous_val
                diff_percent = (diff / previous_val * 100) if previous_val != 0 else 0
                result_text += f"{metric_names[i]:<12} {current_val:<12.2f} {previous_val:<12.2f} {diff:<12.2f} {diff_percent:<12.2f}%\n"
            
            result_text += "\n"
            
            # 2. 趋势分析
            result_text += "2. 趋势分析\n"
            result_text += "-" * 20 + "\n"
            
            # 计算线性趋势
            recent_trend = self.calculate_linear_trend(recent_values)
            previous_trend = self.calculate_linear_trend(previous_values)
            
            result_text += f"当前期趋势系数: {recent_trend:.4f}\n"
            result_text += f"前期趋势系数: {previous_trend:.4f}\n"
            
            if abs(recent_trend) < 0.1:
                recent_trend_desc = "基本稳定"
            elif recent_trend > 0:
                recent_trend_desc = "上升趋势"
            else:
                recent_trend_desc = "下降趋势"
                
            if abs(previous_trend) < 0.1:
                previous_trend_desc = "基本稳定"
            elif previous_trend > 0:
                previous_trend_desc = "上升趋势"
            else:
                previous_trend_desc = "下降趋势"
                
            result_text += f"当前期趋势: {recent_trend_desc}\n"
            result_text += f"前期趋势: {previous_trend_desc}\n"
            
            # 趋势变化分析
            trend_change = recent_trend - previous_trend
            if abs(trend_change) < 0.05:
                trend_change_desc = "趋势基本保持一致"
            elif trend_change > 0 and previous_trend <= 0:
                trend_change_desc = "由稳定/下降转为上升"
            elif trend_change < 0 and previous_trend >= 0:
                trend_change_desc = "由稳定/上升转为下降"
            elif trend_change > 0:
                trend_change_desc = "上升趋势增强"
            else:
                trend_change_desc = "下降趋势增强"
                
            result_text += f"趋势变化: {trend_change_desc}\n\n"
            
            # 3. 稳定性分析
            result_text += "3. 稳定性分析\n"
            result_text += "-" * 20 + "\n"
            
            # 计算波动率
            recent_volatility = np.std([abs(recent_values[i] - recent_values[i-1]) for i in range(1, len(recent_values))]) if len(recent_values) > 1 else 0
            previous_volatility = np.std([abs(previous_values[i] - previous_values[i-1]) for i in range(1, len(previous_values))]) if len(previous_values) > 1 else 0
            
            result_text += f"当前期波动率: {recent_volatility:.4f}\n"
            result_text += f"前期波动率: {previous_volatility:.4f}\n"
            
            volatility_change = recent_volatility - previous_volatility
            if abs(volatility_change) < 0.1:
                volatility_desc = "波动性基本稳定"
            elif volatility_change > 0:
                volatility_desc = "波动性增加"
            else:
                volatility_desc = "波动性减小"
                
            result_text += f"波动性变化: {volatility_desc}\n\n"
            
            # 4. 周期性分析
            result_text += "4. 周期性分析\n"
            result_text += "-" * 20 + "\n"
            
            # 简单的周期性检测
            recent_autocorr = self.calculate_autocorrelation(recent_values, lag=5)
            previous_autocorr = self.calculate_autocorrelation(previous_values, lag=5)
            
            result_text += f"当前期自相关系数(滞后5): {recent_autocorr:.4f}\n"
            result_text += f"前期自相关系数(滞后5): {previous_autocorr:.4f}\n"
            
            if abs(recent_autocorr) > 0.5:
                recent_periodic = "存在明显周期性"
            else:
                recent_periodic = "周期性不明显"
                
            if abs(previous_autocorr) > 0.5:
                previous_periodic = "存在明显周期性"
            else:
                previous_periodic = "周期性不明显"
                
            result_text += f"当前期周期性: {recent_periodic}\n"
            result_text += f"前期周期性: {previous_periodic}\n\n"
            
            # 5. 异常检测
            result_text += "5. 异常检测\n"
            result_text += "-" * 20 + "\n"
            
            # 使用3σ原则检测异常值
            recent_mean = np.mean(recent_values)
            recent_std = np.std(recent_values)
            recent_outliers = [v for v in recent_values if abs(v - recent_mean) > 3 * recent_std]
            
            previous_mean = np.mean(previous_values)
            previous_std = np.std(previous_values)
            previous_outliers = [v for v in previous_values if abs(v - previous_mean) > 3 * previous_std]
            
            result_text += f"当前期异常值数量: {len(recent_outliers)}\n"
            result_text += f"前期异常值数量: {len(previous_outliers)}\n"
            
            if len(recent_outliers) > len(previous_outliers):
                outlier_desc = "异常值增加，需关注"
            elif len(recent_outliers) < len(previous_outliers):
                outlier_desc = "异常值减少，状态改善"
            else:
                outlier_desc = "异常值数量稳定"
                
            result_text += f"异常值变化: {outlier_desc}\n\n"
            
            # 6. 综合评估与建议
            result_text += "6. 综合评估与专业建议\n"
            result_text += "-" * 30 + "\n"
            
            # 综合评估
            avg_change_percent = (recent_stats['avg'] - previous_stats['avg']) / previous_stats['avg'] * 100 if previous_stats['avg'] != 0 else 0
            std_change_percent = (recent_stats['std'] - previous_stats['std']) / previous_stats['std'] * 100 if previous_stats['std'] != 0 else 0
            
            result_text += f"综合评估:\n"
            if abs(avg_change_percent) < 5 and abs(std_change_percent) < 10:
                result_text += "- 数据整体保持稳定，无明显变化\n"
            elif avg_change_percent > 5 and std_change_percent < 10:
                result_text += "- 数据均值上升但稳定性良好\n"
            elif avg_change_percent < -5 and std_change_percent < 10:
                result_text += "- 数据均值下降但稳定性良好\n"
            elif abs(avg_change_percent) < 5 and std_change_percent > 10:
                result_text += "- 数据均值稳定但波动性增加\n"
            else:
                result_text += "- 数据均值和波动性均发生显著变化\n"
                
            # 专业建议
            result_text += f"\n专业建议:\n"
            if abs(avg_change_percent) > 10 or abs(std_change_percent) > 20:
                result_text += "- 建议立即检查传感器工作状态\n"
                result_text += "- 建议检查外部环境是否发生变化\n"
            elif abs(avg_change_percent) > 5 or abs(std_change_percent) > 10:
                result_text += "- 建议关注传感器数据变化趋势\n"
                result_text += "- 建议增加数据采集频率\n"
            else:
                result_text += "- 传感器工作状态正常\n"
                result_text += "- 建议继续保持当前监控策略\n"
                
        self.comparison_result_text.setPlainText(result_text)
        
    def calculate_linear_trend(self, data):
        """计算线性趋势系数"""
        if len(data) < 2:
            return 0
        x = np.arange(len(data))
        slope, _ = np.polyfit(x, data, 1)
        return slope
        
    def calculate_autocorrelation(self, data, lag=1):
        """计算自相关系数"""
        if len(data) <= lag:
            return 0
        series1 = np.array(data[:-lag])
        series2 = np.array(data[lag:])
        correlation = np.corrcoef(series1, series2)[0, 1]
        return correlation if not np.isnan(correlation) else 0
        
    def compare_threshold(self, selected_sensors):
        """阈值比较"""
        # 准备数据
        data = self.historical_data[:30]  # 最近30个数据点
        
        # 设置阈值（这里使用历史数据的平均值±20%作为阈值）
        thresholds = {}
        for sensor in selected_sensors:
            values = [item[sensor] for item in self.historical_data[:100]]  # 使用最近100个数据点
            avg = np.mean(values)
            thresholds[sensor] = {
                'upper': avg * 1.2,
                'lower': avg * 0.8
            }
            
        # 更新图表
        self.comparison_plot.clear()
        
        # 获取选中的端口名称
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        port_names = {}
        if len(selected_ports) > 0:
            port_names['sensor1'] = selected_ports[0]
        if len(selected_ports) > 1:
            port_names['sensor2'] = selected_ports[1]
        if len(selected_ports) > 2:
            port_names['sensor3'] = selected_ports[2]
        if len(selected_ports) > 3:
            port_names['sensor4'] = selected_ports[3]
        
        # 为每个选中的传感器绘制数据和阈值线
        colors = {'sensor1': 'b', 'sensor2': 'g', 'sensor3': 'y', 'sensor4': 'r'}
        names = {'sensor1': '传感器1', 'sensor2': '传感器2', 'sensor3': '传感器3', 'sensor4': '传感器4'}
        
        for sensor in selected_sensors:
            # 传感器数据
            values = [item[sensor] for item in data]
            sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
            self.comparison_plot.plot(values, pen=colors[sensor], name=sensor_name)
            
            # 阈值线
            upper_threshold = thresholds[sensor]['upper']
            lower_threshold = thresholds[sensor]['lower']
            
            self.comparison_plot.plot(
                [upper_threshold] * len(values), 
                pen=pg.mkPen(color=colors[sensor], style=Qt.DashLine), 
                name=f"{sensor_name} 上阈值 ({upper_threshold:.2f})"
            )
            
            self.comparison_plot.plot(
                [lower_threshold] * len(values), 
                pen=pg.mkPen(color=colors[sensor], style=Qt.DashLine), 
                name=f"{sensor_name} 下阈值 ({lower_threshold:.2f})"
            )
            
        # 生成专业级阈值比较结果
        result_text = "阈值比较专业分析报告\n"
        result_text += "=" * 60 + "\n"
        result_text += f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        result_text += f"数据样本: 最近30个数据点\n"
        result_text += f"阈值设定: 平均值±20%\n"
        result_text += f"参与比较传感器数量: {len(selected_sensors)}\n\n"
        
        # 检查每个传感器是否超出阈值
        out_of_threshold = {}
        for sensor in selected_sensors:
            threshold = thresholds[sensor]
            values = [item[sensor] for item in data]
            
            upper_count = sum(1 for val in values if val > threshold['upper'])
            lower_count = sum(1 for val in values if val < threshold['lower'])
            
            # 计算超出阈值的数据点
            upper_outliers = [val for val in values if val > threshold['upper']]
            lower_outliers = [val for val in values if val < threshold['lower']]
            
            # 计算超出阈值的持续时间（连续超出的点数）
            upper_duration = self.calculate_max_consecutive(values, lambda x: x > threshold['upper'])
            lower_duration = self.calculate_max_consecutive(values, lambda x: x < threshold['lower'])
            
            out_of_threshold[sensor] = {
                'upper': upper_count,
                'lower': lower_count,
                'upper_outliers': upper_outliers,
                'lower_outliers': lower_outliers,
                'upper_duration': upper_duration,
                'lower_duration': lower_duration,
                'threshold': threshold,
                'values': values
            }
            
        # 添加详细结果
        result_text += "1. 阈值比较详细结果\n"
        result_text += "-" * 30 + "\n"
        result_text += f"{'传感器':<15} {'阈值范围':<15} {'超出上阈值':<12} {'低于下阈值':<12} {'总超出次数':<12} {'超出比例':<10}\n"
        result_text += "-" * 86 + "\n"
        
        for sensor in selected_sensors:
            sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
            result = out_of_threshold[sensor]
            total_out = result['upper'] + result['lower']
            
            # 计算超出阈值的百分比
            out_percent = (total_out / len(result['values'])) * 100 if len(result['values']) > 0 else 0
            
            threshold_range = f"{result['threshold']['lower']:.2f}-{result['threshold']['upper']:.2f}"
            result_text += f"{sensor_name:<15} {threshold_range:<15} {result['upper']:<12} {result['lower']:<12} {total_out:<12} {out_percent:<10.2f}%\n"
        
        result_text += "\n"
        
        # 添加异常值详细信息
        result_text += "2. 异常值详细分析\n"
        result_text += "-" * 30 + "\n"
        
        for sensor in selected_sensors:
            sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
            result = out_of_threshold[sensor]
            total_out = result['upper'] + result['lower']
            
            result_text += f"{sensor_name}:\n"
            
            if result['upper_outliers']:
                max_upper = max(result['upper_outliers'])
                avg_upper = np.mean(result['upper_outliers'])
                result_text += f"  超出上阈值: {result['upper']} 次 (最大值: {max_upper:.2f}, 平均值: {avg_upper:.2f})\n"
                
            if result['lower_outliers']:
                min_lower = min(result['lower_outliers'])
                avg_lower = np.mean(result['lower_outliers'])
                result_text += f"  低于下阈值: {result['lower']} 次 (最小值: {min_lower:.2f}, 平均值: {avg_lower:.2f})\n"
                
            # 持续时间分析
            if result['upper_duration'] > 0:
                result_text += f"  最长连续超出上阈值: {result['upper_duration']} 个数据点\n"
            if result['lower_duration'] > 0:
                result_text += f"  最长连续低于下阈值: {result['lower_duration']} 个数据点\n"
            
            result_text += "\n"
            
        # 添加趋势分析
        result_text += "3. 趋势与预警分析\n"
        result_text += "-" * 30 + "\n"
        
        for sensor in selected_sensors:
            sensor_name = f"{port_names.get(sensor, names[sensor])}传感器" if sensor in port_names else names[sensor]
            result = out_of_threshold[sensor]
            
            result_text += f"{sensor_name}:\n"
            
            if len(result['values']) > 1:
                # 计算最近几个点的趋势
                recent_values = result['values'][-5:]  # 最近5个点
                if len(recent_values) > 1:
                    trend = recent_values[-1] - recent_values[0]
                    if trend > 0 and result['upper'] > 0:
                        result_text += "  趋势预警: 数据呈上升趋势且有超出上阈值的情况，需重点关注\n"
                    elif trend < 0 and result['lower'] > 0:
                        result_text += "  趋势预警: 数据呈下降趋势且有低于下阈值的情况，需重点关注\n"
                    elif result['upper'] > 0 or result['lower'] > 0:
                        result_text += "  状态提醒: 存在超出阈值的数据点，但趋势相对稳定\n"
                    else:
                        result_text += "  状态评估: 数据在阈值范围内，趋势稳定\n"
            
            # 预警等级评估
            total_out = result['upper'] + result['lower']
            if total_out == 0:
                warning_level = "正常"
                warning_desc = "所有数据在阈值范围内"
            elif total_out <= 2:
                warning_level = "轻微"
                warning_desc = "少量数据超出阈值，属于正常波动"
            elif total_out <= 5:
                warning_level = "注意"
                warning_desc = "较多数据超出阈值，建议关注"
            else:
                warning_level = "警告"
                warning_desc = "大量数据超出阈值，可能存在异常"
                
            result_text += f"  预警等级: {warning_level} ({warning_desc})\n\n"
            
        # 添加综合分析
        result_text += "4. 综合评估与专业建议\n"
        result_text += "-" * 30 + "\n"
        
        total_outliers = sum(out_of_threshold[sensor]['upper'] + out_of_threshold[sensor]['lower'] for sensor in selected_sensors)
        if total_outliers == 0:
            result_text += "综合评估: 所有传感器数据均在正常范围内，系统运行稳定。\n"
            result_text += "专业建议: 继续保持当前监控策略，定期检查传感器状态。\n"
        else:
            avg_outliers = total_outliers / len(selected_sensors)
            if avg_outliers < 1:
                result_text += "综合评估: 大部分传感器工作正常，仅有少量数据超出阈值，属于正常波动。\n"
                result_text += "专业建议: 继续观察，无需特殊处理。\n"
            elif avg_outliers < 3:
                result_text += "综合评估: 部分传感器数据超出阈值较多，建议检查传感器状态。\n"
                result_text += "专业建议: 增加监控频率，准备备用传感器。\n"
            else:
                result_text += "综合评估: 多个传感器数据频繁超出阈值，系统可能存在异常，建议立即检查。\n"
                result_text += "专业建议: 立即停机检查，更换故障传感器，检查外部环境影响。\n"
                
        self.comparison_result_text.setPlainText(result_text)
        
    def calculate_max_consecutive(self, values, condition):
        """计算满足条件的最大连续次数"""
        max_count = 0
        current_count = 0
        
        for val in values:
            if condition(val):
                current_count += 1
                max_count = max(max_count, current_count)
            else:
                current_count = 0
                
        return max_count
        
    def detect_anomalies(self):
        """检测异常"""
        # 获取选中的传感器
        sensor_map = {"传感器1": "sensor1", "传感器2": "sensor2", "传感器3": "sensor3", "传感器4": "sensor4"}
        sensor_select = sensor_map[self.stat_sensor_combo.currentText()]
        
        if not self.historical_data:
            QMessageBox.warning(self, "异常检测", "没有可分析的历史数据")
            return
            
        # 准备数据
        data = self.historical_data[:50]  # 最近50个数据点
        values = [(i, item[sensor_select]) for i, item in enumerate(data)]
        
        # 计算平均值和标准差
        y_values = [val[1] for val in values]
        avg = np.mean(y_values)
        std_dev = np.std(y_values)
        
        # 检测异常值（超过平均值±2个标准差）
        threshold = std_dev * (self.anomaly_threshold / 10)
        normal_data = []
        anomaly_data = []
        
        for x, y in values:
            if abs(y - avg) > threshold:
                anomaly_data.append({'x': x, 'y': y})
            else:
                normal_data.append({'x': x, 'y': y})
                
        # 更新异常检测图表
        self.anomaly_plot.clear()
        
        # 正常数据
        if normal_data:
            normal_x = [point['x'] for point in normal_data]
            normal_y = [point['y'] for point in normal_data]
            self.anomaly_plot.plot(normal_x, normal_y, pen=None, symbol='o', symbolBrush='g', name='正常数据')
            
        # 异常数据
        if anomaly_data:
            anomaly_x = [point['x'] for point in anomaly_data]
            anomaly_y = [point['y'] for point in anomaly_data]
            self.anomaly_plot.plot(anomaly_x, anomaly_y, pen=None, symbol='o', symbolBrush='r', name='异常数据')
            
        # 更新异常计数
        self.anomaly_count_label.setText(str(len(anomaly_data)))
        
        # 更新统计数据
        self.update_statistics(data, sensor_select)
        
        # 显示分析结果
        result_text = "异常检测结果\n\n"
        result_text += f"在最近50个数据点中，检测到 {len(anomaly_data)} 个异常点。\n"
        
        if anomaly_data:
            anomaly_percent = (len(anomaly_data) / len(values)) * 100
            result_text += f"异常率: {anomaly_percent:.2f}%\n"
            
            if anomaly_percent < 5:
                result_text += "异常率较低，系统运行正常。\n"
            elif anomaly_percent < 15:
                result_text += "异常率中等，建议关注系统状态。\n"
            else:
                result_text += "异常率较高，系统可能存在故障。\n"
                
            # 添加可能的异常原因分析
            result_text += "\n可能的异常原因:\n"
            
            # 分析异常模式
            if len(anomaly_data) > 1:
                increasing_anomalies = sum(
                    1 for i, val in enumerate(anomaly_data) 
                    if i > 0 and val['y'] > anomaly_data[i-1]['y']
                )
                
                decreasing_anomalies = sum(
                    1 for i, val in enumerate(anomaly_data) 
                    if i > 0 and val['y'] < anomaly_data[i-1]['y']
                )
                
                if increasing_anomalies > decreasing_anomalies * 2:
                    result_text += "- 传感器数值呈上升趋势，可能存在过载情况\n"
                elif decreasing_anomalies > increasing_anomalies * 2:
                    result_text += "- 传感器数值呈下降趋势，可能存在连接问题\n"
                    
            # 计算平均值
            if values:
                avg_y = np.mean([val[1] for val in values])
                if any(val['y'] > avg_y * 1.5 for val in anomaly_data):
                    result_text += "- 检测到突增异常，可能是传感器受到干扰\n"
                    
                if any(val['y'] < avg_y * 0.5 for val in anomaly_data):
                    result_text += "- 检测到突降异常，可能是传感器故障\n"
                    
            if len(anomaly_data) > 10:
                result_text += "- 连续异常，可能是系统故障\n"
        else:
            result_text += "未检测到异常，系统运行正常。\n"
            
        self.analysis_result_text.setPlainText(result_text)
        
    def update_statistics(self, data, sensor_select):
        """更新统计数据"""
        # 获取最近50个数据点
        values = [item[sensor_select] for item in data[:50]]
        
        # 计算统计数据
        avg = np.mean(values)
        max_val = np.max(values)
        min_val = np.min(values)
        std_dev = np.std(values)
        
        # 更新统计显示
        self.stat_avg_label.setText(f"{avg:.2f}")
        self.stat_max_label.setText(f"{max_val:.2f}")
        self.stat_min_label.setText(f"{min_val:.2f}")
        self.stat_std_label.setText(f"{std_dev:.2f}")
        
    def run_analysis(self):
        """运行分析"""
        # 获取选中的传感器
        sensor_map = {"传感器1": "sensor1", "传感器2": "sensor2", "传感器3": "sensor3", "传感器4": "sensor4"}
        sensor_select = sensor_map[self.stat_sensor_combo.currentText()]
        
        if not self.historical_data:
            QMessageBox.warning(self, "趋势分析", "没有可分析的历史数据")
            return
            
        # 准备数据
        recent_data = self.historical_data[:50]  # 最近50个数据点
        values = [item[sensor_select] for item in recent_data]
        x_values = list(range(len(values)))
        
        # 计算趋势线（简单线性回归）
        n = len(values)
        if n > 1:
            sum_x = sum(x_values)
            sum_y = sum(values)
            sum_xy = sum(x * y for x, y in zip(x_values, values))
            sum_x2 = sum(x * x for x in x_values)
            
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x) if (n * sum_x2 - sum_x * sum_x) != 0 else 0
            intercept = (sum_y - slope * sum_x) / n if n != 0 else 0
            
            # 生成趋势线数据
            trend_line = [slope * x + intercept for x in x_values]
        else:
            slope = 0
            intercept = values[0] if values else 0
            trend_line = [intercept] * len(values)
            
        # 更新趋势分析图表
        self.trend_plot.clear()
        
        # 实际数据
        self.trend_plot.plot(values, pen='b', name='实际数据')
        
        # 趋势线
        self.trend_plot.plot(trend_line, pen=pg.mkPen('r', style=Qt.DashLine), name='趋势线')
        
        # 显示分析结果
        result_text = "趋势分析结果\n\n"
        
        # 分析趋势
        if len(values) > 1:
            trend_percent = (slope / intercept) * 100 * n if intercept != 0 else 0
            
            if abs(trend_percent) < 1:
                result_text += "数据保持稳定，无明显趋势。\n"
            elif trend_percent > 0:
                result_text += f"数据呈现上升趋势，增长率为 {trend_percent:.2f}%。\n"
                if trend_percent > 10:
                    result_text += "增长率较高，建议密切关注。\n"
            else:
                result_text += f"数据呈现下降趋势，下降率为 {abs(trend_percent):.2f}%。\n"
                if abs(trend_percent) > 10:
                    result_text += "下降率较高，建议密切关注。\n"
                
            # 预测未来值
            future_points = 10
            future_x_values = list(range(len(values), len(values) + future_points))
            future_values = [slope * x + intercept for x in future_x_values]
            
            if values:
                last_value = values[-1]
                predicted_value = future_values[-1] if future_values else last_value
                predicted_change = predicted_value - last_value
                predicted_change_percent = (predicted_change / last_value) * 100 if last_value != 0 else 0
                
                result_text += f"\n未来趋势预测:\n"
                result_text += f"基于当前趋势，预计未来10个数据点将{'增加' if predicted_change > 0 else '减少'} {abs(predicted_change):.2f} ({abs(predicted_change_percent):.2f}%)\n"
                
                # 添加建议
                result_text += f"\n建议:\n"
                if trend_percent > 10:
                    result_text += "- 考虑调整系统参数以控制增长趋势\n"
                    result_text += "- 增加监控频率，密切关注系统状态\n"
                elif trend_percent < -10:
                    result_text += "- 检查系统是否存在故障\n"
                    result_text += "- 考虑维护或更换相关组件\n"
                else:
                    result_text += "- 保持当前监控频率\n"
                    result_text += "- 定期检查系统状态，确保稳定运行\n"
        else:
            result_text += "数据不足，无法进行趋势分析。\n"
            
        self.analysis_result_text.setPlainText(result_text)
        
    def update_data_stats(self, data):
        """更新数据统计"""
        # 这里可以实现更复杂的数据统计功能
        pass
        
    def populate_baudrate_lists(self):
        """填充波特率列表"""
        # 这个方法现在不再需要，因为我们使用动态创建的波特率选择框
        pass
        
    def on_simulate_checkbox_changed(self, state):
        """模拟数据复选框状态变化处理"""
        if state == Qt.Checked:
            self.start_simulation_btn.setEnabled(True)
            self.pause_simulation_btn.setEnabled(False)
            self.stop_simulation_btn.setEnabled(True)  # 启用停止按钮
        else:
            self.start_simulation_btn.setEnabled(False)
            self.pause_simulation_btn.setEnabled(False)
            self.stop_simulation_btn.setEnabled(False)
            
    def toggle_simulation(self):
        """切换模拟数据生成"""
        self.is_simulating = self.simulate_checkbox.isChecked()
        
        if self.is_simulating:
            # 启用控制按钮
            self.start_simulation_btn.setEnabled(True)
            self.pause_simulation_btn.setEnabled(False)
            self.stop_simulation_btn.setEnabled(True)
            # 不再自动开始模拟，让用户手动点击开始按钮
        else:
            # 禁用控制按钮
            self.start_simulation_btn.setEnabled(False)
            self.pause_simulation_btn.setEnabled(False)
            self.stop_simulation_btn.setEnabled(False)
            # 停止模拟
            self.stop_simulation()
            
    def start_simulation(self):
        """开始模拟"""
        # 检查是否有选中的端口用于模拟
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        
        if len(selected_ports) == 0:
            # 如果没有选中的端口，提示用户在串口配置中选择端口
            QMessageBox.warning(self, "模拟数据生成", "未检测到选中的串口。\n请在左侧的'串口配置'区域选择至少一个串口以供模拟。")
            return
            
        self.is_simulating = True
        self.simulation_timer.start(self.frequency_slider.value())
        self.start_simulation_btn.setEnabled(False)
        self.pause_simulation_btn.setEnabled(True)
        self.stop_simulation_btn.setEnabled(True)
        self.statusBar().showMessage("模拟数据生成已开始")
        
    def pause_simulation(self):
        """暂停模拟"""
        if self.simulation_timer.isActive():
            self.simulation_timer.stop()
            self.is_simulating = False
            self.start_simulation_btn.setEnabled(True)
            self.pause_simulation_btn.setEnabled(False)
            self.statusBar().showMessage("模拟数据生成已暂停")
        else:
            self.simulation_timer.start(self.frequency_slider.value())
            self.is_simulating = True
            self.start_simulation_btn.setEnabled(False)
            self.pause_simulation_btn.setEnabled(True)
            self.statusBar().showMessage("模拟数据生成已恢复")
        
    def stop_simulation(self):
        """停止模拟"""
        self.simulation_timer.stop()
        self.is_simulating = False
        self.start_simulation_btn.setEnabled(False)
        self.pause_simulation_btn.setEnabled(False)
        self.stop_simulation_btn.setEnabled(False)
        self.statusBar().showMessage("模拟数据生成已停止")
        
    def update_sensor_names(self):
        """根据连接的COM端口更新传感器命名"""
        # 获取选中的端口
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        
        # 更新实时监控选项卡中的传感器组名称
        if hasattr(self, 'sensor1_group'):
            if len(selected_ports) > 0:
                self.sensor1_group.setTitle(f"{selected_ports[0]}传感器数据")
                self.sensor1_group.show()
            else:
                self.sensor1_group.setTitle("未配置的COM口")
                self.sensor1_group.hide()
        if hasattr(self, 'sensor2_group'):
            if len(selected_ports) > 1:
                self.sensor2_group.setTitle(f"{selected_ports[1]}传感器数据")
                self.sensor2_group.show()
            else:
                self.sensor2_group.setTitle("未配置的COM口")
                self.sensor2_group.hide()
        if hasattr(self, 'sensor3_group'):
            if len(selected_ports) > 2:
                self.sensor3_group.setTitle(f"{selected_ports[2]}传感器数据")
                self.sensor3_group.show()
            else:
                self.sensor3_group.setTitle("未配置的COM口")
                self.sensor3_group.hide()
        if hasattr(self, 'sensor4_group'):
            if len(selected_ports) > 3:
                self.sensor4_group.setTitle(f"{selected_ports[3]}传感器数据")
                self.sensor4_group.show()
            else:
                self.sensor4_group.setTitle("未配置的COM口")
                self.sensor4_group.hide()
        
        # 更新历史数据选项卡中的传感器选择
        if hasattr(self, 'history_sensor_combo'):
            self.history_sensor_combo.clear()
            items = ["所有传感器"]
            for i, port in enumerate(selected_ports):
                items.append(f"{port}传感器")
            self.history_sensor_combo.addItems(items)
        
        # 更新数据比较选项卡中的传感器选择
        if hasattr(self, 'sensor1_compare_checkbox'):
            if len(selected_ports) > 0:
                self.sensor1_compare_checkbox.setText(f"{selected_ports[0]}传感器")
                self.sensor1_compare_checkbox.show()
            else:
                self.sensor1_compare_checkbox.setText("未配置的COM口")
                self.sensor1_compare_checkbox.hide()
        if hasattr(self, 'sensor2_compare_checkbox'):
            if len(selected_ports) > 1:
                self.sensor2_compare_checkbox.setText(f"{selected_ports[1]}传感器")
                self.sensor2_compare_checkbox.show()
            else:
                self.sensor2_compare_checkbox.setText("未配置的COM口")
                self.sensor2_compare_checkbox.hide()
        if hasattr(self, 'sensor3_compare_checkbox'):
            if len(selected_ports) > 2:
                self.sensor3_compare_checkbox.setText(f"{selected_ports[2]}传感器")
                self.sensor3_compare_checkbox.show()
            else:
                self.sensor3_compare_checkbox.setText("未配置的COM口")
                self.sensor3_compare_checkbox.hide()
        if hasattr(self, 'sensor4_compare_checkbox'):
            if len(selected_ports) > 3:
                self.sensor4_compare_checkbox.setText(f"{selected_ports[3]}传感器")
                self.sensor4_compare_checkbox.show()
            else:
                self.sensor4_compare_checkbox.setText("未配置的COM口")
                self.sensor4_compare_checkbox.hide()
        
        # 更新数据分析选项卡中的传感器选择
        if hasattr(self, 'stat_sensor_combo'):
            self.stat_sensor_combo.clear()
            items = []
            for i, port in enumerate(selected_ports):
                items.append(f"{port}传感器")
            self.stat_sensor_combo.addItems(items)
        
    def parse_serial_data(self, data, port_index):
        """解析真实串口数据并转换为传感器数据"""
        try:
            # 将字节数据解码为字符串
            data_str = data.decode('utf-8', errors='ignore').strip()
            
            # 如果数据为空，直接返回
            if not data_str:
                return
            
            # 解析数据，假设数据格式为逗号分隔的值
            # 格式示例: "timestamp,value,status"
            parts = data_str.split(',')
            
            # 如果数据格式不正确，生成模拟数据作为后备
            if len(parts) < 3:
                self.generate_simulated_data()
                return
            
            # 获取当前端口名称
            selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
            port_name = selected_ports[port_index] if port_index < len(selected_ports) else f"COM{port_index+1}"
            
            # 提取数据
            timestamp = parts[0]
            value = float(parts[1])
            status = parts[2]
            
            # 确定是否为异常数据
            is_anomaly = status != "正常"
            
            # 根据端口索引创建数据对象，只包含实际存在的传感器数据
            data_obj = {
                'timestamp': timestamp,
                'status': status,
                'is_anomaly': is_anomaly,
                'port_name': port_name  # 添加端口名称信息
            }
            
            # 只为实际存在的端口添加传感器数据
            if port_index == 0 and len(selected_ports) > 0:
                data_obj['sensor1'] = value
            if port_index == 1 and len(selected_ports) > 1:
                data_obj['sensor2'] = value
            if port_index == 2 and len(selected_ports) > 2:
                data_obj['sensor3'] = value
            if port_index == 3 and len(selected_ports) > 3:
                data_obj['sensor4'] = value
            
            # 更新图表数据
            self.update_charts(data_obj)
            
            # 更新原始数据显示
            self.update_raw_data_display(data_obj)
            
            # 保存到历史数据
            if self.auto_save:
                self.save_to_history(data_obj)
                
            # 更新数据统计
            self.update_data_stats(data_obj)
            
        except Exception as e:
            print(f"解析串口数据时出错: {e}")
            # 如果解析失败，生成模拟数据作为后备
            self.generate_simulated_data()
