#!/usr/bin/env python3
"""
Скрипт для быстрого тестирования Backend-TSR API

Использование:
    python test_backend.py
"""

import requests
import json
from datetime import datetime

# Конфигурация
BASE_URL = "http://localhost:8000/api/v1"
TEST_EMAIL = "test@tsr.com"
TEST_PASSWORD = "test123"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_success(msg):
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")

def print_error(msg):
    print(f"{Colors.RED}✗ {msg}{Colors.END}")

def print_info(msg):
    print(f"{Colors.BLUE}ℹ {msg}{Colors.END}")

def print_warning(msg):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.END}")

def test_health():
    """Тест 1: Health Check"""
    print_info("Тест 1: Health Check")
    try:
        response = requests.get(f"{BASE_URL.replace('/api/v1', '')}/health")
        if response.status_code == 200:
            print_success(f"Health check OK: {response.json()}")
            return True
        else:
            print_error(f"Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Health check error: {e}")
        return False

def test_register():
    """Тест 2: Регистрация"""
    print_info("Тест 2: Регистрация пользователя")
    try:
        response = requests.post(
            f"{BASE_URL}/auth/register",
            json={
                "email": TEST_EMAIL,
                "password": TEST_PASSWORD
            }
        )
        if response.status_code == 200:
            data = response.json()
            print_success(f"Регистрация успешна!")
            print_info(f"  User ID: {data.get('user_id')}")
            print_info(f"  Family ID: {data.get('family_id')}")
            print_info(f"  Invite Code: {data.get('invite_code')}")
            return data.get('access_token')
        elif response.status_code == 400 and "already registered" in response.text.lower():
            print_warning("Пользователь уже зарегистрирован, пробуем войти...")
            return test_login()
        else:
            print_error(f"Регистрация failed: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print_error(f"Регистрация error: {e}")
        return None

def test_login():
    """Тест 3: Вход"""
    print_info("Тест 3: Вход в систему")
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={
                "email": TEST_EMAIL,
                "password": TEST_PASSWORD
            }
        )
        if response.status_code == 200:
            data = response.json()
            print_success("Вход успешен!")
            return data.get('access_token')
        else:
            print_error(f"Вход failed: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print_error(f"Вход error: {e}")
        return None

def test_get_me(token):
    """Тест 4: Получение информации о себе"""
    print_info("Тест 4: GET /auth/me")
    try:
        response = requests.get(
            f"{BASE_URL}/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            data = response.json()
            print_success(f"Пользователь получен: {data.get('email')}")
            return True
        else:
            print_error(f"GET /me failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"GET /me error: {e}")
        return False

def test_sync_pull(token):
    """Тест 5: Sync Pull"""
    print_info("Тест 5: GET /sync (Pull)")
    try:
        response = requests.get(
            f"{BASE_URL}/sync?last_pulled_at=0",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            data = response.json()
            print_success("Sync Pull успешен!")
            print_info(f"  Timestamp: {data.get('timestamp')}")
            
            changes = data.get('changes', {})
            for table, records in changes.items():
                created_count = len(records.get('created', []))
                updated_count = len(records.get('updated', []))
                deleted_count = len(records.get('deleted', []))
                print_info(f"  {table}: {created_count} created, {updated_count} updated, {deleted_count} deleted")
            
            return True
        else:
            print_error(f"Sync Pull failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Sync Pull error: {e}")
        return False

def test_sync_push(token):
    """Тест 6: Sync Push - создание TSR Item"""
    print_info("Тест 6: POST /sync (Push TSR Item)")
    
    # Создаем тестовый TSR Item
    test_item = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "Кресло-коляска Otto Bock",
        "quantity": 1,
        "issued_date": int(datetime(2024, 6, 15).timestamp() * 1000),
        "next_replacement_date": int(datetime(2027, 6, 15).timestamp() * 1000),
        "notes": "Тестовый ТСР, модель Avantgarde",
        "created_at": int(datetime.now().timestamp() * 1000),
        "updated_at": int(datetime.now().timestamp() * 1000),
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/sync",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "changes": {
                    "tsr_items": {
                        "created": [test_item],
                        "updated": [],
                        "deleted": []
                    }
                }
            }
        )
        if response.status_code == 200:
            print_success("Sync Push успешен! TSR Item создан")
            return True
        else:
            print_error(f"Sync Push failed: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print_error(f"Sync Push error: {e}")
        return False

def test_sync_pull_after_push(token):
    """Тест 7: Sync Pull после Push - проверка что Item появился"""
    print_info("Тест 7: GET /sync после Push (проверка)")
    try:
        response = requests.get(
            f"{BASE_URL}/sync?last_pulled_at=0",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            data = response.json()
            tsr_items = data.get('changes', {}).get('tsr_items', {})
            created = tsr_items.get('created', [])
            
            if len(created) > 0:
                print_success(f"TSR Item найден! Всего: {len(created)}")
                print_info(f"  Первый item: {created[0].get('name')}")
                return True
            else:
                print_warning("TSR Items пока нет")
                return False
        else:
            print_error(f"Sync Pull failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Sync Pull error: {e}")
        return False

def main():
    print("=" * 60)
    print("🧪 Backend-TSR API Testing")
    print("=" * 60)
    print()
    
    # Тест 1: Health
    if not test_health():
        print_error("\n❌ Backend не доступен! Запустите backend: docker-compose up -d")
        return
    
    print()
    
    # Тест 2/3: Регистрация или вход
    token = test_register()
    if not token:
        print_error("\n❌ Не удалось получить токен!")
        return
    
    print()
    
    # Тест 4: Получить себя
    test_get_me(token)
    print()
    
    # Тест 5: Sync Pull (пустой)
    test_sync_pull(token)
    print()
    
    # Тест 6: Sync Push (создать Item)
    test_sync_push(token)
    print()
    
    # Тест 7: Sync Pull (проверить Item)
    test_sync_pull_after_push(token)
    print()
    
    print("=" * 60)
    print("✅ Тестирование завершено!")
    print()
    print_info(f"Ваш access token (сохраните для тестов):")
    print(f"  {token[:50]}...")
    print()
    print_info("Swagger UI: http://localhost:8000/docs")
    print("=" * 60)

if __name__ == "__main__":
    main()
