import sys
import os
import time
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QPushButton, QLabel, QSpinBox, 
                            QFileDialog, QLineEdit, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
import pyautogui
import numpy as np
from PIL import Image
import keyboard
import win32api
import win32con

class ScreenshotWorker(QThread):
    finished = pyqtSignal()
    progress = pyqtSignal(str)

    def __init__(self, save_dir, right, down, start_x, start_y, end_x, end_y, rows, cols, layers, start_layer, start_row=1, start_col=1):
        super().__init__()
        self.save_dir = save_dir
        self.right = right
        self.down = down
        self.start_x = start_x
        self.start_y = start_y
        self.end_x = end_x
        self.end_y = end_y
        self.rows = rows
        self.cols = cols
        self.layers = layers
        self.start_layer = start_layer
        self.start_row = start_row
        self.start_col = start_col
        self.is_running = True

    def stop(self):
        self.is_running = False

    def run(self):
        self.progress.emit("等待5秒后开始...")
        time.sleep(8)

        width = self.end_x - self.start_x
        height = self.end_y - self.start_y

        # 遍历每一层，从起始层开始
        for layer in range(self.start_layer, self.layers + 1):
            if not self.is_running:
                break
                
            # 创建层对应的子文件夹
            layer_dir = os.path.join(self.save_dir, str(layer))
            os.makedirs(layer_dir, exist_ok=True)
            
            # 按下对应层数的快捷键
            self.progress.emit(f"正在切换到第 {layer} 层...")
            keyboard.press_and_release(str(layer))
            time.sleep(1)

            for row in range(self.start_row, self.rows + 1):
                if not self.is_running:
                    break

                for col in range(self.start_col, self.cols + 1):
                    if not self.is_running:
                        break

                    # 截图
                    time.sleep(0.2)
                    screenshot = pyautogui.screenshot(region=(self.start_x, self.start_y,
                                                            width, height))

                    # 保存图片为jpg格式
                    filename = f"{row}_{col}.jpg"
                    filepath = os.path.join(layer_dir, filename)
                    screenshot.save(filepath, 'JPEG', quality=95)
                    self.progress.emit(f"保存第 {layer} 层图片: {filename}")

                    # 如果不是最后一列，则向右移动
                    if col < self.cols:
                        for _ in range(self.right):
                            keyboard.press_and_release('right')
                            time.sleep(0.05)

                # 如果不是最后一行，则向下移动
                if row < self.rows:
                    for _ in range(self.down):
                        keyboard.press_and_release('down')
                        time.sleep(0.05)
                    time.sleep(0.05)

                    # 回到行的起始位置
                    for _ in range(self.right * (self.cols - self.start_col)):
                        keyboard.press_and_release('left')
                        time.sleep(0.05)
            
            # 如果不是最后一层，回到初始位置(1_1)
            if layer < self.layers:
                # 先回到第一行
                for _ in range(self.down * (self.rows - self.start_row)):
                    keyboard.press_and_release('up')
                    time.sleep(0.05)
                
                # 再回到第一列
                for _ in range(self.right * (self.cols - self.start_col)):
                    keyboard.press_and_release('left')
                    time.sleep(0.05)
                
                time.sleep(0.1)

        self.finished.emit()

