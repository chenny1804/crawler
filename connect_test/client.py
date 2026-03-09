#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
客户端模块
实现TCP和UDP客户端功能
"""

import socket
import threading
import time
import logging
import random
from datetime import datetime
from typing import Dict, Any, List, Optional
import sys
import os

class BaseClient:
    """客户端基类"""
    
    def __init__(self, config: Dict[str, Any], common_config: Dict[str, Any]):
        self.config = config
        self.common_config = common_config
        self.logger = logging.getLogger('ConnectionTester')
        self.running = False
        
        # 客户端配置
        self.server_host = config.get('server_host', '127.0.0.1')
        self.server_port = config.get('server_port', 8888)
        self.connection_counts = config.get('connection_counts', [50, 100, 200])
        self.connection_interval = config.get('connection_interval', 0.1)
        self.heartbeat_interval = config.get('heartbeat_interval', 30)
        self.test_duration = config.get('test_duration', 300)
        
        # 日志文件
        self.log_file = config.get('log_file', 'client.log')
        
        # 连接统计
        self.successful_connections = 0
        self.failed_connections = 0
        self.active_connections = 0
        self.lock = threading.Lock()
        
    def start(self):
        """启动客户端测试"""
        raise NotImplementedError("子类必须实现start方法")
    
    def stop(self):
        """停止客户端测试"""
        self.running = False
        self.logger.info("客户端测试已停止")
    
    def log_test_result(self, stage: str, connections: int, success: int, failed: int):
        """记录测试结果"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = (f"{timestamp} - Stage: {stage}, Target: {connections}, "
                    f"Success: {success}, Failed: {failed}, Success Rate: {success/max(connections,1)*100:.1f}%\n")
        
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry)
        except Exception as e:
            self.logger.error(f"写入日志文件失败: {e}")

