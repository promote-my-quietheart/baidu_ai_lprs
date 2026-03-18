# 各种对话框定义 - 写得乱，但是能用
import os
import csv
import requests
from datetime import datetime

from PyQt5.QtCore import Qt, QDate
from PyQt5.QtWidgets import (
    QWidget,QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QGroupBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QPushButton, QDialogButtonBox, QFormLayout,
    QTabWidget, QLineEdit, QSpinBox, QFileDialog, QMessageBox,
    QDateEdit, QTextEdit
)

# 统计对话框
class StatsDialog(QDialog):
    def __init__(self, db_helper, parent=None):
        super().__init__(parent)
        self.db = db_helper
        self.setWindowTitle("车牌统计")
        self.resize(600, 500)
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # 统计卡片
        stats_wid = QWidget()
        stats_layout = QGridLayout(stats_wid)

        self.total_label = QLabel("总识别次数: 0")
        self.total_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #3498db;")

        self.today_label = QLabel("今日识别: 0")
        self.today_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #27ae60;")

        self.unique_label = QLabel("唯一车牌: 0")
        self.unique_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #e74c3c;")

        stats_layout.addWidget(self.total_label, 0, 0)
        stats_layout.addWidget(self.today_label, 0, 1)
        stats_layout.addWidget(self.unique_label, 1, 0)

        stats_wid.setLayout(stats_layout)
        layout.addWidget(stats_wid)

        # 高频车牌
        top_group = QGroupBox("高频车牌TOP10")
        top_layout = QVBoxLayout()

        self.top_table = QTableWidget()
        self.top_table.setColumnCount(2)
        self.top_table.setHorizontalHeaderLabels(["车牌", "次数"])
        self.top_table.horizontalHeader().setStretchLastSection(True)

        top_layout.addWidget(self.top_table)
        top_group.setLayout(top_layout)
        layout.addWidget(top_group)

        # 按钮
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok)
        btn_box.accepted.connect(self.accept)
        layout.addWidget(btn_box)

    def load_data(self):
        stats = self.db.get_stats()

        self.total_label.setText(f"总识别次数: {stats.get('total_count', 0)}")
        self.today_label.setText(f"今日识别: {stats.get('today_count', 0)}")
        self.unique_label.setText(f"唯一车牌: {stats.get('unique_plates', 0)}")

        # 填充高频车牌
        top_plates = stats.get('top_plates', [])
        self.top_table.setRowCount(len(top_plates))

        for i, (plate, count) in enumerate(top_plates):
            self.top_table.setItem(i, 0, QTableWidgetItem(plate))
            self.top_table.setItem(i, 1, QTableWidgetItem(str(count)))

