# 贡献指南

感谢你对串口数据通讯监控比较系统（Serial Monitor）项目的关注！我们欢迎各种形式的贡献。

## 如何贡献

### 报告 Bug

如果你发现了 Bug，请通过 [GitHub Issues](https://github.com/daybydaymylove2009-max/Serial-Monitor/issues) 报告，并尽量提供以下信息：

- 问题的清晰描述
- 复现步骤
- 预期行为与实际行为
- 环境信息（操作系统、Python 版本等）
- 相关截图（如有）

### 提出功能建议

如果你有新功能的想法，欢迎通过 [GitHub Issues](https://github.com/daybydaymylove2009-max/Serial-Monitor/issues) 提出，请描述：

- 功能的使用场景
- 期望的行为
- 可能的实现思路

### 提交代码

1. **Fork 仓库**
   - 点击 GitHub 页面右上角的 "Fork" 按钮

2. **克隆你的 Fork**
   ```bash
   git clone https://github.com/你的用户名/Serial-Monitor.git
   cd Serial-Monitor
   ```

3. **创建分支**
   ```bash
   git checkout -b feature/你的功能名称
   # 或
   git checkout -b fix/修复的问题
   ```

4. **安装开发依赖**
   ```bash
   pip install -r requirements.txt
   ```

5. **进行修改**
   - 编写清晰的代码
   - 遵循现有的代码风格
   - 添加必要的注释

6. **提交更改**
   ```bash
   git add .
   git commit -m "type: 简短描述"
   ```

   提交信息格式建议：
   - `feat:` 新功能
   - `fix:` 修复 Bug
   - `docs:` 文档更新
   - `style:` 代码格式调整（不影响功能）
   - `refactor:` 代码重构
   - `test:` 测试相关
   - `chore:` 构建过程或辅助工具的变动

7. **推送到你的 Fork**
   ```bash
   git push origin feature/你的功能名称
   ```

8. **创建 Pull Request**
   - 访问原仓库页面
   - 点击 "New Pull Request"
   - 选择你的分支并填写 PR 描述

## 代码规范

- 遵循 PEP 8 风格指南
- 使用有意义的变量名和函数名
- 为复杂逻辑添加注释
- 保持代码简洁可读

## 开发环境

- Python 3.7+
- PyQt5
- pyserial
- pyqtgraph
- numpy

## 许可证

通过贡献代码，你同意你的贡献将在 [MIT 许可证](LICENSE) 下发布。

## 联系方式

如有任何问题，欢迎通过 GitHub Issues 联系我们。
