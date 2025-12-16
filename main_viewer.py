# main_viewer.py (部分代码)

from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout,
                             QPushButton, QApplication, QFileDialog,
                             QMessageBox)
from pyqtgraph import PlotWidget,InfiniteLine
import sys
from vcd_parser import parse_vcd_file
from data_model import VCD_DATABASE
import numpy as np  # 导入 numpy


class WaveformViewerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MVP 波形查看器 (VCD)")
        self.resize(1000, 600)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)

        self.layout = QVBoxLayout(self.central_widget)

        # 1. 绘图区：使用 PlotWidget
        self.plot_widget = PlotWidget()
        self.layout.addWidget(self.plot_widget)

        # 2. 控件区：加载按钮
        self.load_button = QPushButton("加载 VCD 文件")
        self.load_button.clicked.connect(self.load_file_dialog)
        self.layout.addWidget(self.load_button)

        # 3. 初始化绘图区域
        self.setup_plot_area()

        # 4. 创建可拖动的垂直光标 (InfiniteLine)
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

    def update_cursor_display(self, line):
        """光标位置改变时更新显示"""
        cursor_time = line.getPos()[0]

        # 实时显示光标时间
        self.main_plot_item.setTitle(f"波形显示区 (Time: {cursor_time:.6f})")

        # **(进阶功能 - MVP可选)**
        # 遍历 VCD_DATABASE，查找每个信号在 cursor_time 处的值，并显示在单独的面板或控制台上。

    def load_file_dialog(self):
        """打开文件选择对话框并启动解析"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "选择 VCD 文件",
            "",
            "VCD 文件 (*.vcd);;所有文件 (*)"
        )

        if filepath:
            try:
                parse_vcd_file(filepath)
                self.plot_waveforms()
                QMessageBox.information(self, "成功", f"文件加载完成: {filepath}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"解析 VCD 文件失败: {e}")

    def plot_waveforms(self):
        """根据解析出的数据绘制波形"""
        self.main_plot_item.clear()
        y_offset = 0

        # --- 假设 VCD_DATABASE 中的信号数据已解析 ---

        # 1. 确定所有波形的结束时间 (End Time)
        # 找到所有信号中的最大时间点，用于定义波形图的右边界
        max_time = 0
        for signal in VCD_DATABASE.values():
             if signal.times:
                 max_time = max(max_time, signal.times[-1])
        
        # 如果没有信号或数据，直接返回
        if max_time == 0:
            print("没有可绘制的信号数据。")
            return


        for name, signal in VCD_DATABASE.items():
            if not signal.times:
                continue
            
            # 使用原始的 N 个时间点和值
            times = np.array(signal.times)
            values = np.array(signal.values)

            N = len(times)
            if N == 0: continue

            # -----------------------------------------------------------
            # 【最终修复区域】强制创建 N+1 长度的 X 数组
            # -----------------------------------------------------------
            
            # 创建一个长度为 N+1 的新时间数组 (final_times)
            final_times = np.empty(N + 1)
            # 复制原始的 N 个时间点
            final_times[:N] = times
            # 最后一个时间点设置为我们计算出的全局最大时间，让最后一个值持续到图表结束。
            final_times[N] = max_time + (max_time * 0.05) # 增加一个小的偏移量作为结束时间
            
            # 值数组保持 N 个元素
            final_values = values
            
            # -----------------------------------------------------------

            # 2. 为波形添加垂直偏移，使其堆叠起来
            stacked_values = final_values + y_offset 

            # 3. 绘制波形
            curve = self.main_plot_item.plot(
                final_times,           # N+1 个时间点 (X)
                stacked_values,        # N 个值 (Y)
                # 使用最通用的步进模式，它应该能与 N+1 结构兼容
                stepMode=True,         
                pen={'color': 'w', 'width': 1}, 
                name=name
            )
            
            y_offset += 1.5 # 增加垂直偏移量

        # 自动调整视图以显示所有波形
        self.main_plot_item.autoRange()

def main():
    app = QApplication(sys.argv)
    viewer = WaveformViewerApp()
    viewer.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    # 为了方便测试，请确保 data_model.py 和 vcd_parser.py 在同一目录下
    main()
