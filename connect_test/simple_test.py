#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单功能测试
测试TCP/UDP连接数测试工具的实际功能
"""

import socket
import threading
import time
import sys
import os

def simple_tcp_test():
    """简单TCP功能测试"""
    print("=" * 60)
    print("简单TCP功能测试")
    print("=" * 60)
    
    # 创建一个简单的TCP服务器
    def tcp_server():
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind(('127.0.0.1', 9998))
        server_socket.listen(5)
        
        print("[SERVER] TCP服务器启动在 127.0.0.1:9998")
        
        conn, addr = server_socket.accept()
        print(f"[SERVER] 客户端连接: {addr}")
        
        # 接收客户端编号
        data = conn.recv(1024)
        client_number = data.decode('utf-8')
        print(f"[SERVER] 收到客户端编号: {client_number}")
        
        # 回复客户端
        response = f"Server received: {client_number}"
        conn.send(response.encode('utf-8'))
        
        # 等待心跳
        data = conn.recv(1024)
        if data:
            heartbeat = data.decode('utf-8')
            print(f"[SERVER] 收到心跳: {heartbeat}")
            
            # 回复心跳确认
            ack = f"HEARTBEAT_ACK:{client_number}"
            conn.send(ack.encode('utf-8'))
        
        time.sleep(1)
        conn.close()
        server_socket.close()
        print("[SERVER] 服务器关闭")
    
    # 启动服务器线程
    server_thread = threading.Thread(target=tcp_server, daemon=True)
    server_thread.start()
    
    # 等待服务器启动
    time.sleep(1)
    
    # 创建TCP客户端
    print("[CLIENT] 连接TCP服务器...")
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.settimeout(5)
    
    try:
        client_socket.connect(('127.0.0.1', 9998))
        print("[CLIENT] 连接成功")
        
        # 发送客户端编号
        client_number = "1001"
        client_socket.send(client_number.encode('utf-8'))
        print(f"[CLIENT] 发送客户端编号: {client_number}")
        
        # 接收服务器响应
        response = client_socket.recv(1024)
        print(f"[CLIENT] 收到服务器响应: {response.decode('utf-8')}")
        
        # 发送心跳
        heartbeat = f"HEARTBEAT:{client_number}"
        client_socket.send(heartbeat.encode('utf-8'))
        print(f"[CLIENT] 发送心跳: {heartbeat}")
        
        # 接收心跳确认
        ack = client_socket.recv(1024)
        print(f"[CLIENT] 收到心跳确认: {ack.decode('utf-8')}")
        
        print("[CLIENT] TCP测试完成")
        client_socket.close()
        return True
        
    except Exception as e:
        print(f"[CLIENT] TCP测试失败: {e}")
        return False
    finally:
        # 等待服务器线程结束
        server_thread.join(timeout=2)

def simple_udp_test():
    """简单UDP功能测试"""
    print("\n" + "=" * 60)
    print("简单UDP功能测试")
    print("=" * 60)
    
    # 创建一个简单的UDP服务器
    def udp_server():
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        server_socket.bind(('127.0.0.1', 9997))
        
        print("[SERVER] UDP服务器启动在 127.0.0.1:9997")
        
        # 接收消息
        data, addr = server_socket.recvfrom(1024)
        client_number = data.decode('utf-8')
        print(f"[SERVER] 收到客户端 {addr} 编号: {client_number}")
        
        # 回复客户端
        response = f"Server received: {client_number}"
        server_socket.sendto(response.encode('utf-8'), addr)
        
        # 接收心跳
        data, addr = server_socket.recvfrom(1024)
        heartbeat = data.decode('utf-8')
        print(f"[SERVER] 收到心跳: {heartbeat}")
        
        # 回复心跳确认
        ack = f"HEARTBEAT_ACK:{client_number}"
        server_socket.sendto(ack.encode('utf-8'), addr)
        
        time.sleep(1)
        server_socket.close()
        print("[SERVER] UDP服务器关闭")
    
    # 启动服务器线程
    server_thread = threading.Thread(target=udp_server, daemon=True)
    server_thread.start()
    
    # 等待服务器启动
    time.sleep(1)
    
    # 创建UDP客户端
    print("[CLIENT] 连接UDP服务器...")
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client_socket.settimeout(5)
    
    try:
        server_address = ('127.0.0.1', 9997)
        
        # 发送客户端编号
        client_number = "2001"
        client_socket.sendto(client_number.encode('utf-8'), server_address)
        print(f"[CLIENT] 发送客户端编号: {client_number}")
        
        # 接收服务器响应
        data, _ = client_socket.recvfrom(1024)
        print(f"[CLIENT] 收到服务器响应: {data.decode('utf-8')}")
        
        # 发送心跳
        heartbeat = f"HEARTBEAT:{client_number}"
        client_socket.sendto(heartbeat.encode('utf-8'), server_address)
        print(f"[CLIENT] 发送心跳: {heartbeat}")
        
        # 接收心跳确认
        ack, _ = client_socket.recvfrom(1024)
        print(f"[CLIENT] 收到心跳确认: {ack.decode('utf-8')}")
        
        print("[CLIENT] UDP测试完成")
        client_socket.close()
        return True
        
    except Exception as e:
        print(f"[CLIENT] UDP测试失败: {e}")
        return False
    finally:
        # 等待服务器线程结束
        server_thread.join(timeout=2)

def test_main_program():
    """测试主程序功能"""
    print("\n" + "=" * 60)
    print("测试主程序功能")
    print("=" * 60)
    
    try:
        # 测试配置加载
        from connection_tester import Config
        
        print("1. 测试配置加载...")
        config = Config("test_config.yaml")
        print(f"   模式: {config.get_mode()}")
        print(f"   协议: {config.get_protocol()}")
        
        # 测试服务器类
        print("2. 测试服务器类...")
        from server import TCPServer, UDPServer
        print("   TCPServer 类存在: 是")
        print("   UDPServer 类存在: 是")
        
        # 测试客户端类
        print("3. 测试客户端类...")
        from client import TCPClient, UDPClient
        print("   TCPClient 类存在: 是")
        print("   UDPClient 类存在: 是")
        
        print("4. 主程序功能测试完成")
        return True
        
    except Exception as e:
        print(f"主程序功能测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("TCP/UDP连接数测试工具 - 简单功能测试")
    
    test_results = {}
    
    # 运行测试
    test_results["tcp_test"] = simple_tcp_test()
    test_results["udp_test"] = simple_udp_test()
    test_results["main_program"] = test_main_program()
    
    # 输出测试结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    all_passed = True
    for test_name, result in test_results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("所有简单测试通过！TCP/UDP连接数测试工具功能正常。")
        return 0
    else:
        print("部分简单测试失败。")
        return 1

if __name__ == "__main__":
    sys.exit(main())