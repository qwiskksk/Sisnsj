# ==================== bot.py — ПОЛНАЯ ВЕРСИЯ (ИСПРАВЛЕННАЯ) ====================
import asyncio
import logging
import sys
import os
import sqlite3
import json
import time
import random
import string
import re
import urllib.parse
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Any, Tuple

import requests
from bs4 import BeautifulSoup
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile, FSInputFile
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from colorama import init, Fore, Style

init(autoreset=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== КОНФИГУРАЦИЯ ====================
BOT_TOKEN = "8992447126:AAGAS0QA6wxnC8pCFRXIXxCBvRSEu6wtikc"
ADMIN_IDS = [8557521484, 7757856152]

JITLER_KEYS = [
    "2dnIR65njDpE06LEEt6vp3ne",
    "JPl3E4Ng68hyIyWnojUL8XxF",
    "OOm8kHwpAAzqOnxqCVGMnUze",
    "kUULzKkHsZCqsKZyHEGi2z2M",
    "YHT9bpgpNCEv88unmUYKmoNl"
]
NIGHTSEARCH_API_KEY = "sk_66beac29ce86f915b184a9ddde7aecbfc6177ab265cf5c1f579ce53219422234"
SEON_API_KEY = "758f5f54-befb-4125-bd17-931689af6633"
LEAKCHECK_API_KEY = "49535f49545f5245414c4c595f4150495f4b4559"
SHODAN_KEYS = [
    "UJN4abrj0J8qLYvrp48bnWynNWI2wHpn",
    "DF7LYF16WVqSCW5C715egWBpnS03y6si",
    "pHHlgpFt8Ka3Stb5UlTxcaEwciOeF2QM",
    "fW9K4luEx65RscfUiPDakiqp15jiK5f6",
    "17xz7MYEBoXLPoi8RdqbgkPwTV2T2H0y",
    "aytQRnUGbufbvrEoftFAGK5sglpFC6Mi",
    "Jvt0B5uZIDPJ5pbCqMo12CqD7pdnMSEd"
]
TRUECALLER_INSTALLATION_ID = "a1i2N--Ql8rEHHVAS8AVeQ"
DEPSEARCH_TOKEN = "OsMTcjyHTRtfABnWA4V3d12SYKVIYE8z"
TELEGRAM_HISTORY_TOKEN = "124:Bpx2NjYkqfE9hnkgYNm0_c84tFmACk3D"
RAIDFIND_API_KEY = "rf_live_e7285c81c1334de11b211dbda0f81b1e9729c81ecb7589f0"
DEEPSCAN_API_KEY = "deepscan_7757856152:jtJaMGFe"

# VK OSINT
VK_TOKEN = "0af157510af157510af15751aa0a89e69600af10af157516a0bc15996e74fe2b440998c"
VK_API_VERSION = "5.199"

# Face Search
FACE_API_BASE = "https://similarfaces.me"
FACE_MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
FACE_DETECT_ENDPOINT = "/bff/detect-faces"
FACE_SEARCH_ENDPOINT = "/bff/search-faces"

DAILY_LIMIT = 3

SUBSCRIPTION_PRICES = {
    "1day": {"price": 25, "label": "1 день", "days": 1},
    "1week": {"price": 100, "label": "1 неделя", "days": 7},
    "1month": {"price": 175, "label": "1 месяц", "days": 30},
    "unlimited": {"price": 300, "label": "Бесконечная", "days": 9999}
}

PAYMENT_CONTACTS = ["@ipraf", "@thremorr"]
DATABASE_PATH = "data/fish_osint.db"
BANNER_PATH = "/storage/emulated/0/Download/AyuGram/Telegram/IMG_20260723_080327_334.jpg"

# ==================== БАЗА ДАННЫХ ====================
class Database:
    def __init__(self, db_path):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.init_db()

    def init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    balance INTEGER DEFAULT 0,
                    premium_balance INTEGER DEFAULT 0,
                    subscription_type TEXT DEFAULT 'none',
                    subscription_until TIMESTAMP,
                    is_admin INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_usage (
                    user_id INTEGER,
                    date TEXT,
                    count INTEGER DEFAULT 0,
                    PRIMARY KEY (user_id, date)
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS promo_codes (
                    code TEXT PRIMARY KEY,
                    reward_type TEXT,
                    reward_value TEXT,
                    reward_label TEXT,
                    max_activations INTEGER DEFAULT 1,
                    used_count INTEGER DEFAULT 0,
                    expires_at TIMESTAMP,
                    created_by INTEGER,
                    is_active INTEGER DEFAULT 1
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS used_promocodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    code TEXT,
                    used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(user_id),
                    FOREIGN KEY(code) REFERENCES promo_codes(code)
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    search_type TEXT,
                    query TEXT,
                    result TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            logger.info("Database initialized")

    def get_user(self, user_id):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            return cursor.fetchone()

    def create_user(self, user_id, username, first_name):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (user_id, username, first_name, balance, premium_balance)
                VALUES (?, ?, ?, 3, 0)
            """, (user_id, username, first_name))
            conn.commit()
            self.reset_daily_limit(user_id)

    def reset_daily_limit(self, user_id):
        today = datetime.now().strftime("%Y-%m-%d")
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO daily_usage (user_id, date, count)
                VALUES (?, ?, 0)
            """, (user_id, today))
            conn.commit()

    def get_daily_usage(self, user_id):
        today = datetime.now().strftime("%Y-%m-%d")
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT count FROM daily_usage WHERE user_id = ? AND date = ?", (user_id, today))
            result = cursor.fetchone()
            if result:
                return result[0]
            self.reset_daily_limit(user_id)
            return 0

    def increment_daily_usage(self, user_id):
        today = datetime.now().strftime("%Y-%m-%d")
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO daily_usage (user_id, date, count)
                VALUES (?, ?, COALESCE((SELECT count FROM daily_usage WHERE user_id = ? AND date = ?), 0) + 1)
            """, (user_id, today, user_id, today))
            conn.commit()

    def update_balance(self, user_id, amount, is_premium=False):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            if is_premium:
                cursor.execute("UPDATE users SET premium_balance = premium_balance + ? WHERE user_id = ?", (amount, user_id))
            else:
                cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
            conn.commit()

    def get_balances(self, user_id):
        user = self.get_user(user_id)
        if not user:
            return 0, 0
        return user[3], user[4]

    def update_subscription(self, user_id, sub_type, days):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            until = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("UPDATE users SET subscription_type = ?, subscription_until = ? WHERE user_id = ?", (sub_type, until, user_id))
            conn.commit()

    def get_subscription_status(self, user_id):
        user = self.get_user(user_id)
        if not user:
            return None, None
        sub_type = user[5]
        until_str = user[6]
        if not sub_type or sub_type == "none":
            return "none", None
        if until_str:
            try:
                until = datetime.strptime(until_str, "%Y-%m-%d %H:%M:%S")
                if until > datetime.now():
                    return sub_type, until
            except:
                pass
        return "expired", None

    def set_admin(self, user_id, is_admin):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET is_admin = ? WHERE user_id = ?", (is_admin, user_id))
            conn.commit()

    def get_all_users(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, username, first_name, balance, premium_balance, subscription_type, subscription_until FROM users")
            return cursor.fetchall()

    def get_search_stats(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM search_history")
            total = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(DISTINCT user_id) FROM search_history")
            users = cursor.fetchone()[0]
            return total, users

    def save_search_history(self, user_id: int, search_type: str, query: str, result: str):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO search_history (user_id, search_type, query, result) VALUES (?, ?, ?, ?)", (user_id, search_type, query, result))
            conn.commit()

    def create_promo(self, code, reward_type, reward_value, reward_label, max_activations=1):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            expires = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("INSERT INTO promo_codes (code, reward_type, reward_value, reward_label, max_activations, expires_at) VALUES (?, ?, ?, ?, ?, ?)", (code, reward_type, reward_value, reward_label, max_activations, expires))
            conn.commit()

    def use_promo(self, code, user_id):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM promo_codes WHERE code = ? AND is_active = 1", (code,))
            promo = cursor.fetchone()
            if not promo:
                return None, "Промокод не найден"
            expires = datetime.strptime(promo[6], "%Y-%m-%d %H:%M:%S")
            if expires < datetime.now():
                return None, "Срок действия промокода истёк"
            if promo[5] >= promo[4]:
                return None, "Промокод больше не активен"
            cursor.execute("SELECT * FROM used_promocodes WHERE user_id = ? AND code = ?", (user_id, code))
            if cursor.fetchone():
                return None, "Вы уже использовали этот промокод"
            cursor.execute("INSERT INTO used_promocodes (user_id, code) VALUES (?, ?)", (user_id, code))
            cursor.execute("UPDATE promo_codes SET used_count = used_count + 1 WHERE code = ?", (code,))
            conn.commit()
            return promo, None

    def get_all_promos(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM promo_codes ORDER BY created_at DESC")
            return cursor.fetchall()

db = Database(DATABASE_PATH)

# ==================== FACE SEARCH КЛИЕНТ ====================

class FaceSearchClient:
    def __init__(self):
        self.base_url = FACE_API_BASE
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "Referer": "https://similarfaces.me/",
            "Origin": "https://similarfaces.me"
        })
    
    def detect_faces(self, image_data: bytes) -> Dict[str, Any]:
        try:
            if len(image_data) > FACE_MAX_FILE_SIZE:
                return {"success": False, "error": f"Файл слишком большой. Максимум: {FACE_MAX_FILE_SIZE // (1024*1024)}MB"}
            
            files = {
                "image": ("photo.jpg", image_data, "image/jpeg")
            }
            
            response = self.session.post(
                f"{self.base_url}{FACE_DETECT_ENDPOINT}",
                files=files,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                return {"success": True, "data": data}
            elif response.status_code == 403:
                return {"success": False, "error": "Доступ запрещён (403). Возможно, требуется обновить API ключ или сайт изменил эндпоинты."}
            else:
                return {"success": False, "error": f"HTTP {response.status_code}: {response.text[:200]}"}
                
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Превышен таймаут ожидания"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Ошибка подключения к Face Search API"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def search_faces(self, face_data: Dict) -> Dict[str, Any]:
        try:
            response = self.session.post(
                f"{self.base_url}{FACE_SEARCH_ENDPOINT}",
                json=face_data,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                return {"success": True, "data": data}
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
                
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Превышен таймаут ожидания"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Ошибка подключения к Face Search API"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def search_photo(self, image_data: bytes) -> Dict[str, Any]:
        try:
            if len(image_data) < 100:
                return {"success": False, "error": "Файл слишком маленький или повреждён"}
            
            detect_result = self.detect_faces(image_data)
            if not detect_result.get("success"):
                return detect_result
            
            faces = detect_result.get("data", {}).get("faces", [])
            if not faces:
                return {"success": False, "error": "Лица не обнаружены на фото"}
            
            face_data = faces[0]
            search_result = self.search_faces(face_data)
            if not search_result.get("success"):
                return search_result
            
            return {
                "success": True,
                "data": {
                    "detected_faces": len(faces),
                    "face_data": face_data,
                    "search_results": search_result.get("data", {})
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def format_result(self, result: Dict) -> str:
        if not result.get("success"):
            return f"❌ Ошибка: {result.get('error', 'Неизвестная ошибка')}"
        
        data = result.get("data", {})
        if not data:
            return "❌ Данные не найдены"
        
        lines = ["📸 ПОИСК ПО ЛИЦУ", ""]
        
        if "detected_faces" in data:
            lines.append(f"👤 Обнаружено лиц: {data['detected_faces']}")
            lines.append("")
        
        search_results = data.get("search_results", {})
        if search_results:
            if "results" in search_results and search_results["results"]:
                lines.append("🔗 ПОХОЖИЕ ЛИЦА:")
                for i, result_item in enumerate(search_results["results"][:5], 1):
                    if isinstance(result_item, dict):
                        lines.append(f"├ {i}. Найдено совпадение:")
                        for key, value in result_item.items():
                            if value and str(value).strip():
                                if key == "similarity" or key == "score":
                                    lines.append(f"│  └ Сходство: {value}%")
                                elif key == "url" or key == "link" or key == "source_url":
                                    lines.append(f"│  └ Ссылка: {value}")
                                elif key == "name" or key == "title" or key == "full_name":
                                    lines.append(f"│  └ Имя: {value}")
                                elif key == "source" or key == "platform" or key == "site":
                                    lines.append(f"│  └ Источник: {value}")
                                elif key == "photo" or key == "image" or key == "avatar":
                                    lines.append(f"│  └ Фото: {value}")
                                else:
                                    lines.append(f"│  └ {key}: {value}")
                    else:
                        lines.append(f"├ {i}. {result_item}")
                    lines.append("")
            elif "matches" in search_results:
                lines.append("🔗 ПОХОЖИЕ ЛИЦА:")
                for i, match in enumerate(search_results["matches"][:5], 1):
                    if isinstance(match, dict):
                        lines.append(f"├ {i}. Совпадение:")
                        for key, value in match.items():
                            if value and str(value).strip():
                                if key == "similarity" or key == "score":
                                    lines.append(f"│  └ Сходство: {value}%")
                                elif key == "url" or key == "link":
                                    lines.append(f"│  └ Ссылка: {value}")
                                elif key == "name" or key == "title":
                                    lines.append(f"│  └ Имя: {value}")
                                else:
                                    lines.append(f"│  └ {key}: {value}")
                    else:
                        lines.append(f"├ {i}. {match}")
                    lines.append("")
            else:
                lines.append("🔗 РЕЗУЛЬТАТЫ ПОИСКА:")
                for key, value in search_results.items():
                    if value and str(value).strip() and key != "results" and key != "matches":
                        nice_key = key.replace("_", " ").title()
                        if isinstance(value, list):
                            lines.append(f"├ {nice_key}: {', '.join([str(v) for v in value[:3]])}")
                        elif isinstance(value, dict):
                            lines.append(f"├ {nice_key}:")
                            for k, v in value.items():
                                if v and str(v).strip():
                                    lines.append(f"│  └ {k}: {v}")
                        else:
                            lines.append(f"├ {nice_key}: {value}")
        
        if len(lines) <= 2:
            lines.append("❌ Похожие лица не найдены")
        
        return "\n".join(lines)

# ==================== VK OSINT TOOL ====================

class VKOSINTTool:
    def __init__(self):
        self.vk_token = VK_TOKEN
        self.vk_version = VK_API_VERSION
        self.base_url = "https://api.vk.com/method/"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
    
    def _request(self, method: str, params: dict) -> dict:
        params = {
            **params,
            "access_token": self.vk_token,
            "v": self.vk_version
        }
        
        try:
            response = self.session.get(f"{self.base_url}{method}", params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if "error" in data:
                return {"error": data["error"].get("error_msg", "Unknown error")}
            
            return data.get("response", {})
        except Exception as e:
            return {"error": str(e)}
    
    def _extract_vk_id(self, vk_id: str) -> str:
        """Извлекает числовой ID из различных форматов"""
        vk_id = str(vk_id).strip()
        
        if "vk.com/" in vk_id:
            match = re.search(r'vk\.com/(?:id)?(\d+)', vk_id)
            if match:
                return match.group(1)
            match = re.search(r'vk\.com/([a-zA-Z0-9_\.]+)', vk_id)
            if match:
                username = match.group(1)
                try:
                    user = self._request("users.get", {
                        "user_ids": username,
                        "fields": "id"
                    })
                    if user and not user.get("error") and isinstance(user, list) and len(user) > 0:
                        return str(user[0].get("id"))
                except:
                    pass
                return username
        
        if vk_id.isdigit():
            return vk_id
        
        try:
            user = self._request("users.get", {
                "user_ids": vk_id,
                "fields": "id"
            })
            if user and not user.get("error") and isinstance(user, list) and len(user) > 0:
                return str(user[0].get("id"))
        except:
            pass
        
        return vk_id
    
    def search(self, vk_id: str) -> Dict[str, Any]:
        vk_id = self._extract_vk_id(vk_id)
        
        result = {
            "query": vk_id,
            "modules": {}
        }
        
        # 1. Основная информация
        try:
            user = self._request("users.get", {
                "user_ids": vk_id,
                "fields": "photo_max,verified,sex,bdate,city,country,home_town,status,education,about,interests,music,movies,books,games,online,last_seen,followers_count,occupation,relation,personal,schools,universities"
            })
            
            if user and not user.get("error"):
                user_data = user[0] if isinstance(user, list) and len(user) > 0 else user
                if isinstance(user_data, dict):
                    result["modules"]["user_info"] = {
                        "success": True,
                        "data": {
                            "id": user_data.get("id"),
                            "first_name": user_data.get("first_name", ""),
                            "last_name": user_data.get("last_name", ""),
                            "domain": user_data.get("domain", ""),
                            "sex": "Женский" if user_data.get("sex") == 1 else "Мужской" if user_data.get("sex") == 2 else "Не указан",
                            "bdate": user_data.get("bdate", "Не указана"),
                            "city": user_data.get("city", {}).get("title", "Не указан"),
                            "country": user_data.get("country", {}).get("title", "Не указана"),
                            "home_town": user_data.get("home_town", "Не указан"),
                            "status": user_data.get("status", "Нет статуса"),
                            "about": user_data.get("about", ""),
                            "interests": user_data.get("interests", ""),
                            "music": user_data.get("music", ""),
                            "movies": user_data.get("movies", ""),
                            "books": user_data.get("books", ""),
                            "games": user_data.get("games", ""),
                            "verified": user_data.get("verified", 0) == 1,
                            "photo": user_data.get("photo_max", ""),
                            "online": user_data.get("online", 0) == 1,
                            "followers_count": user_data.get("followers_count", 0),
                            "last_seen": user_data.get("last_seen", {}).get("time", 0)
                        }
                    }
        except Exception as e:
            result["modules"]["user_info"] = {"success": False, "error": str(e)}
        
        # 2. Группы
        try:
            groups = self._request("groups.get", {
                "user_id": vk_id,
                "extended": 1,
                "fields": "name,members_count",
                "count": 50
            })
            
            if groups and not groups.get("error"):
                items = groups.get("items", [])
                result["modules"]["groups"] = {
                    "success": True,
                    "data": {
                        "count": groups.get("count", 0),
                        "groups": [{
                            "id": g.get("id"),
                            "name": g.get("name", "Без названия"),
                            "members_count": g.get("members_count", 0)
                        } for g in items[:20]]
                    }
                }
        except Exception as e:
            result["modules"]["groups"] = {"success": False, "error": str(e)}
        
        # 3. Посты
        try:
            wall = self._request("wall.get", {
                "owner_id": vk_id,
                "count": 20,
                "extended": 1
            })
            
            if wall and not wall.get("error"):
                posts = wall.get("items", [])
                result["modules"]["wall"] = {
                    "success": True,
                    "data": {
                        "count": len(posts),
                        "posts": [{
                            "id": p.get("id"),
                            "date": p.get("date"),
                            "text": p.get("text", ""),
                            "likes": p.get("likes", {}).get("count", 0),
                            "reposts": p.get("reposts", {}).get("count", 0),
                            "views": p.get("views", {}).get("count", 0),
                            "comments": p.get("comments", {}).get("count", 0),
                            "link": f"https://vk.com/wall{vk_id}_{p.get('id')}"
                        } for p in posts[:10]]
                    }
                }
        except Exception as e:
            result["modules"]["wall"] = {"success": False, "error": str(e)}
        
        # 4. Друзья
        try:
            friends = self._request("friends.get", {
                "user_id": vk_id,
                "count": 20,
                "fields": "online"
            })
            
            if friends and not friends.get("error"):
                items = friends.get("items", [])
                result["modules"]["friends"] = {
                    "success": True,
                    "data": {
                        "count": friends.get("count", 0),
                        "friends": [{
                            "id": f.get("id"),
                            "first_name": f.get("first_name", ""),
                            "last_name": f.get("last_name", ""),
                            "online": f.get("online", 0) == 1
                        } for f in items[:10]]
                    }
                }
        except Exception as e:
            result["modules"]["friends"] = {"success": False, "error": str(e)}
        
        # 5. Внешние поиски
        try:
            url = f"https://looka.one/vk_user/id{vk_id}"
            response = self.session.get(url, timeout=15, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3",
                "Accept-Encoding": "gzip, deflate",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1"
            })
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")
                info = soup.find("div", class_="profile-info")
                if info:
                    text = info.get_text(" ", strip=True)
                    result["modules"]["looka"] = {"success": True, "data": {"source": "Looka.one", "info": text[:500]}}
        except:
            result["modules"]["looka"] = {"success": False, "error": "Недоступен"}
        
        return result
    
    def format_result(self, result: Dict) -> str:
        if not result:
            return "❌ Данные не найдены"
        
        lines = ["🔗 VK OSINT РЕЗУЛЬТАТЫ", ""]
        
        user_info = result.get("modules", {}).get("user_info", {})
        if user_info.get("success"):
            data = user_info.get("data", {})
            lines.append("👤 ОСНОВНАЯ ИНФОРМАЦИЯ")
            lines.append(f"├ ФИО: {data.get('first_name', '')} {data.get('last_name', '')}")
            lines.append(f"├ ID: {data.get('id', '')}")
            lines.append(f"├ Пол: {data.get('sex', 'Не указан')}")
            lines.append(f"├ ДР: {data.get('bdate', 'Не указана')}")
            lines.append(f"├ Город: {data.get('city', 'Не указан')}")
            lines.append(f"├ Онлайн: {'🟢 Да' if data.get('online') else '⚪ Нет'}")
            if data.get('about'):
                lines.append(f"├ О себе: {data.get('about', '')[:200]}")
            lines.append("")
        
        groups = result.get("modules", {}).get("groups", {})
        if groups.get("success"):
            data = groups.get("data", {})
            lines.append(f"📚 ГРУППЫ ({data.get('count', 0)})")
            for g in data.get("groups", [])[:10]:
                lines.append(f"├ {g.get('name', 'Без названия')} (участников: {g.get('members_count', 0)})")
            lines.append("")
        
        wall = result.get("modules", {}).get("wall", {})
        if wall.get("success"):
            data = wall.get("data", {})
            lines.append(f"📝 ПОСТЫ ({data.get('count', 0)})")
            for p in data.get("posts", [])[:5]:
                text = p.get('text', '')[:100]
                if text:
                    lines.append(f"├ {text}...")
                lines.append(f"│  👍 {p.get('likes', 0)} 💬 {p.get('comments', 0)} 🔁 {p.get('reposts', 0)}")
            lines.append("")
        
        friends = result.get("modules", {}).get("friends", {})
        if friends.get("success"):
            data = friends.get("data", {})
            lines.append(f"👥 ДРУЗЬЯ ({data.get('count', 0)})")
            for f in data.get("friends", [])[:10]:
                status = "🟢" if f.get('online') else "⚪"
                lines.append(f"├ {status} {f.get('first_name', '')} {f.get('last_name', '')}")
            lines.append("")
        
        looka = result.get("modules", {}).get("looka", {})
        if looka.get("success"):
            data = looka.get("data", {})
            lines.append("🔍 LOOKA.ONE")
            info = data.get('info', '')[:300]
            if info:
                lines.append(f"├ {info}")
            lines.append("")
        
        return "\n".join(lines) if len(lines) > 2 else "❌ Данные не найдены"

# ==================== ВСЕ API КЛИЕНТЫ ====================

class JitlerSearch:
    def __init__(self, api_key: str):
        self.base_url = "https://api.jitler.top"
        self.api_key = api_key
        self.headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        self.session = requests.Session()
    
    def search(self, search_type: str, query: str, page: int = 1) -> Dict[str, Any]:
        try:
            response = self.session.post(f"{self.base_url}/search", headers=self.headers, json={"type": search_type, "query": query, "page": page}, timeout=30)
            response.raise_for_status()
            data = response.json()
            if "response" in data:
                return data
            elif "id" in data:
                return self._get_result(data["id"])
            return data
        except Exception as e:
            return {"error": str(e)}
    
    def _get_result(self, task_id: int, max_wait: int = 30) -> Dict[str, Any]:
        waited = 0
        while waited < max_wait:
            try:
                response = self.session.get(f"{self.base_url}/search/{task_id}", headers=self.headers, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if "response" in data:
                        return data
                elif response.status_code == 501:
                    time.sleep(2)
                    waited += 2
                    continue
                else:
                    return {"error": f"HTTP {response.status_code}"}
            except Exception as e:
                return {"error": str(e)}
        return {"error": "Время ожидания истекло"}

class MultiJitler:
    def __init__(self, keys: List[str]):
        self.keys = keys
    
    def search(self, search_type: str, query: str, page: int = 1) -> Dict[str, Any]:
        for key in self.keys:
            client = JitlerSearch(key)
            result = client.search(search_type, query, page)
            if "error" not in result:
                return result
        return {"error": "Все ключи Jitler не работают"}

class SeonFraudChecker:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.seon.io/SeonRestService/phone-api/v2"
        self.headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    
    def check_phone(self, phone: str) -> dict:
        clean_phone = self._clean_phone(phone)
        try:
            response = requests.post(self.base_url, json={"phone": clean_phone, "config": {"timeout": 5000, "priority_timeout": 5000, "include": "cnam_lookup"}}, headers=self.headers, timeout=30)
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _clean_phone(self, phone: str) -> str:
        digits = ''.join(filter(str.isdigit, phone))
        if digits.startswith('8') and len(digits) == 11:
            return '7' + digits[1:]
        elif digits.startswith('9') and len(digits) == 10:
            return '7' + digits
        elif digits.startswith('7') and len(digits) == 11:
            return digits
        return digits[-11:] if len(digits) >= 11 else digits

class NightSearchClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.url = "https://nightsearch.life/api/search"
        self.headers = {"X-API-Key": api_key, "Content-Type": "application/json; charset=utf-8"}
    
    def search(self, query: str, search_type: str = "phone") -> Dict[str, Any]:
        if search_type == "phone":
            query = re.sub(r'[^\d+]', '', query)
            if not query.startswith('+'):
                query = '+' + query
        try:
            response = requests.post(self.url, json={"query": query, "search_type": search_type}, headers=self.headers, timeout=30)
            return response.json()
        except Exception as e:
            return {"error": str(e)}

class LeakCheckClient:
    def __init__(self):
        self.api_url = "http://leakcheck.net/api/public"
        self.api_key = LEAKCHECK_API_KEY
    
    def search_phone(self, phone: str) -> Dict:
        try:
            response = requests.get(self.api_url, params={"key": self.api_key, "check": phone}, timeout=20)
            response.raise_for_status()
            data = response.json()
            sources = [{"name": s.get("name", "unknown"), "date": s.get("date", "unknown")} for s in data.get("sources", [])]
            return {"success": True, "phone": phone, "sources": sources}
        except Exception as e:
            return {"success": False, "error": str(e)}

class TruecallerAPI:
    def __init__(self, installation_id: str = None):
        self.installation_id = installation_id or TRUECALLER_INSTALLATION_ID
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Truecaller/11.2.6 (Android/8.0)', 'Accept': 'application/json', 'Accept-Language': 'ru-RU,ru;q=0.9'})
    
    def search(self, phone: str):
        normalized = self._normalize_phone(phone)
        params = {'q': normalized, 'countryCode': 'RU', 'type': '4', 'encoding': 'json', 'installationId': self.installation_id, 'platform': 'android', 'sdk': '1', 'stacktrace': 'false'}
        try:
            response = self.session.get("https://search5-noneu.truecaller.com/v2/search", params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'data' in data and data['data']:
                    record = data['data'][0]
                    return {'success': True, 'name': record.get('name'), 'phone': record.get('phoneNumber'), 'country': record.get('countryCode'), 'carrier': record.get('carrier'), 'spam': record.get('spam', False), 'spam_count': record.get('spamCount', 0)}
            return {'success': False, 'error': f'HTTP {response.status_code}'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _normalize_phone(self, phone: str) -> str:
        clean = re.sub(r'[^\d+]', '', phone)
        if clean.startswith('8'):
            clean = '7' + clean[1:]
        if not clean.startswith('+'):
            clean = '+' + clean
        return clean

class VKParser:
    @staticmethod
    def parse_vk_id(value: str) -> str:
        value = value.strip().lower()
        match = re.search(r"id(\d+)", value)
        if match:
            return match.group(1)
        if value.isdigit():
            return value
        return ""

class LookaVKClient:
    BASE_URL = "https://looka.one/vk_user/id{}"
    HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    
    @staticmethod
    def search(vk_id: str) -> Dict:
        try:
            vk_id = VKParser.parse_vk_id(vk_id)
            if not vk_id:
                return {"success": False, "error": "Invalid VK ID"}
            response = requests.get(LookaVKClient.BASE_URL.format(vk_id), headers=LookaVKClient.HEADERS, timeout=20)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            info = soup.find("div", class_="profile-info")
            if info:
                result = info.get_text(" ", strip=True)
            else:
                content = soup.find("main") or soup.find("article")
                if not content:
                    return {"success": False, "error": "Info not found"}
                result = content.get_text(" ", strip=True)
            for phrase in ["Ориентировочное положение на карте", "Эта страница создана на лету", "Сайт Looka.one НЕ собирает"]:
                result = result.replace(phrase, "")
            result = re.sub(r"\s+", " ", result).strip()
            return {"success": True, "data": {"url": LookaVKClient.BASE_URL.format(vk_id), "info": result}}
        except Exception as e:
            return {"success": False, "error": str(e)}

class OnliVKClient:
    BASE_URL = "https://onli-vk.ru/id{}"
    HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    PATTERNS = [r"Offline[^.]*?последняя активность[^.]*", r"Online[^.]*", r"Оффлайн[^.]*?последняя активность[^.]*", r"Онлайн[^.]*", r"послед.*активность[^.]*", r"был.*в сети[^.]*", r"была.*в сети[^.]*"]
    
    @staticmethod
    def search(vk_id: str) -> Dict:
        try:
            vk_id = VKParser.parse_vk_id(vk_id)
            if not vk_id:
                return {"success": False, "error": "Invalid VK ID"}
            response = requests.get(OnliVKClient.BASE_URL.format(vk_id), headers=OnliVKClient.HEADERS, timeout=20)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            for line in soup.get_text("\n").splitlines():
                line_clean = " ".join(line.strip().split())
                if not line_clean or len(line_clean) < 5:
                    continue
                for pattern in OnliVKClient.PATTERNS:
                    match = re.search(pattern, line_clean, re.IGNORECASE)
                    if match:
                        return {"success": True, "data": {"url": OnliVKClient.BASE_URL.format(vk_id), "activity": " ".join(match.group(0).split())}}
            return {"success": True, "data": {"url": OnliVKClient.BASE_URL.format(vk_id), "activity": "Информация не найдена"}}
        except Exception as e:
            return {"success": False, "error": str(e)}

class PoiskiProVKClient:
    BASE_URL = "https://poiski.pro/vk/user/id{}"
    HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    
    @staticmethod
    def search(vk_id: str) -> Dict:
        try:
            vk_id = VKParser.parse_vk_id(vk_id)
            if not vk_id:
                return {"success": False, "error": "Invalid VK ID"}
            response = requests.get(PoiskiProVKClient.BASE_URL.format(vk_id), headers=PoiskiProVKClient.HEADERS, timeout=20)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            if "Страница не существует или удалена" in soup.get_text():
                return {"success": True, "data": {"url": PoiskiProVKClient.BASE_URL.format(vk_id), "info": "Страница не существует или удалена"}}
            for tag in soup(["script", "style"]):
                tag.decompose()
            lines = [l.strip() for l in soup.get_text("\n").splitlines() if l.strip() and len(l.strip()) > 3]
            return {"success": True, "data": {"url": PoiskiProVKClient.BASE_URL.format(vk_id), "info": "\n".join(lines)}}
        except Exception as e:
            return {"success": False, "error": str(e)}

class TopdbVKClient:
    BASE_URL = "http://topdb.ru/id{}"
    HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    
    @staticmethod
    def search(vk_id: str) -> Dict:
        try:
            vk_id = VKParser.parse_vk_id(vk_id)
            if not vk_id:
                return {"success": False, "error": "Invalid VK ID"}
            response = requests.get(TopdbVKClient.BASE_URL.format(vk_id), headers=TopdbVKClient.HEADERS, timeout=20)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")
            result = {"url": TopdbVKClient.BASE_URL.format(vk_id)}
            name_tag = soup.find("h1")
            if name_tag:
                result["name"] = name_tag.get_text(strip=True)
            for div in soup.find_all(["div", "p", "span"]):
                text = div.get_text(strip=True)
                if ":" in text and len(text) < 200:
                    parts = text.split(":", 1)
                    if len(parts) == 2:
                        key = parts[0].strip()
                        value = parts[1].strip()
                        if key and value and len(key) < 30:
                            result[key] = value
            followers_match = re.search(r"(\d+)\s*(?:подписчиков|подписчика|followers)", soup.get_text(), re.I)
            if followers_match:
                result["подписчики"] = followers_match.group(0).strip()
            birthday_match = re.search(r"(\d{2}\.\d{2})(?:\s|$)", soup.get_text())
            if birthday_match:
                result["день рождения"] = birthday_match.group(1)
            city_match = re.search(r"(?:г\.|город|city)\s*[:.]?\s*([А-Яа-яA-Za-z\-]+)", soup.get_text(), re.I)
            if city_match:
                result["город"] = city_match.group(1).strip()
            return {"success": True, "data": result}
        except Exception as e:
            return {"success": False, "error": str(e)}

class ProxyNovaClient:
    API_URL = "https://api.proxynova.com/comb"
    
    @staticmethod
    def search_phone(phone: str) -> Dict:
        try:
            response = requests.get(ProxyNovaClient.API_URL, params={"query": phone}, timeout=20)
            response.raise_for_status()
            data = response.json()
            results = []
            seen = set()
            for line in data.get("lines", []):
                if ":" not in line:
                    continue
                email, password = line.split(":", 1)
                email = email.strip()
                password = password.strip()
                key = (email.lower(), password)
                if key in seen:
                    continue
                seen.add(key)
                results.append({"email": email, "password": password, "domain": email.split("@")[-1] if "@" in email else ""})
            return {"success": True, "phone": phone, "count": len(results), "results": results[:5]}
        except Exception as e:
            return {"success": False, "error": str(e)}

class ProzvonkaClient:
    BASE_URL = "https://prozvonka.com/nomer-telefona/{}"
    HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    
    @staticmethod
    def search(phone: str) -> Dict:
        try:
            digits = re.sub(r"\D", "", phone)
            if len(digits) < 10:
                return {"success": False, "error": "Номер закороткий"}
            if len(digits) == 11 and digits.startswith("8"):
                digits = "7" + digits[1:]
            elif len(digits) == 10:
                digits = "7" + digits
            response = requests.get(ProzvonkaClient.BASE_URL.format(digits), headers=ProzvonkaClient.HEADERS, timeout=20, allow_redirects=True)
            if response.status_code == 404:
                return {"success": True, "data": {"phone": digits, "status": "not_found"}}
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            full_text = soup.get_text(" ", strip=True)
            info = {"region": "", "operator": "", "views": 0, "total_reviews": 0}
            views_match = re.search(r"Просмотров:\s*(\d+)", full_text)
            if views_match:
                info["views"] = int(views_match.group(1))
            reviews_match = re.search(r"Отзывов:\s*(\d+)", full_text)
            if reviews_match:
                info["total_reviews"] = int(reviews_match.group(1))
            region_match = re.search(r"Регион:\s*(.+?)(?:\s*Оператор:|$)", full_text)
            if region_match:
                info["region"] = region_match.group(1).strip()
            operator_match = re.search(r"Оператор:\s*(.+?)(?:\s*Оставить|$)", full_text)
            if operator_match:
                info["operator"] = operator_match.group(1).strip()
            return {"success": True, "data": {"phone": digits, "info": info}}
        except Exception as e:
            return {"success": False, "error": str(e)}

class ZvoniliClient:
    BASE_URL = "https://zvonili.com/phone/{}"
    HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    
    @staticmethod
    def search(phone: str) -> Dict:
        try:
            digits = re.sub(r"\D", "", phone)
            if len(digits) < 10:
                return {"success": False, "error": "Номер закороткий"}
            if len(digits) == 11 and digits.startswith("8"):
                digits = "7" + digits[1:]
            elif len(digits) == 10:
                digits = "7" + digits
            formatted = f"+{digits}"
            response = requests.get(ZvoniliClient.BASE_URL.format(formatted), headers=ZvoniliClient.HEADERS, timeout=20)
            if response.status_code == 404:
                return {"success": True, "data": {"phone": formatted, "status": "not_found"}}
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            full_text = soup.get_text("\n", strip=True)
            info = {"rating": "", "views": 0, "total_reviews": 0}
            rating_match = re.search(r"Рейтинг номера:\s*([\d.]+)/5", full_text)
            if rating_match:
                info["rating"] = rating_match.group(1)
            views_match = re.search(r"Просмотров:\s*(\d+)", full_text)
            if views_match:
                info["views"] = int(views_match.group(1))
            reviews_match = re.search(r"Отзывов:\s*(\d+)", full_text)
            if reviews_match:
                info["total_reviews"] = int(reviews_match.group(1))
            return {"success": True, "data": {"phone": formatted, "info": info}}
        except Exception as e:
            return {"success": False, "error": str(e)}

class VoxlinkClient:
    @staticmethod
    def search(phone: str) -> Dict:
        try:
            response = requests.get("http://num.voxlink.ru/get/", params={"num": phone}, timeout=20)
            response.raise_for_status()
            data = response.json()
            return {"success": True, "data": {"operator": data.get("operator", "unknown"), "region": data.get("region", "unknown"), "code": data.get("code", "unknown")}}
        except Exception as e:
            return {"success": False, "error": str(e)}

class DarkAIOpsEngine:
    def __init__(self):
        self.shodan_keys = SHODAN_KEYS
        self.current_shodan_idx = 0
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'DarkAI-BlackOps/6.9.4'})
    
    def get_current_shodan_key(self):
        return self.shodan_keys[self.current_shodan_idx]
    
    def rotate_shodan_key(self):
        self.current_shodan_idx = (self.current_shodan_idx + 1) % len(self.shodan_keys)
    
    def _search_ip_alternative(self, ip: str) -> Optional[Dict]:
        try:
            response = self.session.get(f"https://ipinfo.io/{ip}/json", timeout=8)
            if response.status_code == 200:
                data = response.json()
                if data and "ip" in data:
                    return {
                        "ip": data.get("ip", ip),
                        "city": data.get("city", ""),
                        "region": data.get("region", ""),
                        "country": data.get("country", ""),
                        "org": data.get("org", ""),
                        "loc": data.get("loc", ""),
                        "timezone": data.get("timezone", "")
                    }
        except Exception as e:
            logger.debug(f"ipinfo error: {e}")
        
        try:
            response = self.session.get(f"http://ip-api.com/json/{ip}?fields=status,message,country,regionName,city,isp,org,as,mobile,proxy,hosting,query", timeout=8)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "success":
                    return {
                        "ip": data.get("query", ip),
                        "city": data.get("city", ""),
                        "region": data.get("regionName", ""),
                        "country": data.get("country", ""),
                        "org": data.get("org", ""),
                        "isp": data.get("isp", ""),
                        "asn": data.get("as", ""),
                        "mobile": data.get("mobile", False),
                        "proxy": data.get("proxy", False),
                        "hosting": data.get("hosting", False)
                    }
        except Exception as e:
            logger.debug(f"ip-api error: {e}")
        
        return None
    
    def search_ip(self, ip: str) -> Dict:
        try:
            if not re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', ip):
                return {"success": False, "error": "Invalid IP format"}
            
            result = {"ip": ip, "timestamp": datetime.now().isoformat()}
            
            shodan_data = self._search_shodan(ip)
            if shodan_data:
                result["shodan"] = shodan_data
                result["source"] = "shodan"
            else:
                alt_data = self._search_ip_alternative(ip)
                if alt_data:
                    result.update(alt_data)
                    result["source"] = "alternative"
                else:
                    try:
                        response = self.session.get(f"http://ip-api.com/json/{ip}", timeout=5)
                        if response.status_code == 200:
                            data = response.json()
                            if data.get("status") == "success":
                                result.update({
                                    "country": data.get("country", ""),
                                    "region": data.get("regionName", ""),
                                    "city": data.get("city", ""),
                                    "org": data.get("org", ""),
                                    "isp": data.get("isp", ""),
                                    "source": "ip-api"
                                })
                    except:
                        pass
            
            return {"success": True, "data": result}
            
        except Exception as e:
            logger.error(f"IP search error: {e}")
            return {"success": False, "error": str(e)}
    
    def _search_shodan(self, ip: str) -> Optional[Dict]:
        for attempt in range(len(self.shodan_keys)):
            try:
                key = self.get_current_shodan_key()
                if not key or key == "YOUR_SHODAN_API_KEY":
                    self.rotate_shodan_key()
                    continue
                    
                response = self.session.get(
                    f"https://api.shodan.io/shodan/host/{ip}",
                    params={"key": key},
                    timeout=10
                )
                
                if response.status_code == 200:
                    data = response.json()
                    result = {}
                    
                    for key, label in [
                        ('ip_str', 'ip'), ('asn', 'asn'), ('org', 'organization'),
                        ('isp', 'isp'), ('os', 'os'), ('country_name', 'country'),
                        ('city', 'city'), ('region_name', 'region'),
                        ('last_update', 'last_seen')
                    ]:
                        if key in data and data[key]:
                            result[label] = data[key]
                    
                    if 'ports' in data and data['ports']:
                        result['open_ports'] = sorted(data['ports'])[:20]
                    
                    if 'vulns' in data and data['vulns']:
                        result['vulnerabilities'] = list(data['vulns'].keys())[:10]
                    
                    return result
                    
                elif response.status_code in [401, 429]:
                    self.rotate_shodan_key()
                    continue
                else:
                    self.rotate_shodan_key()
                    continue
                    
            except Exception as e:
                logger.warning(f"Shodan error: {e}")
                self.rotate_shodan_key()
                continue
        
        return None

class DepSearchClient:
    def __init__(self, api_token: str):
        self.api_token = api_token
        self.base_url = "https://api.depsearch.sbs"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "FISH-OSINT/1.0"})
    
    def _make_request(self, endpoint: str, params: dict = None) -> Dict[str, Any]:
        try:
            if params:
                query_string = "&".join([f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items() if v])
                url = f"{self.base_url}{endpoint}?{query_string}&token={self.api_token}"
            else:
                url = f"{self.base_url}{endpoint}?token={self.api_token}"
            
            response = self.session.get(url, timeout=30)
            if response.status_code == 200:
                return response.json()
            return {"error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"error": str(e)}
    
    def search(self, query: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": query, "lang": lang})
    
    def search_phone(self, phone: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": phone, "type": "phone", "lang": lang})
    
    def search_email(self, email: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": email, "type": "email", "lang": lang})
    
    def search_nick(self, nick: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": nick, "type": "nick", "lang": lang})
    
    def search_name(self, name: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": name, "type": "name", "lang": lang})
    
    def search_passport(self, passport: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": passport, "type": "passport", "lang": lang})
    
    def search_inn(self, inn: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": inn, "type": "inn", "lang": lang})
    
    def search_snils(self, snils: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": snils, "type": "snils", "lang": lang})
    
    def search_vin(self, vin: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": vin, "type": "vin", "lang": lang})
    
    def search_car_number(self, car_number: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": car_number, "type": "car_number", "lang": lang})
    
    def search_ip(self, ip: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": ip, "type": "ip", "lang": lang})
    
    def search_telegram(self, telegram_id: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": telegram_id, "type": "telegram", "lang": lang})
    
    def search_vk(self, vk_id: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": vk_id, "type": "vk", "lang": lang})
    
    def search_card(self, card_number: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": card_number, "type": "card", "lang": lang})
    
    def search_imei(self, imei: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": imei, "type": "imei", "lang": lang})
    
    def search_address(self, address: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": address, "type": "address", "lang": lang})
    
    def search_social(self, username: str, lang: str = "ru") -> Dict[str, Any]:
        return self._make_request("/quest", {"quest": username, "type": "social", "lang": lang})
    
    def get_results_list(self, data: Dict) -> List[Dict]:
        results = []
        if data.get("error"):
            return results
        if "results" in data and data["results"]:
            items = data["results"]
            if isinstance(items, list):
                for item in items[:10]:
                    if isinstance(item, dict):
                        flat_data = {}
                        for key, value in item.items():
                            if value and str(value).strip():
                                if isinstance(value, list):
                                    flat_data[key] = ", ".join([str(v) for v in value[:3]])
                                else:
                                    flat_data[key] = value
                        if flat_data:
                            results.append(flat_data)
                    elif isinstance(item, str):
                        results.append({"info": item})
        if "data" in data and data["data"]:
            data_item = data["data"]
            if isinstance(data_item, dict):
                flat_data = {}
                for key, value in data_item.items():
                    if value and str(value).strip():
                        if isinstance(value, list):
                            flat_data[key] = ", ".join([str(v) for v in value[:3]])
                        else:
                            flat_data[key] = value
                if flat_data:
                    results.append(flat_data)
        return results[:10]

class RaidFindClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.raidfind.cc/v1"
        self.headers = {
            "X-API-Key": api_key,
            "User-Agent": "IntelBot/2.0",
            "Content-Type": "application/json"
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def _make_request(self, search_type: str, query: str, **kwargs) -> Dict[str, Any]:
        try:
            payload = {"query": query.strip(), "search_type": search_type}
            payload.update(kwargs)
            response = self.session.post(f"{self.base_url}/search", json=payload, timeout=30)
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            elif response.status_code == 429:
                return {"success": False, "error": "Превышен лимит запросов"}
            elif response.status_code == 401:
                return {"success": False, "error": "Неверный API ключ"}
            elif response.status_code == 404:
                return {"success": False, "error": "Данные не найдены"}
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Превышен таймаут ожидания"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Ошибка подключения к RaidFind API"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def search_phone(self, phone: str) -> Dict[str, Any]:
        return self._make_request("phone", phone)
    
    def search_email(self, email: str) -> Dict[str, Any]:
        return self._make_request("email", email)
    
    def search_name(self, name: str) -> Dict[str, Any]:
        return self._make_request("name", name)
    
    def search_nick(self, nick: str) -> Dict[str, Any]:
        return self._make_request("nick", nick)
    
    def search_vk(self, vk_id: str) -> Dict[str, Any]:
        return self._make_request("vk", vk_id)
    
    def search_ip(self, ip: str) -> Dict[str, Any]:
        return self._make_request("ip", ip)
    
    def search_passport(self, passport: str) -> Dict[str, Any]:
        return self._make_request("passport", passport)
    
    def search_inn(self, inn: str) -> Dict[str, Any]:
        return self._make_request("inn", inn)
    
    def search_snils(self, snils: str) -> Dict[str, Any]:
        return self._make_request("snils", snils)
    
    def search_card(self, card_number: str) -> Dict[str, Any]:
        return self._make_request("card", card_number)
    
    def search_vin(self, vin: str) -> Dict[str, Any]:
        return self._make_request("vin", vin)
    
    def search_car_number(self, car_number: str) -> Dict[str, Any]:
        return self._make_request("car_number", car_number)
    
    def search_address(self, address: str) -> Dict[str, Any]:
        return self._make_request("address", address)
    
    def search_imei(self, imei: str) -> Dict[str, Any]:
        return self._make_request("imei", imei)
    
    def search_social(self, username: str) -> Dict[str, Any]:
        return self._make_request("social", username)
    
    def get_results_list(self, response: Dict) -> List[Dict]:
        results = []
        if not response.get("success"):
            return results
        data = response.get("data", {})
        if "results" in data and data["results"]:
            items = data["results"]
            if isinstance(items, list):
                for item in items[:10]:
                    if isinstance(item, dict):
                        flat_data = {}
                        for key, value in item.items():
                            if value and str(value).strip():
                                if isinstance(value, list):
                                    flat_data[key] = ", ".join([str(v) for v in value[:3]])
                                elif isinstance(value, dict):
                                    for k, v in value.items():
                                        if v and str(v).strip():
                                            flat_data[f"{key}_{k}"] = v
                                else:
                                    flat_data[key] = value
                        if flat_data:
                            results.append(flat_data)
                    elif isinstance(item, str):
                        results.append({"info": item})
        if "sources" in data and data["sources"]:
            sources = data["sources"]
            if isinstance(sources, list):
                for source in sources[:5]:
                    if isinstance(source, dict):
                        results.append(source)
        return results[:10]

class DeepScanClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://deepscan.cc/api/v1"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def search(self, query: str) -> Dict[str, Any]:
        try:
            response = self.session.post(
                f"{self.base_url}/search",
                json={"query": query.strip()},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                return {"success": True, "data": data}
            elif response.status_code == 401:
                return {"success": False, "error": "Неверный API ключ"}
            elif response.status_code == 429:
                return {"success": False, "error": "Превышен лимит запросов"}
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
                
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Превышен таймаут ожидания"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Ошибка подключения к DeepScan API"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_results_list(self, response: Dict) -> List[Dict]:
        results = []
        if not response.get("success"):
            return results
        data = response.get("data", {})
        if isinstance(data, list):
            for item in data[:10]:
                if isinstance(item, dict):
                    flat_data = {}
                    for key, value in item.items():
                        if value and str(value).strip():
                            if isinstance(value, list):
                                flat_data[key] = ", ".join([str(v) for v in value[:3]])
                            elif isinstance(value, dict):
                                for k, v in value.items():
                                    if v and str(v).strip():
                                        flat_data[f"{key}_{k}"] = v
                            else:
                                flat_data[key] = value
                    if flat_data:
                        results.append(flat_data)
                elif isinstance(item, str):
                    results.append({"info": item})
        elif isinstance(data, dict):
            flat_data = {}
            for key, value in data.items():
                if value and str(value).strip():
                    if key == "profiles" and isinstance(value, list):
                        for profile in value[:5]:
                            if isinstance(profile, dict):
                                results.append({"source": "Профиль", "data": profile})
                    elif key == "related" and isinstance(value, list):
                        for rel in value[:5]:
                            if isinstance(rel, dict):
                                results.append({"source": "Связанные данные", "data": rel})
                    elif key == "contacts" and isinstance(value, (list, dict)):
                        if isinstance(value, list):
                            for contact in value[:5]:
                                if isinstance(contact, dict):
                                    results.append({"source": "Контакт", "data": contact})
                        elif isinstance(value, dict):
                            flat_data["контакты"] = ", ".join([f"{k}: {v}" for k, v in value.items() if v])
                    elif key == "banks" and isinstance(value, list):
                        for bank in value[:5]:
                            if isinstance(bank, dict):
                                results.append({"source": "Банк", "data": bank})
                    elif key == "messengers" and isinstance(value, list):
                        for msg in value[:5]:
                            if isinstance(msg, dict):
                                results.append({"source": "Мессенджер", "data": msg})
                    elif key == "social" and isinstance(value, list):
                        for soc in value[:5]:
                            if isinstance(soc, dict):
                                results.append({"source": "Соцсеть", "data": soc})
                    elif isinstance(value, list):
                        flat_data[key] = ", ".join([str(v) for v in value[:3]])
                    elif isinstance(value, dict):
                        for k, v in value.items():
                            if v and str(v).strip():
                                flat_data[f"{key}_{k}"] = v
                    else:
                        flat_data[key] = value
            if flat_data:
                results.append(flat_data)
        return results[:10]

class TelegramHistoryClient:
    def __init__(self, api_token: str = TELEGRAM_HISTORY_TOKEN):
        self.token = api_token
        self.base_url = "https://kartoshka.free/v1"
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def _api_get(self, endpoint: str, params: dict = None) -> Optional[Dict]:
        try:
            response = self.session.get(f"{self.base_url}{endpoint}", params=params, timeout=10)
            if response.status_code != 200:
                return None
            data = response.json()
            if not data.get("ok"):
                return None
            return data.get("result")
        except Exception as e:
            logger.error(f"API error: {e}")
            return None
    
    def search_owner(self, query: str) -> Optional[Dict]:
        result = self._api_get("/owners/search", {"q": query, "limit": 1})
        if result is None:
            return None
        items = result.get("items", [])
        if not items:
            return None
        return items[0]
    
    def _format_user(self, user_obj: Dict) -> str:
        if not user_obj:
            return "Скрыт"
        parts = []
        if user_obj.get("username"):
            parts.append(f"@{user_obj['username']}")
        if user_obj.get("telegramId"):
            parts.append(str(user_obj['telegramId']))
        if not parts:
            if user_obj.get("name"):
                parts.append(f"{user_obj['name']} (Скрыт)")
            else:
                parts.append("Скрыт")
        return " ".join(parts)
    
    def get_gift_history(self, query: str) -> Dict:
        found = self.search_owner(query)
        if found is None:
            return {"error": "Пользователь не найден"}
        owner = found.get("owner", {})
        ref = owner.get("username") or owner.get("telegramId") or owner.get("seeId")
        if not ref:
            return {"error": "Не удалось определить идентификатор"}
        all_items = []
        cursor = None
        while True:
            params = {"limit": 100}
            if cursor:
                params["cursor"] = cursor
            result = self._api_get(f"/owner/{ref}/history", params)
            if result is None:
                break
            items = result.get("items", [])
            if not items:
                break
            all_items.extend(items)
            cursor = result.get("nextCursor")
            if not cursor:
                break
        transfers = [i for i in all_items if i.get("kind") == "GIFT" and i.get("giftAction", {}).get("action") == "transfer"]
        transfers.sort(key=lambda x: x.get("time", ""), reverse=True)
        if not transfers:
            return {"error": "История переводов подарков не найдена"}
        result = []
        for item in transfers:
            ga = item.get("giftAction", {})
            gift = ga.get("gift", {})
            slug = gift.get("slug", "")
            num = gift.get("num", "")
            url = f"https://t.me/nft/{slug}-{num}" if slug else "Нет ссылки"
            sender = self._format_user(ga.get("from"))
            receiver = self._format_user(ga.get("to"))
            date_str = item.get("time", "").replace("T", " ").replace("Z", "")[:16]
            result.append({"url": url, "sender": sender, "receiver": receiver, "date": date_str})
        return {"success": True, "data": result}
    
    def get_names_history(self, query: str) -> Dict:
        found = self.search_owner(query)
        if found is None:
            return {"error": "Пользователь не найден"}
        owner = found.get("owner", {})
        ref = owner.get("username") or owner.get("telegramId") or owner.get("seeId")
        if not ref:
            return {"error": "Не удалось определить идентификатор"}
        all_items = []
        cursor = None
        while True:
            params = {"limit": 100, "fields": "username,usernames,first_name"}
            if cursor:
                params["cursor"] = cursor
            result = self._api_get(f"/owner/{ref}/history", params)
            if result is None:
                break
            items = result.get("items", [])
            if not items:
                break
            all_items.extend(items)
            cursor = result.get("nextCursor")
            if not cursor:
                break
        name_events = [i for i in all_items if i.get("kind") != "GIFT"]
        if not name_events:
            current = []
            if owner.get("username"):
                current.append(f"@{owner['username']}")
            if owner.get("name"):
                current.append(f"Имя: {owner['name']}")
            if current:
                return {"success": True, "data": [{"date": "Текущий", "value": ", ".join(current)}]}
            return {"error": "История смены имени не найдена"}
        name_events.sort(key=lambda x: x.get("time", ""))
        result = []
        last_str = None
        for item in name_events:
            usernames = item.get("usernames", item.get("username", []))
            if isinstance(usernames, str):
                usernames = [usernames]
            formatted = [u if u.startswith("@") else f"@{u}" for u in usernames]
            curr_str = ", ".join(formatted) if formatted else "Нет юзернейма"
            if curr_str != last_str:
                date_str = item.get("time", "")
                if date_str and "T" in date_str:
                    date_str = date_str.split("T")[0]
                if last_str is not None:
                    result.append({"date": date_str, "value": f"{last_str} -> {curr_str}"})
                else:
                    result.append({"date": date_str, "value": curr_str})
                last_str = curr_str
        return {"success": True, "data": result}

class TelegramAggregator:
    @staticmethod
    def search_all(query: str) -> List[Dict]:
        results = []
        clean_query = query.strip()
        if clean_query.startswith('@'):
            clean_query = clean_query[1:]
        try:
            tg = TelegramHistoryClient(TELEGRAM_HISTORY_TOKEN)
            owner = tg.search_owner(clean_query)
            if owner:
                owner_data = owner.get("owner", {})
                if owner_data:
                    result_item = {"source": "Telegram", "data": {"username": owner_data.get("username", ""), "name": owner_data.get("name", ""), "telegramId": owner_data.get("telegramId", ""), "seeId": owner_data.get("seeId", "")}}
                    if any(result_item["data"].values()):
                        results.append(result_item)
            gifts = tg.get_gift_history(clean_query)
            if "error" not in gifts and gifts.get("success") and gifts.get("data"):
                gift_items = []
                for item in gifts["data"][:5]:
                    gift_items.append({"url": item.get("url", ""), "sender": item.get("sender", ""), "receiver": item.get("receiver", ""), "date": item.get("date", "")})
                if gift_items:
                    results.append({"source": "Telegram Подарки", "data": gift_items})
            names = tg.get_names_history(clean_query)
            if "error" not in names and names.get("success") and names.get("data"):
                name_items = []
                for item in names["data"][:5]:
                    name_items.append({"date": item.get("date", ""), "value": item.get("value", "")})
                if name_items:
                    results.append({"source": "Telegram История", "data": name_items})
        except Exception as e:
            logger.error(f"Telegram search error: {e}")
        return results

class CallapModule:
    BASE_URL = "https://callap.ru/api/v1"
    def __init__(self, api_key: str = None):
        self.api_key = api_key or "default_callap_key"
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"})
    def search_username(self, username: str) -> Dict:
        try:
            response = self.session.get(f"{self.base_url}/search", params={"q": username}, timeout=15)
            if response.status_code == 200:
                return response.json()
            return {"error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"error": str(e)}

class EyeconModule:
    BASE_URL = "https://eyecon.ru/api/v2"
    def __init__(self, api_key: str = None):
        self.api_key = api_key or "default_eyecon_key"
        self.session = requests.Session()
        self.session.headers.update({"X-API-Key": self.api_key, "Content-Type": "application/json"})
    def search_username(self, username: str) -> Dict:
        try:
            response = self.session.get(f"{self.base_url}/lookup", params={"username": username}, timeout=15)
            if response.status_code == 200:
                return response.json()
            return {"error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"error": str(e)}

class UniversalSearchModule:
    BASE_URL = "https://universal-search-api.com/v1"
    def __init__(self, api_key: str = "universal_key_2025"):
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {self.api_key}"})
    def search(self, query: str, search_type: str = "auto") -> Dict:
        try:
            response = self.session.get(f"{self.base_url}/search", params={"query": query, "type": search_type, "limit": 10}, timeout=20)
            if response.status_code == 200:
                return response.json()
            return {"error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"error": str(e)}

# ==================== ИНИЦИАЛИЗАЦИЯ КЛИЕНТОВ ====================
callap = CallapModule()
eyecon = EyeconModule()
universal = UniversalSearchModule()
jitler = MultiJitler(JITLER_KEYS)
seon = SeonFraudChecker(SEON_API_KEY)
nightsearch = NightSearchClient(NIGHTSEARCH_API_KEY)
leakcheck = LeakCheckClient()
truecaller = TruecallerAPI()
looka = LookaVKClient()
onli = OnliVKClient()
poiski = PoiskiProVKClient()
topdb = TopdbVKClient()
proxynova = ProxyNovaClient()
prozvonka = ProzvonkaClient()
zvonili = ZvoniliClient()
voxlink = VoxlinkClient()
darkai = DarkAIOpsEngine()
depsearch = DepSearchClient(DEPSEARCH_TOKEN)
raidfind = RaidFindClient(RAIDFIND_API_KEY)
deepscan = DeepScanClient(DEEPSCAN_API_KEY)
face_search = FaceSearchClient()
vk_osint = VKOSINTTool()
telegram_history = TelegramHistoryClient(TELEGRAM_HISTORY_TOKEN)

# ==================== НАСТРОЙКА БОТА ====================
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=None))
dp = Dispatcher()

# ==================== СОСТОЯНИЯ ====================
class SearchStates(StatesGroup):
    waiting_query = State()

class AdminStates(StatesGroup):
    waiting_user_id = State()
    waiting_balance_amount = State()
    waiting_balance_type = State()
    waiting_subscription = State()
    waiting_promo_reward = State()
    waiting_promo_activations = State()
    waiting_promo_label = State()

class PromoStates(StatesGroup):
    waiting_code = State()

# ==================== ПРОВЕРКА АДМИНА ====================
def is_admin(user_id: int) -> bool:
    user = db.get_user(user_id)
    if not user:
        return False
    return user[7] == 1 or user_id in ADMIN_IDS

# ==================== ФОРМАТТЕР РЕЗУЛЬТАТОВ ====================

class ResultsFormatter:
    def __init__(self, results: List[Dict], query: str):
        self.results = results
        self.query = query
        self.items_per_page = 4
    
    def format_full_report(self) -> str:
        text = f"🔍 Результаты поиска: {self.query}\n"
        text += f"📊 Всего записей: {len(self.results)}\n"
        text += "═" * 35 + "\n\n"
        
        grouped = self._group_results()
        
        for group_name, items in grouped.items():
            if items:
                text += f"{group_name}\n"
                for item in items:
                    text += self._format_item(item)
                text += "\n"
        
        return text
    
    def _group_results(self) -> Dict[str, List]:
        groups = {
            "👤 Личные данные": [],
            "📞 Контакты": [],
            "🪪 Документы": [],
            "🌐 Соцсети": [],
            "🚗 Транспорт": [],
            "💳 Финансы": [],
            "📧 Email": [],
            "🌍 IP/Гео": [],
            "🧠 AI Анализ": [],
            "📸 Поиск по лицу": [],
            "🔗 VK OSINT": [],
            "📂 Базы данных": []
        }
        
        for item in self.results:
            source = item.get("source", "")
            
            if "VK OSINT" in source:
                groups["🔗 VK OSINT"].append(item)
            elif "лиц" in source.lower() or "face" in source.lower():
                groups["📸 Поиск по лицу"].append(item)
            elif any(k in source.lower() for k in ["фис", "имя", "личн", "фио"]):
                groups["👤 Личные данные"].append(item)
            elif any(k in source.lower() for k in ["телефон", "номер", "звон", "контакт"]):
                groups["📞 Контакты"].append(item)
            elif any(k in source.lower() for k in ["паспорт", "инн", "снилс", "докум", "удостовер"]):
                groups["🪪 Документы"].append(item)
            elif any(k in source.lower() for k in ["вконтакте", "vk", "telegram", "соцсет", "инстаграм"]):
                groups["🌐 Соцсети"].append(item)
            elif any(k in source.lower() for k in ["vin", "госномер", "авто", "машин"]):
                groups["🚗 Транспорт"].append(item)
            elif any(k in source.lower() for k in ["карт", "банк", "финанс", "деньги"]):
                groups["💳 Финансы"].append(item)
            elif any(k in source.lower() for k in ["email", "почт", "mail"]):
                groups["📧 Email"].append(item)
            elif any(k in source.lower() for k in ["ip", "гео", "локац", "адрес"]):
                groups["🌍 IP/Гео"].append(item)
            elif "deepscan" in source.lower():
                groups["🧠 AI Анализ"].append(item)
            else:
                groups["📂 Базы данных"].append(item)
        
        return {k: v for k, v in groups.items() if v}
    
    def _format_item(self, item: Dict) -> str:
        data = item.get("data", {})
        if isinstance(data, dict):
            lines = []
            for key, value in data.items():
                if value and str(value).strip():
                    if key in ["source", "success", "error"]:
                        continue
                    nice_key = key.replace("_", " ").title()
                    if isinstance(value, list):
                        lines.append(f"├ {nice_key}: {', '.join([str(v) for v in value[:3]])}")
                        if len(value) > 3:
                            lines.append(f"│  └ и ещё {len(value)-3} записей")
                    elif isinstance(value, dict):
                        lines.append(f"├ {nice_key}:")
                        for k, v in value.items():
                            if v and str(v).strip():
                                lines.append(f"│  └ {k}: {v}")
                    else:
                        lines.append(f"├ {nice_key}: {value}")
            return "\n".join(lines) + "\n"
        return ""
    
    def get_page(self, page: int) -> Tuple[str, int, int]:
        total_pages = max(1, (len(self.results) + self.items_per_page - 1) // self.items_per_page)
        page = max(0, min(page, total_pages - 1))
        
        start = page * self.items_per_page
        end = min(start + self.items_per_page, len(self.results))
        page_items = self.results[start:end]
        
        text = f"📄 Страница {page+1}/{total_pages}\n"
        text += f"📊 Показано записей: {len(page_items)} из {len(self.results)}\n"
        text += "─" * 30 + "\n\n"
        
        grouped = {}
        for item in page_items:
            source = item.get("source", "📌 Источник")
            if source not in grouped:
                grouped[source] = []
            grouped[source].append(item)
        
        for source, items in grouped.items():
            text += f"{source}\n"
            for item in items:
                text += self._format_item(item)
            text += "\n"
        
        return text, page + 1, total_pages

# ==================== ХРАНИЛИЩЕ РЕЗУЛЬТАТОВ ====================

user_results_cache: Dict[int, ResultsFormatter] = {}
user_current_page: Dict[int, int] = {}

def save_report_to_file(query: str, results: List[Dict], search_type: str = "standard") -> str:
    try:
        os.makedirs("reports", exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_query = re.sub(r'[^\w\-]', '_', query[:30])
        filename = f"report_{safe_query}_{timestamp}.txt"
        filepath = os.path.join("reports", filename)
        
        formatter = ResultsFormatter(results, query)
        full_report = formatter.format_full_report()
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("=" * 60 + "\n")
            f.write("🐟 FISH OSINT - ОТЧЕТ ПО ПОИСКУ\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"📅 Дата: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n")
            f.write(f"🔍 Тип поиска: {search_type}\n")
            f.write(f"📝 Запрос: {query}\n")
            f.write(f"📊 Всего записей: {len(results)}\n")
            f.write("=" * 60 + "\n\n")
            f.write(full_report)
            f.write("\n\n" + "=" * 60 + "\n")
            f.write("🐟 FISH OSINT - КОНЕЦ ОТЧЕТА\n")
            f.write("=" * 60 + "\n")
        
        return filepath
        
    except Exception as e:
        logger.error(f"Save report error: {e}")
        return None

def get_navigation_keyboard(current_page: int, total_pages: int, user_id: int) -> InlineKeyboardMarkup:
    keyboard = []
    
    keyboard.append([
        InlineKeyboardButton(
            text=f"📄 {current_page}/{total_pages}",
            callback_data="page_info"
        )
    ])
    
    nav_row = []
    if current_page > 1:
        nav_row.append(InlineKeyboardButton(
            text="◀️ Назад",
            callback_data=f"nav_prev_{user_id}"
        ))
    
    if current_page < total_pages:
        nav_row.append(InlineKeyboardButton(
            text="Вперед ▶️",
            callback_data=f"nav_next_{user_id}"
        ))
    
    if nav_row:
        keyboard.append(nav_row)
    
    keyboard.append([
        InlineKeyboardButton(text="💾 Сохранить в файл", callback_data=f"save_file_{user_id}"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data=f"back_to_menu_{user_id}")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

# ==================== ОБРАБОТЧИКИ ====================

@dp.callback_query(F.data.startswith("save_file_"))
async def save_results_to_file(callback: CallbackQuery):
    try:
        parts = callback.data.split("_")
        if len(parts) < 3:
            await callback.answer("❌ Ошибка в данных", show_alert=True)
            return
        
        try:
            user_id = int(parts[-1])
        except ValueError:
            await callback.answer("❌ Неверный формат данных", show_alert=True)
            return
        
        if user_id != callback.from_user.id:
            await callback.answer("❌ Это не ваши результаты", show_alert=True)
            return
        
        formatter = user_results_cache.get(user_id)
        if not formatter:
            await callback.answer("❌ Результаты не найдены. Возможно, кэш очищен.", show_alert=True)
            return
        
        await callback.answer("⏳ Генерация отчета...", show_alert=False)
        
        filepath = save_report_to_file(formatter.query, formatter.results, "standard")
        if filepath and os.path.exists(filepath):
            try:
                with open(filepath, "rb") as f:
                    await callback.message.answer_document(
                        document=BufferedInputFile(f.read(), filename=os.path.basename(filepath)),
                        caption=f"📄 Отчет по запросу: {formatter.query}\n📊 Всего записей: {len(formatter.results)}\n📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}"
                    )
                
                try:
                    os.remove(filepath)
                except:
                    pass
                
                await callback.answer("✅ Файл отправлен!", show_alert=True)
            except Exception as e:
                logger.error(f"Send file error: {e}")
                await callback.answer(f"❌ Ошибка отправки: {str(e)[:50]}", show_alert=True)
        else:
            await callback.answer("❌ Не удалось создать файл", show_alert=True)
    except Exception as e:
        logger.error(f"Save file error: {e}")
        await callback.answer(f"❌ Ошибка: {str(e)[:50]}", show_alert=True)

# ==================== СТАРТ ====================
@dp.message(Command("start"))
async def start_command(message: Message):
    user_id = message.from_user.id
    user = db.get_user(user_id)
    if not user:
        db.create_user(user_id, message.from_user.username, message.from_user.first_name)
    
    banner_exists = os.path.exists(BANNER_PATH)
    
    if banner_exists:
        try:
            banner = FSInputFile(BANNER_PATH)
            await message.answer_photo(
                photo=banner,
                caption="🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ данных\n\nЕжедневный лимит: 3 запроса"
            )
        except Exception as e:
            logger.error(f"Banner error: {e}")
            await message.answer("🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ данных\n\nЕжедневный лимит: 3 запроса")
    else:
        await message.answer("🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ данных\n\nЕжедневный лимит: 3 запроса")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Поиск", callback_data="menu_search")],
        [InlineKeyboardButton(text="👤 Профиль", callback_data="menu_profile")],
        [InlineKeyboardButton(text="💰 Прайс", callback_data="menu_pricing")]
    ])
    if is_admin(user_id):
        keyboard.inline_keyboard.insert(0, [InlineKeyboardButton(text="⚙️ Админ-панель", callback_data="admin_panel")])
    
    await message.answer("Выберите действие:", reply_markup=keyboard)

# ==================== МЕНЮ ====================
@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery):
    user_id = callback.from_user.id
    
    try:
        await callback.message.delete()
    except:
        pass
    
    banner_exists = os.path.exists(BANNER_PATH)
    
    if banner_exists:
        try:
            banner = FSInputFile(BANNER_PATH)
            await callback.message.answer_photo(
                photo=banner,
                caption="🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ данных\n\nЕжедневный лимит: 3 запроса"
            )
        except Exception as e:
            logger.error(f"Banner error: {e}")
            await callback.message.answer("🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ данных\n\nЕжедневный лимит: 3 запроса")
    else:
        await callback.message.answer("🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ данных\n\nЕжедневный лимит: 3 запроса")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Поиск", callback_data="menu_search")],
        [InlineKeyboardButton(text="👤 Профиль", callback_data="menu_profile")],
        [InlineKeyboardButton(text="💰 Прайс", callback_data="menu_pricing")]
    ])
    if is_admin(user_id):
        keyboard.inline_keyboard.insert(0, [InlineKeyboardButton(text="⚙️ Админ-панель", callback_data="admin_panel")])
    
    await callback.message.answer("Выберите действие:", reply_markup=keyboard)
    await callback.answer()


@dp.callback_query(F.data.startswith("back_to_menu_"))
async def back_to_menu_from_results(callback: CallbackQuery):
    try:
        parts = callback.data.split("_")
        if len(parts) < 4:
            await callback.answer("❌ Ошибка в данных", show_alert=True)
            return
        
        try:
            user_id = int(parts[-1])
        except ValueError:
            await callback.answer("❌ Неверный формат данных", show_alert=True)
            return
        
        if user_id != callback.from_user.id:
            await callback.answer("❌ Это не ваши результаты", show_alert=True)
            return
        
        try:
            await callback.message.delete()
        except:
            pass
        
        banner_exists = os.path.exists(BANNER_PATH)
        
        if banner_exists:
            try:
                banner = FSInputFile(BANNER_PATH)
                await callback.message.answer_photo(
                    photo=banner,
                    caption="🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ данных\n\nЕжедневный лимит: 3 запроса"
                )
            except Exception as e:
                logger.error(f"Banner error: {e}")
                await callback.message.answer("🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ данных\n\nЕжедневный лимит: 3 запроса")
        else:
            await callback.message.answer("🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ данных\n\nЕжедневный лимит: 3 запроса")
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔍 Поиск", callback_data="menu_search")],
            [InlineKeyboardButton(text="👤 Профиль", callback_data="menu_profile")],
            [InlineKeyboardButton(text="💰 Прайс", callback_data="menu_pricing")]
        ])
        if is_admin(user_id):
            keyboard.inline_keyboard.insert(0, [InlineKeyboardButton(text="⚙️ Админ-панель", callback_data="admin_panel")])
        
        await callback.message.answer("Выберите действие:", reply_markup=keyboard)
        await callback.answer()
    except Exception as e:
        logger.error(f"Back to menu error: {e}")
        await callback.answer("❌ Ошибка", show_alert=True)


@dp.callback_query(F.data == "menu_search")
async def menu_search(callback: CallbackQuery):
    text = """🔍 Как работать с поиском?

📌 Используйте теги для точного поиска:

👤 /fio Иванов Иван Иванович
📞 /phone 79612307060
📧 /email mail@example.com
🎭 /nick @username
🌐 /ip 8.8.8.8
🪪 /passport 771234567890
🔢 /inn 123456789012
🔢 /snils 123-456-789 01
🔗 /vk 123456789
💬 /tg @username
🚗 /vin XTA21120050123456
🚘 /car А777АА01
💳 /card 1111222233334444
📟 /imei 123456789012345
📍 /address Москва ул Пушкина

📸 Или просто отправьте фото для поиска по лицу

⭐ Премиум-поиск дает доступ ко всем источникам без лимита

Выберите тип поиска:"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📌 Стандартный (3/день)", callback_data="search_standard")],
        [InlineKeyboardButton(text="⭐ Премиум (подписка)", callback_data="search_premium")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


# ==================== СТАНДАРТНЫЙ ПОИСК ====================
@dp.callback_query(F.data == "search_standard")
async def standard_search_start(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    daily_used = db.get_daily_usage(user_id)
    if daily_used >= DAILY_LIMIT:
        await callback.answer(f"❌ Дневной лимит исчерпан! {daily_used}/{DAILY_LIMIT}", show_alert=True)
        return
    remaining = DAILY_LIMIT - daily_used
    text = f"""📌 Стандартный поиск

Введите запрос с тегом или без:

👤 /fio Иванов Иван Иванович
📞 /phone 79612307060
📧 /email mail@example.com
🎭 /nick @username
🌐 /ip 8.8.8.8
🪪 /passport 771234567890
🔢 /inn 123456789012
🔢 /snils 123-456-789 01
🔗 /vk 123456789
💬 /tg @username
🚗 /vin XTA21120050123456
🚘 /car А777АА01
💳 /card 1111222233334444
📟 /imei 123456789012345
📍 /address Москва ул Пушкина

📸 Или просто отправьте фото для поиска по лицу

Без тега - автоматическое определение

🔹 Осталось запросов: {remaining}/{DAILY_LIMIT}"""
    await callback.message.edit_text(text)
    await state.set_state(SearchStates.waiting_query)
    await state.update_data(search_type="standard")
    await callback.answer()


# ==================== ПРЕМИУМ ПОИСК ====================
@dp.callback_query(F.data == "search_premium")
async def premium_search_start(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    
    sub_type, sub_until = db.get_subscription_status(user_id)
    
    if sub_type != "premium" or sub_type == "none" or sub_type == "expired":
        await callback.answer("❌ Премиум доступен только по подписке!\nОформите подписку в разделе 💰 Прайс", show_alert=True)
        return
    
    text = """⭐ Премиум поиск

Введите запрос с тегом или без:

👤 /fio Иванов Иван Иванович
📞 /phone 79612307060
📧 /email mail@example.com
🎭 /nick @username
🌐 /ip 8.8.8.8
🪪 /passport 771234567890
🔢 /inn 123456789012
🔢 /snils 123-456-789 01
🔗 /vk 123456789
💬 /tg @username
🚗 /vin XTA21120050123456
🚘 /car А777АА01
💳 /card 1111222233334444
📟 /imei 123456789012345
📍 /address Москва ул Пушкина

📸 Или просто отправьте фото для поиска по лицу

Без тега - автоматическое определение

🔹 Все источники + расширенный поиск без лимита"""
    
    await callback.message.edit_text(text)
    await state.set_state(SearchStates.waiting_query)
    await state.update_data(search_type="premium")
    await callback.answer()


# ==================== ОБРАБОТЧИК ФОТО ====================

@dp.message(F.photo)
async def handle_photo_search(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    current_state = await state.get_state()
    if current_state not in [SearchStates.waiting_query.state]:
        await message.answer("❌ Сначала выберите тип поиска (стандартный или премиум)")
        return
    
    data = await state.get_data()
    search_type = data.get("search_type", "standard")
    
    if search_type == "standard":
        daily_used = db.get_daily_usage(user_id)
        if daily_used >= DAILY_LIMIT:
            await message.answer("❌ Дневной лимит исчерпан!")
            return
    
    status_msg = await message.answer("📸 Обработка фото...")
    
    try:
        photo = message.photo[-1]
        file = await bot.get_file(photo.file_id)
        
        if file.file_size > FACE_MAX_FILE_SIZE:
            await status_msg.edit_text(f"❌ Файл слишком большой! Максимум: {FACE_MAX_FILE_SIZE // (1024*1024)}MB")
            return
        
        image_data = await bot.download_file(file.file_path)
        image_bytes = image_data.read() if hasattr(image_data, 'read') else image_data
        
        result = face_search.search_photo(image_bytes)
        
        if not result.get("success"):
            await status_msg.edit_text(f"❌ {result.get('error', 'Ошибка поиска')}")
            return
        
        formatted_result = face_search.format_result(result)
        
        if search_type == "standard":
            db.increment_daily_usage(user_id)
        
        results = [{"source": "📸 Поиск по лицу", "data": result.get("data", {})}]
        formatter = ResultsFormatter(results, "Поиск по фото")
        user_results_cache[user_id] = formatter
        user_current_page[user_id] = 0
        
        await status_msg.edit_text(formatted_result)
        
        try:
            filepath = save_report_to_file("Поиск по фото", results, search_type)
            if filepath and os.path.exists(filepath):
                with open(filepath, "rb") as f:
                    await message.answer_document(
                        document=BufferedInputFile(f.read(), filename=os.path.basename(filepath)),
                        caption=f"📄 Полный отчет по фото\n📊 Всего записей: {len(results)}"
                    )
                try:
                    os.remove(filepath)
                except:
                    pass
        except Exception as e:
            logger.error(f"Auto save report error: {e}")
        
        page_text, current_page, total_pages = formatter.get_page(0)
        keyboard = get_navigation_keyboard(current_page, total_pages, user_id)
        
        await message.answer(page_text, reply_markup=keyboard)
        
        db.save_search_history(user_id, search_type, "photo_search", json.dumps(results, ensure_ascii=False))
        
    except Exception as e:
        logger.error(f"Photo search error: {e}")
        await status_msg.edit_text(f"❌ Ошибка: {str(e)}")


# ==================== ОБРАБОТЧИК ПОИСКА ====================
@dp.message(SearchStates.waiting_query)
async def process_search(message: Message, state: FSMContext):
    text = message.text.strip()
    user_id = message.from_user.id
    data = await state.get_data()
    search_type = data.get("search_type", "standard")
    
    tag = None
    query = text
    
    tag_patterns = {
        "/phone": "phone",
        "/fio": "name",
        "/email": "email",
        "/nick": "nick",
        "/passport": "passport",
        "/inn": "inn",
        "/snils": "snils",
        "/vk": "vk",
        "/tg": "telegram",
        "/ip": "ip",
        "/vin": "vin",
        "/car": "car_number",
        "/card": "card",
        "/imei": "imei",
        "/address": "address",
        "/deepscan": "deepscan",
        "/vkosint": "vk_osint"
    }
    
    for t, search_type_tag in tag_patterns.items():
        if text.lower().startswith(t):
            tag = search_type_tag
            query = text[len(t):].strip()
            break
    
    if not tag:
        tag = "auto"
    
    status_msg = await message.answer(f"🔍 Поиск: {query} (тип: {tag})")
    
    try:
        if search_type == "standard":
            daily_used = db.get_daily_usage(user_id)
            if daily_used >= DAILY_LIMIT:
                await status_msg.edit_text("❌ Дневной лимит исчерпан!")
                await state.clear()
                return
        
        results = []
        
        # ===== VK OSINT =====
        if tag in ["vk_osint", "auto"] and (query.isdigit() or "vk.com" in query.lower() or len(query) > 2):
            vk_id = VKParser.parse_vk_id(query)
            if not vk_id:
                vk_id = query
            vk_result = vk_osint.search(vk_id)
            formatted = vk_osint.format_result(vk_result)
            if formatted and "❌" not in formatted:
                results.append({"source": "🔗 VK OSINT", "data": {"info": formatted}})
        
        # ===== Jitler =====
        if tag in ["phone", "auto"] and re.search(r'\d{10,15}', query):
            result = jitler.search("number", query)
            if "error" not in result and result.get("response"):
                data = result["response"]
                if isinstance(data, dict):
                    for k, v in data.items():
                        if v and str(v).strip():
                            results.append({"source": "📱 Jitler (телефон)", "data": {k: v}})
                elif isinstance(data, list):
                    for item in data[:5]:
                        if isinstance(item, dict):
                            results.append({"source": "📱 Jitler (телефон)", "data": item})
        
        if tag in ["vk", "auto"] and (query.isdigit() or "vk.com" in query.lower()):
            vk_id = VKParser.parse_vk_id(query)
            if vk_id:
                result = jitler.search("vk", vk_id)
                if "error" not in result and result.get("response"):
                    data = result["response"]
                    if isinstance(data, dict):
                        for k, v in data.items():
                            if v and str(v).strip():
                                results.append({"source": "🔗 Jitler (VK)", "data": {k: v}})
                    elif isinstance(data, list):
                        for item in data[:5]:
                            if isinstance(item, dict):
                                results.append({"source": "🔗 Jitler (VK)", "data": item})
        
        if tag in ["telegram", "auto"] and ("t.me" in query.lower() or query.startswith("@") or query.isdigit()):
            clean_tg = query.replace("@", "").replace("t.me/", "")
            result = jitler.search("telegram", clean_tg)
            if "error" not in result and result.get("response"):
                data = result["response"]
                if isinstance(data, dict):
                    for k, v in data.items():
                        if v and str(v).strip():
                            results.append({"source": "💬 Jitler (Telegram)", "data": {k: v}})
                elif isinstance(data, list):
                    for item in data[:5]:
                        if isinstance(item, dict):
                            results.append({"source": "💬 Jitler (Telegram)", "data": item})
        
        # ===== ОСТАЛЬНЫЕ API =====
        
        if tag in ["phone", "auto"] and re.search(r'\d{10,15}', query):
            dep_phone = depsearch.search_phone(query)
            if "error" not in dep_phone:
                dep_results = depsearch.get_results_list(dep_phone)
                for item in dep_results:
                    if item:
                        results.append({"source": "📞 DepSearch (телефон)", "data": item})
            
            result = nightsearch.search(query)
            if "error" not in result and result.get("status") == "success" and result.get("results"):
                for item in result["results"][:5]:
                    results.append({"source": "📞 Поисковая система", "data": item})
            
            result = leakcheck.search_phone(query)
            if result.get("success") and result.get("sources"):
                for item in result["sources"][:5]:
                    results.append({"source": "📞 Утечки данных", "data": item})
            
            result = truecaller.search(query)
            if result.get("success"):
                data = {k: v for k, v in result.items() if k != "success" and v}
                if data:
                    results.append({"source": "📞 Телефонный справочник", "data": data})
            
            result = proxynova.search_phone(query)
            if result.get("success") and result.get("results"):
                results.append({"source": "📞 База данных", "data": {"results": result["results"][:5]}})
            
            result = voxlink.search(query)
            if result.get("success"):
                results.append({"source": "📞 Оператор связи", "data": result["data"]})
            
            result = prozvonka.search(query)
            if result.get("success"):
                results.append({"source": "📞 Отзывы о номере", "data": result["data"]})
            
            result = zvonili.search(query)
            if result.get("success"):
                results.append({"source": "📞 Отзывы о номере", "data": result["data"]})
            
            if search_type == "premium":
                raid_phone = raidfind.search_phone(query)
                if raid_phone.get("success"):
                    raid_results = raidfind.get_results_list(raid_phone)
                    for item in raid_results:
                        if item:
                            results.append({"source": "📞 RaidFind", "data": item})
                
                seon_result = seon.check_phone(query)
                if seon_result.get("success"):
                    data = seon_result.get("data", {})
                    if data:
                        results.append({"source": "📞 SEON проверка", "data": data})
        
        if tag in ["name", "auto"] and re.search(r'[А-Яа-я]+\s+[А-Яа-я]+\s*[А-Яа-я]*', query) and len(query) > 5:
            dep_name = depsearch.search_name(query)
            if "error" not in dep_name:
                dep_results = depsearch.get_results_list(dep_name)
                for item in dep_results:
                    if item:
                        results.append({"source": "👤 DepSearch (ФИО)", "data": item})
            
            if search_type == "premium":
                raid_name = raidfind.search_name(query)
                if raid_name.get("success"):
                    raid_results = raidfind.get_results_list(raid_name)
                    for item in raid_results:
                        if item:
                            results.append({"source": "👤 RaidFind", "data": item})
        
        if tag in ["email", "auto"] and "@" in query and "." in query:
            dep_email = depsearch.search_email(query)
            if "error" not in dep_email:
                dep_results = depsearch.get_results_list(dep_email)
                for item in dep_results:
                    if item:
                        results.append({"source": "📧 DepSearch (email)", "data": item})
            
            if search_type == "premium":
                raid_email = raidfind.search_email(query)
                if raid_email.get("success"):
                    raid_results = raidfind.get_results_list(raid_email)
                    for item in raid_results:
                        if item:
                            results.append({"source": "📧 RaidFind", "data": item})
        
        if tag in ["nick", "auto"] and (query.startswith("@") or len(query) < 20):
            clean_query = query.replace("@", "")
            
            dep_nick = depsearch.search_nick(clean_query)
            if "error" not in dep_nick:
                dep_results = depsearch.get_results_list(dep_nick)
                for item in dep_results:
                    if item:
                        results.append({"source": "🎭 DepSearch (ник)", "data": item})
            
            ns_nick = nightsearch.search(clean_query, search_type="nick")
            if "error" not in ns_nick and ns_nick.get("status") == "success" and ns_nick.get("results"):
                for item in ns_nick["results"][:5]:
                    results.append({"source": "🎭 Поисковая система", "data": item})
            
            callap_res = callap.search_username(clean_query)
            if "error" not in callap_res and callap_res.get("results"):
                for item in callap_res["results"][:5]:
                    results.append({"source": "🎭 Социальные сети", "data": item})
            
            eyecon_res = eyecon.search_username(clean_query)
            if "error" not in eyecon_res and eyecon_res.get("data"):
                for item in eyecon_res["data"][:5]:
                    results.append({"source": "🎭 Социальные сети", "data": item})
            
            if search_type == "premium":
                raid_nick = raidfind.search_nick(clean_query)
                if raid_nick.get("success"):
                    raid_results = raidfind.get_results_list(raid_nick)
                    for item in raid_results:
                        if item:
                            results.append({"source": "🎭 RaidFind", "data": item})
        
        if tag in ["telegram", "auto"] and ("t.me" in query.lower() or query.startswith("@") or query.isdigit()):
            clean_tg = query.replace("@", "").replace("t.me/", "")
            
            dep_tg = depsearch.search_telegram(clean_tg)
            if "error" not in dep_tg:
                dep_results = depsearch.get_results_list(dep_tg)
                for item in dep_results:
                    if item:
                        results.append({"source": "💬 DepSearch (Telegram)", "data": item})
            
            tg_results = TelegramAggregator.search_all(clean_tg)
            if tg_results:
                for tg_res in tg_results:
                    if tg_res.get("data"):
                        results.append(tg_res)
        
        if tag in ["vk", "auto"] and (query.isdigit() or "vk.com" in query.lower()):
            vk_id = VKParser.parse_vk_id(query)
            if vk_id:
                dep_vk = depsearch.search_vk(vk_id)
                if "error" not in dep_vk:
                    dep_results = depsearch.get_results_list(dep_vk)
                    for item in dep_results:
                        if item:
                            results.append({"source": "🔗 DepSearch (VK)", "data": item})
                
                if search_type == "premium":
                    raid_vk = raidfind.search_vk(vk_id)
                    if raid_vk.get("success"):
                        raid_results = raidfind.get_results_list(raid_vk)
                        for item in raid_results:
                            if item:
                                results.append({"source": "🔗 RaidFind", "data": item})
                
                vk_data = {}
                for client in [looka, onli, poiski, topdb]:
                    try:
                        result = client.search(vk_id)
                        if result.get("success"):
                            data = result.get("data", {})
                            if data:
                                for k, v in data.items():
                                    if v and str(v).strip():
                                        vk_data[k] = v
                    except Exception as e:
                        logger.error(f"VK client error: {e}")
                if vk_data:
                    results.append({"source": "🔗 ВКонтакте", "data": vk_data})
        
        if tag in ["ip", "auto"] and re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', query):
            dep_ip = depsearch.search_ip(query)
            if "error" not in dep_ip:
                dep_results = depsearch.get_results_list(dep_ip)
                for item in dep_results:
                    if item:
                        results.append({"source": "🌐 DepSearch (IP)", "data": item})
            
            if search_type == "premium":
                raid_ip = raidfind.search_ip(query)
                if raid_ip.get("success"):
                    raid_results = raidfind.get_results_list(raid_ip)
                    for item in raid_results:
                        if item:
                            results.append({"source": "🌐 RaidFind", "data": item})
            
            result = darkai.search_ip(query)
            if result.get("success"):
                data = result.get("data", {})
                if data:
                    results.append({"source": "🌐 IP информация", "data": data})
        
        if tag in ["passport", "auto"] and re.search(r'\d{10,11}', query) and len(query) >= 10:
            dep_passport = depsearch.search_passport(query)
            if "error" not in dep_passport:
                dep_results = depsearch.get_results_list(dep_passport)
                for item in dep_results:
                    if item:
                        results.append({"source": "🪪 DepSearch (паспорт)", "data": item})
            
            if search_type == "premium":
                raid_passport = raidfind.search_passport(query)
                if raid_passport.get("success"):
                    raid_results = raidfind.get_results_list(raid_passport)
                    for item in raid_results:
                        if item:
                            results.append({"source": "🪪 RaidFind", "data": item})
        
        if tag in ["inn", "auto"] and re.search(r'\d{10,12}', query) and len(query) >= 10:
            dep_inn = depsearch.search_inn(query)
            if "error" not in dep_inn:
                dep_results = depsearch.get_results_list(dep_inn)
                for item in dep_results:
                    if item:
                        results.append({"source": "🔢 DepSearch (ИНН)", "data": item})
            
            if search_type == "premium":
                raid_inn = raidfind.search_inn(query)
                if raid_inn.get("success"):
                    raid_results = raidfind.get_results_list(raid_inn)
                    for item in raid_results:
                        if item:
                            results.append({"source": "🔢 RaidFind", "data": item})
        
        if tag in ["snils", "auto"] and re.search(r'\d{3}-\d{3}-\d{3} \d{2}', query):
            dep_snils = depsearch.search_snils(query)
            if "error" not in dep_snils:
                dep_results = depsearch.get_results_list(dep_snils)
                for item in dep_results:
                    if item:
                        results.append({"source": "🆔 DepSearch (СНИЛС)", "data": item})
            
            if search_type == "premium":
                raid_snils = raidfind.search_snils(query)
                if raid_snils.get("success"):
                    raid_results = raidfind.get_results_list(raid_snils)
                    for item in raid_results:
                        if item:
                            results.append({"source": "🆔 RaidFind", "data": item})
        
        if tag in ["vin", "auto"] and re.search(r'[A-HJ-NPR-Z0-9]{17}', query) and len(query) == 17:
            dep_vin = depsearch.search_vin(query)
            if "error" not in dep_vin:
                dep_results = depsearch.get_results_list(dep_vin)
                for item in dep_results:
                    if item:
                        results.append({"source": "🚗 DepSearch (VIN)", "data": item})
            
            if search_type == "premium":
                raid_vin = raidfind.search_vin(query)
                if raid_vin.get("success"):
                    raid_results = raidfind.get_results_list(raid_vin)
                    for item in raid_results:
                        if item:
                            results.append({"source": "🚗 RaidFind", "data": item})
        
        if tag in ["car_number", "auto"] and re.search(r'[А-ЯA-Z]{1}\d{3}[А-ЯA-Z]{2}\d{2,3}', query.upper()):
            dep_car = depsearch.search_car_number(query)
            if "error" not in dep_car:
                dep_results = depsearch.get_results_list(dep_car)
                for item in dep_results:
                    if item:
                        results.append({"source": "🚘 DepSearch (госномер)", "data": item})
            
            if search_type == "premium":
                raid_car = raidfind.search_car_number(query)
                if raid_car.get("success"):
                    raid_results = raidfind.get_results_list(raid_car)
                    for item in raid_results:
                        if item:
                            results.append({"source": "🚘 RaidFind", "data": item})
        
        if tag in ["card", "auto"] and re.search(r'\d{16}', query) and len(query) == 16:
            dep_card = depsearch.search_card(query)
            if "error" not in dep_card:
                dep_results = depsearch.get_results_list(dep_card)
                for item in dep_results:
                    if item:
                        results.append({"source": "💳 DepSearch (карта)", "data": item})
            
            if search_type == "premium":
                raid_card = raidfind.search_card(query)
                if raid_card.get("success"):
                    raid_results = raidfind.get_results_list(raid_card)
                    for item in raid_results:
                        if item:
                            results.append({"source": "💳 RaidFind", "data": item})
        
        if tag in ["imei", "auto"] and re.search(r'\d{15}', query) and len(query) == 15:
            dep_imei = depsearch.search_imei(query)
            if "error" not in dep_imei:
                dep_results = depsearch.get_results_list(dep_imei)
                for item in dep_results:
                    if item:
                        results.append({"source": "📟 DepSearch (IMEI)", "data": item})
            
            if search_type == "premium":
                raid_imei = raidfind.search_imei(query)
                if raid_imei.get("success"):
                    raid_results = raidfind.get_results_list(raid_imei)
                    for item in raid_results:
                        if item:
                            results.append({"source": "📟 RaidFind", "data": item})
        
        if tag in ["address", "auto"] and len(query) > 10:
            dep_address = depsearch.search_address(query)
            if "error" not in dep_address:
                dep_results = depsearch.get_results_list(dep_address)
                for item in dep_results:
                    if item:
                        results.append({"source": "📍 DepSearch (адрес)", "data": item})
            
            if search_type == "premium":
                raid_address = raidfind.search_address(query)
                if raid_address.get("success"):
                    raid_results = raidfind.get_results_list(raid_address)
                    for item in raid_results:
                        if item:
                            results.append({"source": "📍 RaidFind", "data": item})
        
        if tag == "deepscan" and search_type == "premium":
            deep_result = deepscan.search(query)
            if deep_result.get("success"):
                deep_data = deep_result.get("data", {})
                if deep_data:
                    results.append({"source": "🧠 DeepScan AI", "data": deep_data})
                
                deep_results = deepscan.get_results_list(deep_result)
                for item in deep_results:
                    if item:
                        results.append({"source": "🧠 DeepScan AI", "data": item})
        
        if tag == "deepscan" and search_type != "premium":
            await status_msg.edit_text("❌ DeepScan AI доступен только в премиум поиске!")
            await state.clear()
            return
        
        if not results:
            await status_msg.edit_text("❌ Данные не найдены")
            await state.clear()
            return
        
        if search_type == "standard":
            db.increment_daily_usage(user_id)
        
        formatter = ResultsFormatter(results, query)
        user_results_cache[user_id] = formatter
        user_current_page[user_id] = 0
        
        full_report = formatter.format_full_report()
        if len(full_report) > 4000:
            full_report = full_report[:3900] + "\n\n... (отчёт обрезан, используйте навигацию)"
        
        await message.answer(full_report)
        
        try:
            filepath = save_report_to_file(query, results, search_type)
            if filepath and os.path.exists(filepath):
                with open(filepath, "rb") as f:
                    await message.answer_document(
                        document=BufferedInputFile(f.read(), filename=os.path.basename(filepath)),
                        caption=f"📄 Полный отчет по запросу: {query}\n📊 Всего записей: {len(results)}"
                    )
                try:
                    os.remove(filepath)
                except:
                    pass
        except Exception as e:
            logger.error(f"Auto save report error: {e}")
        
        page_text, current_page, total_pages = formatter.get_page(0)
        keyboard = get_navigation_keyboard(current_page, total_pages, user_id)
        
        await status_msg.delete()
        await message.answer(page_text, reply_markup=keyboard)
        
        db.save_search_history(user_id, search_type, query, json.dumps(results, ensure_ascii=False))
        
    except Exception as e:
        logger.error(f"Search error: {e}")
        await status_msg.edit_text(f"❌ Ошибка: {str(e)}")
    
    await state.clear()

# ==================== НАВИГАЦИЯ ====================

@dp.callback_query(F.data.startswith("nav_prev_"))
async def nav_prev_page(callback: CallbackQuery):
    try:
        user_id = int(callback.data.replace("nav_prev_", ""))
        if user_id != callback.from_user.id:
            await callback.answer("❌ Это не ваши результаты", show_alert=True)
            return
        formatter = user_results_cache.get(user_id)
        if not formatter:
            await callback.answer("❌ Результаты не найдены", show_alert=True)
            return
        current_page = user_current_page.get(user_id, 0)
        new_page = max(0, current_page - 1)
        user_current_page[user_id] = new_page
        page_text, current, total = formatter.get_page(new_page)
        keyboard = get_navigation_keyboard(current, total, user_id)
        await callback.message.edit_text(page_text, reply_markup=keyboard)
        await callback.answer()
    except Exception as e:
        logger.error(f"Nav error: {e}")
        await callback.answer("❌ Ошибка навигации", show_alert=True)

@dp.callback_query(F.data.startswith("nav_next_"))
async def nav_next_page(callback: CallbackQuery):
    try:
        user_id = int(callback.data.replace("nav_next_", ""))
        if user_id != callback.from_user.id:
            await callback.answer("❌ Это не ваши результаты", show_alert=True)
            return
        formatter = user_results_cache.get(user_id)
        if not formatter:
            await callback.answer("❌ Результаты не найдены", show_alert=True)
            return
        current_page = user_current_page.get(user_id, 0)
        total_pages = max(1, (len(formatter.results) + formatter.items_per_page - 1) // formatter.items_per_page)
        new_page = min(total_pages - 1, current_page + 1)
        user_current_page[user_id] = new_page
        page_text, current, total = formatter.get_page(new_page)
        keyboard = get_navigation_keyboard(current, total, user_id)
        await callback.message.edit_text(page_text, reply_markup=keyboard)
        await callback.answer()
    except Exception as e:
        logger.error(f"Nav error: {e}")
        await callback.answer("❌ Ошибка навигации", show_alert=True)

@dp.callback_query(F.data == "page_info")
async def page_info(callback: CallbackQuery):
    await callback.answer("📄 Используйте ◀️ ▶️ для переключения страниц", show_alert=True)

# ==================== ПРОФИЛЬ ====================
@dp.callback_query(F.data == "menu_profile")
async def profile(callback: CallbackQuery):
    user_id = callback.from_user.id
    user = db.get_user(user_id)
    if not user:
        await callback.answer("Ошибка", show_alert=True)
        return
    sub_type, sub_until = db.get_subscription_status(user_id)
    daily_used = db.get_daily_usage(user_id)
    balance, premium_balance = db.get_balances(user_id)
    if sub_type == "none":
        sub_status = "Нет подписки"
    elif sub_type == "expired":
        sub_status = "Истекла"
    else:
        sub_status = f"{sub_type.upper()}"
        if sub_until:
            sub_status += f"\nДо: {sub_until.strftime('%d.%m.%Y %H:%M')}"
    text = f"👤 ПРОФИЛЬ\n\n"
    text += f"ID: {user[0]}\n"
    text += f"Имя: {user[2] or '—'}\n"
    text += f"Обычных запросов: {balance}\n"
    text += f"Премиум запросов: {premium_balance}\n"
    text += f"Подписка: {sub_status}\n"
    text += f"Сегодня: {daily_used}/{DAILY_LIMIT}"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎫 Активировать промокод", callback_data="activate_promo")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

# ==================== ПРОМОКОДЫ ====================
@dp.callback_query(F.data == "activate_promo")
async def activate_promo_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Введите промокод:")
    await state.set_state(PromoStates.waiting_code)
    await callback.answer()

@dp.message(PromoStates.waiting_code)
async def activate_promo_process(message: Message, state: FSMContext):
    code = message.text.strip().upper()
    user_id = message.from_user.id
    promo, error = db.use_promo(code, user_id)
    if error:
        await message.answer(f"❌ {error}")
        await state.clear()
        return
    reward_type = promo[2]
    reward_value = int(promo[3])
    reward_label = promo[4]
    if reward_type == "balance":
        db.update_balance(user_id, reward_value, False)
        await message.answer(f"✅ Промокод активирован!\n\nПолучено: {reward_value} обычных запросов\n{reward_label}")
    elif reward_type == "premium_balance":
        db.update_balance(user_id, reward_value, True)
        await message.answer(f"✅ Промокод активирован!\n\nПолучено: {reward_value} премиум запросов\n{reward_label}")
    elif reward_type == "subscription":
        db.update_subscription(user_id, "premium", reward_value)
        await message.answer(f"✅ Промокод активирован!\n\nПолучена подписка PREMIUM на {reward_value} дней\n{reward_label}")
    await state.clear()

# ==================== ПРАЙС ====================
@dp.callback_query(F.data == "menu_pricing")
async def pricing(callback: CallbackQuery):
    text = """💰 ПРАЙС-ЛИСТ

━━━━━━━━━━━━━━━━━━━━━━━━
⭐ ПРЕМИУМ ПОДПИСКА
━━━━━━━━━━━━━━━━━━━━━━━━

1 день — 25 ⭐️
1 неделя — 100 ⭐️
1 месяц — 175 ⭐️
Бесконечная — 300 ⭐️

━━━━━━━━━━━━━━━━━━━━━━━━
📌 ЧТО ДАЁТ ПРЕМИУМ?
━━━━━━━━━━━━━━━━━━━━━━━━

✅ Без дневного лимита
   └ Неограниченное количество запросов

✅ Расширенный поиск
   └ Доступ ко всем источникам данных

✅ Дополнительные API
   └ RaidFind, SEON, DeepScan AI, VK OSINT

✅ Приоритетная обработка
   └ Ваши запросы обрабатываются в первую очередь

✅ DeepScan AI
   └ Умный OSINT анализ с автоопределением

━━━━━━━━━━━━━━━━━━━━━━━━
💳 СПОСОБЫ ОПЛАТЫ
━━━━━━━━━━━━━━━━━━━━━━━━

💠 Telegram Stars (⭐️)
   └ Покупка через Telegram

━━━━━━━━━━━━━━━━━━━━━━━━
📞 ДЛЯ ПОКУПКИ ПИШИТЕ:
━━━━━━━━━━━━━━━━━━━━━━━━"""
    
    for contact in PAYMENT_CONTACTS:
        text += f"\n{contact}"
    
    text += "\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n<i>После оплаты отправьте скриншот менеджеру</i>"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ 1 день - 25⭐", callback_data="buy_1day")],
        [InlineKeyboardButton(text="⭐ 1 неделя - 100⭐", callback_data="buy_1week")],
        [InlineKeyboardButton(text="⭐ 1 месяц - 175⭐", callback_data="buy_1month")],
        [InlineKeyboardButton(text="⭐ Бесконечная - 300⭐", callback_data="buy_unlimited")],
        [InlineKeyboardButton(text="📞 Написать менеджеру", url="https://t.me/ipraf")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()


@dp.callback_query(F.data.startswith("buy_"))
async def buy_subscription(callback: CallbackQuery):
    sub_key = callback.data.replace("buy_", "")
    if sub_key not in SUBSCRIPTION_PRICES:
        await callback.answer("❌ Неверный тариф", show_alert=True)
        return
    
    sub = SUBSCRIPTION_PRICES[sub_key]
    
    text = f"""💳 ОФОРМЛЕНИЕ ПОДПИСКИ

━━━━━━━━━━━━━━━━━━━━━━━━
Тариф: {sub['label']}
Цена: {sub['price']} ⭐️
━━━━━━━━━━━━━━━━━━━━━━━━

📌 Для оплаты напишите:
{', '.join(PAYMENT_CONTACTS)}

📸 После оплаты отправьте скриншот

━━━━━━━━━━━━━━━━━━━━━━━━
<i>Подписка активируется в течение 5 минут</i>"""
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📞 Написать менеджеру", url="https://t.me/ipraf")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu_pricing")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

# ==================== АДМИН-ПАНЕЛЬ ====================
@dp.callback_query(F.data == "admin_panel")
async def admin_panel(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="🎁 Выдать запросы", callback_data="admin_give_balance")],
        [InlineKeyboardButton(text="👑 Выдать подписку", callback_data="admin_give_subscription")],
        [InlineKeyboardButton(text="🎫 Создать промокод", callback_data="admin_create_promo")],
        [InlineKeyboardButton(text="📋 Список промокодов", callback_data="admin_list_promos")],
        [InlineKeyboardButton(text="👤 Назначить админа", callback_data="admin_make_admin")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
    ])
    await callback.message.edit_text("⚙️ Админ-панель", reply_markup=keyboard)
    await callback.answer()

# ==================== АДМИН: ПОЛЬЗОВАТЕЛИ ====================
@dp.callback_query(F.data == "admin_users")
async def admin_users(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    users = db.get_all_users()
    text = "👥 Пользователи:\n\n"
    for user in users[:20]:
        sub = user[5] if user[5] != "none" else "-"
        text += f"{user[0]} | @{user[1] or '—'} | {user[3]} обыч | {user[4]} прем | {sub}\n"
    if len(users) > 20:
        text += f"\n... и ещё {len(users) - 20} пользователей"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

# ==================== АДМИН: СТАТИСТИКА ====================
@dp.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    total_searches, total_users = db.get_search_stats()
    all_users = db.get_all_users()
    text = f"📊 СТАТИСТИКА\n\nВсего пользователей: {len(all_users)}\nВсего поисков: {total_searches}\nУникальных пользователей: {total_users}"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

# ==================== АДМИН: ВЫДАТЬ ЗАПРОСЫ ====================
@dp.callback_query(F.data == "admin_give_balance")
async def admin_give_balance(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Обычные запросы", callback_data="balance_regular")],
        [InlineKeyboardButton(text="Премиум запросы", callback_data="balance_premium")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]
    ])
    await callback.message.edit_text("Выберите тип запросов:", reply_markup=keyboard)
    await state.set_state(AdminStates.waiting_balance_type)
    await callback.answer()

@dp.callback_query(F.data == "balance_regular")
async def balance_regular(callback: CallbackQuery, state: FSMContext):
    await state.update_data(balance_type="regular")
    await callback.message.edit_text("Введите ID пользователя и количество запросов через пробел\nПример: 123456789 50")
    await state.set_state(AdminStates.waiting_balance_amount)
    await callback.answer()

@dp.callback_query(F.data == "balance_premium")
async def balance_premium(callback: CallbackQuery, state: FSMContext):
    await state.update_data(balance_type="premium")
    await callback.message.edit_text("Введите ID пользователя и количество премиум запросов через пробел\nПример: 123456789 10")
    await state.set_state(AdminStates.waiting_balance_amount)
    await callback.answer()

@dp.message(AdminStates.waiting_balance_amount)
async def admin_give_balance_process(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("Доступ запрещён!")
        await state.clear()
        return
    try:
        parts = message.text.strip().split()
        user_id = int(parts[0])
        amount = int(parts[1])
        data = await state.get_data()
        is_premium = data.get("balance_type") == "premium"
        db.update_balance(user_id, amount, is_premium)
        await message.answer(f"✅ Пользователю {user_id} начислено {amount} {'премиум' if is_premium else 'обычных'} запросов")
    except:
        await message.answer("❌ Неверный формат. Используйте: ID КОЛИЧЕСТВО")
    await state.clear()

# ==================== АДМИН: ВЫДАТЬ ПОДПИСКУ ====================
@dp.callback_query(F.data == "admin_give_subscription")
async def admin_give_subscription(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await callback.message.edit_text("Выдача подписки\n\nВведите ID пользователя и количество дней через пробел\nПример: 123456789 30")
    await state.set_state(AdminStates.waiting_subscription)
    await callback.answer()

@dp.message(AdminStates.waiting_subscription)
async def admin_give_subscription_process(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("Доступ запрещён!")
        await state.clear()
        return
    try:
        parts = message.text.strip().split()
        user_id = int(parts[0])
        days = int(parts[1])
        db.update_subscription(user_id, "premium", days)
        await message.answer(f"✅ Пользователю {user_id} выдана подписка PREMIUM на {days} дней")
    except:
        await message.answer("❌ Неверный формат. Используйте: ID ДНИ")
    await state.clear()

# ==================== АДМИН: СОЗДАТЬ ПРОМОКОД ====================
@dp.callback_query(F.data == "admin_create_promo")
async def admin_create_promo(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Обычные запросы", callback_data="promo_balance")],
        [InlineKeyboardButton(text="Премиум запросы", callback_data="promo_premium")],
        [InlineKeyboardButton(text="Подписка", callback_data="promo_subscription")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]
    ])
    await callback.message.edit_text("Создание промокода\n\nВыберите тип награды:", reply_markup=keyboard)
    await callback.answer()

@dp.callback_query(F.data == "promo_balance")
async def promo_balance(callback: CallbackQuery, state: FSMContext):
    await state.update_data(reward_type="balance")
    await callback.message.edit_text("Введите количество обычных запросов для промокода:")
    await state.set_state(AdminStates.waiting_promo_reward)
    await callback.answer()

@dp.callback_query(F.data == "promo_premium")
async def promo_premium(callback: CallbackQuery, state: FSMContext):
    await state.update_data(reward_type="premium_balance")
    await callback.message.edit_text("Введите количество премиум запросов для промокода:")
    await state.set_state(AdminStates.waiting_promo_reward)
    await callback.answer()

@dp.callback_query(F.data == "promo_subscription")
async def promo_subscription(callback: CallbackQuery, state: FSMContext):
    await state.update_data(reward_type="subscription")
    await callback.message.edit_text("Введите количество дней подписки для промокода:")
    await state.set_state(AdminStates.waiting_promo_reward)
    await callback.answer()

@dp.message(AdminStates.waiting_promo_reward)
async def admin_promo_reward(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("Доступ запрещён!")
        await state.clear()
        return
    await state.update_data(reward_value=message.text.strip())
    await message.answer("Введите количество активаций (сколько раз можно использовать):")
    await state.set_state(AdminStates.waiting_promo_activations)

@dp.message(AdminStates.waiting_promo_activations)
async def admin_promo_activations(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("Доступ запрещён!")
        await state.clear()
        return
    try:
        max_activations = int(message.text.strip())
        if max_activations <= 0:
            await message.answer("Введите число больше 0")
            return
        await state.update_data(max_activations=max_activations)
        await message.answer("Введите описание/название промокода:")
        await state.set_state(AdminStates.waiting_promo_label)
    except:
        await message.answer("Введите число")

@dp.message(AdminStates.waiting_promo_label)
async def admin_promo_label(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("Доступ запрещён!")
        await state.clear()
        return
    data = await state.get_data()
    reward_type = data.get("reward_type")
    reward_value = data.get("reward_value")
    reward_label = message.text.strip()
    max_activations = data.get("max_activations", 1)
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    db.create_promo(code, reward_type, reward_value, reward_label, max_activations)
    reward_names = {"balance": f"{reward_value} обычных запросов", "premium_balance": f"{reward_value} премиум запросов", "subscription": f"{reward_value} дней подписки"}
    await message.answer(f"✅ Промокод создан!\n\nКод: {code}\nНаграда: {reward_names.get(reward_type, reward_type)}\nАктиваций: {max_activations}\nОписание: {reward_label}\n\nСрок действия: 7 дней")
    await state.clear()

# ==================== АДМИН: СПИСОК ПРОМОКОДОВ ====================
@dp.callback_query(F.data == "admin_list_promos")
async def admin_list_promos(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    promos = db.get_all_promos()
    if not promos:
        text = "📋 Промокоды не созданы"
    else:
        text = "📋 Список промокодов:\n\n"
        for p in promos[:20]:
            status = "✅" if p[8] == 1 else "❌"
            used = f"{p[5]}/{p[4]}"
            text += f"{status} {p[0]} -> {p[3]} ({p[2]} {p[1]}) [{used}]\n"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

# ==================== АДМИН: НАЗНАЧИТЬ АДМИНА ====================
@dp.callback_query(F.data == "admin_make_admin")
async def admin_make_admin(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await callback.message.edit_text("Назначить админа\n\nВведите ID пользователя:")
    await state.set_state(AdminStates.waiting_user_id)
    await callback.answer()

@dp.message(AdminStates.waiting_user_id)
async def admin_make_admin_process(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("Доступ запрещён!")
        await state.clear()
        return
    try:
        user_id = int(message.text.strip())
        db.set_admin(user_id, 1)
        await message.answer(f"✅ Пользователь {user_id} назначен администратором!")
    except:
        await message.answer("❌ Неверный ID. Введите число.")
    await state.clear()

# ==================== ЗАПУСК ====================
async def main():
    logger.info("FISH OSINT Bot starting...")
    if not BOT_TOKEN:
        logger.error("Token not configured!")
        return
    try:
        logger.info("Bot started successfully!")
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Error: {e}")
        raise
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped")
    except Exception as e:
        logger.error(f"Critical error: {e}")
        sys.exit(1)