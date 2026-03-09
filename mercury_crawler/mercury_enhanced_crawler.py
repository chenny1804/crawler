#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
水星官网增强版爬虫 - 支持INI配置和Selenium浏览器
作者: Cline
创建时间: 2026-03-07

功能特性:
- 支持INI配置文件指定产品类型
- 使用Selenium浏览器模拟访问
- 支持单次抓取单个或多个产品类型
- 自动处理动态加载页面
- 生成带时间戳的Excel文件
"""

import os
import sys
import time
import re
import configparser
from datetime import datetime
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, WebDriverException

# 尝试导入webdriver_manager
try:
    from webdriver_manager.chrome import ChromeDriverManager
    USE_WEBDRIVER_MANAGER = True
except ImportError:
    USE_WEBDRIVER_MANAGER = False
    print("提示: 安装 webdriver-manager 可自动管理ChromeDriver")
    print("  pip install webdriver-manager")


class MercuryEnhancedCrawler:
    """水星官网增强版爬虫"""
    
    # 产品类型URL映射
    PRODUCT_TYPE_URLS = {
        '交换机': 'https://www.mercurycom.com.cn/product-list-3.html',
        '企业无线': 'https://www.mercurycom.com.cn/product-list-4.html',
        '家用无线': 'https://www.mercurycom.com.cn/product-list-2.html',
        '路由器': 'https://www.mercurycom.com.cn/product-list-1.html',
        '安防监控': 'https://www.mercurycom.com.cn/product-list-5.html',
        '网卡': 'https://www.mercurycom.com.cn/product-list-6.html',
    }
    
    # 交换机子类别（用于详细分类）
    SWITCH_SUBCATEGORIES = {
        '100m': '百兆交换机',
        '1000m': '千兆交换机',
        'netmanage': '网管交换机',
        'POEchange': 'POE交换机',
        'mcu': 'MCU POE交换机',
        'supervisory': '安防监控专用交换机',
        'switch_2.5g': '2.5G交换机',
        'industryswitch': '工业交换机'
    }
    
    def __init__(self, config_file='config.ini'):
        """初始化爬虫"""
        self.config = self._load_config(config_file)
        self.driver = None
        self.all_products = []
        self.base_url = "https://www.mercurycom.com.cn"
        
    def _load_config(self, config_file):
        """加载INI配置文件"""
        config = configparser.ConfigParser()
        
        if not os.path.exists(config_file):
            print(f"配置文件 {config_file} 不存在，使用默认配置")
            # 创建默认配置
            config['products'] = {'types': '交换机'}
            config['settings'] = {
                'headless': 'false',
                'page_load_timeout': '30',
                'implicit_wait': '10',
                'request_delay': '2'
            }
            config['output'] = {
                'filename_prefix': '水星产品',
                'output_dir': ''
            }
            # 保存默认配置
            with open(config_file, 'w', encoding='utf-8') as f:
                config.write(f)
            print(f"已创建默认配置文件: {config_file}")
        else:
            config.read(config_file, encoding='utf-8')
            
        return config
    
    def _init_browser(self):
        """初始化浏览器"""
        print("正在初始化浏览器...")
        print("  注意: 首次运行可能需要下载ChromeDriver，请耐心等待...")
        
        chrome_options = Options()
        
        # 根据配置设置是否无头模式
        if self.config.getboolean('settings', 'headless', fallback=False):
            chrome_options.add_argument('--headless')
            print("  使用无头模式（不显示浏览器窗口）")
        
        # 基本设置
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        # 禁用图片加载以提高速度
        prefs = {
            'profile.managed_default_content_settings.images': 2,
            'permissions.default.stylesheet': 2
        }
        chrome_options.add_experimental_option('prefs', prefs)
        
        # 尝试多种方式初始化浏览器
        init_methods = []
        
        # 方法1: 使用webdriver_manager（如果可用）
        if USE_WEBDRIVER_MANAGER:
            init_methods.append(("webdriver_manager", self._init_with_manager))
        
        # 方法2: 使用系统默认ChromeDriver
        init_methods.append(("系统ChromeDriver", self._init_with_system))
        
        # 方法3: 尝试常见路径
        init_methods.append(("常见路径", self._init_with_common_paths))
        
        for method_name, init_func in init_methods:
            try:
                print(f"  尝试使用 {method_name}...")
                self.driver = init_func(chrome_options)
                
                if self.driver:
                    # 设置超时
                    timeout = self.config.getint('settings', 'page_load_timeout', fallback=30)
                    self.driver.set_page_load_timeout(timeout)
                    
                    implicit_wait = self.config.getint('settings', 'implicit_wait', fallback=10)
                    self.driver.implicitly_wait(implicit_wait)
                    
                    print("  ✓ 浏览器初始化成功")
                    return True
                    
            except Exception as e:
                print(f"  ✗ {method_name} 失败: {str(e)[:100]}")
                continue
        
        # 所有方法都失败
        print("\n浏览器初始化失败!")
        print("请尝试以下解决方案:")
        print("1. 安装Chrome浏览器: https://www.google.com/chrome/")
        print("2. 安装webdriver-manager: pip install webdriver-manager")
        print("3. 手动下载ChromeDriver: https://chromedriver.chromium.org/downloads")
        print("4. 将ChromeDriver添加到系统PATH")
        return False
    
    def _init_with_manager(self, chrome_options):
        """使用webdriver_manager初始化"""
        service = Service(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=chrome_options)
    
    def _init_with_system(self, chrome_options):
        """使用系统默认ChromeDriver"""
        return webdriver.Chrome(options=chrome_options)
    
    def _init_with_common_paths(self, chrome_options):
        """尝试常见路径"""
        common_paths = [
            r'C:\Program Files\Google\Chrome\Application\chromedriver.exe',
            r'C:\Program Files (x86)\Google\Chrome\Application\chromedriver.exe',
            r'.\chromedriver.exe',
            r'.\chromedriver\chromedriver.exe',
        ]
        
        for path in common_paths:
            if os.path.exists(path):
                print(f"    找到ChromeDriver: {path}")
                service = Service(path)
                return webdriver.Chrome(service=service, options=chrome_options)
        
        raise FileNotFoundError("未在常见路径找到ChromeDriver")
    
    def _close_browser(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            print("浏览器已关闭")
    
    def _get_delay(self):
        """获取请求间隔"""
        return self.config.getfloat('settings', 'request_delay', fallback=2.0)
    
    def _get_product_types(self):
        """获取要抓取的产品类型列表"""
        types_str = self.config.get('products', 'types', fallback='交换机')
        types = [t.strip() for t in types_str.split(',')]
        return types
    
    def fetch_products_by_type(self, product_type):
        """根据产品类型抓取产品列表"""
        if product_type not in self.PRODUCT_TYPE_URLS:
            print(f"未知的产品类型: {product_type}")
            print(f"支持的产品类型: {', '.join(self.PRODUCT_TYPE_URLS.keys())}")
            return []
        
        url = self.PRODUCT_TYPE_URLS[product_type]
        print(f"\n正在抓取 {product_type} 产品...")
        print(f"URL: {url}")
        
        products = []
        
        try:
            # 访问页面
            self.driver.get(url)
            time.sleep(self._get_delay())
            
            # 等待页面加载完成
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
            except TimeoutException:
                print("页面加载超时，继续处理...")
            
            # 获取页面源码
            html = self.driver.page_source
            soup = BeautifulSoup(html, 'html.parser')
            
            # 解析产品列表
            product_items = soup.select('li')
            
            for item in product_items:
                a_tag = item.find('a', href=True)
                if not a_tag:
                    continue
                    
                href = a_tag.get('href', '')
                
                # 匹配产品链接格式
                if re.match(r'^/product-\d+-\d+\.html$', href):
                    # 提取型号
                    span = a_tag.find('span')
                    model = span.get_text(strip=True) if span else ''
                    
                    # 提取描述
                    p_tag = a_tag.find('p')
                    description = p_tag.get_text(strip=True) if p_tag else ''
                    
                    if model and description:
                        detail_url = urljoin(self.base_url, href)
                        spec_url = detail_url.replace('-1.html', '-0.html')
                        
                        product = {
                            '型号': model,
                            '产品描述': description,
                            '产品大类': product_type,
                            '产品细类': '',  # 将在后续步骤中填充
                            '详情页链接': detail_url,
                            '参数页链接': spec_url,
                            '规格参数': {},
                            '爬取状态': '待处理'
                        }
                        
                        # 检查是否已存在（去重）
                        existing = next((p for p in self.all_products if p['型号'] == model), None)
                        if existing:
                            # 更新产品大类
                            if product_type not in existing['产品大类']:
                                existing['产品大类'] = f"{existing['产品大类']}/{product_type}"
                        else:
                            products.append(product)
            
            print(f"  找到 {len(products)} 个新产品")
            
            # 对于交换机类型，进一步获取子类别信息
            if product_type == '交换机':
                self._enrich_switch_subcategory(products)
            
            return products
            
        except Exception as e:
            print(f"  抓取失败: {e}")
            return []
    
    def _enrich_switch_subcategory(self, products):
        """为交换机产品添加子类别信息"""
        print("  正在获取交换机子类别信息...")
        
        for subcat_key, subcat_name in self.SWITCH_SUBCATEGORIES.items():
            try:
                url = f"{self.base_url}/product-tip-{subcat_key}.html"
                self.driver.get(url)
                time.sleep(0.5)
                
                html = self.driver.page_source
                soup = BeautifulSoup(html, 'html.parser')
                
                for item in soup.select('li'):
                    a_tag = item.find('a', href=True)
                    if not a_tag:
                        continue
                    
                    span = a_tag.find('span')
                    if span:
                        model = span.get_text(strip=True)
                        # 查找匹配的产品
                        for product in products:
                            if product['型号'] == model:
                                if product['产品细类']:
                                    if subcat_name not in product['产品细类']:
                                        product['产品细类'] += f"/{subcat_name}"
                                else:
                                    product['产品细类'] = subcat_name
                                break
                                
            except Exception as e:
                print(f"    获取{subcat_name}信息失败: {e}")
    
    def fetch_product_specifications(self, product):
        """获取单个产品的规格参数"""
        try:
            self.driver.get(product['参数页链接'])
            time.sleep(0.5)
            
            html = self.driver.page_source
            soup = BeautifulSoup(html, 'html.parser')
            
            specs = {}
            
            # 查找规格表格
            spec_div = soup.find('div', class_='spe')
            if spec_div:
                table = spec_div.find('table')
                if table:
                    specs = self._parse_spec_table(table)
            
            # 备选方案
            if not specs:
                tables = soup.find_all('table')
                for table in tables:
                    text = table.get_text()
                    if any(kw in text for kw in ['网络标准', '端口', '规格']):
                        specs = self._parse_spec_table(table)
                        if specs:
                            break
            
            product['规格参数'] = specs
            product['爬取状态'] = '成功'
            return True
            
        except Exception as e:
            product['爬取状态'] = f'失败: {e}'
            return False
    
    def _parse_spec_table(self, table):
        """解析规格表格"""
        specs = {}
        for row in table.find_all('tr'):
            cols = row.find_all('td')
            if len(cols) >= 2:
                name = cols[0].get_text(strip=True)
                value = cols[1].get_text(strip=True)
                if name and value:
                    # 清理列名
                    clean_name = re.sub(r'[\\/*?:\[\]]', '_', name)
                    specs[clean_name] = value
        return specs
    
    def run(self):
        """运行爬虫"""
        print("="*60)
        print("水星官网增强版爬虫")
        print("="*60)
        
        # 获取配置的产品类型
        product_types = self._get_product_types()
        print(f"配置的产品类型: {', '.join(product_types)}")
        
        # 初始化浏览器
        if not self._init_browser():
            return None
        
        try:
            # 抓取所有配置类型的产品
            for product_type in product_types:
                products = self.fetch_products_by_type(product_type)
                self.all_products.extend(products)
                time.sleep(self._get_delay())
            
            # 去重
            seen = set()
            unique_products = []
            for p in self.all_products:
                if p['型号'] not in seen:
                    seen.add(p['型号'])
                    unique_products.append(p)
            self.all_products = unique_products
            
            print(f"\n总计获取: {len(self.all_products)} 个产品（已去重）")
            
            if not self.all_products:
                print("未获取到任何产品")
                return None
            
            # 获取规格参数
            print("\n正在获取产品规格参数...")
            for i, product in enumerate(self.all_products, 1):
                print(f"  [{i}/{len(self.all_products)}] {product['型号']}")
                self.fetch_product_specifications(product)
                time.sleep(0.3)
            
            # 保存到Excel
            filename = self._save_to_excel()
            
            # 显示摘要
            self._show_summary()
            
            return filename
            
        finally:
            self._close_browser()
    
    def _save_to_excel(self):
        """保存到Excel文件"""
        # 获取输出配置
        prefix = self.config.get('output', 'filename_prefix', fallback='水星产品')
        output_dir = self.config.get('output', 'output_dir', fallback='')
        
        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        filename = f"{prefix}_{timestamp}.xlsx"
        
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            filename = os.path.join(output_dir, filename)
        
        # 准备数据
        rows = []
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        for product in self.all_products:
            row = {
                '型号': product.get('型号', ''),
                '产品描述': product.get('产品描述', ''),
                '产品大类': product.get('产品大类', ''),
                '产品细类': product.get('产品细类', ''),
                '详情页链接': product.get('详情页链接', ''),
                '参数页链接': product.get('参数页链接', ''),
                '爬取状态': product.get('爬取状态', ''),
                '爬取时间': current_time
            }
            
            # 添加规格参数
            for key, value in product.get('规格参数', {}).items():
                clean_key = key[:50]  # 限制列名长度
                row[clean_key] = value
            
            rows.append(row)
        
        # 创建DataFrame并保存
        df = pd.DataFrame(rows)
        df.to_excel(filename, index=False)
        
        print(f"\n数据已保存: {filename}")
        print(f"统计: {len(df)} 行 × {len(df.columns)} 列")
        
        return filename
    
    def _show_summary(self):
        """显示摘要"""
        print("\n" + "="*60)
        print("爬取结果摘要")
        print("="*60)
        
        # 按大类统计
        from collections import Counter
        categories = [p['产品大类'] for p in self.all_products]
        cat_counts = Counter(categories)
        
        print(f"总计产品: {len(self.all_products)}")
        print("\n按产品大类统计:")
        for cat, count in sorted(cat_counts.items()):
            print(f"  {cat}: {count}个")
        
        # 按细类统计（仅交换机）
        switch_products = [p for p in self.all_products if '交换机' in p.get('产品细类', '')]
        if switch_products:
            print(f"\n交换机细类统计:")
            subcats = []
            for p in switch_products:
                subcats.extend(p.get('产品细类', '').split('/'))
            subcat_counts = Counter([s for s in subcats if s])
            for subcat, count in sorted(subcat_counts.items()):
                print(f"  {subcat}: {count}个")
        
        success = sum(1 for p in self.all_products if p['爬取状态'] == '成功')
        print(f"\n规格获取: {success}/{len(self.all_products)} 成功")


def main():
    """主函数"""
    # 检查命令行参数
    config_file = sys.argv[1] if len(sys.argv) > 1 else 'config.ini'
    
    crawler = MercuryEnhancedCrawler(config_file)
    
    try:
        excel_file = crawler.run()
        
        if excel_file:
            print(f"\n{'='*60}")
            print(f"完成! Excel文件: {excel_file}")
            print(f"{'='*60}")
            
            # 预览数据
            try:
                df = pd.read_excel(excel_file)
                print("\n数据预览（前3行）:")
                preview_cols = ['型号', '产品描述', '产品大类', '产品细类', '爬取状态']
                available_cols = [c for c in preview_cols if c in df.columns]
                print(df[available_cols].head(3).to_string())
            except Exception as e:
                print(f"预览数据失败: {e}")
        else:
            print("\n爬取失败")
            
    except KeyboardInterrupt:
        print("\n用户中断")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()