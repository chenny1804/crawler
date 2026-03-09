#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
服务器模块
实现TCP和UDP服务器功能
"""

import socket
import threading
import time
import logging
import json
from datetime import datetime
from typing import Dict, Any, Set, Tuple, Optional
import select
import sys
import os

from connection_stats import ConnectionStats

class BaseServer:
    """服务器基类"""
    
    def __init__(self, config: Dict[str, Any], common_config: Dict[str, Any]):
        self.config = config
        self.common_config = common_config
        self.logger = logging.getLogger('ConnectionTester')
        self.stats = ConnectionStats()
        self.running = False
        self.server_socket = None
        
        # 连接管理
        self.connections: Dict[str, Any] = {}
        self.connections_lock = threading.Lock()
        
        # 服务器配置
        self.host = config.get('host', '0.0.0.0')
        self.port = config.get('port', 8888)
        self.max_connections = config.get('max_connections', 100000)
        self.stats_interval = config.get('stats_interval', 3)
        
        # 日志文件
        self.log_file = config.get('log_file', 'server.log')
        
    def start(self):
        """启动服务器"""
        raise NotImplementedError("子类必须实现start方法")
    
    def stop(self):
        """停止服务器"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        self.logger.info("服务器已停止")
    
    def handle_client(self, client_socket: socket.socket, address: Tuple[str, int]):
        """处理客户端连接"""
        raise NotImplementedError("子类必须实现handle_client方法")
    
    def log_connection(self, client_id: str, action: str):
        """记录连接日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"{timestamp} - Client {client_id} {action}\n"
        
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry)
        except Exception as e:
            self.logger.error(f"写入日志文件失败: {e}")
    
    def stats_monitor(self):
        """统计监控线程"""
        while self.running:
            try:
                stats = self.stats.get_stats()
                self.logger.info(
                    f"连接统计 - 活跃: {stats['active_connections']}, "
                    f"峰值: {stats['peak_connections']}, "
                    f"总数: {stats['total_connections']}, "
                    f"错误: {stats['connection_errors']}"
                )
                time.sleep(self.stats_interval)
            except Exception as e:
                self.logger.error(f"统计监控错误: {e}")
                time.sleep(self.stats_interval)

class TCPServer(BaseServer):
    """TCP服务器"""
    
    def __init__(self, config: Dict[str, Any], common_config: Dict[str, Any]):
        super().__init__(config, common_config)
        self.client_threads: Set[threading.Thread] = set()
        self.buffer_size = common_config.get('buffer_size', 1024)
    
    def start(self):
        """启动TCP服务器"""
        try:
            # 创建服务器套接字
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            
            # 设置非阻塞模式
            self.server_socket.setblocking(0)
            
            # 绑定地址和端口
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(self.max_connections)
            
            self.logger.info(f"TCP服务器启动于 {self.host}:{self.port}")
            self.logger.info(f"最大连接数: {self.max_connections}")
            
            self.running = True
            
            # 启动统计监控线程
            stats_thread = threading.Thread(target=self.stats_monitor, daemon=True)
            stats_thread.start()
            
            # 主接收循环
            self.accept_connections()
            
        except Exception as e:
            self.logger.error(f"启动TCP服务器失败: {e}")
            raise
    
    def accept_connections(self):
        """接受客户端连接"""
        inputs = [self.server_socket]
        
        while self.running:
            try:
                readable, _, exceptional = select.select(inputs, [], inputs, 1.0)
                
                for s in readable:
                    if s is self.server_socket:
                        try:
                            client_socket, address = s.accept()
                            client_socket.setblocking(0)
                            
                            # 创建客户端处理线程
                            client_thread = threading.Thread(
                                target=self.handle_client,
                                args=(client_socket, address),
                                daemon=True
                            )
                            client_thread.start()
                            self.client_threads.add(client_thread)
                            
                        except socket.error as e:
                            self.logger.error(f"接受连接失败: {e}")
                            self.stats.add_error()
                
                # 清理完成的线程
                self.cleanup_threads()
                
                # 处理异常套接字
                for s in exceptional:
                    self.logger.error(f"套接字异常: {s}")
                    if s is self.server_socket:
                        self.running = False
                        
            except select.error as e:
                self.logger.error(f"select错误: {e}")
                time.sleep(1)
            except Exception as e:
                self.logger.error(f"接受连接循环错误: {e}")
                time.sleep(1)
    
    def handle_client(self, client_socket: socket.socket, address: Tuple[str, int]):
        """处理TCP客户端连接"""
        client_id = f"{address[0]}:{address[1]}"
        client_ip = address[0]
        client_port = address[1]
        
        self.logger.info(f"客户端连接: {client_id}")
        self.stats.add_connection(client_id)
        self.log_connection(client_id, "connected")
        
        try:
            # 接收客户端初始消息（客户端编号）
            data = client_socket.recv(self.buffer_size)
            if data:
                client_number = data.decode('utf-8').strip()
                self.logger.info(f"客户端 {client_id} 编号: {client_number}")
                
                # 回复客户端
                response = f"Server received client number: {client_number}"
                client_socket.send(response.encode('utf-8'))
                
                # 设置套接字为非阻塞
                client_socket.setblocking(0)
                
                # 心跳处理循环
                last_heartbeat = time.time()
                heartbeat_interval = 30  # 30秒心跳间隔
                
                while self.running:
                    try:
                        # 检查是否有数据
                        ready = select.select([client_socket], [], [], 1.0)
                        
                        if ready[0]:
                            data = client_socket.recv(self.buffer_size)
                            if data:
                                # 处理心跳消息
                                message = data.decode('utf-8').strip()
                                if message.startswith("HEARTBEAT:"):
                                    client_num = message.split(":")[1] if ":" in message else "unknown"
                                    response = f"HEARTBEAT_ACK:{client_num}"
                                    client_socket.send(response.encode('utf-8'))
                                    last_heartbeat = time.time()
                                    self.logger.debug(f"收到心跳来自 {client_id}: {client_num}")
                            else:
                                # 连接关闭
                                break
                        
                        # 检查心跳超时
                        if time.time() - last_heartbeat > heartbeat_interval * 2:
                            self.logger.warning(f"客户端 {client_id} 心跳超时")
                            break
                            
                    except socket.error as e:
                        if e.errno == socket.errno.EWOULDBLOCK:
                            # 没有数据可读，继续循环
                            time.sleep(0.1)
                            continue
                        else:
                            self.logger.error(f"处理客户端 {client_id} 错误: {e}")
                            break
                    except Exception as e:
                        self.logger.error(f"处理客户端 {client_id} 异常: {e}")
                        break
                
        except Exception as e:
            self.logger.error(f"处理客户端 {client_id} 失败: {e}")
            self.stats.add_error()
        
        finally:
            # 关闭连接
            try:
                client_socket.close()
            except:
                pass
            
            self.logger.info(f"客户端断开: {client_id}")
            self.stats.remove_connection(client_id)
            self.log_connection(client_id, "disconnected")
    
    def cleanup_threads(self):
        """清理完成的线程"""
        active_threads = set()
        for thread in self.client_threads:
            if thread.is_alive():
                active_threads.add(thread)
        self.client_threads = active_threads

class UDPServer(BaseServer):
    """UDP服务器"""
    
    def __init__(self, config: Dict[str, Any], common_config: Dict[str, Any]):
        super().__init__(config, common_config)
        self.buffer_size = common_config.get('buffer_size', 1024)
        self.clients: Dict[str, Dict] = {}  # 客户端状态记录
        self.clients_lock = threading.Lock()
    
    def start(self):
        """启动UDP服务器"""
        try:
            # 创建UDP套接字
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            
            # 绑定地址和端口
            self.server_socket.bind((self.host, self.port))
            
            self.logger.info(f"UDP服务器启动于 {self.host}:{self.port}")
            self.logger.info(f"最大连接数: {self.max_connections}")
            
            self.running = True
            
            # 启动统计监控线程
            stats_thread = threading.Thread(target=self.stats_monitor, daemon=True)
            stats_thread.start()
            
            # 启动客户端清理线程
            cleanup_thread = threading.Thread(target=self.cleanup_clients, daemon=True)
            cleanup_thread.start()
            
            # 主接收循环
            self.receive_messages()
            
        except Exception as e:
            self.logger.error(f"启动UDP服务器失败: {e}")
            raise
    
    def receive_messages(self):
        """接收UDP消息"""
        while self.running:
            try:
                data, address = self.server_socket.recvfrom(self.buffer_size)
                client_id = f"{address[0]}:{address[1]}"
                
                # 处理消息
                self.handle_message(data, address, client_id)
                
            except socket.error as e:
                if self.running:
                    self.logger.error(f"接收UDP消息错误: {e}")
                time.sleep(0.1)
            except Exception as e:
                self.logger.error(f"处理UDP消息异常: {e}")
                time.sleep(0.1)
    
    def handle_message(self, data: bytes, address: Tuple[str, int], client_id: str):
        """处理UDP消息"""
        try:
            message = data.decode('utf-8').strip()
            
            with self.clients_lock:
                # 检查是否是新的客户端
                if client_id not in self.clients:
                    # 新客户端连接
                    self.clients[client_id] = {
                        'address': address,
                        'last_seen': time.time(),
                        'client_number': message,
                        'connect_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    }
                    
                    self.logger.info(f"UDP客户端连接: {client_id} 编号: {message}")
                    self.stats.add_connection(client_id)
                    self.log_connection(client_id, "connected")
                    
                    # 回复客户端
                    response = f"Server received client number: {message}"
                    self.server_socket.sendto(response.encode('utf-8'), address)
                
                else:
                    # 更新客户端最后活跃时间
                    self.clients[client_id]['last_seen'] = time.time()
                    
                    # 处理心跳消息
                    if message.startswith("HEARTBEAT:"):
                        client_num = message.split(":")[1] if ":" in message else "unknown"
                        response = f"HEARTBEAT_ACK:{client_num}"
                        self.server_socket.sendto(response.encode('utf-8'), address)
                        self.logger.debug(f"收到UDP心跳来自 {client_id}: {client_num}")
            
        except Exception as e:
            self.logger.error(f"处理UDP消息 {client_id} 失败: {e}")
            self.stats.add_error()
    
    def cleanup_clients(self):
        """清理超时的UDP客户端"""
        timeout = 60  # 60秒超时
        
        while self.running:
            try:
                current_time = time.time()
                disconnected_clients = []
                
                with self.clients_lock:
                    for client_id, client_info in list(self.clients.items()):
                        if current_time - client_info['last_seen'] > timeout:
                            disconnected_clients.append(client_id)
                    
                    # 移除超时客户端
                    for client_id in disconnected_clients:
                        del self.clients[client_id]
                        self.stats.remove_connection(client_id)
                        self.log_connection(client_id, "disconnected (timeout)")
                        self.logger.info(f"UDP客户端超时断开: {client_id}")
                
                time.sleep(10)  # 每10秒检查一次
                
            except Exception as e:
                self.logger.error(f"清理UDP客户端错误: {e}")
                time.sleep(10)