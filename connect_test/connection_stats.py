#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
连接统计模块
"""

import threading
from datetime import datetime
from typing import Dict, Any, List

class ConnectionStats:
    """连接统计类"""
    
    def __init__(self):
        self.total_connections = 0
        self.active_connections = 0
        self.peak_connections = 0
        self.connection_errors = 0
        self.start_time = datetime.now()
        self.lock = threading.Lock()
        
        # 连接历史记录
        self.connection_history: List[Dict] = []
    
    def add_connection(self, client_id: str):
        """添加新连接"""
        with self.lock:
            self.total_connections += 1
            self.active_connections += 1
            if self.active_connections > self.peak_connections:
                self.peak_connections = self.active_connections
            
            # 记录连接历史
            connection_info = {
                'client_id': client_id,
                'connect_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'action': 'connect'
            }
            self.connection_history.append(connection_info)
    
    def remove_connection(self, client_id: str):
        """移除连接"""
        with self.lock:
            if self.active_connections > 0:
                self.active_connections -= 1
            
            # 记录断开历史
            disconnect_info = {
                'client_id': client_id,
                'disconnect_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'action': 'disconnect'
            }
            self.connection_history.append(disconnect_info)
    
    def add_error(self):
        """增加错误计数"""
        with self.lock:
            self.connection_errors += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self.lock:
            uptime = datetime.now() - self.start_time
            return {
                'total_connections': self.total_connections,
                'active_connections': self.active_connections,
                'peak_connections': self.peak_connections,
                'connection_errors': self.connection_errors,
                'uptime_seconds': uptime.total_seconds(),
                'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S'),
                'current_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
    
    def get_recent_history(self, limit: int = 100) -> List[Dict]:
        """获取最近的连接历史"""
        with self.lock:
            return self.connection_history[-limit:] if self.connection_history else []
    
    def save_history_to_file(self, filename: str):
        """保存连接历史到文件"""
        with self.lock:
            try:
                import json
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(self.connection_history, f, ensure_ascii=False, indent=2)
                return True
            except Exception as e:
                return False