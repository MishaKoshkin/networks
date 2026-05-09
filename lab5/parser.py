from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium_stealth import stealth  # <-- ДОБАВИТЬ
import time
import re
from random import uniform
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

def run_parser(start_page, max_pages, base_url=None):
    results = []
    
    # URL по умолчанию – как в рабочем скрипте (без localPriority, но с основными фильтрами)
    if base_url is None:
        base_url = "https://www.avito.ru/novosibirsk/avtomobili?cd=1&radius=200&searchRadius=200"
    
    # НЕ УДАЛЯЕМ параметры! Только убираем 'p' (если он вдруг есть)
    parsed_url = urlparse(base_url)
    query_params = parse_qs(parsed_url.query)
    query_params.pop('p', None)                 # удаляем только p
    clean_query = urlencode(query_params, doseq=True)
    # Если после удаления параметров не осталось – оставляем пустую строку
    if clean_query:
        clean_base_url = urlunparse((
            parsed_url.scheme,
            parsed_url.netloc,
            parsed_url.path,
            parsed_url.params,
            clean_query,
            parsed_url.fragment
        ))
    else:
        clean_base_url = urlunparse((
            parsed_url.scheme,
            parsed_url.netloc,
            parsed_url.path,
            parsed_url.params,
            "",
            parsed_url.fragment
        ))
    
    print(f"Базовый URL для парсинга: {clean_base_url}")
    
    # --- НАСТРОЙКИ ДРАЙВЕРА С STEALTH ---
    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--headless=new")         # или оставить, но с stealth
    options.page_load_strategy = 'eager'
    
    # Важный момент: User-Agent задаётся через stealth, но можно и тут
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    driver.set_page_load_timeout(30)
    driver.implicitly_wait(10)
    
    # ПРИМЕНЯЕМ STEALTH (маскируем headless-режим)
    stealth(driver,
        languages=["ru-RU", "ru"],
        vendor="Google Inc.",
        platform="Win32",
        webgl_vendor="Intel Inc.",
        renderer="Intel Iris OpenGL Engine",
        fix_hairline=True,
    )
    
    try:
        page = start_page
        while page <= max_pages:
            # Формируем URL для текущей страницы
            if page == 1:
                current_url = clean_base_url
            else:
                # Если есть параметры, добавляем &p=... иначе ?p=...
                if clean_base_url.endswith('?') or ('?' in clean_base_url and clean_base_url.split('?')[1] == ''):
                    current_url = f"{clean_base_url}p={page}"
                elif '?' in clean_base_url:
                    current_url = f"{clean_base_url}&p={page}"
                else:
                    current_url = f"{clean_base_url}?p={page}"
            
            print(f"Переходим на страницу {page} → {current_url}")
            try:
                driver.get(current_url)
                time.sleep(4)
            except Exception as e:
                print(f"Ошибка загрузки: {e}")
                page += 1
                continue
            
            title_elements = driver.find_elements(By.CSS_SELECTOR, "[data-marker='item-title']")
            print(f"Найдено объявлений: {len(title_elements)}")
            if len(title_elements) == 0:
                # Возможно, страница заблокирована – сохраним скриншот для отладки
                driver.save_screenshot("debug_blocked.png")
                print("Скриншот сохранён как debug_blocked.png (пустая страница или капча)")
                break
            
            for elem in title_elements:
                try:
                    full_title = elem.get_attribute("title")
                    href = elem.get_attribute("href")
                    full_link = "https://www.avito.ru" + href if href and not href.startswith("http") else href
                    
                    name_part = full_title.split(",")[0].strip()
                    year_match = re.search(r',\s*(\d{4})\s*,', full_title)
                    year = year_match.group(1) if year_match else ""
                    mileage_match = re.search(r'(\d[\d\s]*)\s*км', full_title)
                    mileage = mileage_match.group(1).replace(" ", "") + " км" if mileage_match else ""
                    price_match = re.search(r'цена\s*(?:от\s*)?([\d\s]+)\s*руб', full_title)
                    price = price_match.group(1).replace(" ", "") + " руб" if price_match else ""
                    
                    results.append({
                        "name": name_part,
                        "year": year,
                        "mileage": mileage,
                        "price": price,
                        "link": full_link
                    })
                except Exception as e:
                    print(f"Ошибка парсинга элемента: {e}")
                    continue
            
            page += 1
            if page <= max_pages:
                time.sleep(uniform(3.0, 5.5))
    
    except Exception as e:
        print(f"Критическая ошибка: {e}")
    finally:
        driver.quit()
    
    print(f"Парсинг завершён. Собрано {len(results)} объявлений.")
    return results