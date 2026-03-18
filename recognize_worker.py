# 车牌识别线程
# 调用百度API处理识别
import time
import json
import base64
import urllib.parse
import requests
import os
import cv2
import numpy as np

from PyQt5.QtCore import QThread, pyqtSignal

class RecogWorker(QThread):
    # 信号定义
    finish_signal = pyqtSignal(object)
    progress_signal = pyqtSignal(int)
    log_signal = pyqtSignal(str, str)
    error_signal = pyqtSignal(str)

    def __init__(self, img_path, token, parent=None):
        super().__init__(parent)
        self.img_path = img_path
        self.token = token
        self.start_t = time.time()

    # 线程执行函数
    def run(self):
        thread_id = int(QThread.currentThreadId())
        print(f"[线程{thread_id}] 开始识别: {self.img_path}")

        # 检查文件是否存在
        if not os.path.exists(self.img_path):
            self.error_signal.emit(f"文件不存在: {self.img_path}")
            return

        file_size = os.path.getsize(self.img_path)
        print(f"[线程{thread_id}] 文件大小: {file_size} 字节")

        self.log_signal.emit("开始处理图片...", "INFO")
        self.progress_signal.emit(10)

        try:
            # 读取图片
            img_data = self.read_img()
            if not img_data:
                return

            self.progress_signal.emit(30)
            self.log_signal.emit("图片读取成功，编码中...", "INFO")

            # Base64编码
            base64_str = base64.b64encode(img_data).decode('utf-8')
            url_encode_str = urllib.parse.quote(base64_str)

            print(f"[线程{thread_id}] Base64长度: {len(base64_str)}")
            self.log_signal.emit("编码完成，发请求...", "INFO")
            self.progress_signal.emit(50)

            # 调用百度API
            res = self.call_baidu_api(url_encode_str)

            if not res:
                self.error_signal.emit("API调用失败")
                return

            self.progress_signal.emit(80)
            self.log_signal.emit("收到响应，解析结果...", "INFO")

            # 解析结果
            parsed_res = self.parse_res(res)

            # 计算处理时间
            use_time = time.time() - self.start_t
            parsed_res['deal_time'] = use_time
            parsed_res['img_path'] = self.img_path

            print(f"[线程{thread_id}] 识别完成: {parsed_res.get('plate_num', '未知')} ({use_time:.2f}s)")
            self.progress_signal.emit(100)
            self.log_signal.emit(f"识别完成，耗时: {use_time:.2f}秒", "SUCCESS")

            self.finish_signal.emit(parsed_res)

        except Exception as e:
            print(f"[线程{thread_id}] 识别异常: {str(e)}")
            self.error_signal.emit(f"处理异常: {str(e)}")

    # 读取图片文件
    def read_img(self):
        try:
            with open(self.img_path, 'rb') as f:
                return f.read()
        except Exception as e:
            self.error_signal.emit(f"读图片失败: {str(e)}")
            return None

    # 调用百度API
    def call_baidu_api(self, base64_data):
        url = f"https://aip.baidubce.com/rest/2.0/ocr/v1/license_plate?access_token={self.token}"

        headers = {
            'Content-Type': 'application/x-www-form-urlencoded'
        }

        data = f"image={base64_data}"

        try:
            print("发请求到百度云...")
            resp = requests.post(url, data=data, headers=headers, timeout=15)

            if resp.status_code != 200:
                self.error_signal.emit(f"HTTP错误: {resp.status_code}")
                return None

            return resp.text

        except requests.exceptions.Timeout:
            self.error_signal.emit("请求超时")
        except requests.exceptions.ConnectionError:
            self.error_signal.emit("连接失败")
        except Exception as e:
            self.error_signal.emit(f"请求异常: {str(e)}")

        return None

    # 解析API返回结果
    def parse_res(self, json_str):
        res = {
            'plate_num': '',
            'plate_color': '',
            'confidence': 0.0,
            'success': False,
            'error_msg': '',
            'raw_data': json_str
        }

        try:
            data = json.loads(json_str)

            # 检查错误码
            if 'error_code' in data:
                err_map = {
                    17: "每日请求量超限",
                    18: "QPS超限",
                    100: "无效的access_token",
                    110: "token过期",
                    282000: "服务器内部错误"
                }
                code = data['error_code']
                res['error_msg'] = err_map.get(code, f"错误码{code}")
                return res

            # 解析车牌信息
            if 'words_result' in data:
                words = data['words_result']
                res['plate_num'] = words.get('number', '')
                res['plate_color'] = words.get('color', '未知')

                # 处理置信度
                if 'probability' in words:
                    probs = words['probability']
                    if isinstance(probs, (int, float)):
                        res['confidence'] = float(probs)
                    elif isinstance(probs, dict):
                        # 取平均值
                        vals = [v for v in probs.values() if isinstance(v, (int, float))]
                        if vals:
                            res['confidence'] = sum(vals) / len(vals)

                res['success'] = bool(res['plate_num'])

            return res

        except json.JSONDecodeError:
            res['error_msg'] = "JSON解析失败"
            return res