# 主窗口UI定义 - 写得乱，但是能用
import sys
import os
import time
import cv2
import numpy as np
from datetime import datetime

from PyQt5.QtCore import (
    Qt, QTimer, QThread, pyqtSignal, QDateTime, QUrl, QPoint, QSettings
)
from PyQt5.QtGui import (
    QPixmap, QImage, QFont, QColor, QTextCursor, QIcon, QPainter, QPen, QBrush
)
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QGroupBox, QFrame, QTextEdit, QProgressBar, QTabWidget,
    QFileDialog, QMessageBox, QStatusBar, QTableWidget, QTableWidgetItem,
    QHeaderView, QSplitter, QComboBox, QLineEdit, QDateEdit, QCheckBox,
    QSpinBox, QDoubleSpinBox, QDialog, QDialogButtonBox, QFormLayout,
    QMenu, QAction, QToolBar, QSystemTrayIcon, QMenuBar, QInputDialog
)

from db_helper import DBHelper
from recognize_worker import RecogWorker
from dialogs import StatsDialog, RecodeDialog, SettingsDialog

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        # 数据库
        self.db = DBHelper()

        # 百度Token - 从数据库读
        self.baidu_token = self.db.get_set("access_token", "")

        # 图像数据
        self.ori_img = None
        self.deal_img = None
        self.cur_img_path = ""

        # 定时器
        self.status_timer = QTimer()
        self.deal_timer = None

        # 识别线程
        self.worker = None

        # 初始化UI
        self.init_ui()
        self.init_menu()
        self.init_connect()

        # 启动定时器
        self.status_timer.start(1000)

        # 启动日志
        self.add_log("=" * 50)
        self.add_log("车牌识别系统启动", "SUCCESS")
        self.add_log(f"版本: 1.0 ", "INFO")
        self.add_log(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", "INFO")
        self.add_log("=" * 50)

        if not self.baidu_token:
            self.add_log("警告: 百度Token未设置", "WARNING")
        else:
            self.add_log(f"百度Token已加载 (长度: {len(self.baidu_token)})", "INFO")

    # 初始化UI
    def init_ui(self):
        self.setWindowTitle("车牌识别系统 v1.0")
        self.resize(1300, 850)

        # 中央部件
        central = QWidget()
        self.setCentralWidget(central)

        # 主布局
        main_layout = QHBoxLayout(central)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # 左侧面板
        left_panel = self.make_left_panel()
        main_layout.addWidget(left_panel, 2)

        # 右侧面板
        right_panel = self.make_right_panel()
        main_layout.addWidget(right_panel, 3)

        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.status_msg = QLabel("就绪")
        self.status_bar.addWidget(self.status_msg)

        self.clock_label = QLabel()
        self.status_bar.addPermanentWidget(self.clock_label)

    # 制作左侧面板
    def make_left_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(10)

        # 控制面板
        control_group = QGroupBox("控制面板")
        control_layout = QVBoxLayout(control_group)
        control_layout.setSpacing(8)

        # 打开图片
        self.open_btn = self.make_btn("打开图片", "#3498db")
        self.open_btn.clicked.connect(self.open_img)
        control_layout.addWidget(self.open_btn)

        # 图像预处理
        pre_label = QLabel("图像预处理")
        pre_label.setStyleSheet("font-weight: bold; color: #3498db; margin-top: 10px;")
        control_layout.addWidget(pre_label)

        self.gray_btn = self.make_btn("灰度处理", "#95a5a6", enabled=False)
        self.gray_btn.clicked.connect(self.deal_gray)
        control_layout.addWidget(self.gray_btn)

        self.binary_btn = self.make_btn("二值化", "#2c3e50", enabled=False)
        self.binary_btn.clicked.connect(self.deal_binary)
        control_layout.addWidget(self.binary_btn)

        self.edge_btn = self.make_btn("边缘检测", "#34495e", enabled=False)
        self.edge_btn.clicked.connect(self.deal_edge)
        control_layout.addWidget(self.edge_btn)

        # 车牌识别
        recog_label = QLabel("车牌识别")
        recog_label.setStyleSheet("font-weight: bold; color: #e74c3c; margin-top: 10px;")
        control_layout.addWidget(recog_label)

        self.recognize_btn = self.make_btn("开始识别", "#27ae60", enabled=False, big=True)
        self.recognize_btn.clicked.connect(self.start_recog)
        control_layout.addWidget(self.recognize_btn)

        # 系统工具
        sys_label = QLabel("系统工具")
        sys_label.setStyleSheet("font-weight: bold; color: #9b59b6; margin-top: 10px;")
        control_layout.addWidget(sys_label)

        self.save_btn = self.make_btn("保存图片", "#9b59b6", enabled=False)
        self.save_btn.clicked.connect(self.save_img)
        control_layout.addWidget(self.save_btn)

        self.reset_btn = self.make_btn("重置", "#7f8c8d")
        self.reset_btn.clicked.connect(self.reset_sys)
        control_layout.addWidget(self.reset_btn)

        control_layout.addStretch()

        # 快捷操作
        quick_group = QGroupBox("快捷操作")
        quick_layout = QVBoxLayout(quick_group)

        self.stats_btn = QPushButton("查看统计")
        self.stats_btn.setStyleSheet("background-color: #16a085; color: white;")
        self.stats_btn.clicked.connect(self.show_stats)
        quick_layout.addWidget(self.stats_btn)

        self.records_btn = QPushButton("历史记录")
        self.records_btn.setStyleSheet("background-color: #f39c12; color: white;")
        self.records_btn.clicked.connect(self.show_recodes)
        quick_layout.addWidget(self.records_btn)

        self.settings_btn = QPushButton("系统设置")
        self.settings_btn.setStyleSheet("background-color: #7f8c8d; color: white;")
        self.settings_btn.clicked.connect(self.show_settings)
        quick_layout.addWidget(self.settings_btn)


        layout.addWidget(control_group)
        layout.addWidget(quick_group)

        return panel

    # 制作右侧面板
    def make_right_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(10)

        # 图像显示
        display_group = QGroupBox("图像显示")
        display_layout = QVBoxLayout(display_group)

        self.step_label = QLabel("当前步骤: 等图片加载")
        self.step_label.setStyleSheet("font-size: 12px; color: #bdc3c7;")
        self.step_label.setAlignment(Qt.AlignCenter)
        display_layout.addWidget(self.step_label)

        self.img_label = QLabel()
        self.img_label.setAlignment(Qt.AlignCenter)
        self.img_label.setMinimumSize(500, 350)
        self.img_label.setStyleSheet("background-color: #2c3e50; border-radius: 5px;")
        self.img_label.setText("点'打开图片'开始")
        display_layout.addWidget(self.img_label)

        layout.addWidget(display_group)

        # 识别结果
        result_group = QGroupBox("识别结果")
        result_layout = QHBoxLayout(result_group)

        self.result_label = QLabel("未识别")
        self.result_label.setStyleSheet(
            "font-size: 28px; font-weight: bold; color: #e74c3c; "
            "background-color: #2c3e50; border: 2px solid #e74c3c; "
            "border-radius: 8px; padding: 15px; min-width: 250px;"
        )
        self.result_label.setAlignment(Qt.AlignCenter)

        self.copy_btn = QPushButton("复制")
        self.copy_btn.setStyleSheet("background-color: #3498db; color: white;")
        self.copy_btn.clicked.connect(self.copy_result)

        result_layout.addWidget(self.result_label, 1)
        result_layout.addWidget(self.copy_btn)

        layout.addWidget(result_group)

        # 状态信息
        status_group = QGroupBox("处理状态")
        status_layout = QGridLayout(status_group)

        status_layout.addWidget(QLabel("处理时间:"), 0, 0)
        self.time_label = QLabel("00:00:00")
        self.time_label.setStyleSheet("color: #2ecc71; font-weight: bold;")
        status_layout.addWidget(self.time_label, 0, 1)

        status_layout.addWidget(QLabel("系统状态:"), 1, 0)
        self.status_value = QLabel("就绪")
        self.status_value.setStyleSheet("color: #2ecc71; font-weight: bold;")
        status_layout.addWidget(self.status_value, 1, 1)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        status_layout.addWidget(self.progress_bar, 2, 0, 1, 2)

        layout.addWidget(status_group)

        # 日志区域
        log_group = QGroupBox("系统日志")
        log_layout = QVBoxLayout(log_group)

        self.log_text = QTextEdit()
        self.log_text.setMaximumHeight(150)
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("font-family: 'Consolas', monospace; font-size: 11px;")

        log_btn_layout = QHBoxLayout()
        self.clear_log_btn = QPushButton("清空日志")
        self.clear_log_btn.setStyleSheet("background-color: #e74c3c; color: white; max-width: 100px;")
        self.clear_log_btn.clicked.connect(self.clear_log)

        log_btn_layout.addStretch()
        log_btn_layout.addWidget(self.clear_log_btn)

        log_layout.addWidget(self.log_text)
        log_layout.addLayout(log_btn_layout)

        layout.addWidget(log_group)

        return panel

    # 制作按钮
    def make_btn(self, text, color, enabled=True, big=False):
        btn = QPushButton(text)
        style = f"background-color: {color}; color: white; border: none; border-radius: 4px; padding: 8px;"
        if big:
            style += " font-size: 15px; padding: 12px;"
        btn.setStyleSheet(style)
        btn.setEnabled(enabled)
        return btn

    # 初始化菜单
    def init_menu(self):
        menubar = self.menuBar()

        # 文件菜单
        file_menu = menubar.addMenu("文件")

        open_action = QAction("打开图片", self)
        open_action.triggered.connect(self.open_img)
        file_menu.addAction(open_action)

        save_action = QAction("保存图片", self)
        save_action.triggered.connect(self.save_img)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 识别菜单
        recog_menu = menubar.addMenu("识别")

        start_action = QAction("开始识别", self)
        start_action.triggered.connect(self.start_recog)
        recog_menu.addAction(start_action)

        # 数据菜单
        data_menu = menubar.addMenu("数据")

        stats_action = QAction("统计信息", self)
        stats_action.triggered.connect(self.show_stats)
        data_menu.addAction(stats_action)

        records_action = QAction("历史记录", self)
        records_action.triggered.connect(self.show_recodes)
        data_menu.addAction(records_action)

        # 设置菜单
        settings_menu = menubar.addMenu("设置")

        config_action = QAction("系统设置", self)
        config_action.triggered.connect(self.show_settings)
        settings_menu.addAction(config_action)


    # 初始化信号连接
    def init_connect(self):
        self.status_timer.timeout.connect(self.update_clock)

    # 更新时钟
    def update_clock(self):
        self.clock_label.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    # 打开图片
    def open_img(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选图片",
            os.path.expanduser("~"),
            "图片 (*.jpg *.jpeg *.png *.bmp)"
        )

        if not file_path:
            return

        self.add_log(f"打开图片: {os.path.basename(file_path)}")

        # 检查文件
        if not os.path.exists(file_path):
            self.add_log("文件不存在", "ERROR")
            QMessageBox.warning(self, "错误", "文件不存在")
            return

        try:
            # 读图片（支持中文路径）- 这招是我试了N次才搞出来的，教练，我想学这个！
            with open(file_path, 'rb') as f:
                img_bytes = f.read()

            img_array = np.frombuffer(img_bytes, np.uint8)
            self.ori_img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

            if self.ori_img is None:
                self.add_log("读图片失败", "ERROR")
                QMessageBox.warning(self, "错误", "读不了图片 - 这不科学！")
                return

            self.cur_img_path = file_path
            self.deal_img = None

            # 显示图片
            self.show_img(self.ori_img)
            self.step_label.setText("当前步骤: 原始图像")

            h, w = self.ori_img.shape[:2]
            self.add_log(f"图片加载OK: {w}x{h}", "SUCCESS")

            # 启用按钮
            self.set_btn_status(True)

            # 计时
            self.deal_timer = time.time()

        except FileNotFoundError:
            self.add_log("文件找不到", "ERROR")
            QMessageBox.warning(self, "错误", "文件找不到 - 我大意了啊，路径输错了？")
        except PermissionError:
            self.add_log("没权限读文件", "ERROR")
            QMessageBox.warning(self, "错误", "没权限读文件 - 权限不够，冲！")
        except Exception as e:
            self.add_log(f"加载异常: {str(e)}", "ERROR")
            QMessageBox.warning(self, "错误", f"加载失败: {str(e)}")

    # 显示图片
    def show_img(self, img):
        if img is None:
            return

        # 转换格式
        h, w = img.shape[:2]
        if len(img.shape) == 3:
            rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            bytes_per_line = 3 * w
            q_img = QImage(rgb_img.data, w, h, bytes_per_line, QImage.Format_RGB888)
        else:
            bytes_per_line = w
            q_img = QImage(img.data, w, h, bytes_per_line, QImage.Format_Grayscale8)

        # 缩放（保持比例）
        pixmap = QPixmap.fromImage(q_img)
        label_size = self.img_label.size()
        scaled_pixmap = pixmap.scaled(label_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.img_label.setPixmap(scaled_pixmap)

    # 灰度处理
    def deal_gray(self):
        if self.ori_img is None:
            return

        gray = cv2.cvtColor(self.ori_img, cv2.COLOR_BGR2GRAY)
        self.deal_img = gray
        self.show_img(gray)
        self.step_label.setText("当前步骤: 灰度图像")
        self.save_btn.setEnabled(True)
        self.add_log("灰度处理OK", "SUCCESS")

    # 二值化
    def deal_binary(self):
        if self.ori_img is None:
            return

        gray = cv2.cvtColor(self.ori_img, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        self.deal_img = binary
        self.show_img(binary)
        self.step_label.setText("当前步骤: 二值化图像")
        self.save_btn.setEnabled(True)
        self.add_log("二值化OK", "SUCCESS")

    # 边缘检测
    def deal_edge(self):
        if self.ori_img is None:
            return

        gray = cv2.cvtColor(self.ori_img, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        edges = cv2.Canny(binary, 110, 100)
        self.deal_img = edges
        self.show_img(edges)
        self.step_label.setText("当前步骤: 边缘检测")
        self.save_btn.setEnabled(True)
        self.add_log("边缘检测OK", "SUCCESS")

    # 开始识别
    def start_recog(self):
        if self.ori_img is None:
            QMessageBox.warning(self, "提示", "先打开图片")
            return

        # 检查Token
        if not self.baidu_token:
            self.add_log("百度Token没设置", "ERROR")
            ret = QMessageBox.question(
                self, "Token没设置",
                "百度Token没设置，现在去设置？",
                QMessageBox.Yes | QMessageBox.No
            )
            if ret == QMessageBox.Yes:
                self.show_settings()
            return

        self.add_log("开始识别...", "INFO")
        self.update_status("识别中...", 10)

        # 禁用按钮
        self.recognize_btn.setEnabled(False)
        self.recognize_btn.setText("识别中...")

        # 保存临时图片
        temp_dir = os.path.join(os.path.expanduser("~"), ".cache", "car_plate")
        os.makedirs(temp_dir, exist_ok=True)

        temp_file = os.path.join(
            temp_dir,
            f"temp_{int(time.time())}.jpg"
        )

        # 调整图片大小（避免超出百度API限制）
        h, w = self.ori_img.shape[:2]
        max_size = 4096
        if max(w, h) > max_size:
            scale = max_size / max(w, h)
            new_w = int(w * scale)
            new_h = int(h * scale)
            img = cv2.resize(self.ori_img, (new_w, new_h), interpolation=cv2.INTER_AREA)
            self.add_log(f"图片缩放: {new_w}x{new_h}", "INFO")
        else:
            img = self.ori_img.copy()

        # 保存临时文件
        cv2.imwrite(temp_file, img, [cv2.IMWRITE_JPEG_QUALITY, 90])

        # 启动识别线程
        self.worker = RecogWorker(temp_file, self.baidu_token)
        self.worker.finish_signal.connect(self.recog_finish)
        self.worker.progress_signal.connect(self.progress_bar.setValue)
        self.worker.log_signal.connect(self.add_log)
        self.worker.error_signal.connect(self.recog_error)
        self.worker.start()

    # 识别完成
    def recog_finish(self, result):
        self.recognize_btn.setEnabled(True)
        self.recognize_btn.setText("开始识别")

        if result.get('success'):
            plate = result['plate_num']
            color = result['plate_color']
            conf = result.get('confidence', 0)

            show_text = f"{plate} [{color}]"
            self.result_label.setText(show_text)

            self.add_log(f"识别成功: {plate} ({color}) 置信度: {conf:.2f}", "SUCCESS")
            self.update_status("识别完成", 100)

            # 计算处理时间
            if self.deal_timer:
                deal_time = time.time() - self.deal_timer
                self.time_label.setText(f"{deal_time:.2f} 秒")
            else:
                self.time_label.setText(f"{result.get('deal_time', 0):.2f} 秒")

            # 存数据库
            try:
                self.db.add_recode(
                    plate_num=plate,
                    plate_color=color,
                    confidence=conf,
                    img_path=result.get('img_path', ''),
                    ori_path=self.cur_img_path,
                    deal_time=result.get('deal_time', 0),
                    location="默认",
                    notes=""
                )
                self.add_log("识别记录已保存到数据库", "INFO")
            except Exception as e:
                self.add_log(f"存记录失败: {e}", "WARNING")

            QMessageBox.information(self, "成功", f"识别结果: {plate}\n颜色: {color}\n置信度: {conf:.2f}")
        else:
            error = result.get('error_msg', '未知错误')
            self.add_log(f"识别失败: {error}", "ERROR")
            self.update_status("识别失败", 0)
            QMessageBox.warning(self, "失败", f"识别失败: {error}")

    # 识别错误
    def recog_error(self, msg):
        self.recognize_btn.setEnabled(True)
        self.recognize_btn.setText("开始识别")
        self.add_log(f"识别错误: {msg}", "ERROR")
        self.update_status("错误", 0)
        QMessageBox.warning(self, "错误", msg)

    # 保存图片
    def save_img(self):
        if self.deal_img is None:
            QMessageBox.warning(self, "提示", "没可保存的图片（请先进行图像预处理）")
            return

        # 选择保存路径
        default_name = f"车牌_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存图片",
            default_name,
            "PNG (*.png);;JPG (*.jpg)"
        )

        if file_path:
            # 保存图片
            try:
                cv2.imwrite(file_path, self.deal_img)
                self.add_log(f"图片保存: {os.path.basename(file_path)}", "SUCCESS")
                QMessageBox.information(self, "成功", "图片保存成功")
            except PermissionError:
                self.add_log("保存图片失败: 没权限", "ERROR")
                QMessageBox.warning(self, "失败", "没权限写文件 - 我大意了啊，路径选错了？")
            except Exception as e:
                self.add_log(f"保存图片失败: {str(e)}", "ERROR")
                QMessageBox.warning(self, "失败", f"保存失败: {str(e)}")

    # 重置系统
    def reset_sys(self):
        self.ori_img = None
        self.deal_img = None
        self.cur_img_path = ""

        self.img_label.setText("点'打开图片'开始")
        self.result_label.setText("未识别")
        self.step_label.setText("当前步骤: 等图片加载")
        self.progress_bar.setValue(0)
        self.time_label.setText("00:00:00")

        self.set_btn_status(False)
        self.save_btn.setEnabled(False)

        self.add_log("系统重置", "INFO")
        self.update_status("就绪", 0)

    # 复制结果
    def copy_result(self):
        text = self.result_label.text()
        if text and text != "未识别":
            clipboard = QApplication.clipboard()
            clipboard.setText(text)
            self.add_log("结果复制到剪贴板", "SUCCESS")
            QMessageBox.information(self, "成功", "识别结果已复制到剪贴板")
        else:
            QMessageBox.warning(self, "提示", "暂无识别结果可复制")

    # 显示统计
    def show_stats(self):
        dlg = StatsDialog(self.db, self)
        dlg.exec_()

    # 显示记录
    def show_recodes(self):
        dlg = RecodeDialog(self.db, self)
        dlg.exec_()

    # 显示设置
    def show_settings(self):
        dlg = SettingsDialog(self.db, self)
        if dlg.exec_() == QDialog.Accepted:
            # 重新读Token
            self.baidu_token = self.db.get_set("access_token", "")
            self.add_log("系统设置已更新，重新加载Token", "INFO")



    # 清空日志
    def clear_log(self):
        self.log_text.clear()
        self.add_log("日志已清空", "INFO")

    # 添加日志
    def add_log(self, msg, level="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")

        colors = {
            "INFO": "#3498db",
            "SUCCESS": "#2ecc71",
            "WARNING": "#f39c12",
            "ERROR": "#e74c3c"
        }
        color = colors.get(level, "#3498db")

        log_line = f'<span style="color: gray;">[{timestamp}]</span> ' \
                   f'<span style="color: {color}; font-weight: bold;">[{level}]</span> ' \
                   f'{msg}'

        self.log_text.append(log_line)

        # 自动滚到底
        cursor = self.log_text.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.log_text.setTextCursor(cursor)

    # 更新状态
    def update_status(self, status, progress=None):
        self.status_msg.setText(status)
        self.status_value.setText(status)

        if progress is not None:
            self.progress_bar.setValue(progress)

    # 设置按钮状态
    def set_btn_status(self, enable):
        self.gray_btn.setEnabled(enable)
        self.binary_btn.setEnabled(enable)
        self.edge_btn.setEnabled(enable)
        self.recognize_btn.setEnabled(enable)