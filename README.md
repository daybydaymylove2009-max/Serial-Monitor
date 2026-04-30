# 串口数据通讯监控比较系统 (Serial Data Communication Monitor)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![PyQt5](https://img.shields.io/badge/PyQt5-5.15+-green.svg)](https://pypi.org/project/PyQt5/)
[![Build Status](https://github.com/daybydaymylove2009-max/Serial-Monitor/actions/workflows/build.yml/badge.svg)](https://github.com/daybydaymylove2009-max/Serial-Monitor/actions)

## 项目简介

本项目是一个基于 Python 和 PyQt5 开发的串口数据通讯监控比较系统，具有图形用户界面，能够实时监控串口数据、比较不同串口间的数据差异，并提供数据分析功能。

## 界面预览

> 截图待添加：建议截取主界面、实时监控、数据比较等关键功能的界面图片，保存到 `docs/images/` 目录后更新下方链接。

<!--
![主界面](docs/images/main_window.png)
![实时监控](docs/images/realtime_monitor.png)
![数据比较](docs/images/data_comparison.png)
-->

## 功能特点

- **串口自动检测**：自动检测系统中可用的串口设备
- **统一串口模式**：根据选择的串口数量自动判断单 COM 口或多 COM 口模式
- **实时数据监控**：实时显示传感器数据变化趋势
- **数据可视化**：使用图表展示传感器数据变化
- **历史数据管理**：保存和查看历史数据记录
- **数据比较分析**：支持不同传感器间的数据比较
- **异常检测**：自动检测数据异常并标记
- **智能数据分析**：提供趋势分析和预测功能
- **模拟数据生成**：支持生成带有随机波动和异常点的模拟数据流，用于测试系统功能
  - 可选择是否启用模拟数据
  - 模拟真实环境下的 COM 口数据通讯情况
  - 支持多种异常数据类型（突增/突降、持续偏移、噪声增加、数据丢失）
- **异常数据高亮显示**：异常数据在原始数据显示区域中以红色粗体整行高亮显示

## 技术栈

- Python 3.7+
- PyQt5 (图形界面)
- pyserial (串口通讯)
- pyqtgraph (数据可视化)
- numpy (数值计算)

## 项目结构

```
Com_Monitor/
├── serial_monitor/          # 主程序包
│   ├── __init__.py
│   ├── __main__.py          # 程序入口
│   ├── main.py              # 主逻辑
│   ├── main_window.py       # 主窗口
│   └── main_window_new.py   # 新界面实现
├── build/                   # 构建输出目录 (已忽略)
├── dist/                    # 分发文件目录 (已忽略)
├── run.py                   # 启动脚本
├── requirements.txt         # Python 依赖
├── pyproject.toml           # 项目配置 (Briefcase 打包)
├── README.md                # 项目说明
├── LICENSE                  # 开源许可证
└── .gitignore               # Git 忽略规则
```

## 安装与运行

### 环境要求

- Python 3.7 或更高版本
- Windows 7 或更高版本（推荐）

### 安装依赖

```bash
pip install -r requirements.txt
```

### 运行程序

```bash
# 方式一：直接运行
python run.py

# 方式二：作为模块运行
python -m serial_monitor

# 方式三：直接运行主文件
python serial_monitor/main.py
```

## 使用说明

1. 启动程序后，系统会自动检测可用的串口设备
2. 在串口配置区域选择要连接的串口设备：
   - 选择一个串口：单 COM 口模式
   - 选择多个串口：多 COM 口模式
3. 点击"连接"按钮建立串口连接
4. 在"实时监控"选项卡中查看传感器数据
5. 可切换到其他选项卡查看历史数据、数据比较和分析结果

### 模拟数据功能

如果暂时没有实际的串口设备，可以使用模拟数据功能进行测试：

1. 在左侧面板中勾选"启用模拟数据"
2. 调整异常概率滑块以设置异常数据生成概率
3. 点击"开始模拟"按钮开始生成模拟数据
4. 可通过"暂停模拟"和"停止模拟"按钮控制模拟数据生成

## 打包为可执行文件

本项目使用 [Briefcase](https://briefcase.readthedocs.io/) 进行打包：

```bash
# 安装 Briefcase
pip install briefcase

# 创建打包
briefcase create

# 构建应用
briefcase build

# 打包为安装程序
briefcase package
```

## 许可证

本项目采用 [MIT 许可证](LICENSE) 开源。

## 贡献

欢迎提交 Issue 和 Pull Request！详细贡献指南请参见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 更新日志

### v1.0.0
- 实现串口自动检测与统一串口模式
- 实时数据监控与可视化
- 数据比较分析功能
- 异常检测与高亮显示
- 模拟数据生成功能
- 使用 Briefcase 打包为独立 Windows 应用