# 记录管理对话框
class RecodeDialog(QDialog):
    def __init__(self, db_helper, parent=None):
        super().__init__(parent)
        self.db = db_helper
        self.cur_page = 0
        self.page_size = 50
        self.setWindowTitle("记录管理")
        self.resize(900, 600)
        self.init_ui()
        self.load_recode()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # 工具栏
        tool_bar = QWidget()
        tool_layout = QHBoxLayout(tool_bar)
        tool_layout.setContentsMargins(0, 0, 0, 0)

        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("输入车牌筛选...")
        self.filter_edit.textChanged.connect(self.on_filter_change)

        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(datetime.now().date())
        self.date_from.setDisplayFormat("yyyy-MM-dd")
        self.date_from.setSpecialValueText("开始日期")

        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(datetime.now().date())
        self.date_to.setDisplayFormat("yyyy-MM-dd")
        self.date_to.setSpecialValueText("结束日期")

        self.search_btn = QPushButton("搜索")
        self.search_btn.clicked.connect(self.load_recode)

        self.export_btn = QPushButton("导出CSV")
        self.export_btn.clicked.connect(self.export_csv)

        tool_layout.addWidget(QLabel("筛选:"))
        tool_layout.addWidget(self.filter_edit)
        tool_layout.addWidget(QLabel("从:"))
        tool_layout.addWidget(self.date_from)
        tool_layout.addWidget(QLabel("到:"))
        tool_layout.addWidget(self.date_to)
        tool_layout.addWidget(self.search_btn)
        tool_layout.addStretch()
        tool_layout.addWidget(self.export_btn)

        layout.addWidget(tool_bar)

        # 表格
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "ID", "车牌", "颜色", "时间", "图片", "备注", "操作"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)

        layout.addWidget(self.table)

        # 分页
        page_wid = QWidget()
        page_layout = QHBoxLayout(page_wid)

        self.prev_btn = QPushButton("上一页")
        self.prev_btn.clicked.connect(self.prev_page)

        self.page_label = QLabel("第 1 页")

        self.next_btn = QPushButton("下一页")
        self.next_btn.clicked.connect(self.next_page)

        page_layout.addStretch()
        page_layout.addWidget(self.prev_btn)
        page_layout.addWidget(self.page_label)
        page_layout.addWidget(self.next_btn)
        page_layout.addStretch()

        layout.addWidget(page_wid)

        # 按钮
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok)
        btn_box.accepted.connect(self.accept)
        layout.addWidget(btn_box)

    def load_recode(self):
        # 获取日期筛选条件
        date_from = self.date_from.date().toString("yyyy-MM-dd") if self.date_from.date().isValid() else ""
        date_to = self.date_to.date().toString("yyyy-MM-dd") if self.date_to.date().isValid() else ""
        
        recodes = self.db.get_recode(
            limit=self.page_size,
            offset=self.cur_page * self.page_size,
            plate_filter=self.filter_edit.text(),
            date_from=date_from,
            date_to=date_to
        )

        self.table.setRowCount(len(recodes))

        for i, rec in enumerate(recodes):
            self.table.setItem(i, 0, QTableWidgetItem(str(rec.get('id', ''))))
            self.table.setItem(i, 1, QTableWidgetItem(rec.get('plate_num', '')))
            self.table.setItem(i, 2, QTableWidgetItem(rec.get('plate_color', '')))

            date = rec.get('recode_date', '')
            time = rec.get('recode_time', '')
            self.table.setItem(i, 3, QTableWidgetItem(f"{date} {time}"))

            img_path = rec.get('img_path', '')
            img_item = QTableWidgetItem("有" if img_path and os.path.exists(img_path) else "无")
            self.table.setItem(i, 4, img_item)

            self.table.setItem(i, 5, QTableWidgetItem(rec.get('notes', '')))

            # 删除按钮
            del_btn = QPushButton("删除")
            del_btn.setStyleSheet("background-color: #e74c3c; color: white; padding: 2px;")
            del_btn.clicked.connect(lambda checked, rid=rec.get('id'): self.del_recode(rid))

            self.table.setCellWidget(i, 6, del_btn)

        self.page_label.setText(f"第 {self.cur_page + 1} 页")
        # 禁用/启用分页按钮
        self.prev_btn.setEnabled(self.cur_page > 0)
        self.next_btn.setEnabled(len(recodes) >= self.page_size)

    def del_recode(self, recode_id):
        reply = QMessageBox.question(
            self, "确认删除", "确定删这条记录？",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            if self.db.del_recode(recode_id):
                QMessageBox.information(self, "成功", "记录已删")
                self.load_recode()
            else:
                QMessageBox.warning(self, "失败", "删除失败")

    def export_csv(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存CSV", f"车牌记录_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "CSV文件 (*.csv)"
        )

        if not file_path:
            return

        recodes = self.db.get_recode(limit=10000)  # 最多1万条

        try:
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                if recodes:
                    writer = csv.DictWriter(f, fieldnames=recodes[0].keys())
                    writer.writeheader()
                    writer.writerows(recodes)

            QMessageBox.information(self, "成功", f"导出 {len(recodes)} 条记录")
        except PermissionError:
            QMessageBox.warning(self, "失败", "没权限写文件 - 我大意了啊，路径选错了？")
        except Exception as e:
            QMessageBox.warning(self, "失败", f"导出失败: {str(e)}")

    def on_filter_change(self):
        self.cur_page = 0
        self.load_recode()

    def prev_page(self):
        if self.cur_page > 0:
            self.cur_page -= 1
            self.load_recode()

    def next_page(self):
        self.cur_page += 1
        self.load_recode()

# 设置对话框
class SettingsDialog(QDialog):
    def __init__(self, db_helper, parent=None):
        super().__init__(parent)
        self.db = db_helper
        self.setWindowTitle("系统设置")
        self.resize(500, 400)
        self.init_ui()
        self.load_set()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # 标签页
        tabs = QTabWidget()

        # API设置
        api_tab = QWidget()
        api_layout = QFormLayout(api_tab)

        self.api_key_edit = QLineEdit()
        self.secret_key_edit = QLineEdit()
        self.secret_key_edit.setEchoMode(QLineEdit.Password)
        self.token_edit = QLineEdit()
        self.token_edit.setEchoMode(QLineEdit.Password)

        api_layout.addRow("API Key:", self.api_key_edit)
        api_layout.addRow("Secret Key:", self.secret_key_edit)
        api_layout.addRow("Access Token:", self.token_edit)

        # 生成Token按钮
        token_btn = QPushButton("生成Token")
        token_btn.clicked.connect(self.gen_token)
        api_layout.addRow("", token_btn)

        # 通用设置
        general_tab = QWidget()
        general_layout = QFormLayout(general_tab)

        self.save_path_edit = QLineEdit()
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self.browse_path)

        path_layout = QHBoxLayout()
        path_layout.addWidget(self.save_path_edit)
        path_layout.addWidget(browse_btn)

        self.max_records_spin = QSpinBox()
        self.max_records_spin.setRange(100, 10000)
        self.max_records_spin.setValue(1000)

        general_layout.addRow("保存路径:", path_layout)
        general_layout.addRow("最大记录数:", self.max_records_spin)

        tabs.addTab(api_tab, "百度API")
        tabs.addTab(general_tab, "通用设置")

        layout.addWidget(tabs)

        # 按钮
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self.save_set)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def load_set(self):
        # 加载设置
        self.api_key_edit.setText(self.db.get_set("api_key", ""))
        self.secret_key_edit.setText(self.db.get_set("secret_key", ""))
        self.token_edit.setText(self.db.get_set("access_token", ""))

        self.save_path_edit.setText(self.db.get_set("save_path", os.path.expanduser("~/Pictures/car_plate")))
        self.max_records_spin.setValue(int(self.db.get_set("max_records", "1000")))

    def save_set(self):
        # 保存设置
        self.db.save_set("api_key", self.api_key_edit.text())
        self.db.save_set("secret_key", self.secret_key_edit.text())
        self.db.save_set("access_token", self.token_edit.text())
        self.db.save_set("save_path", self.save_path_edit.text())
        self.db.save_set("max_records", str(self.max_records_spin.value()))

        QMessageBox.information(self, "成功", "设置已保存")
        self.accept()

    def gen_token(self):
        # 生成Token
        api_key = self.api_key_edit.text().strip()
        secret_key = self.secret_key_edit.text().strip()

        if not api_key or not secret_key:
            QMessageBox.warning(self, "提示", "先填API Key和Secret Key")
            return

        url = f"https://aip.baidubce.com/oauth/2.0/token"
        params = {
            'grant_type': 'client_credentials',
            'client_id': api_key,
            'client_secret': secret_key
        }

        try:
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()

            if 'access_token' in data:
                token = data['access_token']
                self.token_edit.setText(token)
                QMessageBox.information(self, "成功", "Token生成成功")
            else:
                error = data.get('error_description', '未知错误')
                QMessageBox.warning(self, "失败", f"获取Token失败: {error}")

        except requests.exceptions.Timeout:
            QMessageBox.warning(self, "失败", "请求超时，请检查网络 - 这不科学！")
        except requests.exceptions.ConnectionError:
            QMessageBox.warning(self, "失败", "网络连接失败 - 网断了？")
        except Exception as e:
            QMessageBox.warning(self, "失败", f"请求失败: {str(e)} - 教练，我想学排错！")

    def browse_path(self):
        # 选择保存路径
        path = QFileDialog.getExistingDirectory(self, "选路径", self.save_path_edit.text())
        if path:
            self.save_path_edit.setText(path)