# 添加过期检查类
class ExpiryChecker:
    EXPIRY_DATE = datetime(2026, 5, 15)

    @staticmethod
    def check_expiry():
        current_date = datetime.now()
        if current_date > ExpiryChecker.EXPIRY_DATE:
            return False, f"软件已过期！\n请联系管理员续期"
        return True, "软件正常使用中"

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # 检查软件是否过期
        is_valid, message = ExpiryChecker.check_expiry()
        if not is_valid:
            QMessageBox.critical(None, "软件过期", message)
            sys.exit(1)

        self.initUI()
        self.worker = None

    def initUI(self):
        self.setWindowTitle('自动截图工具')
        self.setGeometry(100, 100, 400, 400)  # 增加窗口高度以容纳新控件

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # 保存目录选择
        dir_layout = QHBoxLayout()
        self.dir_edit = QLineEdit()
        dir_btn = QPushButton('选择保存目录')
        dir_btn.clicked.connect(self.choose_directory)
        dir_layout.addWidget(QLabel('保存目录:'))
        dir_layout.addWidget(self.dir_edit)
        dir_layout.addWidget(dir_btn)
        layout.addLayout(dir_layout)

        # 步长设置
        steps_layout = QHBoxLayout()
        self.right_step = QSpinBox()
        self.down_step = QSpinBox()
        for spinbox in [self.right_step, self.down_step]:
            spinbox.setRange(0, 1000)
            spinbox.setValue(1)

        steps_layout.addWidget(QLabel('右步长:'))
        steps_layout.addWidget(self.right_step)
        steps_layout.addWidget(QLabel('下步长:'))
        steps_layout.addWidget(self.down_step)
        layout.addLayout(steps_layout)

        # 图片层数设置
        layers_layout = QHBoxLayout()
        self.layers = QSpinBox()
        self.start_layer = QSpinBox()
        self.layers.setRange(1, 10)
        self.start_layer.setRange(1, 10)
        self.layers.setValue(1)
        self.start_layer.setValue(1)
        layers_layout.addWidget(QLabel('起始层:'))
        layers_layout.addWidget(self.start_layer)
        layers_layout.addWidget(QLabel('结束层:'))
        layers_layout.addWidget(self.layers)
        layout.addLayout(layers_layout)

        # 行列数设置
        grid_layout = QHBoxLayout()
        self.rows = QSpinBox()
        self.cols = QSpinBox()
        self.start_row = QSpinBox()
        self.start_col = QSpinBox()
        for spinbox in [self.rows, self.cols, self.start_row, self.start_col]:
            spinbox.setRange(1, 1000)
            spinbox.setValue(1)

        grid_layout.addWidget(QLabel('行数:'))
        grid_layout.addWidget(self.rows)
        grid_layout.addWidget(QLabel('列数:'))
        grid_layout.addWidget(self.cols)
        grid_layout.addWidget(QLabel('起始行:'))
        grid_layout.addWidget(self.start_row)
        grid_layout.addWidget(QLabel('起始列:'))
        grid_layout.addWidget(self.start_col)
        layout.addLayout(grid_layout)

        # 坐标输入
        coords_layout = QHBoxLayout()
        self.start_x = QSpinBox()
        self.start_y = QSpinBox()
        self.end_x = QSpinBox()
        self.end_y = QSpinBox()
        for spinbox in [self.start_x, self.start_y, self.end_x, self.end_y]:
            spinbox.setRange(0, 9999)
        
        # 设置默认值
        self.start_x.setValue(5)
        self.start_y.setValue(125)
        self.end_x.setValue(2555)
        self.end_y.setValue(1345)

        coords_layout.addWidget(QLabel('起始X:'))
        coords_layout.addWidget(self.start_x)
        coords_layout.addWidget(QLabel('起始Y:'))
        coords_layout.addWidget(self.start_y)
        coords_layout.addWidget(QLabel('结束X:'))
        coords_layout.addWidget(self.end_x)
        coords_layout.addWidget(QLabel('结束Y:'))
        coords_layout.addWidget(self.end_y)
        layout.addLayout(coords_layout)

        # 状态显示
        self.status_label = QLabel('就绪')
        layout.addWidget(self.status_label)

        # 控制按钮
        control_layout = QHBoxLayout()
        self.start_btn = QPushButton('开始')
        self.start_btn.clicked.connect(self.start_screenshot)
        self.stop_btn = QPushButton('停止')
        self.stop_btn.clicked.connect(self.stop_screenshot)
        self.stop_btn.setEnabled(False)
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.stop_btn)
        layout.addLayout(control_layout)

    def choose_directory(self):
        dir_path = QFileDialog.getExistingDirectory(self, '选择保存目录')
        if dir_path:
            self.dir_edit.setText(dir_path)

    def start_screenshot(self):
        # 每次开始截图时也检查一次
        is_valid, message = ExpiryChecker.check_expiry()
        if not is_valid:
            QMessageBox.critical(self, "软件过期", message)
            return

        if not self.dir_edit.text():
            self.status_label.setText('请选择保存目录！')
            return
            
        # 验证起始层小于等于结束层
        if self.start_layer.value() > self.layers.value():
            self.status_label.setText('错误：起始层不能大于结束层！')
            return

        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)

        self.worker = ScreenshotWorker(
            self.dir_edit.text(),
            self.right_step.value(),
            self.down_step.value(),
            self.start_x.value(),
            self.start_y.value(),
            self.end_x.value(),
            self.end_y.value(),
            self.rows.value(),
            self.cols.value(),
            self.layers.value(), # 传递层数
            self.start_layer.value(), # 传递起始层
            self.start_row.value(),
            self.start_col.value()
        )
        self.worker.progress.connect(self.update_status)
        self.worker.finished.connect(self.screenshot_finished)
        self.worker.start()

    def stop_screenshot(self):
        if self.worker:
            self.worker.stop()

    def update_status(self, message):
        self.status_label.setText(message)

    def screenshot_finished(self):
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.status_label.setText('截图完成')

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_()) 