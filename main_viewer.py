# main_viewer.py (部分代码)

from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, # 导入 QHBoxLayout
                             QPushButton, QApplication, QFileDialog, 
                             QMessageBox, QListWidget, QListWidgetItem) # 导入 QListWidget
from pyqtgraph import PlotWidget,InfiniteLine
import sys
from vcd_parser import parse_vcd_file
from data_model import VCD_DATABASE
import numpy as np  # 导入 numpy


class WaveformViewerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MVP 波形查看器 (VCD)")
        self.resize(1200, 600)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)

		# 使用水平布局容纳信号列表和绘图区
        self.main_layout = QHBoxLayout(self.central_widget)

		# 1. 左侧：信号列表 (QListWidget)
        self.signal_list_widget = QListWidget()
        self.signal_list_widget.setMinimumWidth(200)
        self.main_layout.addWidget(self.signal_list_widget)
        
        # 2. 右侧：绘图和按钮区域
        self.right_panel = QWidget()
        self.right_layout = QVBoxLayout(self.right_panel)
        
        # 2a. 绘图区：使用 PlotWidget
        self.plot_widget = PlotWidget()
        self.right_layout.addWidget(self.plot_widget)
        
        # 2b. 控件区：加载按钮 (放在右侧底部)
        self.load_button = QPushButton("加载 VCD 文件")
        self.load_button.clicked.connect(self.load_file_dialog)
        self.right_layout.addWidget(self.load_button)
        
        # 3. 将右侧面板添加到主布局
        self.main_layout.addWidget(self.right_panel)
        
        # 【新增/修改】存储已绘制的波形对象和它们的 Y 轴偏移量
        self.waveform_items = {} 
        self.current_y_offset = 0 # 记录下一个波形应该从哪里开始
        self.y_ticks = []         # 存储 Y 轴刻度信息 (name, position)

        # 4. 初始化绘图区域
        self.setup_plot_area()

		# 连接信号列表的交互事件
        self.signal_list_widget.itemClicked.connect(self.handle_signal_click)

        # 5. 创建可拖动的垂直光标 (InfiniteLine)
        self.cursor_line = InfiniteLine(
            pos=0,
            angle=90,          # 90度表示垂直线
            movable=True,
            pen={'color': 'r', 'width': 1.5}
        )
        self.main_plot_item.addItem(self.cursor_line)

        # 链接光标拖动事件
        self.cursor_line.sigPositionChanged.connect(self.update_cursor_display)

    def setup_plot_area(self):
        """配置 PyQtGraph 绘图区域的通用设置"""
        self.plot_widget.setLabel('bottom', '时间 (Time)')
        # 启用自动缩放/平移功能
        self.plot_widget.setMouseEnabled(x=True, y=False)
        self.plot_widget.showGrid(x=True, y=True)
        # 使用 GraphicsLayout/PlotItem 结构来共享 X 轴（时间轴）
        self.main_plot_item = self.plot_widget.getPlotItem()
        self.main_plot_item.setTitle("波形显示区")
        self.main_plot_item.clear()
        self.main_plot_item.setXRange(0, 1) 
        self.main_plot_item.setLimits(xMin=0)

    def update_cursor_display(self, line):
        """光标位置改变时更新显示"""
        cursor_time = line.getPos()[0]

        # 实时显示光标时间
        self.main_plot_item.setTitle(f"波形显示区 (Time: {cursor_time:.6f})")

        # **(进阶功能 - MVP可选)**
        # 遍历 VCD_DATABASE，查找每个信号在 cursor_time 处的值，并显示在单独的面板或控制台上。

    def load_file_dialog(self):
        """打开文件对话框，解析VCD文件并填充信号列表"""
        filepath, _ = QFileDialog.getOpenFileName(
            self, 
            "选择 VCD 文件", 
            "", 
            "VCD 文件 (*.vcd);;所有文件 (*)"
        )
        
        if filepath:
            try:
                parse_vcd_file(filepath)
                # ----------------------------------------
                # 【修改】加载完成后，只填充信号列表
                # ----------------------------------------
                self.populate_signal_list()
                QMessageBox.information(self, "成功", f"文件加载完成: {filepath}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"解析 VCD 文件失败: {e}")

    def populate_signal_list(self):
        """清空并用解析出的信号名称填充 QListWidget"""
        self.signal_list_widget.clear()
        
        # 重置绘图相关状态
        self.main_plot_item.clear()
        self.waveform_items.clear()
        self.current_y_offset = 0
        self.y_ticks.clear()

        # 填充列表
        for name in VCD_DATABASE.keys():
            QListWidgetItem(name, self.signal_list_widget)
        
        # 重置 Y 轴刻度，使其为空
        self.main_plot_item.getAxis('left').setTicks([[]])
        self.main_plot_item.setLabel('left', '信号名称 (Signal Name)')

    def handle_signal_click(self, item):
        """处理信号列表点击事件：绘制/显示被点击的波形"""
        signal_name = item.text()
        
        if signal_name in self.waveform_items:
            # 信号已绘制，切换显示状态
            self.toggle_waveform_visibility(signal_name)
        else:
            # 信号未绘制，进行绘制并显示
            self.draw_and_show_waveform(signal_name)

    def draw_and_show_waveform(self, name):
        """绘制并显示指定名称的波形"""
        
        signal = VCD_DATABASE.get(name)
        if not signal or not signal.times:
            print(f"信号 {name} 无数据或不存在。")
            return
            
        # 1. 确定 End Time (需要重新计算，因为是按需绘制)
        max_time = 0
        for sig_name, sig_data in VCD_DATABASE.items():
            if sig_data.times:
                # 只需要关注当前已绘制的信号和正在绘制的信号
                if sig_name in self.waveform_items or sig_name == name:
                    max_time = max(max_time, sig_data.times[-1])
        
        # 2. 准备 N+1 数据（保持上一步的修复逻辑）
        times = np.array(signal.times)
        values = np.array(signal.values)
        N = len(times)

        final_times = np.empty(N + 1)
        final_times[:N] = times
        final_times[N] = max_time + (max_time * 0.05) if max_time else 1.0
        final_values = values
        
        # 3. 计算偏移量并绘制
        # 使用 self.current_y_offset 作为新的起始 Y 坐标
        stacked_values = final_values + self.current_y_offset 

        curve = self.main_plot_item.plot(
            final_times,
            stacked_values,
            stepMode=True,
            pen={'color': 'w', 'width': 1},
            name=name
        )
        
        # 【存储】保存波形对象和 Y 轴信息
        self.waveform_items[name] = curve
        
        # 【更新】更新 Y 轴刻度信息
        tick_position = self.current_y_offset + 0.5 
        self.y_ticks.append((tick_position, name))
        
        # 【重要】更新下一个波形的偏移量
        self.current_y_offset += 1.5
        
        # 【更新 UI】重新设置 Y 轴刻度
        self.main_plot_item.getAxis('left').setTicks([self.y_ticks])
        self.main_plot_item.setYRange(0, self.current_y_offset) 
        self.main_plot_item.autoRange(x=True, y=False)
        
        print(f"绘制并显示信号: {name} @ Y={tick_position}")

    def toggle_waveform_visibility(self, signal_name):
        """
        切换已绘制波形的显示/隐藏状态。
        """
        if signal_name in self.waveform_items:
            curve = self.waveform_items[signal_name]
            
            if curve.isVisible():
                curve.hide()
                print(f"隐藏信号: {signal_name}")
            else:
                curve.show()
                print(f"显示信号: {signal_name}")

def main():
    app = QApplication(sys.argv)
    viewer = WaveformViewerApp()
    viewer.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    # 为了方便测试，请确保 data_model.py 和 vcd_parser.py 在同一目录下
    main()
