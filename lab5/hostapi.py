from fastapi import FastAPI, Query, HTTPException
import psycopg2
from psycopg2.extras import RealDictCursor
from parser import run_parser
from urllib.parse import urlparse

app = FastAPI(title="Avito Parser API", description="API для парсинга объявлений с Avito")

# Подключение к БД
import os

def get_db_connection():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME", "cars"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432")
    )


# endpoint запуска парсера с параметром url
@app.get("/parse")
def parse(
    url: str = Query(
        default="https://www.avito.ru/novosibirsk/avtomobili",
        description="URL страницы Avito (без параметров пагинации)"
    ),
    pages: int = Query(1, description="Количество страниц для парсинга", ge=1, le=10)
):
    
    try:
        # Запускаем парсер с переданным URL
        print(f"Запуск парсера для URL: {url}, страниц: {pages}")
        data = run_parser(start_page=1, max_pages=pages, base_url=url)
        
        if not data:
            return {"status": "warning", "message": "Объявления не найдены", "inserted": 0}
        
        # Подключаемся к БД
        conn = get_db_connection()
        cursor = conn.cursor()
        
        inserted_count = 0
        skipped_count = 0
        
        for item in data:
            try:
                # Проверяем, существует ли уже такая ссылка
                cursor.execute("SELECT id FROM cars WHERE link = %s", (item["link"],))
                exists = cursor.fetchone()
                
                if not exists:
                    # Вставляем новую запись
                    cursor.execute("""
                        INSERT INTO cars (name, year, mileage, price, link)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (
                        item["name"],
                        item["year"],
                        item["mileage"],
                        item["price"],
                        item["link"]
                    ))
                    inserted_count += 1
                else:
                    skipped_count += 1
                    
            except Exception as e:
                print(f"Ошибка вставки данных: {e}")
                # Откатываем текущую транзакцию, если произошла ошибка
                conn.rollback()
                skipped_count += 1
                continue
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return {
            "status": "ok",
            "url": url,
            "pages_parsed": pages,
            "total_found": len(data),
            "inserted": inserted_count,
            "skipped_duplicates": skipped_count
        }
        
    except Exception as e:
        print(f"Ошибка при выполнении парсинга: {e}")
        # Откатываем транзакцию в случае ошибки
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=f"Ошибка парсинга: {str(e)}")

# endpoint получения данных из БД
@app.get("/data")
def get_data(
    limit: int = Query(100, description="Максимальное количество записей", ge=1, le=1000),
    offset: int = Query(0, description="Смещение для пагинации", ge=0),
    search: str = Query(None, description="Поиск по названию автомобиля")
):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Базовый запрос
        query = "SELECT id, name, year, mileage, price, link FROM cars"
        params = []
        
        # Добавляем поиск, если указан
        if search:
            query += " WHERE name ILIKE %s"
            params.append(f"%{search}%")
        
        # Добавляем сортировку и пагинацию
        query += " ORDER BY id DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # Получаем общее количество записей
        count_query = "SELECT COUNT(*) FROM cars"
        count_params = []
        if search:
            count_query += " WHERE name ILIKE %s"
            count_params.append(f"%{search}%")
        
        cursor.execute(count_query, count_params)
        total_count = cursor.fetchone()['count']
        
        cursor.close()
        conn.close()
        
        return {
            "total": total_count,
            "limit": limit,
            "offset": offset,
            "data": rows
        }
        
    except Exception as e:
        print(f"Ошибка получения данных: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка получения данных: {str(e)}")

# endpoint для получения статистики
@app.get("/stats")
def get_stats():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM cars")
        total = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(DISTINCT name) FROM cars")
        unique_names = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        return {
            "total_records": total,
            "unique_car_names": unique_names
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# endpoint для удаления всех данных (опционально)
@app.delete("/clear")
def clear_data():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM cars")
        deleted_count = cursor.rowcount
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return {
            "status": "ok",
            "deleted_records": deleted_count
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
