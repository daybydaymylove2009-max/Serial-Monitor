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
    QListWidget, QListWidgetItem
)
from PyQt5.QtCore import Qt, QTimer, QDate
from PyQt5.QtGui import QFont, QColor, QPalette, QTextCursor
import serial
import serial.tools.list_ports
import json
import numpy as np
from datetime import datetime
import pyqtgraph as pg

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("串口数据通讯监控比较系统")
        self.setGeometry(100, 100, 1200, 800)
        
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
        
    def create_left_panel(self):
        """创建左侧面板"""
        panel = QFrame()
        panel.setFrameStyle(QFrame.StyledPanel)
        layout = QVBoxLayout(panel)
        
        # 串口模式选择
        mode_group = QGroupBox("串口模式")
        mode_layout = QVBoxLayout(mode_group)
        
        self.auto_detect_radio = QRadioButton("自动检测模式")
        self.manual_mode_radio = QRadioButton("手动模式")
        self.auto_detect_radio.setChecked(True)  # 默认自动检测模式
        
        mode_layout.addWidget(self.auto_detect_radio)
        mode_layout.addWidget(self.manual_mode_radio)
        
        # 连接模式切换信号
        self.auto_detect_radio.toggled.connect(self.on_mode_changed)
        self.manual_mode_radio.toggled.connect(self.on_mode_changed)
        
        layout.addWidget(mode_group)
        
        # 串口配置组
        self.config_group = QGroupBox("串口配置")
        config_layout = QVBoxLayout()
        self.config_group.setLayout(config_layout)
        
        # 动态串口配置区域
        self.port_config_area = QVBoxLayout()
        config_layout.addLayout(self.port_config_area)
        
        # 手动模式下的串口配置
        self.manual_config_widget = QWidget()
        self.manual_config_layout = QVBoxLayout(self.manual_config_widget)
        
        # 串口选择区域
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
        
        self.manual_config_layout.addWidget(port_selection_group)
        
        # 自动模式下的串口选择区域
        self.auto_config_widget = QWidget()
        self.auto_config_layout = QVBoxLayout(self.auto_config_widget)
        
        # 自动检测到的串口列表
        auto_port_selection_group = QGroupBox("选择要连接的串口")
        auto_port_selection_layout = QVBoxLayout(auto_port_selection_group)
        
        self.auto_ports_list = QListWidget()
        self.auto_ports_list.setSelectionMode(QListWidget.MultiSelection)
        auto_port_selection_layout.addWidget(self.auto_ports_list)
        
        self.auto_config_layout.addWidget(auto_port_selection_group)
        self.auto_config_layout.addStretch()
        
        # 串口配置区域
        self.port_settings_area = QVBoxLayout()
        self.manual_config_layout.addLayout(self.port_settings_area)
        
        # 初始化串口设置区域
        self.port_settings_widgets = []
        
        config_layout.addWidget(self.manual_config_widget)
        config_layout.addWidget(self.auto_config_widget)
        
        layout.addWidget(self.config_group)
        
        # 连接控制组
        control_group = QGroupBox("连接控制")
        control_layout = QVBoxLayout(control_group)
        
        self.connect_btn = QPushButton("连接")
        self.connect_btn.clicked.connect(self.toggle_connection)
        control_layout.addWidget(self.connect_btn)
        
        # 自动检测按钮
        self.detect_ports_btn = QPushButton("检测串口")
        self.detect_ports_btn.clicked.connect(self.auto_detect_ports)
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
        sensor1_group = QGroupBox("传感器1数据")
        sensor1_layout = QVBoxLayout(sensor1_group)
        self.sensor1_value_label = QLabel("0.00 mV")
        sensor1_layout.addWidget(self.sensor1_value_label)
        self.sensor1_plot = pg.PlotWidget()
        self.sensor1_plot.setFixedHeight(200)
        sensor1_layout.addWidget(self.sensor1_plot)
        charts_layout.addWidget(sensor1_group, 0, 0)
        
        # 传感器2图表
        sensor2_group = QGroupBox("传感器2数据")
        sensor2_layout = QVBoxLayout(sensor2_group)
        self.sensor2_value_label = QLabel("0.00 mV")
        sensor2_layout.addWidget(self.sensor2_value_label)
        self.sensor2_plot = pg.PlotWidget()
        self.sensor2_plot.setFixedHeight(200)
        sensor2_layout.addWidget(self.sensor2_plot)
        charts_layout.addWidget(sensor2_group, 0, 1)
        
        # 传感器3图表
        sensor3_group = QGroupBox("传感器3数据")
        sensor3_layout = QVBoxLayout(sensor3_group)
        self.sensor3_value_label = QLabel("0.00 mV")
        sensor3_layout.addWidget(self.sensor3_value_label)
        self.sensor3_plot = pg.PlotWidget()
        self.sensor3_plot.setFixedHeight(200)
        sensor3_layout.addWidget(self.sensor3_plot)
        charts_layout.addWidget(sensor3_group, 1, 0)
        
        # 传感器4图表
        sensor4_group = QGroupBox("传感器4数据")
        sensor4_layout = QVBoxLayout(sensor4_group)
        self.sensor4_value_label = QLabel("0.00 mV")
        sensor4_layout.addWidget(self.sensor4_value_label)
        self.sensor4_plot = pg.PlotWidget()
        self.sensor4_plot.setFixedHeight(200)
        sensor4_layout.addWidget(self.sensor4_plot)
        charts_layout.addWidget(sensor4_group, 1, 1)
        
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
        available_ports = [port.device for port in serial.tools.list_ports.comports()]
        
        # 清除现有的动态配置
        self.clear_dynamic_port_config()
        
        # 更新自动模式下的串口列表
        self.auto_ports_list.clear()
        for port in available_ports:
            item = QListWidgetItem(port)
            self.auto_ports_list.addItem(item)
            
        # 如果有可用串口，默认选择所有串口
        if available_ports:
            for i in range(self.auto_ports_list.count()):
                self.auto_ports_list.item(i).setSelected(True)
        
        # 根据串口数量生成对应配置
        if len(available_ports) == 0:
            self.statusBar().showMessage("未检测到可用串口")
        else:
            self.statusBar().showMessage(f"检测到 {len(available_ports)} 个可用串口")
            
    def clear_dynamic_port_config(self):
        """清除动态生成的串口配置"""
        # 清除所有动态添加的控件
        for i in reversed(range(self.port_config_area.count())):
            widget = self.port_config_area.itemAt(i).widget()
            if widget:
                widget.setParent(None)
                
        # 清除串口对象列表
        if hasattr(self, 'dynamic_ports'):
            self.dynamic_ports = []
            
    def refresh_available_ports(self):
        """刷新可用串口列表"""
        # 清空现有列表
        self.available_ports_list.clear()
        self.auto_ports_list.clear()
        
        # 获取所有可用串口
        ports = [port.device for port in serial.tools.list_ports.comports()]
        
        # 添加到列表
        for port in ports:
            item = QListWidgetItem(port)
            self.available_ports_list.addItem(item)
            self.auto_ports_list.addItem(QListWidgetItem(port))
            
    def on_mode_changed(self):
        """模式切换处理"""
        if self.auto_detect_radio.isChecked():
            # 自动检测模式
            self.manual_config_widget.setVisible(False)
            self.auto_config_widget.setVisible(True)
            self.auto_detect_ports()
        else:
            # 手动模式
            self.clear_dynamic_port_config()
            self.manual_config_widget.setVisible(True)
            self.auto_config_widget.setVisible(False)
            # 刷新串口列表
            self.refresh_available_ports()
            
    def on_port_selection_changed(self):
        """串口选择变化处理"""
        selected_ports = [item.text() for item in self.available_ports_list.selectedItems()]
        
        # 清除现有的端口设置控件
        for widget in self.port_settings_widgets:
            widget.setParent(None)
        self.port_settings_widgets.clear()
        
        # 为每个选中的端口创建设置控件
        for i, port in enumerate(selected_ports):
            port_config_widget = self.create_port_config_widget(port, i)
            self.port_settings_area.addWidget(port_config_widget)
            self.port_settings_widgets.append(port_config_widget)
            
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
            if self.auto_detect_radio.isChecked():
                # 自动检测模式
                selected_items = self.auto_ports_list.selectedItems()
                if not selected_items:
                    QMessageBox.warning(self, "连接错误", "请至少选择一个串口")
                    return
                    
                # 连接选中的串口
                self.serial_ports = []
                connection_info = []
                
                for item in selected_items:
                    port_name = item.text()
                    # 默认波特率
                    baudrate = 115200
                    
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
            else:
                # 手动模式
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
        """断开串口连接"""
        # 关闭所有串口
        if hasattr(self, 'serial_ports'):
            for serial_port in self.serial_ports:
                if serial_port and serial_port.is_open:
                    serial_port.close()
            self.serial_ports = []
            
        self.is_connected = False
        self.connect_btn.setText("连接")
        self.connection_status_label.setText("未连接")
        
        # 停止数据读取定时器
        if hasattr(self, 'read_timer'):
            self.read_timer.stop()
            
        # 停止模拟数据
        if self.is_simulating:
            self.toggle_simulation()
            
    def toggle_simulation(self):
        """切换模拟数据生成"""
        self.is_simulating = self.simulate_checkbox.isChecked()
        
        if self.is_simulating:
            # 开始模拟
            frequency = self.frequency_slider.value()
            self.simulation_timer.start(frequency)
        else:
            # 停止模拟
            self.simulation_timer.stop()
            
    def generate_simulated_data(self):
        """生成模拟数据"""
        if not self.is_connected:
            return
            
        # 生成基础数据（带有小的随机波动）
        now = datetime.now()
        timestamp = now.isoformat()
        
        # 生成基础数据（带有小的随机波动）
        base_value1 = 500 + np.sin(now.timestamp() / 10000) * 100
        base_value2 = 400 + np.cos(now.timestamp() / 8000) * 80
        base_value3 = 600 + np.sin(now.timestamp() / 12000) * 120
        base_value4 = 300 + np.cos(now.timestamp() / 15000) * 150
        
        # 添加随机波动
        value1 = base_value1 + (np.random.random() * 20 - 10)
        value2 = base_value2 + (np.random.random() * 15 - 7.5)
        value3 = base_value3 + (np.random.random() * 25 - 12.5)
        value4 = base_value4 + (np.random.random() * 30 - 15)
        
        # 可能添加异常值
        anomaly_prob = self.anomaly_slider.value() / 100
        is_anomaly1 = np.random.random() < anomaly_prob
        is_anomaly2 = np.random.random() < anomaly_prob
        is_anomaly3 = np.random.random() < anomaly_prob
        is_anomaly4 = np.random.random() < anomaly_prob
        
        final_value1 = value1 * (1 + (np.random.random() * 0.4 + 0.1) * (1 if np.random.random() > 0.5 else -1)) if is_anomaly1 else value1
        final_value2 = value2 * (1 + (np.random.random() * 0.4 + 0.1) * (1 if np.random.random() > 0.5 else -1)) if is_anomaly2 else value2
        final_value3 = value3 * (1 + (np.random.random() * 0.4 + 0.1) * (1 if np.random.random() > 0.5 else -1)) if is_anomaly3 else value3
        final_value4 = value4 * (1 + (np.random.random() * 0.4 + 0.1) * (1 if np.random.random() > 0.5 else -1)) if is_anomaly4 else value4
        
        # 确定系统状态
        status = "正常"
        if is_anomaly1 or is_anomaly2 or is_anomaly3 or is_anomaly4:
            status = "异常"
        elif final_value1 > 600 or final_value2 > 500 or final_value3 > 700 or final_value4 > 400:
            status = "警告"
            
        # 创建数据对象
        data = {
            'timestamp': timestamp,
            'sensor1': final_value1,
            'sensor2': final_value2,
            'sensor3': final_value3,
            'sensor4': final_value4,
            'status': status,
            'is_anomaly': is_anomaly1 or is_anomaly2 or is_anomaly3 or is_anomaly4
        }
        
        # 更新图表数据
        self.update_charts(data)
        
        # 更新原始数据显示
        self.update_raw_data_display(data)
        
        # 保存到历史数据
        if self.auto_save:
            self.save_to_history(data)
            
        # 更新数据统计
        self.update_data_stats(data)
        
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
                for i, serial_port in enumerate(self.serial_ports):
                    if serial_port and serial_port.is_open and serial_port.in_waiting > 0:
                        # 读取数据
                        data = serial_port.read(serial_port.in_waiting)
                        self.received_data_count += len(data)
                        
            # 如果启用了模拟数据但没有实际串口连接，则生成模拟数据
            if self.simulate_checkbox.isChecked() and (not hasattr(self, 'serial_ports') or len(self.serial_ports) == 0):
                self.generate_simulated_data()
                    
        except Exception as e:
            QMessageBox.critical(self, "读取错误", f"读取串口数据时出错: {str(e)}")
            
    def update_charts(self, data):
        """更新图表"""
        # 移除最旧的数据点
        self.chart_data['sensor1'].pop(0)
        self.chart_data['sensor2'].pop(0)
        self.chart_data['sensor3'].pop(0)
        self.chart_data['sensor4'].pop(0)
        self.chart_data['timestamps'].pop(0)
        
        # 添加新的数据点
        self.chart_data['sensor1'].append(data['sensor1'])
        self.chart_data['sensor2'].append(data['sensor2'])
        self.chart_data['sensor3'].append(data['sensor3'])
        self.chart_data['sensor4'].append(data['sensor4'])
        
        now = datetime.now()
        time_str = now.strftime("%H:%M:%S")
        self.chart_data['timestamps'].append(time_str)
        
        # 更新传感器数值显示
        self.sensor1_value_label.setText(f"{self.format_value(data['sensor1'])} mV")
        self.sensor2_value_label.setText(f"{self.format_value(data['sensor2'])} mV")
        self.sensor3_value_label.setText(f"{self.format_value(data['sensor3'])} mV")
        self.sensor4_value_label.setText(f"{self.format_value(data['sensor4'])} mV")
        
        # 更新系统状态显示
        self.status_label.setText(data['status'])
        
        # 更新图表
        self.update_sensor_plots()
        
    def update_sensor_plots(self):
        """更新传感器图表"""
        # 更新传感器1图表
        self.sensor1_plot.clear()
        self.sensor1_plot.plot(self.chart_data['sensor1'], pen='b')
        
        # 更新传感器2图表
        self.sensor2_plot.clear()
        self.sensor2_plot.plot(self.chart_data['sensor2'], pen='g')
        
        # 更新传感器3图表
        self.sensor3_plot.clear()
        self.sensor3_plot.plot(self.chart_data['sensor3'], pen='y')
        
        # 更新传感器4图表
        self.sensor4_plot.clear()
        self.sensor4_plot.plot(self.chart_data['sensor4'], pen='r')
        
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
        # 格式化数据
        formatted_data = f"{data['timestamp']},{self.format_value(data['sensor1'])},{self.format_value(data['sensor2'])},{self.format_value(data['sensor3'])},{self.format_value(data['sensor4'])},{data['status']}"
        
        # 添加到显示区域
        self.raw_data_text.append(formatted_data)
        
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
        
        for sensor in selected_sensors:
            values = [item[sensor] for item in data]
            self.comparison_plot.plot(values, pen=colors[sensor], name=names[sensor])
            
        # 生成比较结果
        result_text = "传感器间比较结果\n\n"
        
        # 计算每个传感器的统计数据
        stats = {}
        for sensor in selected_sensors:
            values = [item[sensor] for item in data]
            avg = np.mean(values)
            max_val = np.max(values)
            min_val = np.min(values)
            stats[sensor] = {'avg': avg, 'max': max_val, 'min': min_val}
            
        # 添加统计数据
        for sensor in selected_sensors:
            sensor_name = names[sensor]
            stat = stats[sensor]
            result_text += f"{sensor_name}:\n"
            result_text += f"  平均值: {stat['avg']:.2f}\n"
            result_text += f"  最大值: {stat['max']:.2f}\n"
            result_text += f"  最小值: {stat['min']:.2f}\n\n"
            
        # 添加比较分析
        if len(selected_sensors) > 1:
            sensor1 = selected_sensors[0]
            sensor2 = selected_sensors[1]
            diff = abs(stats[sensor1]['avg'] - stats[sensor2]['avg'])
            diff_percent = (diff / ((stats[sensor1]['avg'] + stats[sensor2]['avg']) / 2)) * 100
            
            result_text += f"传感器{sensor1[-1]}与传感器{sensor2[-1]}的平均差异为 {diff:.2f} ({diff_percent:.2f}%)\n"
            
            if diff_percent < 5:
                result_text += "两个传感器数据非常接近，一致性良好。\n"
            elif diff_percent < 15:
                result_text += "两个传感器数据存在一定差异，建议检查校准情况。\n"
            else:
                result_text += "两个传感器数据差异较大，可能存在故障或需要重新校准。\n"
        else:
            result_text += "请选择至少两个传感器进行比较分析。\n"
            
        self.comparison_result_text.setPlainText(result_text)
        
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
        
        # 只显示第一个选中的传感器
        if selected_sensors:
            main_sensor = selected_sensors[0]
            names = {'sensor1': '传感器1', 'sensor2': '传感器2', 'sensor3': '传感器3', 'sensor4': '传感器4'}
            colors = {'sensor1': 'b', 'sensor2': 'g', 'sensor3': 'y', 'sensor4': 'r'}
            
            # 当前数据
            recent_values = [item[main_sensor] for item in recent_data]
            self.comparison_plot.plot(recent_values, pen=colors[main_sensor], name=f"{names[main_sensor]} (当前)")
            
            # 历史数据
            previous_values = [item[main_sensor] for item in previous_data]
            self.comparison_plot.plot(
                previous_values, 
                pen=pg.mkPen(color=colors[main_sensor], style=Qt.DashLine), 
                name=f"{names[main_sensor]} (之前)"
            )
            
        # 生成比较结果
        result_text = "时间序列比较结果\n\n"
        
        if selected_sensors and recent_data and previous_data:
            main_sensor = selected_sensors[0]
            names = {'sensor1': '传感器1', 'sensor2': '传感器2', 'sensor3': '传感器3', 'sensor4': '传感器4'}
            
            # 计算统计数据
            recent_values = [item[main_sensor] for item in recent_data]
            previous_values = [item[main_sensor] for item in previous_data]
            
            recent_avg = np.mean(recent_values)
            previous_avg = np.mean(previous_values)
            
            recent_max = np.max(recent_values)
            previous_max = np.max(previous_values)
            
            recent_min = np.min(recent_values)
            previous_min = np.min(previous_values)
            
            # 计算变化百分比
            avg_change = recent_avg - previous_avg
            avg_change_percent = (avg_change / previous_avg) * 100 if previous_avg != 0 else 0
            
            # 添加结果
            result_text += f"当前数据 (最近30个点):\n"
            result_text += f"  平均值: {recent_avg:.2f}\n"
            result_text += f"  最大值: {recent_max:.2f}\n"
            result_text += f"  最小值: {recent_min:.2f}\n\n"
            
            result_text += f"历史数据 (之前30个点):\n"
            result_text += f"  平均值: {previous_avg:.2f}\n"
            result_text += f"  最大值: {previous_max:.2f}\n"
            result_text += f"  最小值: {previous_min:.2f}\n\n"
            
            result_text += f"平均值变化: {avg_change:.2f} ({avg_change_percent:.2f}%)\n"
            
            # 添加趋势分析
            if abs(avg_change_percent) < 3:
                result_text += "数据保持稳定，无明显变化趋势。\n"
            elif avg_change_percent > 0:
                result_text += f"数据呈现上升趋势，增长率为 {avg_change_percent:.2f}%。\n"
                if avg_change_percent > 15:
                    result_text += "增长率较高，建议密切关注。\n"
            else:
                result_text += f"数据呈现下降趋势，下降率为 {abs(avg_change_percent):.2f}%。\n"
                if abs(avg_change_percent) > 15:
                    result_text += "下降率较高，建议密切关注。\n"
                    
        self.comparison_result_text.setPlainText(result_text)
        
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
        
        # 为每个选中的传感器绘制数据和阈值线
        colors = {'sensor1': 'b', 'sensor2': 'g', 'sensor3': 'y', 'sensor4': 'r'}
        names = {'sensor1': '传感器1', 'sensor2': '传感器2', 'sensor3': '传感器3', 'sensor4': '传感器4'}
        
        for sensor in selected_sensors:
            # 传感器数据
            values = [item[sensor] for item in data]
            self.comparison_plot.plot(values, pen=colors[sensor], name=names[sensor])
            
            # 阈值线
            upper_threshold = thresholds[sensor]['upper']
            lower_threshold = thresholds[sensor]['lower']
            
            self.comparison_plot.plot(
                [upper_threshold] * len(values), 
                pen=pg.mkPen(color=colors[sensor], style=Qt.DashLine), 
                name=f"{names[sensor]} 上阈值"
            )
            
            self.comparison_plot.plot(
                [lower_threshold] * len(values), 
                pen=pg.mkPen(color=colors[sensor], style=Qt.DashLine), 
                name=f"{names[sensor]} 下阈值"
            )
            
        # 生成比较结果
        result_text = "阈值比较结果\n\n"
        
        # 检查每个传感器是否超出阈值
        out_of_threshold = {}
        for sensor in selected_sensors:
            threshold = thresholds[sensor]
            values = [item[sensor] for item in data]
            
            upper_count = sum(1 for val in values if val > threshold['upper'])
            lower_count = sum(1 for val in values if val < threshold['lower'])
            
            out_of_threshold[sensor] = {
                'upper': upper_count,
                'lower': lower_count,
                'threshold': threshold
            }
            
        # 添加结果
        for sensor in selected_sensors:
            sensor_name = names[sensor]
            result = out_of_threshold[sensor]
            total_out = result['upper'] + result['lower']
            
            result_text += f"{sensor_name}:\n"
            result_text += f"  阈值范围: {result['threshold']['lower']:.2f} - {result['threshold']['upper']:.2f}\n"
            result_text += f"  超出上阈值: {result['upper']} 次\n"
            result_text += f"  低于下阈值: {result['lower']} 次\n"
            
            if total_out == 0:
                result_text += "  所有数据在阈值范围内\n"
            elif total_out < 5:
                result_text += f"  有 {total_out} 个数据点超出阈值范围\n"
            else:
                result_text += f"  有 {total_out} 个数据点超出阈值范围，需要关注\n"
            result_text += "\n"
            
        self.comparison_result_text.setPlainText(result_text)
        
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