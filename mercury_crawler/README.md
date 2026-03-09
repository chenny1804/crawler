# 水星官网产品爬虫

基于Selenium的动态页面爬虫，支持水星官网所有产品类别的抓取。

## 功能特性

- ✅ 支持所有产品类别（7大类，共53个子类别）
- ✅ 自动处理JavaScript动态加载
- ✅ 智能识别产品型号和规格参数
- ✅ 自动去重和分类
- ✅ 生成带时间戳的Excel文件
- ✅ 支持多类别同时抓取

## 支持的产品类别

### 1. 交换机 (8个子类别)
- 百兆交换机 `#100m`
- 千兆交换机 `#1000m`
- 网管交换机 `#netmanage`
- POE交换机 `#POEchange`
- MCU POE交换机 `#mcu`
- 安防监控专用交换机 `#supervisory`
- 2.5G交换机 `#switch_2.5g`
- 工业交换机 `#industryswitch`

### 2. 企业无线 (6个子类别)
- 企业路由器 `#wirelessroute`
- 吸顶AP `#wirelessAP2`
- 面板AP `#wirelessAP`
- 室外AP `#wirelessAP3`
- 无线控制器 `#wirelessAC`
- 无线网桥 `#wirelessbridge`

### 3. 家用无线 (9个子类别)
- WiFi7 `#wifi7`
- WiFi6 `#wifi6`
- WiFi5 `#wifi5`
- Mesh `#mesh`
- 1900M `#1900m`
- 百兆无线 `#100m`
- 4G无线路由 `#4g`
- 无线网卡 `#wifi_adapter`
- 无线扩展器 `#wifi_extender`

### 4. 路由器 (8个子类别)
- WiFi7路由器 `#wifi7wireless`
- WiFi6路由器 `#wifi6wireless`
- Mesh路由器 `#meshwireless`
- 1900M路由器 `#1900mwireless`
- wifi4无线 `#11nwireless`
- 其它规格 `#otherspec`
- 无线扩展 `#wirelessextension`
- 有线路由器 `#cablerouter`

### 5. 安防监控 (4个子类别)
- 网络摄像机 `#ipcamera`
- 网络硬盘录像机 `#nvr`
- 监控套装 `#camerakit`
- 监控配件 `#cameraaccessory`

### 6. 网卡 (6个子类别)
- 150M无线网卡 `#card150mwireless`
- 300M无线网卡 `#card300mwireless`
- 双频无线网卡 `#carddualbandwireless`
- WiFi6网卡 `#wifi6network`
- WiFi7网卡 `#wifi7network`
- USB有线网卡 `#usblan`

### 7. 其它产品 (6个子类别)
- 光模块 `#opticaltransceiver`
- ADSL `#adsl`
- 光通信 `#optical`
- 便携无线 `#portablewireless`
- 电力线 `#plc`
- 其他 `#other`

## 安装依赖

```bash
pip install -r requirements.txt
```

### 必需依赖
- selenium >= 4.15.0
- beautifulsoup4 >= 4.12.0
- pandas >= 2.0.0
- openpyxl >= 3.1.0
- requests >= 2.31.0
- webdriver-manager >= 4.0.0 (可选，自动管理ChromeDriver)

### 浏览器要求
- Google Chrome 浏览器
- 或 Chromium 浏览器

## 使用方法

### 1. 配置要抓取的产品类型

编辑 `config.ini` 文件：

```ini
[products]
types = 交换机
```

支持多个类型，用逗号分隔：
```ini
[products]
types = 交换机,路由器,网卡
```

### 2. 运行爬虫

```bash
python mercury_crawler_selenium.py
```

### 3. 查看结果

生成的Excel文件格式：`水星产品_类别_年月日时分秒.xlsx`

例如：`水星产品_交换机_20260308120000.xlsx`

## 配置文件说明

### config.ini 完整示例

```ini
[products]
; 要抓取的产品类型，多个类型用逗号分隔
types = 交换机

[settings]
; 是否使用无头模式（不显示浏览器窗口）
headless = true
; 页面加载等待时间（秒）
page_load_timeout = 30
; 元素等待时间（秒）
implicit_wait = 10
; 请求间隔（秒）
request_delay = 2

[output]
; Excel文件名前缀
filename_prefix = 水星产品
; 输出目录（留空表示当前目录）
output_dir =
```

## 输出字段说明

| 字段 | 说明 |
|------|------|
| 型号 | 产品型号 |
| 产品描述 | 产品简短描述 |
| 产品大类 | 主类别（如：交换机） |
| 产品细类 | 子类别（如：千兆交换机） |
| 详情页链接 | 产品详情页URL |
| 参数页链接 | 产品规格参数页URL |
| 规格参数 | 各规格项（动态列） |
| 爬取状态 | 成功/失败 |
| 爬取时间 | 抓取时间戳 |

## 常见问题

### 1. ChromeDriver未找到
**解决方案：**
```bash
pip install webdriver-manager
```
程序会自动下载和管理ChromeDriver。

### 2. 浏览器初始化失败
**检查：**
- 是否安装了Google Chrome
- Chrome版本是否与ChromeDriver匹配
- 尝试设置 `headless = false` 查看错误信息

### 3. 抓取结果为空
**可能原因：**
- 页面结构变化
- 网络连接问题
- 网站反爬虫机制

**解决方案：**
- 增加 `request_delay` 值
- 检查网站是否可访问
- 查看浏览器窗口中的实际页面

### 4. 中文乱码
确保文件使用UTF-8编码，Python文件开头有：
```python
# -*- coding: utf-8 -*-
```

## 技术说明

### 动态页面处理
使用Selenium WebDriver模拟浏览器行为：
1. 访问产品类别页面
2. 点击子类别Tab（通过锚点定位）
3. 等待JavaScript渲染内容
4. 解析产品列表
5. 获取产品规格参数

### 数据去重
- 同一产品在不同子类别中只保留一条记录
- 产品细类字段会合并所有所属子类别

## 更新日志

### v2.0 (2024-03-08)
- ✅ 支持全部7个产品类别
- ✅ 新增53个子类别配置
- ✅ 优化动态页面抓取逻辑
- ✅ 添加JavaScript点击备选方案
- ✅ 完善错误处理和日志输出

## 免责声明

本工具仅供学习研究使用，请遵守：
- 水星官网的使用条款
- 相关法律法规
- 合理控制爬取频率，避免对服务器造成压力

## 作者

Cline Assistant

## 许可证

MIT License