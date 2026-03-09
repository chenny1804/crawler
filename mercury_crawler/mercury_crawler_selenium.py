#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
水星官网爬虫 - Selenium版本（处理动态加载页面）
适用于企业无线等需要JavaScript渲染的页面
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
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException

try:
    from webdriver_manager.chrome import ChromeDriverManager
    USE_WEBDRIVER_MANAGER = True
except ImportError:
    USE_WEBDRIVER_MANAGER = False


class MercuryCrawlerSelenium:
    """水星官网爬虫 - Selenium版本"""
    
    # 产品类别配置
    # 注意: 所有类别都使用动态加载，因为水星官网大部分页面都是JavaScript渲染
    PRODUCT_CATEGORIES = {
        '交换机': {
            'url': 'https://www.mercurycom.com.cn/product-list-3.html',
            'dynamic': True,  # 动态页面
            'subcategories': {
                '百兆交换机': '#100m',
                '千兆交换机': '#1000m',
                '网管交换机': '#netmanage',
                'POE交换机': '#POEchange',
                'MCU POE交换机': '#mcu',
                '安防监控专用交换机': '#supervisory',
                '2.5G交换机': '#switch_2.5g',
                '工业交换机': '#industryswitch',
            }
        },
        '企业无线': {
            'url': 'https://www.mercurycom.com.cn/product-list-5.html',
            'dynamic': True,
            'subcategories': {
                '企业路由器': '#wirelessroute',
                '吸顶AP': '#wirelessAP2',
                '面板AP': '#wirelessAP',
                '室外AP': '#wirelessAP3',
                '无线控制器': '#wirelessAC',
                '无线网桥': '#wirelessbridge',
            }
        },
        '家用无线': {
            'url': 'https://www.mercurycom.com.cn/product-list-2.html',
            'dynamic': True,
            'subcategories': {
                'WiFi7': '#wifi7',
                'WiFi6': '#wifi6',
                'WiFi5': '#wifi5',
                'Mesh': '#mesh',
                '1900M': '#1900m',
                '百兆无线': '#100m',
                '4G无线路由': '#4g',
                '无线网卡': '#wifi_adapter',
                '无线扩展器': '#wifi_extender',
            }
        },
        '路由器': {
            'url': 'https://www.mercurycom.com.cn/product-list-1.html',
            'dynamic': True,
            'subcategories': {
                'WiFi7路由器': '#wifi7wireless',
                'WiFi6路由器': '#wifi6wireless', 
                'Mesh路由器': '#meshwireless',
                '1900M路由器': '#1900mwireless',
                'wifi4无线': '#11nwireless',
                '其它规格': '#otherspec',
                '无线扩展': '#wirelessextension',
                '有线路由器': '#cablerouter',
            }
        },
        '安防监控': {
            'url': 'https://www.mercurycom.com.cn/product-list-5.html',
            'dynamic': True,
            'subcategories': {
                '网络摄像机': '#ipcamera',
                '网络硬盘录像机': '#nvr',
                '监控套装': '#camerakit',
                '监控配件': '#cameraaccessory',
            }
        },
        '网卡': {
            'url': 'https://www.mercurycom.com.cn/product-list-2.html',
            'dynamic': True,
            'subcategories': {
                '150M无线网卡': '#card150mwireless',
                '300M无线网卡': '#card300mwireless',
                '双频无线网卡': '#carddualbandwireless',
                'WiFi6网卡': '#wifi6network',
                'WiFi7网卡': '#wifi7network',
                'USB有线网卡': '#usblan',
            }
        },
        '其它产品': {
            'url': 'https://www.mercurycom.com.cn/product-list-7.html',
            'dynamic': True,
            'subcategories': {
                '光模块': '#opticaltransceiver',
                'ADSL': '#adsl',
                '光通信': '#optical',
                '便携无线': '#portablewireless',
                '电力线': '#plc',
                '其他': '#other',
            }
        },
    }
    
    def __init__(self, config_file='config.ini'):
        self.config = self._load_config(config_file)
        self.all_products = []
        self.base_url = "https://www.mercurycom.com.cn"
        self.driver = None
        
    def _load_config(self, config_file):
        config = configparser.ConfigParser()
        if not os.path.exists(config_file):
            config['products'] = {'types': '交换机'}
            config['settings'] = {'headless': 'true', 'request_delay': '2'}
            config['output'] = {'filename_prefix': '水星产品', 'output_dir': ''}
            with open(config_file, 'w', encoding='utf-8') as f:
                config.write(f)
        else:
            config.read(config_file, encoding='utf-8')
        return config
    
    def _init_browser(self):
        """初始化浏览器"""
        print("初始化浏览器...")
        print("  注意: 首次运行可能需要下载ChromeDriver，请耐心等待...")
        
        chrome_options = Options()
        
        if self.config.getboolean('settings', 'headless', fallback=True):
            chrome_options.add_argument('--headless')
            print("  使用无头模式")
        
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        # 禁用图片
        prefs = {'profile.managed_default_content_settings.images': 2}
        chrome_options.add_experimental_option('prefs', prefs)
        
        # 尝试多种方式初始化
        init_methods = []
        
        if USE_WEBDRIVER_MANAGER:
            init_methods.append(("webdriver_manager", self._init_with_manager))
        
        init_methods.append(("系统ChromeDriver", self._init_with_system))
        init_methods.append(("常见路径", self._init_with_common_paths))
        
        for method_name, init_func in init_methods:
            try:
                print(f"  尝试使用 {method_name}...")
                self.driver = init_func(chrome_options)
                
                if self.driver:
                    self.driver.set_page_load_timeout(30)
                    self.driver.implicitly_wait(10)
                    print("  ✓ 浏览器初始化成功")
                    return True
            except Exception as e:
                print(f"  ✗ {method_name} 失败: {str(e)[:100]}")
                continue
        
        print("\n浏览器初始化失败!")
        print("请尝试以下解决方案:")
        print("1. 安装Chrome浏览器")
        print("2. 安装webdriver-manager: pip install webdriver-manager")
        print("3. 手动下载ChromeDriver并添加到PATH")
        return False
    
    def _find_chrome_binary(self):
        """查找Chrome浏览器可执行文件"""
        chrome_paths = [
            r'C:\Program Files\Google\Chrome\Application\chrome.exe',
            r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
            r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe',
            r'%USERPROFILE%\AppData\Local\Google\Chrome\Application\chrome.exe',
        ]
        
        for path in chrome_paths:
            expanded_path = os.path.expandvars(path)
            if os.path.exists(expanded_path):
                return expanded_path
        
        # 尝试从环境变量查找
        import shutil
        chrome_path = shutil.which('chrome') or shutil.which('google-chrome')
        if chrome_path:
            return chrome_path
            
        return None
    
    def _init_with_manager(self, chrome_options):
        """使用webdriver_manager初始化"""
        from webdriver_manager.core.os_manager import ChromeType
        
        # 查找Chrome二进制文件
        chrome_binary = self._find_chrome_binary()
        if chrome_binary:
            print(f"    找到Chrome: {chrome_binary}")
            chrome_options.binary_location = chrome_binary
        
        try:
            service = Service(ChromeDriverManager().install())
            return webdriver.Chrome(service=service, options=chrome_options)
        except Exception as e:
            # 尝试使用Chromium
            print(f"    尝试使用Chromium...")
            service = Service(ChromeDriverManager(chrome_type=ChromeType.CHROMIUM).install())
            return webdriver.Chrome(service=service, options=chrome_options)
    
    def _init_with_system(self, chrome_options):
        """使用系统默认ChromeDriver"""
        chrome_binary = self._find_chrome_binary()
        if chrome_binary:
            print(f"    找到Chrome: {chrome_binary}")
            chrome_options.binary_location = chrome_binary
        else:
            print("    警告: 未找到Chrome，尝试系统默认...")
        return webdriver.Chrome(options=chrome_options)
    
    def _init_with_common_paths(self, chrome_options):
        """尝试常见路径"""
        # 先查找Chrome浏览器
        chrome_binary = self._find_chrome_binary()
        if chrome_binary:
            print(f"    找到Chrome: {chrome_binary}")
            chrome_options.binary_location = chrome_binary
        
        # 再查找ChromeDriver
        common_paths = [
            r'C:\Program Files\Google\Chrome\Application\chromedriver.exe',
            r'C:\Program Files (x86)\Google\Chrome\Application\chromedriver.exe',
            r'%LOCALAPPDATA%\Google\Chrome\Application\chromedriver.exe',
            r'.\chromedriver.exe',
            r'.\chromedriver\chromedriver.exe',
        ]
        
        for path in common_paths:
            expanded_path = os.path.expandvars(path)
            if os.path.exists(expanded_path):
                print(f"    找到ChromeDriver: {expanded_path}")
                service = Service(expanded_path)
                return webdriver.Chrome(service=service, options=chrome_options)
        
        raise FileNotFoundError("未在常见路径找到ChromeDriver")
    
    def _close_browser(self):
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    def _get_delay(self):
        return self.config.getfloat('settings', 'request_delay', fallback=2.0)
    
    def _get_product_types(self):
        types_str = self.config.get('products', 'types', fallback='交换机')
        return [t.strip() for t in types_str.split(',')]
    
    def fetch_products_static(self, url, category_name, subcategory_name=''):
        """使用requests抓取静态页面"""
        import requests
        products = []
        try:
            response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, 'html.parser')
            return self._parse_products(soup, category_name, subcategory_name)
        except Exception as e:
            print(f"  抓取失败: {e}")
            return []
    
    def fetch_products_dynamic(self, url, anchor='', category_name='', subcategory_name=''):
        """使用Selenium抓取动态页面"""
        products = []
        try:
            # 先访问基础页面
            print(f"    访问: {url}")
            self.driver.get(url)
            time.sleep(2)
            
            # 如果有锚点，点击对应的tab
            if anchor:
                try:
                    # 在 product-list-nav 容器内查找tab
                    # 选择器: #main > div.product-list-nav > div.global-container > div
                    nav_container = self.driver.find_element(By.CSS_SELECTOR, '#main > div.product-list-nav > div.global-container > div')
                    if nav_container:
                        # 在容器内查找对应锚点的tab
                        tab = nav_container.find_element(By.CSS_SELECTOR, f"a[href='{anchor}']")
                        if tab:
                            print(f"    点击tab: {anchor} ({subcategory_name})")
                            tab.click()
                            time.sleep(2)  # 等待内容加载
                    else:
                        # 如果找不到容器，尝试全局查找
                        tab = self.driver.find_element(By.CSS_SELECTOR, f"a[href='{anchor}']")
                        if tab:
                            print(f"    点击tab: {anchor} ({subcategory_name})")
                            tab.click()
                            time.sleep(2)
                except Exception as e:
                    print(f"    点击tab失败: {e}")
                    # 尝试JavaScript点击
                    try:
                        tab = self.driver.find_element(By.CSS_SELECTOR, f"a[href='{anchor}']")
                        self.driver.execute_script("arguments[0].click();", tab)
                        print(f"    使用JS点击tab: {anchor}")
                        time.sleep(2)
                    except Exception as e2:
                        print(f"    JS点击也失败: {e2}")
            
            # 获取页面源码
            html = self.driver.page_source
            soup = BeautifulSoup(html, 'html.parser')
            return self._parse_products(soup, category_name, subcategory_name)
        except Exception as e:
            print(f"  抓取失败: {e}")
            return []
    
    def _parse_products(self, soup, category_name, subcategory_name=''):
        """解析产品列表"""
        products = []
        for item in soup.select('li'):
            a_tag = item.find('a', href=True)
            if not a_tag:
                continue
                
            href = a_tag.get('href', '')
            if re.match(r'^/product-\d+-\d+\.html$', href):
                span = a_tag.find('span')
                p_tag = a_tag.find('p')
                
                if span and p_tag:
                    model = span.get_text(strip=True)
                    desc = p_tag.get_text(strip=True)
                    
                    if model:
                        detail_url = urljoin(self.base_url, href)
                        spec_url = detail_url.replace('-1.html', '-0.html')
                        
                        existing = next((p for p in self.all_products if p['型号'] == model), None)
                        if existing:
                            if category_name not in existing['产品大类']:
                                existing['产品大类'] += f"/{category_name}"
                            if subcategory_name and subcategory_name not in existing['产品细类']:
                                existing['产品细类'] = f"{existing['产品细类']}/{subcategory_name}" if existing['产品细类'] else subcategory_name
                        else:
                            products.append({
                                '型号': model, '产品描述': desc,
                                '产品大类': category_name, '产品细类': subcategory_name,
                                '详情页链接': detail_url, '参数页链接': spec_url,
                                '规格参数': {}, '爬取状态': '待处理'
                            })
        return products
    
    def fetch_category(self, name, info):
        """抓取产品类别"""
        print(f"\n{'='*60}\n抓取: {name}\n{'='*60}")
        all_products = []
        
        is_dynamic = info.get('dynamic', False)
        url = info['url']
        subs = info.get('subcategories', {})
        
        if is_dynamic and self.driver:
            # 动态页面使用Selenium
            print(f"\n[动态页面] {url}")
            main = self.fetch_products_dynamic(url, '', name)
            print(f"  主类别找到 {len(main)} 个")
            all_products.extend(main)
            
            # 抓取子类别
            if subs:
                print(f"\n[子类别] 共 {len(subs)} 个")
                for i, (sub_name, anchor) in enumerate(subs.items(), 1):
                    print(f"\n  [{i}/{len(subs)}] {sub_name}")
                    sub_products = self.fetch_products_dynamic(url, anchor, name, sub_name)
                    print(f"    找到 {len(sub_products)} 个")
                    all_products.extend(sub_products)
        else:
            # 静态页面使用requests
            print(f"\n[静态页面] {url}")
            main = self.fetch_products_static(url, name)
            print(f"  主类别找到 {len(main)} 个")
            all_products.extend(main)
            
            # 抓取子类别
            if subs:
                print(f"\n[子类别] 共 {len(subs)} 个")
                for i, (sub_name, sub_url) in enumerate(subs.items(), 1):
                    print(f"\n  [{i}/{len(subs)}] {sub_name}")
                    sub_products = self.fetch_products_static(sub_url, name, sub_name)
                    print(f"    找到 {len(sub_products)} 个")
                    all_products.extend(sub_products)
        
        # 去重
        seen = set()
        unique = [p for p in all_products if not (p['型号'] in seen or seen.add(p['型号']))]
        print(f"\n类别总计: {len(unique)} 个（已去重）")
        return unique
    
    def fetch_specs(self, product):
        """获取规格参数"""
        import requests
        try:
            response = requests.get(product['参数页链接'], headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, 'html.parser')
            
            specs = {}
            spec_div = soup.find('div', class_='spe')
            if spec_div and spec_div.find('table'):
                specs = self._parse_table(spec_div.find('table'))
            
            if not specs:
                for table in soup.find_all('table'):
                    if any(kw in table.get_text() for kw in ['网络标准', '端口', '规格']):
                        specs = self._parse_table(table)
                        if specs:
                            break
            
            product['规格参数'] = specs
            product['爬取状态'] = '成功'
            return True
        except Exception as e:
            product['爬取状态'] = f'失败: {e}'
            return False
    
    def _parse_table(self, table):
        """解析规格表格"""
        specs = {}
        for row in table.find_all('tr'):
            cols = row.find_all('td')
            if len(cols) >= 2:
                name = cols[0].get_text(strip=True)
                value = cols[1].get_text(strip=True)
                if name and value:
                    specs[re.sub(r'[\\/*?:\[\]]', '_', name)] = value
        return specs
    
    def run(self):
        """运行爬虫"""
        print("="*60)
        print("水星官网爬虫 - Selenium版本")
        print("="*60)
        
        types = self._get_product_types()
        print(f"产品类型: {', '.join(types)}")
        
        # 检查是否需要浏览器
        need_browser = any(self.PRODUCT_CATEGORIES.get(t, {}).get('dynamic', False) for t in types if t in self.PRODUCT_CATEGORIES)
        
        if need_browser:
            if not self._init_browser():
                print("浏览器初始化失败，退出")
                return None
        
        try:
            # 抓取每个类型
            for t in types:
                if t in self.PRODUCT_CATEGORIES:
                    products = self.fetch_category(t, self.PRODUCT_CATEGORIES[t])
                    self.all_products.extend(products)
            
            # 去重
            seen = set()
            self.all_products = [p for p in self.all_products if not (p['型号'] in seen or seen.add(p['型号']))]
            
            print(f"\n{'='*60}")
            print(f"总计: {len(self.all_products)} 个产品")
            print(f"{'='*60}")
            
            if not self.all_products:
                return None
            
            # 获取规格
            print("\n获取规格...")
            for i, p in enumerate(self.all_products, 1):
                print(f"  [{i}/{len(self.all_products)}] {p['型号']}")
                self.fetch_specs(p)
                time.sleep(0.3)
            
            return self._save()
            
        finally:
            self._close_browser()
    
    def _save(self):
        """保存到Excel"""
        prefix = self.config.get('output', 'filename_prefix', fallback='水星产品')
        
        # 获取产品类型用于文件名
        types = self._get_product_types()
        types_str = '_'.join(types) if len(types) <= 2 else f"{types[0]}等{len(types)}类"
        
        filename = f"{prefix}_{types_str}_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
        
        rows = []
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        for p in self.all_products:
            row = {
                '型号': p.get('型号', ''), '产品描述': p.get('产品描述', ''),
                '产品大类': p.get('产品大类', ''), '产品细类': p.get('产品细类', ''),
                '详情页链接': p.get('详情页链接', ''), '参数页链接': p.get('参数页链接', ''),
                '爬取状态': p.get('爬取状态', ''), '爬取时间': now
            }
            for k, v in p.get('规格参数', {}).items():
                row[k[:50]] = v
            rows.append(row)
        
        df = pd.DataFrame(rows)
        df.to_excel(filename, index=False)
        
        print(f"\n已保存: {filename}")
        print(f"统计: {len(df)} 行 × {len(df.columns)} 列")
        
        # 摘要
        from collections import Counter
        print("\n摘要:")
        for cat, cnt in sorted(Counter([p['产品大类'] for p in self.all_products]).items()):
            print(f"  {cat}: {cnt}个")
        
        subcats = []
        for p in self.all_products:
            if p.get('产品细类'):
                subcats.extend(p['产品细类'].split('/'))
        if subcats:
            print("  子类别:")
            for sub, cnt in sorted(Counter([s for s in subcats if s]).items()):
                print(f"    {sub}: {cnt}个")
        
        success = sum(1 for p in self.all_products if p['爬取状态'] == '成功')
        print(f"\n规格: {success}/{len(self.all_products)} 成功")
        
        return filename


def main():
    config_file = sys.argv[1] if len(sys.argv) > 1 else 'config.ini'
    crawler = MercuryCrawlerSelenium(config_file)
    
    try:
        filename = crawler.run()
        print(f"\n完成: {filename}" if filename else "失败")
    except KeyboardInterrupt:
        print("\n中断")
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()