#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cudy官网交换机爬虫
支持动态加载页面和分页爬取
"""

import os
import sys
import time
import re
import configparser
from datetime import datetime
from urllib.parse import urljoin, urlparse

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

import pandas as pd
import requests
from bs4 import BeautifulSoup


class CudyCrawler:
    """Cudy官网爬虫"""
    
    # Cudy网站基础URL
    BASE_URL = "https://www.cudy.com"
    
    # 产品类别映射
    PRODUCT_CATEGORIES = {
        'Business WiFi': {
            'url': 'https://www.cudy.com/collections/business-wifi',
            'type': 'Business WiFi'
        },
        'Switching': {
            'url': 'https://www.cudy.com/collections/all-switches',
            'type': 'Switching',
            'subcategories': {
                'PoE Switch': 'PoE Switch',
                'Unmanaged Switch': 'Unmanaged Switch',
                'Managed Switch': 'Managed Switch',
                'Non-PoE Switch': 'Non-PoE Switch'
            }
        },
        'Router': {
            'url': 'https://www.cudy.com/collections/wired-routers',
            'type': 'Router'
        },
        'Accessories': {
            'url': 'https://www.cudy.com/collections/accessories',
            'type': 'Accessories'
        }
    }
    
    def __init__(self, config_file='config.ini'):
        self.config = self._load_config(config_file)
        self.all_products = []
        self.driver = None
        self.wait = None
        
    def _load_config(self, config_file):
        """加载配置文件"""
        config = configparser.ConfigParser()
        if not os.path.exists(config_file):
            config['products'] = {
                'categories': 'Switching',
                'switch_types': 'PoE Switch,Unmanaged Switch,Managed Switch,Non-PoE Switch'
            }
            config['settings'] = {
                'headless': 'false',
                'page_load_timeout': '30',
                'implicit_wait': '10',
                'request_delay': '2',
                'max_pages': '50'
            }
            config['output'] = {
                'filename_prefix': 'Cudy产品',
                'output_dir': ''
            }
            with open(config_file, 'w', encoding='utf-8') as f:
                config.write(f)
        else:
            config.read(config_file, encoding='utf-8')
        return config
    
    def _init_driver(self):
        """初始化Selenium WebDriver"""
        chrome_options = Options()
        
        # 是否使用无头模式
        if self.config.getboolean('settings', 'headless', fallback=False):
            chrome_options.add_argument('--headless')
        
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        # 尝试使用webdriver-manager自动管理ChromeDriver
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
        except Exception as e:
            print(f"使用webdriver-manager失败: {e}")
            print("尝试直接使用Chrome...")
            self.driver = webdriver.Chrome(options=chrome_options)
        
        # 设置隐式等待时间
        wait_time = self.config.getint('settings', 'implicit_wait', fallback=10)
        self.driver.implicitly_wait(wait_time)
        self.wait = WebDriverWait(self.driver, wait_time)
        
        # 设置页面加载超时
        page_load_timeout = self.config.getint('settings', 'page_load_timeout', fallback=30)
        self.driver.set_page_load_timeout(page_load_timeout)
        
        print("WebDriver初始化成功")
    
    def _close_driver(self):
        """关闭WebDriver"""
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    def _get_delay(self):
        """获取请求延迟时间"""
        return self.config.getfloat('settings', 'request_delay', fallback=2.0)
    
    def _get_max_pages(self):
        """获取最大分页数"""
        return self.config.getint('settings', 'max_pages', fallback=50)
    
    def _get_categories(self):
        """获取要抓取的类别"""
        categories_str = self.config.get('products', 'categories', fallback='Switching')
        return [c.strip() for c in categories_str.split(',')]
    
    def _get_switch_types(self):
        """获取要抓取的交换机类型"""
        types_str = self.config.get('products', 'switch_types', fallback='PoE Switch,Unmanaged Switch,Managed Switch,Non-PoE Switch')
        return [t.strip() for t in types_str.split(',')]
    
    def _normalize_url(self, url):
        """规范化URL"""
        if not url:
            return ''
        if url.startswith('//'):
            return 'https:' + url
        if url.startswith('/'):
            return urljoin(self.BASE_URL, url)
        if not url.startswith('http'):
            return urljoin(self.BASE_URL, '/' + url)
        return url
    
    def _extract_product_info_from_card(self, card_element):
        """从产品卡片元素提取产品信息"""
        try:
            # 查找产品标题
            title_elem = card_element.find_element(By.CSS_SELECTOR, 
                'a.product-card__title, h2.product-card__title, .product-title, a[href*="/products/"]')
            
            product_name = title_elem.text.strip()
            product_url = title_elem.get_attribute('href')
            
            if not product_name or not product_url:
                return None
            
            # 查找产品型号（可能在标题中）
            model = product_name
            
            # 查找价格
            price = ''
            try:
                price_elem = card_element.find_element(By.CSS_SELECTOR, 
                    '.price, .product-card__price, .money')
                price = price_elem.text.strip()
            except:
                pass
            
            # 查找描述
            description = ''
            try:
                desc_elem = card_element.find_element(By.CSS_SELECTOR, 
                    '.product-card__description, .product-description')
                description = desc_elem.text.strip()
            except:
                pass
            
            # 查找图片
            image_url = ''
            try:
                img_elem = card_element.find_element(By.CSS_SELECTOR, 
                    'img.product-card__image, img[src*="products"]')
                image_url = img_elem.get_attribute('src') or img_elem.get_attribute('data-src')
            except:
                pass
            
            return {
                '型号': model,
                '产品名称': product_name,
                '产品URL': self._normalize_url(product_url),
                '价格': price,
                '描述': description,
                '图片URL': self._normalize_url(image_url),
                '爬取状态': '待处理'
            }
            
        except Exception as e:
            print(f"提取产品信息失败: {e}")
            return None
    
    def _get_page_products(self, url, category, subcategory=''):
        """获取单个页面的产品列表"""
        print(f"  访问页面: {url}")
        
        try:
            self.driver.get(url)
            time.sleep(self._get_delay() * 2)  # 等待页面加载
            
            # 滚动页面以加载动态内容
            self._scroll_page()
            
            products = []
            
            # 查找产品卡片
            product_cards = self.driver.find_elements(By.CSS_SELECTOR,
                'div.product-card, article.product, li.product, div.product-item')
            
            print(f"  找到 {len(product_cards)} 个产品卡片")
            
            for i, card in enumerate(product_cards):
                try:
                    product_info = self._extract_product_info_from_card(card)
                    if product_info:
                        # 添加类别信息
                        product_info['产品大类'] = category
                        product_info['产品细类'] = subcategory
                        products.append(product_info)
                        
                        if len(products) % 10 == 0:
                            print(f"    已提取 {len(products)} 个产品")
                except Exception as e:
                    print(f"    处理第 {i+1} 个产品卡片失败: {e}")
                    continue
            
            return products
            
        except Exception as e:
            print(f"  获取页面失败: {e}")
            return []
    
    def _scroll_page(self):
        """滚动页面以加载动态内容"""
        try:
            # 获取页面高度
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            
            for _ in range(3):  # 最多滚动3次
                # 滚动到底部
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)  # 等待加载
                
                # 计算新的高度
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
                
        except Exception as e:
            print(f"滚动页面失败: {e}")
    
    def _has_next_page(self):
        """检查是否有下一页"""
        try:
            # 查找下一页按钮
            next_buttons = self.driver.find_elements(By.CSS_SELECTOR,
                'a[rel="next"], a[aria-label*="Next"], a:contains("Next")')
            
            for btn in next_buttons:
                if btn.is_displayed() and btn.is_enabled():
                    return btn.get_attribute('href')
            
            # 查找分页链接
            pagination_links = self.driver.find_elements(By.CSS_SELECTOR,
                'ul.pagination a, nav.pagination a, .pagination a')
            
            current_page = None
            next_page_url = None
            
            for link in pagination_links:
                text = link.text.strip()
                href = link.get_attribute('href')
                
                if text.isdigit():
                    if current_page and int(text) == current_page + 1:
                        next_page_url = href
                        break
                    
                    # 检查是否有当前页标记
                    try:
                        parent = link.find_element(By.XPATH, '..')
                        if 'active' in parent.get_attribute('class') or 'current' in parent.get_attribute('class'):
                            current_page = int(text)
                    except:
                        pass
            
            return next_page_url
            
        except Exception as e:
            print(f"检查分页失败: {e}")
            return None
    
    def _fetch_category_products(self, category_name, category_info):
        """抓取指定类别的所有产品（含分页）"""
        print(f"\n{'='*60}")
        print(f"抓取类别: {category_name}")
        print(f"{'='*60}")
        
        all_products = []
        base_url = category_info.get('url', '')
        
        if not base_url:
            print(f"类别 {category_name} 没有URL，跳过")
            return []
        
        # 处理主类别
        current_url = base_url
        page_num = 1
        max_pages = self._get_max_pages()
        
        while current_url and page_num <= max_pages:
            print(f"\n[第 {page_num} 页] {current_url}")
            
            page_products = self._get_page_products(current_url, category_name)
            print(f"  本页找到 {len(page_products)} 个产品")
            
            all_products.extend(page_products)
            
            # 检查是否有下一页
            next_page_url = self._has_next_page()
            if not next_page_url:
                break
            
            # 如果下一页URL与当前页相同，则停止
            if next_page_url == current_url:
                break
                
            current_url = next_page_url
            page_num += 1
            
            # 延迟以避免被封
            time.sleep(self._get_delay())
        
        # 去重
        seen = set()
        unique_products = []
        for p in all_products:
            product_url = p.get('产品URL', '')
            model = p.get('型号', '')
            key = f"{product_url}_{model}"
            
            if key not in seen:
                seen.add(key)
                unique_products.append(p)
        
        print(f"\n类别总计: {len(unique_products)} 个产品（已去重）")
        return unique_products
    
    def _fetch_product_details(self, product):
        """获取产品详情和规格参数"""
        try:
            url = product.get('产品URL', '')
            if not url:
                product['爬取状态'] = '失败: 无产品URL'
                return False
            
            print(f"  获取详情: {product.get('型号', '未知型号')}")
            
            # 使用Selenium访问产品详情页
            self.driver.get(url)
            time.sleep(self._get_delay())
            
            # 获取页面源代码
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # 提取规格参数
            specs = self._extract_specifications(soup)
            
            # 提取详细描述
            description = self._extract_description(soup)
            
            # 更新产品信息
            product['规格参数'] = specs
            product['详细描述'] = description
            
            # 尝试自动分类交换机类型
            self._classify_switch_type(product)
            
            product['爬取状态'] = '成功'
            return True
            
        except Exception as e:
            error_msg = str(e)[:100]
            product['爬取状态'] = f'失败: {error_msg}'
            print(f"  获取详情失败: {e}")
            return False
    
    def _extract_specifications(self, soup):
        """从产品页面提取规格参数"""
        specs = {}
        
        try:
            # 查找规格表格
            spec_tables = soup.find_all('table')
            
            for table in spec_tables:
                for row in table.find_all('tr'):
                    cols = row.find_all(['td', 'th'])
                    if len(cols) >= 2:
                        key = cols[0].get_text(strip=True)
                        value = cols[1].get_text(strip=True)
                        
                        if key and value:
                            # 清理键名
                            clean_key = re.sub(r'[\\/*?:\[\]]', '_', key)
                            specs[clean_key] = value
            
            # 如果没有找到表格，尝试查找规格列表
            if not specs:
                spec_sections = soup.find_all(['div', 'section'], class_=re.compile(r'spec|feature|parameter', re.I))
                
                for section in spec_sections:
                    # 查找标题和内容
                    headings = section.find_all(['h3', 'h4', 'strong'])
                    for heading in headings:
                        key = heading.get_text(strip=True)
                        # 查找下一个兄弟元素
                        next_elem = heading.find_next_sibling()
                        if next_elem:
                            value = next_elem.get_text(strip=True)
                            if key and value:
                                clean_key = re.sub(r'[\\/*?:\[\]]', '_', key)
                                specs[clean_key] = value
        
        except Exception as e:
            print(f"提取规格失败: {e}")
        
        return specs
    
    def _extract_description(self, soup):
        """提取产品描述"""
        description = ''
        
        try:
            # 查找描述区域
            desc_divs = soup.find_all(['div', 'section'], 
                class_=re.compile(r'description|product-description|content', re.I))
            
            for div in desc_divs:
                text = div.get_text(strip=True)
                if len(text) > 100:  # 只取较长的文本
                    description = text
                    break
            
            # 如果没有找到，尝试查找meta描述
            if not description:
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                if meta_desc:
                    description = meta_desc.get('content', '')
        
        except Exception as e:
            print(f"提取描述失败: {e}")
        
        return description
    
    def _classify_switch_type(self, product):
        """根据产品信息分类交换机类型"""
        if 'Switching' not in product.get('产品大类', ''):
            return
        
        model = product.get('型号', '').upper()
        description = (product.get('描述', '') + ' ' + product.get('详细描述', '')).upper()
        specs = product.get('规格参数', {})
        
        # 检查关键词
        is_poe = any(keyword in model + description for keyword in ['POE', 'POWER OVER ETHERNET'])
        is_managed = any(keyword in model + description for keyword in ['MANAGED', 'WEB MANAGEMENT', 'CLI'])
        is_unmanaged = any(keyword in model + description for keyword in ['UNMANAGED', 'PLUG AND PLAY'])
        
        # 检查规格
        for key, value in specs.items():
            key_upper = key.upper()
            value_upper = str(value).upper()
            
            if 'POE' in key_upper or 'POE' in value_upper:
                is_poe = True
            if 'MANAGED' in key_upper or 'MANAGED' in value_upper:
                is_managed = True
            if 'UNMANAGED' in key_upper or 'UNMANAGED' in value_upper:
                is_unmanaged = True
        
        # 确定类型
        if is_poe:
            product['交换机类型'] = 'PoE Switch'
        elif is_managed:
            product['交换机类型'] = 'Managed Switch'
        elif is_unmanaged:
            product['交换机类型'] = 'Unmanaged Switch'
        else:
            product['交换机类型'] = 'Non-PoE Switch'
    
    def run(self):
        """运行爬虫"""
        print("="*60)
        print("Cudy官网爬虫")
        print("="*60)
        
        # 初始化WebDriver
        self._init_driver()
        
        try:
            # 获取要抓取的类别
            categories = self._get_categories()
            print(f"抓取类别: {', '.join(categories)}")
            
            # 抓取每个类别的产品
            for category_name in categories:
                if category_name in self.PRODUCT_CATEGORIES:
                    category_info = self.PRODUCT_CATEGORIES[category_name]
                    products = self._fetch_category_products(category_name, category_info)
                    self.all_products.extend(products)
                else:
                    print(f"警告: 未知类别 '{category_name}'，跳过")
            
            # 去重
            seen = set()
            unique_products = []
            for p in self.all_products:
                product_url = p.get('产品URL', '')
                model = p.get('型号', '')
                key = f"{product_url}_{model}"
                
                if key not in seen:
                    seen.add(key)
                    unique_products.append(p)
            
            self.all_products = unique_products
            
            print(f"\n{'='*60}")
            print(f"总计: {len(self.all_products)} 个产品")
            print(f"{'='*60}")
            
            if not self.all_products:
                print("没有找到产品，退出")
                return None
            
            # 获取产品详情和规格
            print("\n获取产品详情和规格...")
            for i, product in enumerate(self.all_products, 1):
                print(f"  [{i}/{len(self.all_products)}] {product.get('型号', '未知型号')}")
                self._fetch_product_details(product)
                time.sleep(self._get_delay())
            
            # 保存结果
            return self._save_results()
            
        except Exception as e:
            print(f"爬虫运行失败: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            # 关闭WebDriver
            self._close_driver()
    
    def _save_results(self):
        """保存结果到Excel"""
        # 获取配置
        prefix = self.config.get('output', 'filename_prefix', fallback='Cudy产品')
        output_dir = self.config.get('output', 'output_dir', fallback='')
        
        # 创建文件名
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        
        # 获取类别用于文件名
        categories = self._get_categories()
        if len(categories) == 1:
            categories_str = categories[0]
        else:
            categories_str = f"{len(categories)}类产品"
        
        filename = f"{prefix}_{categories_str}_{timestamp}.xlsx"
        
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            filename = os.path.join(output_dir, filename)
        
        # 准备数据行
        rows = []
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        for product in self.all_products:
            row = {
                '型号': product.get('型号', ''),
                '产品名称': product.get('产品名称', ''),
                '产品大类': product.get('产品大类', ''),
                '产品细类': product.get('产品细类', ''),
                '交换机类型': product.get('交换机类型', ''),
                '价格': product.get('价格', ''),
                '描述': product.get('描述', ''),
                '详细描述': product.get('详细描述', ''),
                '产品URL': product.get('产品URL', ''),
                '图片URL': product.get('图片URL', ''),
                '爬取状态': product.get('爬取状态', ''),
                '爬取时间': now
            }
            
            # 添加规格参数
            specs = product.get('规格参数', {})
            for key, value in specs.items():
                # 限制键名长度
                clean_key = str(key)[:50]
                row[clean_key] = value
            
            rows.append(row)
        
        # 创建DataFrame
        df = pd.DataFrame(rows)
        
        # 保存到Excel
        try:
            df.to_excel(filename, index=False, engine='openpyxl')
            print(f"\n已保存到: {filename}")
            print(f"数据维度: {len(df)} 行 × {len(df.columns)} 列")
            
            # 显示统计信息
            self._show_statistics(df)
            
            return filename
            
        except Exception as e:
            print(f"保存Excel失败: {e}")
            # 尝试保存为CSV
            csv_filename = filename.replace('.xlsx', '.csv')
            df.to_csv(csv_filename, index=False, encoding='utf-8-sig')
            print(f"已保存为CSV: {csv_filename}")
            return csv_filename
    
    def _show_statistics(self, df):
        """显示统计信息"""
        print("\n统计信息:")
        print("-" * 40)
        
        # 按类别统计
        if '产品大类' in df.columns:
            category_counts = df['产品大类'].value_counts()
            print("按产品大类统计:")
            for category, count in category_counts.items():
                print(f"  {category}: {count}个")
        
        # 按交换机类型统计
        if '交换机类型' in df.columns:
            type_counts = df['交换机类型'].value_counts()
            print("\n按交换机类型统计:")
            for switch_type, count in type_counts.items():
                print(f"  {switch_type}: {count}个")
        
        # 爬取成功率
        if '爬取状态' in df.columns:
            success_count = df[df['爬取状态'] == '成功'].shape[0]
            total_count = len(df)
            success_rate = (success_count / total_count * 100) if total_count > 0 else 0
            print(f"\n爬取成功率: {success_count}/{total_count} ({success_rate:.1f}%)")


def main():
    """主函数"""
    config_file = sys.argv[1] if len(sys.argv) > 1 else 'config.ini'
    
    # 确保使用相对路径
    if not os.path.exists(config_file) and os.path.exists(os.path.join('cudy_crawler', config_file)):
        config_file = os.path.join('cudy_crawler', config_file)
    
    print("Cudy官网爬虫启动...")
    crawler = CudyCrawler(config_file)
    
    try:
        result_file = crawler.run()
        if result_file:
            print(f"\n{'='*60}")
            print(f"完成! 结果已保存到: {result_file}")
            print(f"{'='*60}")
        else:
            print("\n爬取失败，请检查网络连接或网站结构。")
    except KeyboardInterrupt:
        print("\n用户中断")
    except Exception as e:
        print(f"程序错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()