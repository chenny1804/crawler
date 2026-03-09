# TCP/UDP连接数测试工具

一个用于测试TCP/UDP连接数的C/S模式工具，支持通过配置文件切换服务器和客户端角色。

## 功能特性

- **C/S架构**：同一个程序通过配置文件切换服务器/客户端角色
- **双协议支持**：同时支持TCP和UDP协议测试
- **高并发支持**：服务器端支持10万并发连接
- **递增测试**：客户端支持按阶段递增并发连接数（如50,100,200）
- **心跳机制**：客户端每30秒发送心跳，服务器回复确认
- **实时统计**：服务器每3秒更新连接统计，实时显示活跃连接数
- **详细日志**：完整记录客户端连接/断开时间和编号
- **灵活配置**：通过YAML配置文件管理所有参数

## 系统要求

- Python 3.7+
- 支持的操作系统：Windows/Linux/macOS

## 安装

1. 克隆或下载项目到本地
2. 安装依赖：

```bash
cd connect_test
pip install -r requirements.txt
```

## 配置文件说明

配置文件为 `config.yaml`，主要包含以下部分：

### 运行模式
```yaml
mode: "server"  # 或 "client"
protocol: "tcp" # 或 "udp"
```

### 服务器配置
```yaml
server:
  host: "0.0.0.0"          # 监听地址
  port: 8888               # 监听端口
  max_connections: 100000  # 最大并发连接数
  stats_interval: 3        # 统计更新间隔(秒)
  log_file: "server.log"   # 日志文件路径
```

### 客户端配置
```yaml
client:
  server_host: "127.0.0.1"  # 服务器地址
  server_port: 8888         # 服务器端口
  connection_counts: [50, 100, 200]  # 并发连接数配置
  connection_interval: 0.1  # 连接建立间隔(秒)
  heartbeat_interval: 30    # 心跳间隔(秒)
  test_duration: 300       # 测试持续时间(秒)，0表示无限
  log_file: "client.log"   # 日志文件路径
```

## 使用方法

### 1. 启动服务器

编辑 `config.yaml`，设置 `mode: "server"`，选择协议 `protocol: "tcp"` 或 `protocol: "udp"`：

```bash
python connection_tester.py
```

或使用命令行参数：

```bash
# 启动TCP服务器
python connection_tester.py --mode server --protocol tcp

# 启动UDP服务器
python connection_tester.py --mode server --protocol udp
```

### 2. 启动客户端

编辑 `config.yaml`，设置 `mode: "client"`，配置服务器地址和测试参数：

```bash
python connection_tester.py
```

或使用命令行参数：

```bash
# 启动TCP客户端测试
python connection_tester.py --mode client --protocol tcp

# 启动UDP客户端测试
python connection_tester.py --mode client --protocol udp
```

### 3. 命令行参数

```bash
python connection_tester.py --help

可选参数:
  -h, --help            显示帮助信息
  --config CONFIG, -c CONFIG
                        配置文件路径 (默认: config.yaml)
  --mode MODE, -m MODE  运行模式: server 或 client
  --protocol PROTOCOL, -p PROTOCOL
                        测试协议: tcp 或 udp
```

## 测试流程

1. **服务器启动**：服务器在指定端口监听连接
2. **客户端测试**：客户端按配置的`connection_counts`分阶段建立连接
   - 第一阶段：建立50个连接
   - 第二阶段：建立100个连接
   - 第三阶段：建立200个连接
3. **心跳维护**：每个连接每30秒发送心跳，服务器回复确认
4. **实时监控**：服务器每3秒输出当前连接统计
5. **日志记录**：所有连接/断开事件记录到日志文件

## 输出示例

### 服务器输出
```
2026-03-08 11:20:00 - ConnectionTester - INFO - TCP服务器启动于 0.0.0.0:8888
2026-03-08 11:20:00 - ConnectionTester - INFO - 最大连接数: 100000
2026-03-08 11:20:03 - ConnectionTester - INFO - 连接统计 - 活跃: 50, 峰值: 50, 总数: 50, 错误: 0
2026-03-08 11:20:06 - ConnectionTester - INFO - 连接统计 - 活跃: 150, 峰值: 150, 总数: 150, 错误: 0
2026-03-08 11:20:09 - ConnectionTester - INFO - 连接统计 - 活跃: 350, 峰值: 350, 总数: 350, 错误: 0
```

### 客户端输出
```
2026-03-08 11:20:00 - ConnectionTester - INFO - TCP客户端测试开始，目标服务器: 127.0.0.1:8888
2026-03-08 11:20:00 - ConnectionTester - INFO - 连接数配置: [50, 100, 200]
2026-03-08 11:20:02 - ConnectionTester - INFO - 阶段 1 完成: 成功 50, 失败 0
2026-03-08 11:20:12 - ConnectionTester - INFO - 阶段 2 完成: 成功 100, 失败 0
2026-03-08 11:20:22 - ConnectionTester - INFO - 阶段 3 完成: 成功 200, 失败 0
```

## 日志文件

### 服务器日志 (server.log)
记录所有客户端连接和断开事件：
```
2026-03-08 11:20:01 - Client 192.168.1.100:54321 connected
2026-03-08 11:20:01 - Client 192.168.1.100:54322 connected
2026-03-08 11:20:31 - Client 192.168.1.100:54321 disconnected
2026-03-08 11:20:32 - Client 192.168.1.100:54322 disconnected
```

### 客户端日志 (client.log)
记录测试结果统计：
```
2026-03-08 11:20:02 - Stage: Stage_1, Target: 50, Success: 50, Failed: 0, Success Rate: 100.0%
2026-03-08 11:20:12 - Stage: Stage_2, Target: 100, Success: 100, Failed: 0, Success Rate: 100.0%
2026-03-08 11:20:22 - Stage: Stage_3, Target: 200, Success: 200, Failed: 0, Success Rate: 100.0%
```

## 文件结构

```
connect_test/
├── README.md                 # 本文档
├── config.yaml               # 配置文件
├── connection_tester.py      # 主程序
├── server.py                 # 服务器模块
├── client.py                 # 客户端模块
├── connection_stats.py       # 连接统计模块
├── requirements.txt          # 依赖文件
└── TCPUDP连接数测试工具产品需求：.txt  # 原始需求文档
```

## 注意事项

1. **防火墙设置**：确保服务器端口在防火墙中开放
2. **资源限制**：测试大量连接时，可能需要调整系统文件描述符限制
3. **网络环境**：建议在局域网或本地环境进行测试
4. **性能监控**：测试大量连接时，监控系统资源使用情况

## 故障排除

### 常见问题

1. **连接被拒绝**：检查服务器是否已启动，防火墙设置是否正确
2. **连接数不足**：调整系统文件描述符限制（Linux: ulimit -n）
3. **内存不足**：减少测试连接数或增加系统内存
4. **端口被占用**：修改配置文件中的端口号

### 调试模式

启用调试模式查看详细信息：
```yaml
common:
  debug: true
```

## 许可证

本项目仅供学习和测试使用。

## 更新日志

- v1.0.0 (2026-03-08): 初始版本发布
  - 支持TCP/UDP双协议
  - 实现C/S架构
  - 支持10万并发连接
  - 完整日志记录功能