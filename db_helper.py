# 数据库操作类
# 主要处理sqlite3的增删改查
import sqlite3
import os
from datetime import datetime

class DBHelper:
    def __init__(self, db_file="car_plate.db"):
        self.db_path = db_file
        self.init_db()  # 初始化数据库

    # 初始化数据库表结构
    def init_db(self):
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()

            # 识别记录表
            cur.execute('''
                CREATE TABLE IF NOT EXISTS recode (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plate_num TEXT NOT NULL,
                    plate_color TEXT,
                    confidence REAL,
                    img_path TEXT,
                    ori_img_path TEXT,
                    deal_time REAL,
                    recode_date TEXT,
                    recode_time TEXT,
                    location TEXT,
                    notes TEXT
                )
            ''')

            # 统计信息表
            cur.execute('''
                CREATE TABLE IF NOT EXISTS plate_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plate_num TEXT UNIQUE,
                    plate_color TEXT,
                    first_seen TEXT,
                    last_seen TEXT,
                    count INTEGER DEFAULT 1,
                    total_conf REAL DEFAULT 0,
                    avg_conf REAL DEFAULT 0
                )
            ''')

            # 系统设置表
            cur.execute('''
                CREATE TABLE IF NOT EXISTS sys_set (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')

            conn.commit()
            print("数据库初始化OK")
            
        except Exception as e:
            print(f"数据库初始化失败: {e}")
        finally:
            if conn:
                conn.close()

    # 添加识别记录
    def add_recode(self, plate_num, plate_color="未知", confidence=0.0, 
                   img_path="", ori_path="", deal_time=0.0, 
                   location="", notes=""):
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()

            # 获取当前时间
            now = datetime.now()
            date_str = now.strftime("%Y-%m-%d")
            time_str = now.strftime("%H:%M:%S")

            # 插入识别记录
            cur.execute('''
                INSERT INTO recode 
                (plate_num, plate_color, confidence, img_path, ori_img_path,
                 deal_time, recode_date, recode_time, location, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (plate_num, plate_color, confidence, img_path, ori_path,
                  deal_time, date_str, time_str, location, notes))

            # 更新统计表
            cur.execute('''
                INSERT INTO plate_stats 
                (plate_num, plate_color, first_seen, last_seen, count, total_conf, avg_conf)
                VALUES (?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT(plate_num) DO UPDATE SET
                    last_seen = ?,
                    count = count + 1,
                    total_conf = total_conf + ?,
                    avg_conf = (total_conf + ?) / (count + 1)
            ''', (plate_num, plate_color, f"{date_str} {time_str}", f"{date_str} {time_str}", 
                  confidence, confidence, f"{date_str} {time_str}", confidence, confidence))

            conn.commit()
            return True
            
        except Exception as e:
            print(f"添加记录失败: {e}")
            return False
        finally:
            if conn:
                conn.close()

    # 获取识别记录（带筛选）
    def get_recode(self, limit=100, offset=0, plate_filter="", date_from="", date_to=""):
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()

            sql = "SELECT * FROM recode WHERE 1=1"
            params = []

            if plate_filter:
                sql += " AND plate_num LIKE ?"
                params.append(f"%{plate_filter}%")

            if date_from:
                sql += " AND recode_date >= ?"
                params.append(date_from)

            if date_to:
                sql += " AND recode_date <= ?"
                params.append(date_to)

            sql += " ORDER BY recode_date DESC, recode_time DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cur.execute(sql, params)
            cols = [desc[0] for desc in cur.description]
            rows = cur.fetchall()

            # 转成字典返回
            return [dict(zip(cols, row)) for row in rows]
            
        except Exception as e:
            print(f"查记录失败: {e}")
            return []
        finally:
            if conn:
                conn.close()

    # 获取统计数据
    def get_stats(self):
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()

            stats = {}

            # 总识别次数
            cur.execute("SELECT COUNT(*) FROM recode")
            stats['total_count'] = cur.fetchone()[0]

            # 今日识别次数
            today = datetime.now().strftime("%Y-%m-%d")
            cur.execute("SELECT COUNT(*) FROM recode WHERE recode_date = ?", (today,))
            stats['today_count'] = cur.fetchone()[0]

            # 唯一车牌数
            cur.execute("SELECT COUNT(DISTINCT plate_num) FROM recode")
            stats['unique_plates'] = cur.fetchone()[0]

            # 高频车牌TOP5
            cur.execute('''
                SELECT plate_num, COUNT(*) as count 
                FROM recode 
                GROUP BY plate_num 
                ORDER BY count DESC 
                LIMIT 5
            ''')
            stats['top_plates'] = cur.fetchall()

            # 最近7天趋势
            cur.execute('''
                SELECT recode_date, COUNT(*) 
                FROM recode 
                WHERE recode_date >= date('now', '-7 days')
                GROUP BY recode_date
                ORDER BY recode_date
            ''')
            stats['weekly_trend'] = cur.fetchall()

            return stats
            
        except Exception as e:
            print(f"查统计失败: {e}")
            return {}
        finally:
            if conn:
                conn.close()

    # 删除记录
    def del_recode(self, recode_id):
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute("DELETE FROM recode WHERE id = ?", (recode_id,))
            conn.commit()
            return True
        except:
            return False
        finally:
            if conn:
                conn.close()

    # 保存设置
    def save_set(self, key, value):
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute('''
                INSERT INTO sys_set (key, value) 
                VALUES (?, ?) 
                ON CONFLICT(key) DO UPDATE SET value = ?
            ''', (key, value, value))
            conn.commit()
            return True
        except:
            return False
        finally:
            if conn:
                conn.close()

    # 获取设置
    def get_set(self, key, default=""):
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute("SELECT value FROM sys_set WHERE key = ?", (key,))
            res = cur.fetchone()
            return res[0] if res else default
        except:
            return default
        finally:
            if conn:
                conn.close()