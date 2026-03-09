#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析水星官网页面结构
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup
import time
import json


def analyze_page(url, name):
    """分析页面结构"""
    print(f"\n{'='*60}")
    print(f"分析: {name}")
    print(f"URL: {url}")
    print('='*60)
    
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    
    service = Service()
    driver = webdriver.Chrome(service=service, options=chrome_options)
    driver.set_page_load_timeout(30)
    
    try:
        driver.get(url)
        time.sleep(3)
        
        # 1. 查找导航tab
        print("\n1. 导航Tab:")
        try:
            nav = driver.find_element(By.CSS_SELECTOR, '#main > div.product-list-nav > div.global-container > div')
            tabs = nav.find_elements(By.TAG_NAME, 'a')
            print(f"   找到 {len(tabs)} 个tab")
            for tab in tabs:
                href = tab.get_attribute('href')
                text = tab.text.strip()
                if href and '#' in href:
                    anchor = href.split('#')[-1]
                    print(f"   - {text}: #{anchor}")
        except Exception as e:
            print(f"   查找失败: {e}")
        
        # 2. 查找所有锚点链接
        print("\n2. 所有锚点链接:")
        tabs = driver.find_elements(By.CSS_SELECTOR, 'a[href^="#"]')
        unique_tabs = {}
        for tab in tabs:
            href = tab.get_attribute('href')
            text = tab.text.strip()
            if href and text and '#' in href:
                anchor = href.split('#')[-1]
                if anchor not in unique_tabs:
                    unique_tabs[anchor] = text
        for anchor, text in sorted(unique_tabs.items()):
            print(f"   - {text}: #{anchor}")
        
        # 3. 查找产品
        print("\n3. 产品列表:")
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')
        
        products = []
        for li in soup.select('li'):
            a = li.find('a', href=True)
            if a:
                href = a.get('href', '')
                if 'product-' in href and href.endswith('.html'):
                    span = a.find('span')
                    p_tag = a.find('p')
                    if span and p_tag:
                        model = span.get_text(strip=True)
                        desc = p_tag.get_text(strip=True)
                        products.append({'型号': model, '描述': desc})
        
        print(f"   找到 {len(products)} 个产品")
        for p in products[:5]:
            print(f"   - {p['型号']}: {p['描述'][:30]}...")
        
        # 保存结果
        result = {
            'name': name,
            'url': url,
            'tabs': unique_tabs,
            'product_count': len(products),
            'products': products[:10]
        }
        
        with open(f'analyze_{name}.json', 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n结果已保存到 analyze_{name}.json")
        
    finally:
        driver.quit()


if __name__ == '__main__':
    # 分析家用无线页面
    analyze_page('https://www.mercurycom.com.cn/product-list-2.html', 'home_wireless')
    
    # 分析网卡页面
    analyze_page('https://www.mercurycom.com.cn/product-list-6.html', 'network_card')