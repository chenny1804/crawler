import requests
from bs4 import BeautifulSoup

url = 'https://www.cudy.com/collections/all-switches'
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

try:
    r = requests.get(url, headers=headers, timeout=10)
    r.encoding = 'utf-8'
    soup = BeautifulSoup(r.text, 'html.parser')
    
    print('Status Code:', r.status_code)
    print('Title:', soup.title.string if soup.title else 'No title')
    
    # 检查产品数量
    product_items = soup.find_all('div', class_='product-item')
    print('Product items (div.product-item):', len(product_items))
    
    # 查找产品标题
    product_titles = soup.find_all('a', class_='product-item__title')
    print('Product titles (a.product-item__title):', len(product_titles))
    
    print('\nFirst 5 product titles:')
    for i, item in enumerate(product_titles[:5]):
        print(f'  {i+1}: {item.get_text(strip=True)}')
        print(f'     Link: {item.get("href", "")}')
    
    # 查找分页信息
    pagination = soup.find('ul', class_='pagination')
    if pagination:
        print('\nPagination found:', pagination.get_text(strip=True))
    else:
        print('\nNo pagination found')
        
    # 保存HTML用于分析
    with open('cudy_page.html', 'w', encoding='utf-8') as f:
        f.write(r.text)
    print('\nSaved page to cudy_page.html')
    
except Exception as e:
    print(f'Error: {e}')