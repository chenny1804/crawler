from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

# 使用Chrome浏览器
options = webdriver.ChromeOptions()
options.add_argument('--headless')  # 无头模式
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')
options.add_argument('--disable-gpu')
options.add_argument('--window-size=1920,1080')
options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

driver = webdriver.Chrome(options=options)
url = 'https://www.cudy.com/collections/all-switches'

try:
    print(f'Accessing {url}')
    driver.get(url)
    
    # 等待页面加载
    time.sleep(5)
    
    # 等待产品加载
    wait = WebDriverWait(driver, 10)
    
    # 尝试查找产品元素
    print('Page title:', driver.title)
    
    # 查找产品卡片
    product_cards = driver.find_elements(By.CSS_SELECTOR, 'div.product-card, div.product-item, article.product')
    print(f'Found {len(product_cards)} product cards')
    
    # 查找产品标题
    product_titles = driver.find_elements(By.CSS_SELECTOR, 'a.product-title, h2.product-title, h3.product-title, a[href*="/products/"]')
    print(f'Found {len(product_titles)} product title elements')
    
    # 显示前几个产品
    print('\nFirst 10 product links:')
    for i, title in enumerate(product_titles[:10]):
        text = title.text.strip()
        href = title.get_attribute('href')
        if text or href:
            print(f'  {i+1}: {text}')
            if href:
                print(f'     Link: {href}')
    
    # 查找分页
    pagination = driver.find_elements(By.CSS_SELECTOR, 'ul.pagination, nav.pagination, div.pagination, a[aria-label*="Page"], a[href*="page="]')
    print(f'\nFound {len(pagination)} pagination elements')
    
    # 保存页面源代码
    with open('cudy_page_selenium.html', 'w', encoding='utf-8') as f:
        f.write(driver.page_source)
    print('\nSaved page source to cudy_page_selenium.html')
    
    # 截屏
    driver.save_screenshot('cudy_page.png')
    print('Saved screenshot to cudy_page.png')
    
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()
finally:
    driver.quit()