# PySide6 跨平台上位机工作台

可直接运行的 Qt Widgets 示例，提供两个菜单页：

- 数据采集与看板：4 路模拟信号、后台采集、实时趋势、阈值提示、事件日志及 CSV 导出。
- 运动控制：XYZ 三轴模拟、使能、回零、绝对和相对定位、按住点动、软件限位及模拟停止锁定。

当前程序仅使用模拟设备，不加载运动卡 SDK，也不连接真实硬件。项目未配置远程控制、云服务或设备网络连接。

## 环境

- Python 3.10 或更高版本；建议在各目标系统使用单独的虚拟环境。
- PySide6 Essentials 6.8 至 7.0 之前版本，依赖范围见 requirements.txt。它是官方 PySide6 的基础模块发行包，导入方式仍为 PySide6。
- 本项目只用 QtCore、QtGui、QtWidgets；曲线由 QPainter 绘制，没有额外绘图库依赖。
- 界面采用中文，Linux 请安装合适的中文字体，例如 Noto Sans CJK。

代码按 Windows、Linux、macOS 的路径与 Qt API 编写。实际自动化验证结果见 docs/验证记录.md；没有声称已在未验证的平台完成测试。

## Windows 运行

如果交付目录内已经有 .venv，双击 start.cmd，或在 PowerShell 中执行：

    cd D:\Github\bilibiliDemo\Pyside6
    .\.venv\Scripts\python.exe main.py

首次安装或克隆到另一台电脑：

    cd D:\Github\bilibiliDemo\Pyside6
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe main.py

也可在 PowerShell 执行策略允许的情况下使用：

    .\start.ps1 -Install

如果 python 指向 Microsoft Store 占位程序，请先安装正式 Python，或者将命令中的 python 换成可用解释器的完整路径。不要把另一台电脑的虚拟环境直接复制过来。

## Linux / macOS 运行

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python main.py

安装依赖需要访问包源。桌面系统仍需具备 Qt 所需的图形环境与系统库；Python wheel 不等于包含所有系统组件。

也支持在虚拟环境中安装项目后使用 control-workbench 命令：

    python -m pip install -e .
    control-workbench

## 两个页面怎么用？

### 数据采集与看板

1. 选择 100 / 250 / 500 / 1000 ms 的采样间隔，点击“开始采集”。
2. 查看温度、压力、转速与振动的数值，使用曲线右上角的下拉框切换通道。
3. 点击“停止采集”，缓存保留；再次开始会继续累计采集时间，停止期间不计入累计时间。
4. 点击“导出 CSV”保存当前缓存。文件包含带时区时间戳、累计采集时间和四路数值。
5. 停止后可以清空数据。内存最多保留最近 20000 帧，趋势图保留最近 180 点，日志保留 100 行。

阈值仅是演示配置，不是工业设备的报警标准。CSV 导出的是点击导出时的内存快照，不是无限历史数据，也不是持续落盘。

### 运动控制

1. 进入运动菜单，选择 X、Y 或 Z 轴。
2. 勾选“使能当前轴”，点击“回零”，等待完成。
3. 设置目标位置、速度、加速度和相对步长，执行绝对或相对定位。
4. 按住点动按钮开始运动，松开停止。窗口失去激活时会停止点动；离开运动页会停止所有模拟运动。
5. “停止并锁定（模拟）”会停止所有轴并关闭使能。解除锁定后需要重新使能、回零。

X/Y 软件限位为 -100 至 100 mm；Z 为 -25 至 50 mm。超限或状态不满足时，模型拒绝命令。回零是移动到模拟坐标 0，不包含实际原点开关搜索。

模拟运动采用简化的速度、加速度和制动距离计算，停止为模拟瞬停。界面定时器、软件限位和停止锁定均不构成真实伺服或硬件安全功能。

## 目录

    main.py                         启动入口与缺少依赖时的提示
    app/
      application.py                主窗口、菜单、主题与退出流程
      dashboard.py                  采集与看板页面
      motion.py                     运动控制页面
      widgets.py                    指标卡、趋势图、XY 位置示意
      services.py                   采集线程、CSV 导出
      core/models.py                无 Qt 依赖的数据与运动模型
    tests/
      test_core.py                  采样、状态、限位与运动逻辑测试
      test_ui.py                    页面、采集线程、导出与点动测试
    tools/capture_preview.py        用真实 Qt 控件生成离屏界面截图
    docs/使用PySide6开发跨平台上位机.md
    docs/验证记录.md
    docs/images/                    已验证界面截图
    requirements.txt                可接受的依赖范围
    requirements-lock.txt           交付环境的精确版本
    pyproject.toml                  包元数据与桌面命令入口

## 测试和截图

Windows：

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    .\.venv\Scripts\python.exe tools\capture_preview.py

Linux / macOS 使用 .venv/bin/python 替换解释器路径。UI 测试使用 Qt 的 offscreen 平台，不弹出窗口；这类测试不能替代真实桌面与设备验收。

## 接入真实设备

- 采集入口在 app/services.py 的 AcquisitionWorker.run。把 DataSimulator 替换成带超时的串口、Modbus、OPC UA 或厂商 SDK 适配器，采样结果统一转换成 Sample。
- 运动入口目前是 MotionSimulator。接硬件时应另建适配器，使用真实状态反馈、异步命令确认、超时与故障恢复；不要仅修改 position 变量。
- 阻塞通信和耗时算法放到工作线程或进程，Qt 控件只在主线程更新。
- 运动轨迹和伺服闭环由 PLC、驱动器、运动卡或专用实时系统承担。普通 Python 界面线程不负责 EtherCAT 周期同步。
- 真实设备需要独立评估硬件急停、限位、STO 及联锁。当前模拟停止按钮不能替代它们。

完整说明见 docs/使用PySide6开发跨平台上位机.md。

## 打包

可评估 Qt 官方的 pyside6-deploy。本项目默认仅安装 Essentials；如当前版本未提供打包工具，可另外安装同版本完整 PySide6 并按官方文档配置。在目标系统的虚拟环境中运行：

    pyside6-deploy main.py

首次可能需要下载构建依赖并生成部署配置，应按官方文档检查配置和输出。项目本次交付的是源码与运行环境，没有声称已生成安装包。

Windows、Linux、macOS 应分别构建和测试，不能拿一个 Windows 可执行文件当作三平台发行包。发布前检查 Qt 插件、字体、协议库、原生 SDK 和依赖许可。

## 官方参考

- [Qt for Python 入门](https://doc.qt.io/qtforpython-6/gettingstarted.html)
- [QThread](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QThread.html)
- [信号与槽](https://doc.qt.io/qtforpython-6/tutorials/basictutorial/signals_and_slots.html)
- [pyside6-deploy](https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html)

