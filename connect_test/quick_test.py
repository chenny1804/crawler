#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速测试脚本
验证TCP/UDP连接数测试工具的基本功能
"""

import sys
import os
import socket
import time
import threading
from connection_stats import ConnectionStats

def test_connection_stats():
    """测试连接统计功能"""
    print("测试连接统计功能...")
    
    stats = ConnectionStats()
    
    # 测试添加连接
    stats.add_connection("client_1")
    stats.add_connection("client_2")
    stats.add_connection("client_3")
    
    # 测试移除连接
    stats.remove_connection("client_2")
    
    # 测试添加错误
    stats.add_error()
    
    # 获取统计信息
    stats_info = stats.get_stats()
    
    print(f"总连接数: {stats_info['total_connections']} (期望: 3)")
    print(f"活跃连接数: {stats_info['active_connections']} (期望: 2)")
    print(f"峰值连接数: {stats_info['peak_connections']} (期望: 3)")
    print(f"连接错误数: {stats_info['connection_errors']} (期望: 1)")
    
    # 验证结果
    success = (
        stats_info['total_connections'] == 3 and
        stats_info['active_connections'] == 2 and
        stats_info['peak_connections'] == 3 and
        stats_info['connection_errors'] == 1
    )
    
    if success:
        print("[PASS] 连接统计功能测试通过")
    else:
        print("[FAIL] 连接统计功能测试失败")
    
    return success

def test_config_module():
    """测试配置模块"""
    print("\n测试配置模块...")
    
    try:
        # 创建一个临时配置文件
        temp_config = """
mode: "test"
protocol: "tcp"
server:
  host: "127.0.0.1"
  port: 9999
  max_connections: 100
client:
  server_host: "localhost"
  server_port: 9999
  connection_counts: [10, 20]
"""
        
        temp_file = "temp_config.yaml"
        with open(temp_file, "w", encoding="utf-8") as f:
            f.write(temp_config)
        
        # 测试导入Config类
        from connection_tester import Config
        
        config = Config(temp_file)
        
        print(f"运行模式: {config.get_mode()} (期望: test)")
        print(f"测试协议: {config.get_protocol()} (期望: tcp)")
        print(f"服务器端口: {config.get_server_config().get('port')} (期望: 9999)")
        print(f"客户端连接数配置: {config.get_client_config().get('connection_counts')} (期望: [10, 20])")
        
        # 清理临时文件
        os.remove(temp_file)
        
        # 验证结果
        success = (
            config.get_mode() == "test" and
            config.get_protocol() == "tcp" and
            config.get_server_config().get('port') == 9999 and
            config.get_client_config().get('connection_counts') == [10, 20]
        )
        
        if success:
            print("[PASS] 配置模块测试通过")
        else:
            print("[FAIL] 配置模块测试失败")
        
        return success
        
    except Exception as e:
        print(f"配置模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        
        # 清理临时文件
        if os.path.exists("temp_config.yaml"):
            os.remove("temp_config.yaml")
        
        return False

def test_basic_socket():
    """测试基本socket功能"""
    print("\n测试基本socket功能...")
    
    success = False
    server_socket = None
    client_socket = None
    
    try:
        # 创建服务器socket
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind(('127.0.0.1', 0))  # 使用随机端口
        server_port = server_socket.getsockname()[1]
        server_socket.listen(1)
        
        # 创建客户端socket
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(2)
        
        # 客户端连接服务器
        client_socket.connect(('127.0.0.1', server_port))
        
        # 服务器接受连接
        server_socket.settimeout(2)
        conn, addr = server_socket.accept()
        
        # 测试数据发送/接收
        test_message = b"Hello, World!"
        client_socket.send(test_message)
        
        received = conn.recv(1024)
        
        if received == test_message:
            print(f"发送消息: {test_message}")
            print(f"接收消息: {received}")
            print("[PASS] 基本socket功能测试通过")
            success = True
        else:
            print(f"发送消息: {test_message}")
            print(f"接收消息: {received}")
            print("[FAIL] 基本socket功能测试失败 - 消息不匹配")
        
        # 关闭连接
        conn.close()
        
    except Exception as e:
        print(f"基本socket功能测试失败: {e}")
    finally:
        # 清理资源
        if client_socket:
            client_socket.close()
        if server_socket:
            server_socket.close()
    
    return success

def test_module_structure():
    """测试模块结构"""
    print("\n测试模块结构...")
    
    modules = [
        "connection_tester",
        "server",
        "client",
        "connection_stats"
    ]
    
    all_imported = True
    
    for module_name in modules:
        try:
            if module_name == "connection_tester":
                import connection_tester
                # 检查主要类是否存在
                assert hasattr(connection_tester, 'Config')
                assert hasattr(connection_tester, 'Logger')
                assert hasattr(connection_tester, 'ConnectionStats')
                print(f"[PASS] {module_name} 模块结构正确")
            elif module_name == "server":
                import server
                # 检查主要类是否存在
                assert hasattr(server, 'BaseServer')
                assert hasattr(server, 'TCPServer')
                assert hasattr(server, 'UDPServer')
                print(f"[PASS] {module_name} 模块结构正确")
            elif module_name == "client":
                import client
                # 检查主要类是否存在
                assert hasattr(client, 'BaseClient')
                assert hasattr(client, 'TCPClient')
                assert hasattr(client, 'UDPClient')
                print(f"[PASS] {module_name} 模块结构正确")
            elif module_name == "connection_stats":
                import connection_stats
                # 检查主要类是否存在
                assert hasattr(connection_stats, 'ConnectionStats')
                print(f"[PASS] {module_name} 模块结构正确")
        except Exception as e:
            print(f"[FAIL] {module_name} 模块结构错误: {e}")
            all_imported = False
    
    return all_imported

def main():
    """主测试函数"""
    print("=" * 60)
    print("TCP/UDP连接数测试工具 - 快速功能测试")
    print("=" * 60)
    
    test_results = {}
    
    # 运行测试
    test_results["connection_stats"] = test_connection_stats()
    test_results["config_module"] = test_config_module()
    test_results["basic_socket"] = test_basic_socket()
    test_results["module_structure"] = test_module_structure()
    
    # 输出测试结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    all_passed = True
    for test_name, result in test_results.items():
        status = "[PASS] 通过" if result else "[FAIL] 失败"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("所有快速测试通过！TCP/UDP连接数测试工具基本功能正常。")
        return 0
    else:
        print("部分快速测试失败，请检查代码和配置。")
        return 1

if __name__ == "__main__":
    sys.exit(main())