class TCPClient(BaseClient):
    """TCP客户端"""
    
    def __init__(self, config: Dict[str, Any], common_config: Dict[str, Any]):
        super().__init__(config, common_config)
        self.buffer_size = common_config.get('buffer_size', 1024)
        self.connections: List[threading.Thread] = []
        self.client_sockets: List[socket.socket] = []
    
    def start(self):
        """启动TCP客户端测试"""
        self.logger.info(f"TCP客户端测试开始，目标服务器: {self.server_host}:{self.server_port}")
        self.logger.info(f"连接数配置: {self.connection_counts}")
        
        self.running = True
        
        # 按阶段进行测试
        for stage_index, target_connections in enumerate(self.connection_counts):
            self.logger.info(f"开始阶段 {stage_index + 1}: 建立 {target_connections} 个连接")
            
            # 重置统计
            stage_success = 0
            stage_failed = 0
            
            # 创建连接
            for i in range(target_connections):
                if not self.running:
                    break
                    
                client_id = f"TCP_Client_{stage_index}_{i}"
                thread = threading.Thread(
                    target=self.create_tcp_connection,
                    args=(client_id, i, stage_index),
                    daemon=True
                )
                thread.start()
                self.connections.append(thread)
                
                # 记录统计
                with self.lock:
                    if self.successful_connections > stage_success:
                        stage_success = self.successful_connections
                    if self.failed_connections > stage_failed:
                        stage_failed = self.failed_connections
                
                # 连接间隔
                time.sleep(self.connection_interval)
            
            # 等待所有连接线程启动
            time.sleep(2)
            
            # 记录阶段结果
            self.logger.info(f"阶段 {stage_index + 1} 完成: 成功 {stage_success}, 失败 {stage_failed}")
            self.log_test_result(
                f"Stage_{stage_index+1}",
                target_connections,
                stage_success,
                stage_failed
            )
            
            # 维持连接一段时间
            if self.test_duration > 0 and stage_index < len(self.connection_counts) - 1:
                maintain_time = min(60, self.test_duration // len(self.connection_counts))
                self.logger.info(f"维持连接 {maintain_time} 秒...")
                time.sleep(maintain_time)
        
        # 如果是最后一个阶段，维持连接直到测试结束
        if self.test_duration > 0:
            self.logger.info(f"测试将持续 {self.test_duration} 秒")
            
            start_time = time.time()
            while self.running and (time.time() - start_time) < self.test_duration:
                # 显示当前状态
                with self.lock:
                    active = self.active_connections
                    success = self.successful_connections
                    failed = self.failed_connections
                
                self.logger.info(
                    f"测试进行中 - 活跃连接: {active}, 成功: {success}, 失败: {failed}, "
                    f"剩余时间: {self.test_duration - (time.time() - start_time):.1f}秒"
                )
                time.sleep(5)
        
        # 测试完成，关闭连接
        self.logger.info("测试完成，正在关闭连接...")
        self.stop_all_connections()
        
        # 最终统计
        with self.lock:
            self.logger.info(f"最终统计 - 成功连接: {self.successful_connections}, "
                           f"失败连接: {self.failed_connections}, "
                           f"活跃连接: {self.active_connections}")
        
        self.logger.info("TCP客户端测试结束")
    
    def create_tcp_connection(self, client_id: str, client_number: int, stage_index: int):
        """创建TCP连接并维持"""
        try:
            # 创建TCP套接字
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.settimeout(10)
            
            # 连接到服务器
            client_socket.connect((self.server_host, self.server_port))
            
            # 发送客户端编号
            message = str(client_number)
            client_socket.send(message.encode('utf-8'))
            
            # 接收服务器响应
            response = client_socket.recv(self.buffer_size)
            self.logger.debug(f"客户端 {client_id} 收到响应: {response.decode('utf-8')}")
            
            # 更新统计
            with self.lock:
                self.successful_connections += 1
                self.active_connections += 1
            
            self.logger.info(f"客户端 {client_id} 连接成功")
            
            # 将套接字添加到列表
            self.client_sockets.append(client_socket)
            
            # 设置套接字为非阻塞
            client_socket.setblocking(0)
            
            # 心跳循环
            last_heartbeat = time.time()
            
            while self.running:
                try:
                    # 发送心跳
                    if time.time() - last_heartbeat >= self.heartbeat_interval:
                        heartbeat_msg = f"HEARTBEAT:{client_number}"
                        client_socket.send(heartbeat_msg.encode('utf-8'))
                        last_heartbeat = time.time()
                        self.logger.debug(f"客户端 {client_id} 发送心跳")
                    
                    # 尝试接收响应
                    try:
                        data = client_socket.recv(self.buffer_size)
                        if data:
                            response = data.decode('utf-8')
                            if "HEARTBEAT_ACK" in response:
                                self.logger.debug(f"客户端 {client_id} 收到心跳确认")
                    except socket.error:
                        # 没有数据可读，正常情况
                        pass
                    
                    # 检查连接是否仍然有效
                    client_socket.send(b'')  # 空数据包检查连接
                    
                    time.sleep(1)
                    
                except (socket.error, ConnectionError) as e:
                    self.logger.warning(f"客户端 {client_id} 连接错误: {e}")
                    break
                except Exception as e:
                    self.logger.error(f"客户端 {client_id} 异常: {e}")
                    break
            
        except (socket.timeout, ConnectionRefusedError, ConnectionError) as e:
            self.logger.warning(f"客户端 {client_id} 连接失败: {e}")
            with self.lock:
                self.failed_connections += 1
        except Exception as e:
            self.logger.error(f"客户端 {client_id} 创建连接异常: {e}")
            with self.lock:
                self.failed_connections += 1
        
        finally:
            # 清理连接
            try:
                client_socket.close()
            except:
                pass
            
            with self.lock:
                if self.active_connections > 0:
                    self.active_connections -= 1
            
            # 从列表中移除套接字
            try:
                self.client_sockets.remove(client_socket)
            except:
                pass
    
    def stop_all_connections(self):
        """停止所有连接"""
        self.logger.info("正在关闭所有TCP连接...")
        self.running = False
        
        # 关闭所有套接字
        for sock in self.client_sockets:
            try:
                sock.close()
            except:
                pass
        
        # 等待所有线程结束
        for thread in self.connections:
            try:
                thread.join(timeout=2)
            except:
                pass
        
        self.client_sockets.clear()
        self.connections.clear()

class UDPClient(BaseClient):
    """UDP客户端"""
    
    def __init__(self, config: Dict[str, Any], common_config: Dict[str, Any]):
        super().__init__(config, common_config)
        self.buffer_size = common_config.get('buffer_size', 1024)
        self.connections: List[threading.Thread] = []
    
    def start(self):
        """启动UDP客户端测试"""
        self.logger.info(f"UDP客户端测试开始，目标服务器: {self.server_host}:{self.server_port}")
        self.logger.info(f"连接数配置: {self.connection_counts}")
        
        self.running = True
        
        # 按阶段进行测试
        for stage_index, target_connections in enumerate(self.connection_counts):
            self.logger.info(f"开始阶段 {stage_index + 1}: 模拟 {target_connections} 个UDP客户端")
            
            # 重置统计
            stage_success = 0
            stage_failed = 0
            
            # 创建UDP客户端线程
            for i in range(target_connections):
                if not self.running:
                    break
                    
                client_id = f"UDP_Client_{stage_index}_{i}"
                thread = threading.Thread(
                    target=self.udp_client_worker,
                    args=(client_id, i, stage_index),
                    daemon=True
                )
                thread.start()
                self.connections.append(thread)
                
                # 更新统计
                with self.lock:
                    stage_success = self.successful_connections
                    stage_failed = self.failed_connections
                
                # 连接间隔
                time.sleep(self.connection_interval)
            
            # 等待线程启动
            time.sleep(2)
            
            # 记录阶段结果
            self.logger.info(f"阶段 {stage_index + 1} 完成: 成功 {stage_success}, 失败 {stage_failed}")
            self.log_test_result(
                f"Stage_{stage_index+1}",
                target_connections,
                stage_success,
                stage_failed
            )
            
            # 维持连接一段时间
            if self.test_duration > 0 and stage_index < len(self.connection_counts) - 1:
                maintain_time = min(60, self.test_duration // len(self.connection_counts))
                self.logger.info(f"维持UDP通信 {maintain_time} 秒...")
                time.sleep(maintain_time)
        
        # 如果是最后一个阶段，维持连接直到测试结束
        if self.test_duration > 0:
            self.logger.info(f"测试将持续 {self.test_duration} 秒")
            
            start_time = time.time()
            while self.running and (time.time() - start_time) < self.test_duration:
                # 显示当前状态
                with self.lock:
                    active = self.active_connections
                    success = self.successful_connections
                    failed = self.failed_connections
                
                self.logger.info(
                    f"测试进行中 - 活跃UDP客户端: {active}, 成功: {success}, 失败: {failed}, "
                    f"剩余时间: {self.test_duration - (time.time() - start_time):.1f}秒"
                )
                time.sleep(5)
        
        # 测试完成
        self.logger.info("测试完成，正在停止UDP客户端...")
        self.running = False
        
        # 等待所有线程结束
        for thread in self.connections:
            try:
                thread.join(timeout=2)
            except:
                pass
        
        # 最终统计
        with self.lock:
            self.logger.info(f"最终统计 - 成功UDP客户端: {self.successful_connections}, "
                           f"失败UDP客户端: {self.failed_connections}")
        
        self.logger.info("UDP客户端测试结束")
    
    def udp_client_worker(self, client_id: str, client_number: int, stage_index: int):
        """UDP客户端工作线程"""
        try:
            # 创建UDP套接字
            udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            udp_socket.settimeout(5)
            
            server_address = (self.server_host, self.server_port)
            
            # 发送初始消息（客户端编号）
            message = str(client_number)
            udp_socket.sendto(message.encode('utf-8'), server_address)
            
            # 接收响应
            try:
                data, _ = udp_socket.recvfrom(self.buffer_size)
                response = data.decode('utf-8')
                self.logger.debug(f"UDP客户端 {client_id} 收到响应: {response}")
                
                # 更新统计
                with self.lock:
                    self.successful_connections += 1
                    self.active_connections += 1
                
                self.logger.info(f"UDP客户端 {client_id} 通信成功")
                
            except socket.timeout:
                self.logger.warning(f"UDP客户端 {client_id} 响应超时")
                with self.lock:
                    self.failed_connections += 1
                return
            
            # 心跳循环
            last_heartbeat = time.time()
            last_response_time = time.time()
            
            while self.running:
                try:
                    # 发送心跳
                    if time.time() - last_heartbeat >= self.heartbeat_interval:
                        heartbeat_msg = f"HEARTBEAT:{client_number}"
                        udp_socket.sendto(heartbeat_msg.encode('utf-8'), server_address)
                        last_heartbeat = time.time()
                        self.logger.debug(f"UDP客户端 {client_id} 发送心跳")
                    
                    # 尝试接收响应
                    try:
                        udp_socket.settimeout(1)
                        data, _ = udp_socket.recvfrom(self.buffer_size)
                        if data:
                            response = data.decode('utf-8')
                            if "HEARTBEAT_ACK" in response:
                                last_response_time = time.time()
                                self.logger.debug(f"UDP客户端 {client_id} 收到心跳确认")
                    except socket.timeout:
                        # 超时正常，继续循环
                        pass
                    
                    # 检查是否长时间没有收到响应
                    if time.time() - last_response_time > self.heartbeat_interval * 3:
                        self.logger.warning(f"UDP客户端 {client_id} 长时间未收到响应")
                        break
                    
                    time.sleep(1)
                    
                except socket.error as e:
                    self.logger.warning(f"UDP客户端 {client_id} 套接字错误: {e}")
                    break
                except Exception as e:
                    self.logger.error(f"UDP客户端 {client_id} 异常: {e}")
                    break
            
        except Exception as e:
            self.logger.error(f"UDP客户端 {client_id} 创建异常: {e}")
            with self.lock:
                self.failed_connections += 1
        
        finally:
            # 清理
            try:
                udp_socket.close()
            except:
                pass
            
            with self.lock:
                if self.active_connections > 0:
                    self.active_connections -= 1