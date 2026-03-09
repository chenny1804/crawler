#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基本功能测试脚本
测试TCP/UDP连接数测试工具的核心功能
"""

import subprocess
import time
import os
import signal
import sys
import threading
import socket

def check_port_available(port):
    """检查端口是否可用"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('127.0.0.1', port))
        sock.close()
        return result != 0  # 0表示端口被占用
    except:
        return True

def test_tcp_server_client():
    """测试TCP服务器和客户端功能"""
    print("=" * 60)
    print("测试TCP服务器和客户端功能")
    print("=" * 60)
    
    # 检查端口是否可用
    if not check_port_available(9999):
        print("端口9999被占用，无法启动测试")
        return False
    
    # 启动服务器
    print("1. 启动TCP服务器...")
    server_proc = subprocess.Popen(
        [sys.executable, "connection_tester.py", "--config", "test_config.yaml", "--mode", "server", "--protocol", "tcp"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )
    
    # 等待服务器启动
    time.sleep(3)
    
    # 检查服务器是否正常运行
    if server_proc.poll() is not None:
        stdout, stderr = server_proc.communicate()
        print(f"服务器启动失败:\nstdout: {stdout}\nstderr: {stderr}")
        return False
    
    print("   TCP服务器启动成功")
    
    # 启动客户端
    print("2. 启动TCP客户端...")
    client_proc = subprocess.Popen(
        [sys.executable, "connection_tester.py", "--config", "test_config.yaml", "--mode", "client", "--protocol", "tcp"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )
    
    # 等待客户端测试完成
    print("3. 等待客户端测试完成(35秒)...")
    time.sleep(35)
    
    # 检查客户端是否完成
    if client_proc.poll() is None:
        print("   客户端测试仍在运行，强制停止...")
        client_proc.terminate()
        client_proc.wait(timeout=5)
    
    # 停止服务器
    print("4. 停止TCP服务器...")
    server_proc.terminate()
    server_proc.wait(timeout=5)
    
    # 检查日志文件
    print("5. 检查日志文件...")
    log_files_exist = True
    
    for log_file in ["test_server.log", "test_client.log"]:
        if os.path.exists(log_file):
            print(f"   {log_file} 已创建")
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    print(f"   {log_file} 大小: {len(content)} 字节")
                    if len(content) > 0:
                        print(f"   {log_file} 内容预览:")
                        lines = content.strip().split('\n')
                        for line in lines[:5]:  # 显示前5行
                            print(f"     {line}")
                    else:
                        print(f"   {log_file} 为空")
            except Exception as e:
                print(f"   读取 {log_file} 失败: {e}")
                log_files_exist = False
        else:
            print(f"   {log_file} 不存在")
            log_files_exist = False
    
    # 清理测试文件
    print("6. 清理测试文件...")
    for log_file in ["test_server.log", "test_client.log"]:
        if os.path.exists(log_file):
            try:
                os.remove(log_file)
                print(f"   已删除 {log_file}")
            except Exception as e:
                print(f"   删除 {log_file} 失败: {e}")
    
    print("7. TCP功能测试完成")
    return log_files_exist

def test_udp_server_client():
    """测试UDP服务器和客户端功能"""
    print("\n" + "=" * 60)
    print("测试UDP服务器和客户端功能")
    print("=" * 60)
    
    # 检查端口是否可用
    if not check_port_available(9999):
        print("端口9999被占用，无法启动测试")
        return False
    
    # 启动服务器
    print("1. 启动UDP服务器...")
    server_proc = subprocess.Popen(
        [sys.executable, "connection_tester.py", "--config", "test_config.yaml", "--mode", "server", "--protocol", "udp"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )
    
    # 等待服务器启动
    time.sleep(2)
    
    # 检查服务器是否正常运行
    if server_proc.poll() is not None:
        stdout, stderr = server_proc.communicate()
        print(f"服务器启动失败:\nstdout: {stdout}\nstderr: {stderr}")
        return False
    
    print("   UDP服务器启动成功")
    
    # 启动客户端
    print("2. 启动UDP客户端...")
    client_proc = subprocess.Popen(
        [sys.executable, "connection_tester.py", "--config", "test_config.yaml", "--mode", "client", "--protocol", "udp"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )
    
    # 等待客户端测试完成
    print("3. 等待客户端测试完成(20秒)...")
    time.sleep(20)
    
    # 检查客户端是否完成
    if client_proc.poll() is None:
        print("   客户端测试仍在运行，强制停止...")
        client_proc.terminate()
        client_proc.wait(timeout=5)
    
    # 停止服务器
    print("4. 停止UDP服务器...")
    server_proc.terminate()
    server_proc.wait(timeout=5)
    
    # 检查日志文件
    print("5. 检查日志文件...")
    log_files_exist = True
    
    for log_file in ["test_server.log", "test_client.log"]:
        if os.path.exists(log_file):
            print(f"   {log_file} 已创建")
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    print(f"   {log_file} 大小: {len(content)} 字节")
            except Exception as e:
                print(f"   读取 {log_file} 失败: {e}")
                log_files_exist = False
        else:
            print(f"   {log_file} 不存在")
            log_files_exist = False
    
    # 清理测试文件
    print("6. 清理测试文件...")
    for log_file in ["test_server.log", "test_client.log"]:
        if os.path.exists(log_file):
            try:
                os.remove(log_file)
                print(f"   已删除 {log_file}")
            except Exception as e:
                print(f"   删除 {log_file} 失败: {e}")
    
    print("7. UDP功能测试完成")
    return log_files_exist

def test_config_loading():
    """测试配置文件加载功能"""
    print("\n" + "=" * 60)
    print("测试配置文件加载功能")
    print("=" * 60)
    
    try:
        # 先禁用logging，避免错误输出干扰
        import logging
        logging.disable(logging.CRITICAL)
        
        # 直接测试配置加载
        from connection_tester import Config
        
        print("1. 测试默认配置文件加载...")
        config = Config("config.yaml")
        print(f"   运行模式: {config.get_mode()}")
        print(f"   测试协议: {config.get_protocol()}")
        print(f"   服务器配置: {config.get_server_config()}")
        print(f"   客户端配置: {config.get_client_config()}")
        
        print("2. 测试测试配置文件加载...")
        test_config = Config("test_config.yaml")
        print(f"   运行模式: {test_config.get_mode()}")
        print(f"   测试协议: {test_config.get_protocol()}")
        
        # 恢复logging
        logging.disable(logging.NOTSET)
        
        print("3. 配置文件加载测试完成")
        return True
    except Exception as e:
        print(f"配置文件加载测试失败: {e}")
        import traceback
        traceback.print_exc()
        
        # 恢复logging
        import logging
        logging.disable(logging.NOTSET)
        return False

def test_module_imports():
    """测试模块导入功能"""
    print("\n" + "=" * 60)
    print("测试模块导入功能")
    print("=" * 60)
    
    modules_to_test = [
        "connection_tester",
        "server",
        "client", 
        "connection_stats"
    ]
    
    all_imported = True
    
    for module_name in modules_to_test:
        try:
            print(f"1. 导入 {module_name} 模块...")
            if module_name == "connection_tester":
                import connection_tester
                print(f"   {module_name} 导入成功")
            elif module_name == "server":
                import server
                print(f"   {module_name} 导入成功")
            elif module_name == "client":
                import client
                print(f"   {module_name} 导入成功")
            elif module_name == "connection_stats":
                import connection_stats
                print(f"   {module_name} 导入成功")
        except Exception as e:
            print(f"   {module_name} 导入失败: {e}")
            all_imported = False
    
    print("2. 模块导入测试完成")
    return all_imported

def main():
    """主测试函数"""
    print("开始TCP/UDP连接数测试工具功能测试")
    print("=" * 60)
    
    test_results = {}
    
    # 测试模块导入
    test_results["module_imports"] = test_module_imports()
    
    # 测试配置文件加载
    test_results["config_loading"] = test_config_loading()
    
    # 测试TCP功能
    test_results["tcp_functionality"] = test_tcp_server_client()
    
    # 测试UDP功能
    test_results["udp_functionality"] = test_udp_server_client()
    
    # 输出测试结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    all_passed = True
    for test_name, result in test_results.items():
        status = "通过" if result else "失败"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("所有测试通过！TCP/UDP连接数测试工具功能正常。")
        return 0
    else:
        print("部分测试失败，请检查代码和配置。")
        return 1

if __name__ == "__main__":
    sys.exit(main())