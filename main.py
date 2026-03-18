# 车牌识别系统 - 启动器就这尿性，简单粗暴
import sys
import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime

# PyQt5这玩意儿导入慢得一批，我大意了啊，没加缓存
from PyQt5.QtWidgets import QApplication

from ui_main import MainWindow
from db_helper import DBHelper

# 日志轮转配置 - 别让日志把磁盘干爆了，过来人经验
def init_logger():
    log_dir = os.path.join(os.path.expanduser("~"), ".car_plate_log")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "plate_recog.log")
    
    # 前方高能：日志最多5个文件，每个100M，多了自动滚
    handler = RotatingFileHandler(
        log_file, maxBytes=100*1024*1024, backupCount=5, encoding="utf-8"
    )
    fmt = logging.Formatter("[%(asctime)s][%(threadName)s][%(levelname)s] %(message)s")
    handler.setFormatter(fmt)
    
    logger = logging.getLogger("plate_recog")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger

# 全局日志对象 - 教练，我想学这个！（其实就这几行，装啥呢）
log = init_logger()

def main():
    # 解决中文路径玄学问题 - 这步不加，Windows下读图片能给你整懵
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = os.path.join(
            os.path.dirname(sys.executable), "Lib\\site-packages\\PyQt5\\Qt5\\plugins"
        )
    
    app = QApplication(sys.argv)
    app.setApplicationName("车牌识别工具")
    app.setApplicationVersion("1.0")
    
    # FIXME: 以后要加启动参数解析，比如--debug模式
    win = MainWindow()
    win.show()
    
    log.info("系统启动成功 - 芜湖~起飞！")
    sys.exit(app.exec_())

if __name__ == "__main__":
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] 启动车牌识别系统...")
    # 防一手启动失败，try一下但别太矫情
    try:
        main()
    except ImportError as e:
        print(f"我超，依赖没装全：{e} - 教练，我想学装依赖！")
        log.error(f"启动失败：{e}")
    except Exception as e:
        # 这不科学！居然还有未知错误
        print(f"启动炸了：{e}")
        log.critical(f"启动核心错误：{e}")