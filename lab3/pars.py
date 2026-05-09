from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import csv
import time
import re
from random import uniform

URL = "https://www.avito.ru/novosibirsk/avtomobili?cd=1&radius=200&searchRadius=200"
CSV_FILENAME = "avito_novosibirsk_cars.csv"
MAX_PAGES = 3   

options = Options()
options.add_argument("--no-sandbox")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
wait = WebDriverWait(driver, 12)

print("Запуск парсера Авито...")

driver.get(URL)
time.sleep(5)

with open(CSV_FILENAME, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["Название", "Год", "Пробег", "Цена", "Ссылка"])

    page = 1
    base_url = "https://www.avito.ru/novosibirsk/avtomobili?"

    while page <= MAX_PAGES:
        # Формируем ссылку для текущей страницы
        if page == 1:
            current_url = base_url
        else:
            current_url = f"{base_url}&p={page}"

        print(f"Переходим на страницу {page} → {current_url}")
        
        driver.get(current_url)
        time.sleep(4)   # даём странице нормально загрузиться

        # === Парсинг объявлений (твой текущий код парсинга) ===
        title_elements = driver.find_elements(By.CSS_SELECTOR, "[data-marker='item-title']")
        print(f"   Найдено объявлений: {len(title_elements)}")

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

                price_match = re.search(r'цена\s*([\d\s]+)\s*руб', full_title)
                price = price_match.group(1).replace(" ", "") + " руб" if price_match else ""

                writer.writerow([name_part, year, mileage, price, full_link])

            except:
                continue

        page += 1
        time.sleep(uniform(3.0, 5.5))   # пауза между страницами

print(f"\nДанные сохранены в {CSV_FILENAME}")
driver.quit()