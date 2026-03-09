#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TCP/UDP连接数测试工具
支持C/S模式，通过配置文件切换角色
"""

import yaml
import argparse
import logging
import sys
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
import threading
import time
import socket
import select
import json

class Config:
    """配置管理类"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        self.load_config()
    
    def load_config(self):
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
            
            # 设置默认值
            if 'mode' not in self.config:
                self.config['mode'] = 'server'
            if 'protocol' not in self.config:
                self.config['protocol'] = 'tcp'
            
            logging.info(f"配置文件加载成功: {self.config_path}")
            
        except FileNotFoundError:
            logging.error(f"配置文件不存在: {self.config_path}")
            sys.exit(1)
        except yaml.YAMLError as e:
            logging.error(f"配置文件格式错误: {e}")
            sys.exit(1)
    
    def get_mode(self) -> str:
        """获取运行模式"""
        return self.config.get('mode', 'server')
    
    def get_protocol(self) -> str:
        """获取测试协议"""
        return self.config.get('protocol', 'tcp')
    
    def get_server_config(self) -> Dict[str, Any]:
        """获取服务器配置"""
        return self.config.get('server', {})
    
    def get_client_config(self) -> Dict[str, Any]:
        """获取客户端配置"""
        return self.config.get('client', {})
    
    def get_common_config(self) -> Dict[str, Any]:
        """获取通用配置"""
        return self.config.get('common', {})

class Logger:
    """日志管理类"""
    
    @staticmethod
    def setup_logger(name: str, log_file: str = None, level=logging.INFO):
        """设置日志记录器"""
        logger = logging.getLogger(name)
        logger.setLevel(level)
        
        # 清除已有处理器
        logger.handlers.clear()
        
        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        
        # 文件处理器
        if log_file:
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(level)
        
        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        console_handler.setFormatter(formatter)
        if log_file:
            file_handler.setFormatter(formatter)
        
        logger.addHandler(console_handler)
        if log_file:
            logger.addHandler(file_handler)
        
        return logger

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

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='TCP/UDP连接数测试工具')
    parser.add_argument('--config', '-c', default='config.yaml', 
                       help='配置文件路径 (默认: config.yaml)')
    parser.add_argument('--mode', '-m', choices=['server', 'client'],
                       help='运行模式 (覆盖配置文件)')
    parser.add_argument('--protocol', '-p', choices=['tcp', 'udp'],
                       help='测试协议 (覆盖配置文件)')
    
    args = parser.parse_args()
    
    # 加载配置
    config = Config(args.config)
    
    # 命令行参数覆盖配置文件
    if args.mode:
        config.config['mode'] = args.mode
    if args.protocol:
        config.config['protocol'] = args.protocol
    
    # 设置日志
    mode = config.get_mode()
    if mode == 'server':
        log_file = config.get_server_config().get('log_file', 'server.log')
    else:
        log_file = config.get_client_config().get('log_file', 'client.log')
    
    logger = Logger.setup_logger('ConnectionTester', log_file)
    
    logger.info(f"启动TCP/UDP连接数测试工具")
    logger.info(f"运行模式: {mode}")
    logger.info(f"测试协议: {config.get_protocol()}")
    
    # 根据模式启动相应的服务
    if mode == 'server':
        from server import TCPServer, UDPServer
        
        protocol = config.get_protocol()
        server_config = config.get_server_config()
        
        if protocol == 'tcp':
            server = TCPServer(server_config, config.get_common_config())
        else:  # udp
            server = UDPServer(server_config, config.get_common_config())
        
        try:
            server.start()
        except KeyboardInterrupt:
            logger.info("收到中断信号，正在停止服务器...")
            server.stop()
        except Exception as e:
            logger.error(f"服务器运行错误: {e}")
            sys.exit(1)
            
    else:  # client mode
        from client import TCPClient, UDPClient
        
        protocol = config.get_protocol()
        client_config = config.get_client_config()
        
        if protocol == 'tcp':
            client = TCPClient(client_config, config.get_common_config())
        else:  # udp
            client = UDPClient(client_config, config.get_common_config())
        
        try:
            client.start()
        except KeyboardInterrupt:
            logger.info("收到中断信号，正在停止客户端...")
            client.stop()
        except Exception as e:
            logger.error(f"客户端运行错误: {e}")
            sys.exit(1)
    
    logger.info("程序正常退出")

if __name__ == "__main__":
    main()