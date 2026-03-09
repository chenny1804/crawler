#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
水星官网增强版爬虫 - 最终版
完整支持所有产品类型和子类别
"""

import os
import sys
import time
import re
import configparser
from datetime import datetime
from urllib.parse import urljoin

import requests
import pandas as pd
from bs4 import BeautifulSoup


class MercuryCrawlerFinal:
    """水星官网爬虫 - 最终版（完整子类别支持）"""
    
    # 产品类别和子类别URL映射
    PRODUCT_CATEGORIES = {
        '交换机': {
            'url': 'https://www.mercurycom.com.cn/product-list-3.html',
            'subcategories': {
                '百兆交换机': 'https://www.mercurycom.com.cn/product-tip-100m.html',
                '千兆交换机': 'https://www.mercurycom.com.cn/product-tip-1000m.html',
                '网管交换机': 'https://www.mercurycom.com.cn/product-tip-netmanage.html',
                'POE交换机': 'https://www.mercurycom.com.cn/product-tip-POEchange.html',
                'MCU POE交换机': 'https://www.mercurycom.com.cn/product-tip-mcu.html',
                '安防监控专用交换机': 'https://www.mercurycom.com.cn/product-tip-supervisory.html',
                '2.5G交换机': 'https://www.mercurycom.com.cn/product-tip-switch_2.5g.html',
                '工业交换机': 'https://www.mercurycom.com.cn/product-tip-industryswitch.html',
            }
        },
        '企业无线': {
            'url': 'https://www.mercurycom.com.cn/product-list-5.html',
            'subcategories': {
                '企业路由器': 'https://www.mercurycom.com.cn/product-list-5.html#wirelessroute',
                '吸顶AP': 'https://www.mercurycom.com.cn/product-list-5.html#wirelessAP2',
                '面板AP': 'https://www.mercurycom.com.cn/product-list-5.html#wirelessAP',
                '室外AP': 'https://www.mercurycom.com.cn/product-list-5.html#wirelessAP3',
                '无线控制器': 'https://www.mercurycom.com.cn/product-list-5.html#wirelessAC',
                '无线网桥': 'https://www.mercurycom.com.cn/product-list-5.html#wirelessbridge'
            }
        },
        '家用无线': {
            'url': 'https://www.mercurycom.com.cn/product-list-2.html',
            'subcategories': {
                '无线路由器': 'https://www.mercurycom.com.cn/product-tip-wifi_router.html',
                '无线网卡': 'https://www.mercurycom.com.cn/product-tip-wifi_adapter.html',
                '无线扩展器': 'https://www.mercurycom.com.cn/product-tip-wifi_extender.html',
            }
        },
        '路由器': {
            'url': 'https://www.mercurycom.com.cn/product-list-1.html',
            'subcategories': {
                '家用路由器': 'https://www.mercurycom.com.cn/product-tip-home_router.html',
                '4G路由器': 'https://www.mercurycom.com.cn/product-tip-4g_router.html',
                '企业路由器': 'https://www.mercurycom.com.cn/product-tip-enterprise_router.html',
            }
        },
        '安防监控': {
            'url': 'https://www.mercurycom.com.cn/product-list-5.html',
            'subcategories': {
                '网络摄像机': 'https://www.mercurycom.com.cn/product-tip-ip_camera.html',
                '网络硬盘录像机': 'https://www.mercurycom.com.cn/product-tip-nvr.html',
                '监控套装': 'https://www.mercurycom.com.cn/product-tip-camera_kit.html',
                '监控配件': 'https://www.mercurycom.com.cn/product-tip-camera_accessory.html',
            }
        },
        '网卡': {
            'url': 'https://www.mercurycom.com.cn/product-list-6.html',
            'subcategories': {
                '无线网卡': 'https://www.mercurycom.com.cn/product-tip-wireless_card.html',
                '有线网卡': 'https://www.mercurycom.com.cn/product-tip-wired_card.html',
            }
        },
    }
    
    def __init__(self, config_file='config.ini'):
        self.config = self._load_config(config_file)
        self.all_products = []
        self.base_url = "https://www.mercurycom.com.cn"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def _load_config(self, config_file):
        config = configparser.ConfigParser()
        if not os.path.exists(config_file):
            config['products'] = {'types': '交换机'}
            config['settings'] = {'request_delay': '1', 'timeout': '15'}
            config['output'] = {'filename_prefix': '水星产品', 'output_dir': ''}
            with open(config_file, 'w', encoding='utf-8') as f:
                config.write(f)
        else:
            config.read(config_file, encoding='utf-8')
        return config
    
    def _get_delay(self):
        return self.config.getfloat('settings', 'request_delay', fallback=1.0)
    
    def _get_timeout(self):
        return self.config.getint('settings', 'timeout', fallback=15)
    
    def _get_product_types(self):
        types_str = self.config.get('products', 'types', fallback='交换机')
        return [t.strip() for t in types_str.split(',')]
    
    def fetch_products(self, url, category_name, subcategory_name=''):
        """从URL抓取产品"""
        products = []
        try:
            response = self.session.get(url, timeout=self._get_timeout())
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, 'html.parser')
            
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
        except Exception as e:
            print(f"  失败: {e}")
            return []
    
    def fetch_category(self, name, info):
        """抓取类别（含子类别）"""
        print(f"\n{'='*60}\n抓取: {name}\n{'='*60}")
        all_products = []
        
        # 主类别
        print(f"\n[主类别] {info['url']}")
        main = self.fetch_products(info['url'], name)
        print(f"  找到 {len(main)} 个")
        all_products.extend(main)
        time.sleep(self._get_delay())
        
        # 子类别
        subs = info.get('subcategories', {})
        if subs:
            print(f"\n[子类别] 共 {len(subs)} 个")
            for i, (sub_name, sub_url) in enumerate(subs.items(), 1):
                print(f"\n  [{i}/{len(subs)}] {sub_name}")
                sub_products = self.fetch_products(sub_url, name, sub_name)
                print(f"    找到 {len(sub_products)} 个")
                all_products.extend(sub_products)
                time.sleep(self._get_delay())
        
        # 去重
        seen = set()
        unique = [p for p in all_products if not (p['型号'] in seen or seen.add(p['型号']))]
        print(f"\n类别总计: {len(unique)} 个（已去重）")
        return unique
    
    def fetch_specs(self, product):
        """获取规格"""
        try:
            response = self.session.get(product['参数页链接'], timeout=self._get_timeout())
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
        """解析表格"""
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
        """运行"""
        print("="*60)
        print("水星官网爬虫 - 最终版")
        print("="*60)
        
        types = self._get_product_types()
        print(f"产品类型: {', '.join(types)}")
        
        # 抓取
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
    
    def _save(self):
        """保存"""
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
    crawler = MercuryCrawlerFinal(config_file)
    
    try:
        filename = crawler.run()
        print(f"\n完成: {filename}" if filename else "失败")
    except KeyboardInterrupt:
        print("\n中断")
    except Exception as e:
        print(f"错误: {e}")


if __name__ == "__main__":
    main()