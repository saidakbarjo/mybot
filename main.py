# main.py
"""
PsixologiyaBot ULTIMATE PRO — максимальный апгрейд с AI, играми, аналитикой и премиум функциями
"""

import os
import json
import random
import hashlib
import logging
import threading
import time
import sqlite3
from datetime import datetime, date, timedelta
import re
from typing import Dict, List, Optional, Tuple

import telebot
from telebot import types
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ---------------- CONFIG ----------------
TOKEN = os.getenv("BOT_TOKEN", "8426470316:AAGbtkCd3P-UOx3GT9VkkrywAgPEAIgjJ-k")
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

# Настройки
DATA_FILE = "psychology_bot_ultimate.db"
LOG_FILE = "bot.log"
ADMINS = [6474238860]

# ---------------- LOGGING ----------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("PsixologiyaBot")

# ---------------- DATABASE SETUP ----------------
def init_db():
    """Инициализация базы данных SQLite"""
    conn = sqlite3.connect(DATA_FILE)
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            joined_date TEXT,
            last_activity TEXT,
            language TEXT DEFAULT 'ru',
            streak INTEGER DEFAULT 0,
            last_streak_date TEXT,
            premium INTEGER DEFAULT 0,
            coins INTEGER DEFAULT 100,
            level INTEGER DEFAULT 1,
            exp INTEGER DEFAULT 0,
            settings TEXT DEFAULT '{}',
            awaiting_diary INTEGER DEFAULT 0,
            current_game TEXT DEFAULT NULL,
            last_advice_date TEXT
        )
    ''')
    
    # Таблица дневника
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS diary_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date TEXT,
            text TEXT,
            mood TEXT,
            mood_score INTEGER,
            tags TEXT,
            created_at TEXT
        )
    ''')
    
    # Таблица избранных советов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            advice_text TEXT,
            category TEXT,
            saved_date TEXT
        )
    ''')
    
    # Таблица достижений
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            achievement_id TEXT,
            achieved_date TEXT
        )
    ''')
    
    # Таблица игрового прогресса
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_progress (
            user_id INTEGER,
            game_id TEXT,
            progress_data TEXT,
            last_played TEXT,
            PRIMARY KEY (user_id, game_id)
        )
    ''')
    
    # Таблица уведомлений
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT,
            message TEXT,
            is_read INTEGER DEFAULT 0,
            created_at TEXT
        )
    ''')
    
    # Проверяем существование колонки last_advice_date и добавляем если её нет
    try:
        cursor.execute("SELECT last_advice_date FROM users LIMIT 1")
    except sqlite3.OperationalError:
        logger.info("Adding missing column: last_advice_date")
        cursor.execute("ALTER TABLE users ADD COLUMN last_advice_date TEXT")
    
    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")

# ---------------- AI PSYCHOLOGY ENHANCED ----------------
class AdvancedPsychologyAI:
    """Продвинутый AI для психологической поддержки"""
    
    MOOD_PATTERNS = {
        "depression": ["грустно", "одинок", "безнадежно", "уныние", "тоска", "апатия", "подавлен", "отчаяние"],
        "anxiety": ["тревожно", "страх", "беспокойство", "паника", "нервничаю", "волнуюсь", "боюсь", "опасение"],
        "stress": ["стресс", "устал", "выгорание", "напряжение", "давление", "утомление", "перегружен", "истощение"],
        "anger": ["злой", "гнев", "раздражение", "ярость", "злость", "негодование", "возмущение"],
        "joy": ["радость", "счастье", "восторг", "энергия", "вдохновение", "удовольствие", "воодушевление"],
        "calm": ["спокоен", "умиротворение", "гармония", "баланс", "расслабление", "мир", "равновесие"],
        "love": ["любовь", "нежность", "привязанность", "забота", "теплота", "симпатия"],
        "confidence": ["уверен", "сила", "успех", "гордость", "достижение", "победа"]
    }
    
    # БОЛЬШАЯ БАЗА СОВЕТОВ
    ADVICE_DATABASE = {
        "motivation": [
            "🎯 Начните день с маленькой победы - заправьте постель. Это задаст тон всему дню!",
            "🌟 Помните: даже самые длинные путешествия начинаются с первого шага.",
            "💪 Вы сильнее, чем думаете. Ваши прошлые трудности - доказательство этому.",
            "🚀 Не сравнивайте свою главу 1 с чужой главой 20. У каждого свой темп.",
            "🌈 После дождя всегда появляется радуга. После трудностей - новые возможности.",
        ],
        "stress_relief": [
            "🌬️ Сделайте глубокий вдох и представьте, что выпускаете напряжение с выдохом.",
            "💆‍♂️ Помассируйте виски круговыми движениями - это снимает головную боль напряжения.",
            "🛀 Примите теплую ванну с морской солью перед сном для глубокого расслабления.",
            "🌿 Зажгите ароматическую свечу с лавандой - запах успокаивает нервную систему.",
            "🎵 Включите спокойную инструментальную музыку и закройте глаза на 5 минут.",
        ],
        "relationships": [
            "💖 Слушайте не чтобы ответить, а чтобы понять.",
            "🤝 Искренний интерес к другому человеку - лучший способ построить связь.",
            "🌉 Мосты строятся с двух сторон. Будьте готовы встретиться на полпути.",
            "🎭 Будьте собой - настоящие отношения строятся на authenticity.",
            "📞 Сделайте неожиданный звонок просто так, чтобы сказать 'Я думаю о тебе'.",
        ],
        "self_development": [
            "📚 Читайте по 20 минут в день - это 24 книги в год!",
            "🎯 Ставьте SMART-цели: конкретные, измеримые, достижимые, релевантные, ограниченные во времени.",
            "🌅 Начинайте день с самого сложного задачи - утром максимальная продуктивность.",
            "🔄 Привычка формируется за 21 день. Начните с микро-привычек.",
            "📊 Ведите дневник прогресса - визуализация успехов мотивирует.",
        ],
        "mindfulness": [
            "🌼 Осознайте 5 вещей, которые видите прямо сейчас. Просто наблюдайте.",
            "🎵 Прислушайтесь к 4 разным звукам вокруг. Без оценки.",
            "👃 Найдите 3 разных запаха. Что чувствуете?",
            "✋ Коснитесь 2 предметов с разной текстурой. Ощутите разницу.",
            "👅 Попробуйте что-то с особым вниманием к вкусу. Как на языке?",
        ]
    }
    
    @staticmethod
    def deep_mood_analysis(text: str) -> dict:
        """Глубокий анализ настроения и эмоционального состояния"""
        text_lower = text.lower()
        
        # Детектирование паттернов
        detected_patterns = []
        emotional_intensity = 0
        
        for pattern, keywords in AdvancedPsychologyAI.MOOD_PATTERNS.items():
            matches = sum(1 for word in keywords if word in text_lower)
            if matches > 0:
                detected_patterns.append(pattern)
                emotional_intensity += matches
        
        # Анализ эмоционального тона
        positive_words = ["хорошо", "отлично", "рад", "счастлив", "уверен", "спокоен"]
        negative_words = ["плохо", "грустно", "тревожно", "страх", "злость", "устал"]
        
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        # Определение доминирующей эмоции
        if positive_count > negative_count:
            dominant_mood = "positive"
            mood_score = min(10, 5 + positive_count)
        elif negative_count > positive_count:
            dominant_mood = "negative"
            mood_score = max(1, 5 - negative_count)
        else:
            dominant_mood = "neutral"
            mood_score = 5
        
        # Анализ срочности
        urgency_keywords = ["помогите", "срочно", "кризис", "не могу", "больно", "страшно"]
        urgency_level = "normal"
        if any(word in text_lower for word in urgency_keywords):
            urgency_level = "high"
        
        # Анализ длины текста
        word_count = len(text.split())
        complexity = "simple" if word_count < 50 else "medium" if word_count < 200 else "complex"
        
        return {
            "dominant_mood": dominant_mood,
            "mood_score": mood_score,
            "detected_patterns": detected_patterns,
            "emotional_intensity": emotional_intensity,
            "urgency_level": urgency_level,
            "positive_words": positive_count,
            "negative_words": negative_count,
            "word_count": word_count,
            "complexity": complexity
        }
    
    @staticmethod
    def generate_personalized_advice(mood_analysis: dict, user_stats: dict) -> str:
        """Генерация персонализированного совета на основе анализа"""
        
        urgency_level = mood_analysis.get("urgency_level", "normal")
        
        # Выбор подходящего совета
        if urgency_level == "high":
            return random.choice([
                "🚨 Ваши чувства важны. Если нужно, обратитесь за профессиональной помощью.",
                "📞 Помните: вы не одни. Есть люди, готовые выслушать и поддержать вас.",
                "💝 Берегите себя прямо сейчас. Сделайте что-то доброе для себя в этот момент.",
            ])
        
        detected_patterns = mood_analysis.get("detected_patterns", [])
        
        # Выбор категории на основе обнаруженных паттернов
        category_map = {
            "depression": "motivation",
            "anxiety": "stress_relief", 
            "stress": "stress_relief",
            "anger": "mindfulness",
            "joy": "motivation",
            "calm": "mindfulness",
            "love": "relationships",
            "confidence": "self_development"
        }
        
        # Выбираем категорию на основе доминирующего паттерна
        selected_category = "motivation"  # по умолчанию
        for pattern in detected_patterns:
            if pattern in category_map:
                selected_category = category_map[pattern]
                break
        
        # Получаем случайный совет из выбранной категории
        if selected_category in AdvancedPsychologyAI.ADVICE_DATABASE:
            advice = random.choice(AdvancedPsychologyAI.ADVICE_DATABASE[selected_category])
        else:
            advice = random.choice(AdvancedPsychologyAI.ADVICE_DATABASE["motivation"])
        
        return advice
    
    @staticmethod
    def get_advice_by_category(category: str) -> str:
        """Получение совета по конкретной категории"""
        if category in AdvancedPsychologyAI.ADVICE_DATABASE:
            return random.choice(AdvancedPsychologyAI.ADVICE_DATABASE[category])
        return random.choice(AdvancedPsychologyAI.ADVICE_DATABASE["motivation"])

# ---------------- GAMIFICATION SYSTEM ENHANCED ----------------
class UltimateGamification:
    """Максимальная система геймификации"""
    
    ACHIEVEMENTS = {
        "first_steps": {"name": "Первые шаги 👣", "description": "Получите первый совет", "reward": 50},
        "week_streak": {"name": "Неделя последовательности 🔥", "description": "7 дней подряд", "reward": 100},
        "diary_writer": {"name": "Писатель 📖", "description": "10 записей в дневнике", "reward": 80},
        "advice_collector": {"name": "Коллекционер советов ❤️", "description": "Сохраните 5 советов", "reward": 70},
        "game_master": {"name": "Мастер игр 🎮", "description": "Победите в игре 5 раз", "reward": 150},
    }
    
    LEVELS = {
        1: {"exp": 0, "reward": 0},
        2: {"exp": 100, "reward": 50},
        3: {"exp": 250, "reward": 100},
        4: {"exp": 500, "reward": 150},
        5: {"exp": 1000, "reward": 200},
    }
    
    @staticmethod
    def calculate_level(exp: int) -> Tuple[int, int, int]:
        """Расчет текущего уровня и прогресса"""
        current_level = 1
        next_level_exp = 0
        progress = 0
        
        for level, data in UltimateGamification.LEVELS.items():
            if exp >= data["exp"]:
                current_level = level
            else:
                next_level_exp = data["exp"]
                prev_level_exp = UltimateGamification.LEVELS.get(current_level, {"exp": 0})["exp"]
                if next_level_exp > prev_level_exp:
                    progress = (exp - prev_level_exp) / (next_level_exp - prev_level_exp) * 100
                break
        
        return current_level, next_level_exp, progress
    
    @staticmethod
    def add_experience(user_id: int, exp_amount: int, activity_type: str):
        """Добавление опыта пользователю"""
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        cursor.execute('SELECT exp, level FROM users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        
        if result:
            current_exp, current_level = result
            new_exp = current_exp + exp_amount
            
            # Проверка повышения уровня
            new_level, _, _ = UltimateGamification.calculate_level(new_exp)
            
            cursor.execute(
                'UPDATE users SET exp = ?, level = ? WHERE user_id = ?',
                (new_exp, new_level, user_id)
            )
            
            # Награда за повышение уровня
            if new_level > current_level:
                level_reward = UltimateGamification.LEVELS.get(new_level, {}).get("reward", 0)
                cursor.execute(
                    'UPDATE users SET coins = coins + ? WHERE user_id = ?',
                    (level_reward, user_id)
                )
                
                # Создаем уведомление о новом уровне
                cursor.execute(
                    'INSERT INTO notifications (user_id, type, message, created_at) VALUES (?, ?, ?, ?)',
                    (user_id, "level_up", f"🎉 Поздравляем! Вы достигли {new_level} уровня! +{level_reward} монет", 
                     datetime.now().isoformat())
                )
            
            conn.commit()
        
        conn.close()
        return exp_amount
    
    @staticmethod
    def check_achievements(user_id: int) -> List[dict]:
        """Проверка и выдача достижений"""
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        # Проверяем существующие достижения
        cursor.execute('SELECT achievement_id FROM achievements WHERE user_id = ?', (user_id,))
        existing = [row[0] for row in cursor.fetchall()]
        
        new_achievements = []
        
        # Собираем статистику пользователя
        cursor.execute('SELECT streak FROM users WHERE user_id = ?', (user_id,))
        streak_result = cursor.fetchone()
        streak = streak_result[0] if streak_result else 0
        
        cursor.execute('SELECT COUNT(*) FROM diary_entries WHERE user_id = ?', (user_id,))
        diary_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM favorites WHERE user_id = ?', (user_id,))
        favorites_count = cursor.fetchone()[0]
        
        # Проверяем условия для достижений
        achievements_to_check = [
            ("first_steps", streak > 0),
            ("week_streak", streak >= 7),
            ("diary_writer", diary_count >= 10),
            ("advice_collector", favorites_count >= 5),
        ]
        
        for achievement_id, condition in achievements_to_check:
            if condition and achievement_id not in existing:
                achievement_data = UltimateGamification.ACHIEVEMENTS[achievement_id]
                
                cursor.execute(
                    'INSERT INTO achievements (user_id, achievement_id, achieved_date) VALUES (?, ?, ?)',
                    (user_id, achievement_id, datetime.now().isoformat())
                )
                
                # Награда за достижение
                cursor.execute(
                    'UPDATE users SET coins = coins + ? WHERE user_id = ?',
                    (achievement_data["reward"], user_id)
                )
                
                # Уведомление
                cursor.execute(
                    'INSERT INTO notifications (user_id, type, message, created_at) VALUES (?, ?, ?, ?)',
                    (user_id, "achievement", 
                     f"🏆 Новое достижение: {achievement_data['name']}! +{achievement_data['reward']} монет",
                     datetime.now().isoformat())
                )
                
                new_achievements.append(achievement_data)
                logger.info(f"User {user_id} earned achievement: {achievement_id}")
            
        conn.commit()
        conn.close()
        
        return new_achievements

# ---------------- NUMBER GUESSING GAME ----------------
class NumberGuessingGame:
    """Игра 'Угадай число'"""
    
    @staticmethod
    def start_game(user_id: int, message):
        """Начало новой игры"""
        # Генерируем случайное число от 1 до 10
        secret_number = random.randint(1, 10)
        attempts = 3
        
        game_data = {
            "type": "number_guess",
            "secret_number": secret_number,
            "attempts_left": attempts,
            "score": 0,
            "start_time": datetime.now().isoformat()
        }
        
        # Сохраняем состояние игры
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT OR REPLACE INTO game_progress (user_id, game_id, progress_data, last_played) VALUES (?, ?, ?, ?)',
            (user_id, "number_guess", json.dumps(game_data), datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
        
        # Создаем клавиатуру с цифрами
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=5)
        numbers = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]
        markup.add(*numbers)
        markup.add("❌ Выйти из игры")
        
        bot.send_message(
            message.chat.id,
            "🎮 <b>Игра 'Угадай число'</b>\n\n"
            f"Я загадал число от 1 до 10!\n"
            f"У тебя есть <b>{attempts}</b> попытки.\n\n"
            "Выбери число:",
            reply_markup=markup
        )
    
    @staticmethod
    def handle_guess(user_id: int, message, user_input: str):
        """Обработка попытки угадать число"""
        if user_input == "❌ Выйти из игры":
            NumberGuessingGame.end_game(user_id, message, cancelled=True)
            return
        
        if not user_input.isdigit():
            bot.send_message(message.chat.id, "❌ Пожалуйста, выбери число от 1 до 10!")
            return
        
        guess = int(user_input)
        
        if guess < 1 or guess > 10:
            bot.send_message(message.chat.id, "❌ Число должно быть от 1 до 10!")
            return
        
        # Получаем данные игры
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute('SELECT progress_data FROM game_progress WHERE user_id = ? AND game_id = ?', (user_id, "number_guess"))
        result = cursor.fetchone()
        
        if not result:
            bot.send_message(message.chat.id, "❌ Игра не найдена. Начни заново!")
            conn.close()
            return
        
        game_data = json.loads(result[0])
        secret_number = game_data["secret_number"]
        attempts_left = game_data["attempts_left"]
        
        # Проверяем угадал ли пользователь
        if guess == secret_number:
            # Победа!
            NumberGuessingGame.win_game(user_id, message, game_data)
            conn.close()
            return
        else:
            # Не угадал
            attempts_left -= 1
            game_data["attempts_left"] = attempts_left
            
            if attempts_left > 0:
                # Еще есть попытки
                hint = "🔽 Меньше" if guess > secret_number else "🔼 Больше"
                
                # Обновляем прогресс
                cursor.execute(
                    'UPDATE game_progress SET progress_data = ? WHERE user_id = ? AND game_id = ?',
                    (json.dumps(game_data), user_id, "number_guess")
                )
                conn.commit()
                conn.close()
                
                bot.send_message(
                    message.chat.id,
                    f"{hint}\n"
                    f"❌ Не угадал! Попробуй еще раз.\n"
                    f"Осталось попыток: <b>{attempts_left}</b>"
                )
            else:
                # Попытки закончились
                conn.close()
                NumberGuessingGame.lose_game(user_id, message, secret_number)
    
    @staticmethod
    def win_game(user_id: int, message, game_data: dict):
        """Обработка победы в игре"""
        # Награждаем пользователя
        coins_earned = 50
        exp_earned = 30
        
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        cursor.execute(
            'UPDATE users SET coins = coins + ?, exp = exp + ? WHERE user_id = ?',
            (coins_earned, exp_earned, user_id)
        )
        
        # Удаляем прогресс игры
        cursor.execute('DELETE FROM game_progress WHERE user_id = ? AND game_id = ?', (user_id, "number_guess"))
        
        conn.commit()
        conn.close()
        
        # Отправляем поздравление
        win_text = f"""
🎉 <b>ПОБЕДА!</b>

✅ Ты угадал число!
💰 <b>+{coins_earned} монет</b>
⭐ <b>+{exp_earned} опыта</b>

Отличная работа! 🎯
        """
        
        bot.send_message(
            message.chat.id,
            win_text,
            reply_markup=UltimatePsychologyBot().create_main_menu()
        )
        
        # Проверяем достижения
        UltimateGamification.check_achievements(user_id)
    
    @staticmethod
    def lose_game(user_id: int, message, secret_number: int):
        """Обработка проигрыша в игре"""
        # Небольшая награда за участие
        coins_earned = 10
        exp_earned = 5
        
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        cursor.execute(
            'UPDATE users SET coins = coins + ?, exp = exp + ? WHERE user_id = ?',
            (coins_earned, exp_earned, user_id)
        )
        
        # Удаляем прогресс игры
        cursor.execute('DELETE FROM game_progress WHERE user_id = ? AND game_id = ?', (user_id, "number_guess"))
        
        conn.commit()
        conn.close()
        
        # Отправляем сообщение о проигрыше
        lose_text = f"""
😔 <b>Попытки закончились!</b>

Загаданное число было: <b>{secret_number}</b>

💡 Не расстраивайся! Попробуй еще раз!
💰 <b>+{coins_earned} монет</b> за участие
⭐ <b>+{exp_earned} опыта</b> за усилия
        """
        
        bot.send_message(
            message.chat.id,
            lose_text,
            reply_markup=UltimatePsychologyBot().create_main_menu()
        )
        
        # Проверяем достижения
        UltimateGamification.check_achievements(user_id)
    
    @staticmethod
    def end_game(user_id: int, message, cancelled: bool = False):
        """Завершение игры"""
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM game_progress WHERE user_id = ? AND game_id = ?', (user_id, "number_guess"))
        conn.commit()
        conn.close()
        
        if cancelled:
            bot.send_message(
                message.chat.id,
                "❌ Игра отменена.",
                reply_markup=UltimatePsychologyBot().create_main_menu()
            )
        else:
            bot.send_message(
                message.chat.id,
                "🎮 Игра завершена!",
                reply_markup=UltimatePsychologyBot().create_main_menu()
            )

# ---------------- MEDITATION & BREATHING ENHANCED ----------------
class AdvancedMeditationCoach:
    """Продвинутый тренер медитации"""
    
    MEDITATION_SESSIONS = {
        "beginner": {
            "name": "🧘 Для начинающих",
            "duration": "5 минут",
            "description": "Базовая практика для новичков",
            "steps": [
                "Сядьте удобно с прямой спиной",
                "Закройте глаза и сделайте 3 глубоких вдоха",
                "Сосредоточьтесь на дыхании - не меняйте его",
            ]
        },
        "stress_relief": {
            "name": "🌊 Снятие стресса", 
            "duration": "10 минут",
            "description": "Техники для быстрого снятия напряжения",
            "steps": [
                "Лягте или сядьте удобно",
                "Напрягите все мышцы на 5 секунд, затем расслабьте",
                "Представьте спокойное место - пляж, лес, горы",
            ]
        }
    }
    
    @staticmethod
    def start_guided_meditation(meditation_type: str, message):
        """Запуск управляемой медитации"""
        session = AdvancedMeditationCoach.MEDITATION_SESSIONS.get(meditation_type)
        if not session:
            return False
        
        user_id = message.from_user.id
        
        # Начинаем медитацию
        bot.send_message(
            message.chat.id,
            f"<b>{session['name']}</b>\n⏰ {session['duration']}\n💡 {session['description']}\n\n"
            "Начинаем медитацию... Найдите удобное положение 🪑"
        )
        
        # Отправляем шаги с задержкой
        for i, step in enumerate(session['steps'], 1):
            time.sleep(8)  # 8 секунд на каждый шаг
            bot.send_message(message.chat.id, f"{i}. {step}")
        
        # Завершение и награда
        time.sleep(5)
        bot.send_message(
            message.chat.id, 
            "🌸 <b>Медитация завершена.</b> Почувствовали ли вы спокойствие?\n\n"
            "⭐ +20 опыта за практику медитации!",
            reply_markup=UltimatePsychologyBot().create_main_menu()
        )
        
        # Награждаем пользователя
        UltimateGamification.add_experience(user_id, 20, "meditation")
        UltimateGamification.check_achievements(user_id)
        
        return True

# ---------------- SHOP & REWARDS SYSTEM ----------------
class PsychologyShop:
    """Магазин психологических инструментов и наград"""
    
    SHOP_ITEMS = {
        "premium_theme": {
            "name": "💎 Премиум тема",
            "description": "Эксклюзивная цветовая тема интерфейса",
            "price": 500,
            "type": "cosmetic"
        },
        "custom_advice": {
            "name": "💫 Персональный совет",
            "description": "Индивидуальный совет от AI на основе ваших данных",
            "price": 200,
            "type": "service"
        }
    }
    
    @staticmethod
    def show_shop(user_id: int, message):
        """Показ магазина"""
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute('SELECT coins FROM users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        coins = result[0] if result else 0
        conn.close()
        
        shop_text = f"🛍️ <b>Магазин психологических инструментов</b>\n\n💰 <b>Ваш баланс:</b> {coins} монет\n\n"
        
        markup = types.InlineKeyboardMarkup(row_width=1)
        for item_id, item in PsychologyShop.SHOP_ITEMS.items():
            shop_text += f"<b>{item['name']}</b>\n{item['description']}\n💵 <b>Цена:</b> {item['price']} монет\n\n"
            markup.add(types.InlineKeyboardButton(
                f"🛒 {item['name']} - {item['price']} монет",
                callback_data=f"buy_{item_id}"
            ))
        
        markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="back_to_main"))
        
        bot.send_message(message.chat.id, shop_text, reply_markup=markup)
    
    @staticmethod
    def handle_purchase(user_id: int, item_id: str, message):
        """Обработка покупки"""
        item = PsychologyShop.SHOP_ITEMS.get(item_id)
        if not item:
            bot.answer_callback_query(message.id, "❌ Товар не найден")
            return
        
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute('SELECT coins FROM users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        
        if not result or result[0] < item["price"]:
            bot.answer_callback_query(message.id, "❌ Недостаточно монет")
            conn.close()
            return
        
        # Совершаем покупку
        cursor.execute(
            'UPDATE users SET coins = coins - ? WHERE user_id = ?',
            (item["price"], user_id)
        )
        
        if item_id == "custom_advice":
            # Генерируем персонализированный совет
            mood_analysis = {
                "dominant_mood": "neutral", 
                "mood_score": 5,
                "urgency_level": "normal",
                "detected_patterns": []
            }
            
            cursor.execute('SELECT streak FROM users WHERE user_id = ?', (user_id,))
            streak_result = cursor.fetchone()
            streak = streak_result[0] if streak_result else 0
            
            advice = AdvancedPsychologyAI.generate_personalized_advice(
                mood_analysis, 
                {"streak": streak}
            )
            
            conn.commit()
            conn.close()
            
            bot.answer_callback_query(message.id, f"✅ Успешная покупка: {item['name']}")
            bot.send_message(
                message.chat.id,
                f"🎉 <b>Поздравляем с покупкой!</b>\n\n"
                f"💫 <b>Ваш персональный совет:</b>\n\n{advice}\n\n"
                f"💵 <b>Списано:</b> {item['price']} монет\n\n"
                f"Спасибо за использование нашего магазина! 🛍️",
                reply_markup=UltimatePsychologyBot().create_main_menu()
            )
        else:
            conn.commit()
            conn.close()
            
            bot.answer_callback_query(message.id, f"✅ Успешная покупка: {item['name']}")
            bot.send_message(
                message.chat.id,
                f"🎉 <b>Поздравляем с покупкой!</b>\n\n"
                f"Вы приобрели: <b>{item['name']}</b>\n"
                f"💵 <b>Списано:</b> {item['price']} монет\n\n"
                f"Спасибо за использование нашего магазина! 🛍️",
                reply_markup=UltimatePsychologyBot().create_main_menu()
            )

# ---------------- ULTIMATE BOT CORE ----------------
class UltimatePsychologyBot:
    """Максимально улучшенная версия бота"""
    
    def __init__(self):
        self.setup_handlers()
        
    def setup_handlers(self):
        """Настройка обработчиков"""
        
        @bot.message_handler(commands=['start'])
        def start_handler(message):
            self.handle_start(message)
            
        @bot.message_handler(commands=['shop'])
        def shop_handler(message):
            PsychologyShop.show_shop(message.from_user.id, message)
            
        @bot.message_handler(commands=['stats'])
        def stats_handler(message):
            self.show_detailed_stats(message)
            
        @bot.message_handler(commands=['notifications'])
        def notifications_handler(message):
            self.show_notifications(message)
            
        @bot.message_handler(content_types=['text'])
        def text_handler(message):
            self.handle_text(message)
    
    def handle_start(self, message):
        """Обработчик команды start"""
        user_id = message.from_user.id
        
        # Регистрация пользователя
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        # Сначала проверяем существование пользователя
        cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
        existing_user = cursor.fetchone()
        
        if not existing_user:
            # Создаем нового пользователя
            cursor.execute('''
                INSERT INTO users 
                (user_id, username, first_name, last_name, joined_date, last_activity, coins, level, exp, last_advice_date)
                VALUES (?, ?, ?, ?, ?, ?, 100, 1, 0, ?)
            ''', (user_id, message.from_user.username, message.from_user.first_name,
                  message.from_user.last_name, datetime.now().isoformat(), datetime.now().isoformat(), 
                  date.today().isoformat()))
        else:
            # Обновляем активность существующего пользователя
            cursor.execute('UPDATE users SET last_activity = ? WHERE user_id = ?', 
                         (datetime.now().isoformat(), user_id))
        
        conn.commit()
        conn.close()
        
        welcome_text = f"""
🚀 <b>Добро пожаловать в PsixologiyaBot ULTIMATE PRO, {message.from_user.first_name}!</b>

✨ <b>НОВЫЕ ФУНКЦИИ PRO:</b>
• 🧠 Уникальные советы
• 🔍 AI-анализ текста
• 🎮 Психологические игры
• 💰 Система монет и магазин
• 🏆 Достижения
• 🧘 Медитации
• 📊 Аналитика настроения

<b>Ваш путь к психологическому благополучию начинается здесь!</b> 🌈
        """
        
        bot.send_message(message.chat.id, welcome_text, 
                        reply_markup=self.create_main_menu())
        
        logger.info(f"User started: {user_id}")
    
    def create_main_menu(self):
        """Создание главного меню"""
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        
        markup.row("🧠 Совет дня", "🎯 AI Анализ")
        markup.row("📝 Дневник настроения", "📊 Моя статистика")
        markup.row("🧘 Медитации", "🎮 Мини-игры")
        markup.row("❤️ Избранное", "🏆 Достижения")
        markup.row("🛍️ Магазин", "🔔 Уведомления")
        markup.row("ℹ️ Помощь")
                
        return markup

    def create_back_button(self):
        """Создание кнопки Назад"""
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add("⬅️ Назад")
        return markup
    
    def handle_text(self, message):
        """Обработка текстовых сообщений"""
        text = message.text
        user_id = message.from_user.id
        
        # Проверяем активные игры
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute('SELECT progress_data FROM game_progress WHERE user_id = ? AND game_id = ?', (user_id, "number_guess"))
        game_result = cursor.fetchone()
        conn.close()
        
        if game_result:
            # Если есть активная игра - обрабатываем ход
            NumberGuessingGame.handle_guess(user_id, message, text)
            return
        
        # Основное меню
        if text == "🧠 Совет дня":
            self.send_daily_advice(message)
        elif text == "🎯 AI Анализ":
            self.start_ai_analysis(message)
        elif text == "📝 Дневник настроения":
            self.show_diary_menu(message)
        elif text == "📊 Моя статистика":
            self.show_detailed_stats(message)
        elif text == "🧘 Медитации":
            self.show_meditation_menu(message)
        elif text == "🎮 Мини-игры":
            self.show_games_menu(message)
        elif text == "❤️ Избранное":
            self.show_favorites(message)
        elif text == "🏆 Достижения":
            self.show_achievements(message)
        elif text == "🛍️ Магазин":
            PsychologyShop.show_shop(user_id, message)
        elif text == "🔔 Уведомления":
            self.show_notifications(message)
        elif text == "ℹ️ Помощь":
            self.show_help(message)
        elif text in ["😊 Хорошее настроение", "😐 Нейтральное", "😔 Плохое настроение"]:
            self.handle_mood_selection(message, text)
        elif text == "📖 Мои записи":
            self.show_diary_entries(message)
        elif text == "🎯 Угадай число":
            NumberGuessingGame.start_game(user_id, message)
        elif text == "⬅️ Назад":
            bot.send_message(message.chat.id, "Главное меню:", reply_markup=self.create_main_menu())
        else:
            # Проверяем, не является ли это ответом на запрос дневника
            conn = sqlite3.connect(DATA_FILE)
            cursor = conn.cursor()
            cursor.execute('SELECT awaiting_diary FROM users WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            conn.close()
            
            if result and result[0]:
                self.handle_diary_entry(message, text)
            else:
                bot.send_message(message.chat.id, 
                               "Выберите действие из меню ниже 👇",
                               reply_markup=self.create_main_menu())
    
    def send_daily_advice(self, message):
        """Отправка ежедневного совета с защитой от повторов"""
        user_id = message.from_user.id
        today = date.today().isoformat()
        
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        # Проверяем, получал ли пользователь совет сегодня
        cursor.execute('SELECT last_advice_date FROM users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        
        if result and result[0] == today:
            # Уже получал совет сегодня
            bot.send_message(message.chat.id, 
                           "🌟 Вы уже получали совет сегодня! Попробуйте другие функции бота.",
                           reply_markup=self.create_main_menu())
            conn.close()
            return
        
        # Обновляем дату последнего совета
        cursor.execute('UPDATE users SET last_advice_date = ? WHERE user_id = ?', (today, user_id))
        conn.commit()
        conn.close()
        
        # Генерируем совет
        mood_analysis = {
            "dominant_mood": "neutral", 
            "mood_score": 5,
            "urgency_level": "normal",
            "detected_patterns": []
        }
        
        advice = AdvancedPsychologyAI.generate_personalized_advice(
            mood_analysis, 
            {"streak": 0}
        )
        
        markup = types.InlineKeyboardMarkup()
        advice_hash = hashlib.md5(advice.encode()).hexdigest()[:8]
        markup.add(types.InlineKeyboardButton("❤️ Сохранить", callback_data=f"save_{advice_hash}"))
        markup.add(types.InlineKeyboardButton("💫 Еще совет", callback_data="more_advice"))
        markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="back_to_main"))
        
        bot.send_message(message.chat.id, f"🌟 <b>Сегодняшний совет:</b>\n\n{advice}", reply_markup=markup)
        
        # Обновляем стрик и награждаем
        self.update_streak(message.from_user.id)
        UltimateGamification.add_experience(user_id, 10, "daily_advice")
        UltimateGamification.check_achievements(user_id)
    
    def start_ai_analysis(self, message):
        """Запуск AI анализа настроения"""
        bot.send_message(
            message.chat.id,
            "🔍 <b>AI Анализ настроения</b>\n\n"
            "Расскажите о своем текущем состоянии, мыслях или чувствах, "
            "и я проведу глубокий анализ:",
            reply_markup=self.create_back_button()
        )
        
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET awaiting_diary = 1 WHERE user_id = ?', (message.from_user.id,))
        conn.commit()
        conn.close()
    
    def show_diary_menu(self, message):
        """Меню дневника"""
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.row("😊 Хорошее настроение", "😐 Нейтральное")
        markup.row("😔 Плохое настроение")
        markup.row("📖 Мои записи")
        markup.row("⬅️ Назад")
                
        bot.send_message(message.chat.id, 
                        "📝 <b>Дневник настроения и самоанализа</b>",
                        reply_markup=markup)
    
    def handle_mood_selection(self, message, mood_text):
        """Обработка выбора настроения"""
        mood_map = {
            "😊 Хорошее настроение": "good",
            "😐 Нейтральное": "neutral", 
            "😔 Плохое настроение": "bad"
        }
        
        mood = mood_map.get(mood_text, "neutral")
        
        # Устанавливаем флаг ожидания записи дневника
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET awaiting_diary = 1 WHERE user_id = ?', (message.from_user.id,))
        conn.commit()
        conn.close()
        
        bot.send_message(message.chat.id,
                        f"📝 <b>Записываем {mood_text.lower()}...</b>\n"
                        f"Опишите подробнее ваши мысли и чувства:",
                        reply_markup=self.create_back_button())
    
    def handle_diary_entry(self, message, text):
        """Обработка записи дневника с AI анализом"""
        user_id = message.from_user.id
        
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        # Сбрасываем флаг ожидания
        cursor.execute('UPDATE users SET awaiting_diary = 0 WHERE user_id = ?', (user_id,))
        
        # Обычный анализ настроения
        mood_analysis = AdvancedPsychologyAI.deep_mood_analysis(text)
        
        # Сохраняем запись с анализом
        today = date.today().isoformat()
        cursor.execute('''
            INSERT INTO diary_entries 
            (user_id, date, text, mood, mood_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, today, text, mood_analysis["dominant_mood"], 
              mood_analysis["mood_score"], datetime.now().isoformat()))
        
        # Получаем статистику пользователя для персонализированного совета
        cursor.execute('SELECT streak FROM users WHERE user_id = ?', (user_id,))
        streak_result = cursor.fetchone()
        streak = streak_result[0] if streak_result else 0
        
        conn.commit()
        conn.close()
        
        # Генерируем персонализированный совет
        personalized_advice = AdvancedPsychologyAI.generate_personalized_advice(
            mood_analysis, {"streak": streak}
        )
        
        # Формируем детальный ответ
        mood_emojis = {"positive": "😊", "negative": "😔", "neutral": "😐"}
        emoji = mood_emojis.get(mood_analysis["dominant_mood"], "📝")
        
        patterns_text = ""
        if mood_analysis["detected_patterns"]:
            patterns_text = "\n🔍 <b>Обнаруженные паттерны:</b> " + ", ".join(mood_analysis["detected_patterns"])
        
        response = f"""
✅ <b>Запись сохранена!</b> {emoji}

📊 <b>Детальный анализ:</b>
• <b>Основное настроение:</b> {mood_analysis['dominant_mood']}
• <b>Интенсивность:</b> {mood_analysis['emotional_intensity']}/10
• <b>Уровень срочности:</b> {mood_analysis['urgency_level']}
• <b>Слов проанализировано:</b> {mood_analysis['word_count']}{patterns_text}

💡 <b>Персональный совет:</b>
{personalized_advice}

⭐ <b>+15 опыта за саморефлексию!</b>
        """
        
        bot.send_message(message.chat.id, response, 
                        reply_markup=self.create_main_menu())
        
        # Награждаем пользователя
        UltimateGamification.add_experience(user_id, 15, "diary_entry")
        UltimateGamification.check_achievements(user_id)
    
    def show_detailed_stats(self, message):
        """Показ детальной статистики"""
        user_id = message.from_user.id
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        cursor.execute('SELECT streak, coins, level, exp FROM users WHERE user_id = ?', (user_id,))
        user_data = cursor.fetchone()
        
        if user_data:
            streak, coins, level, exp = user_data
        else:
            streak, coins, level, exp = 0, 0, 1, 0
        
        cursor.execute('SELECT COUNT(*) FROM diary_entries WHERE user_id = ?', (user_id,))
        diary_entries = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM favorites WHERE user_id = ?', (user_id,))
        favorites = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM achievements WHERE user_id = ?', (user_id,))
        achievements = cursor.fetchone()[0]
        
        # Анализ настроения
        cursor.execute('SELECT mood, COUNT(*) FROM diary_entries WHERE user_id = ? GROUP BY mood', (user_id,))
        mood_stats = cursor.fetchall()
        
        conn.close()
        
        # Расчет прогресса до следующего уровня
        next_level, next_level_exp, progress = UltimateGamification.calculate_level(exp)
        
        stats_text = f"""
📊 <b>ДЕТАЛЬНАЯ СТАТИСТИКА</b>

🎯 <b>Уровень:</b> {level}
⭐ <b>Опыт:</b> {exp}/{next_level_exp}
📈 <b>Прогресс:</b> {progress:.1f}%
💰 <b>Монеты:</b> {coins}
🔥 <b>Стрик:</b> {streak} дней

📝 <b>АКТИВНОСТЬ:</b>
• Записей в дневнике: {diary_entries}
• Сохраненных советов: {favorites}
• Достижений: {achievements}

😊 <b>СТАТИСТИКА НАСТРОЕНИЯ:</b>
{chr(10).join(f"• {mood}: {count}" for mood, count in mood_stats) if mood_stats else "• Нет данных"}
        """
        
        bot.send_message(message.chat.id, stats_text, reply_markup=self.create_back_button())
    
    def show_meditation_menu(self, message):
        """Меню медитаций"""
        markup = types.InlineKeyboardMarkup(row_width=1)
        for key, session in AdvancedMeditationCoach.MEDITATION_SESSIONS.items():
            markup.add(types.InlineKeyboardButton(
                f"{session['name']} ({session['duration']})", 
                callback_data=f"meditation_{key}"
            ))
        markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="back_to_main"))
        
        bot.send_message(message.chat.id,
                        "🧘 <b>Выберите медитационную сессию:</b>",
                        reply_markup=markup)
    
    def show_games_menu(self, message):
        """Меню мини-игр"""
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        
        markup.row("🎯 Угадай число")
        markup.row("📋 Правила игры")
        markup.row("⬅️ Назад")
        
        games_text = """
🎮 <b>Психологические мини-игры</b>

🕹️ <b>Доступные игры:</b>

🎯 <b>Угадай число</b>
• Угадай число от 1 до 10
• 3 попытки на игру
• Награды за победу!

💡 <b>Правила:</b>
• Я загадываю число от 1 до 10
• У тебя 3 попытки угадать
• После каждой попытки даю подсказку "Больше/Меньше"
• Победа: 50 монет + 30 опыта
• Участие: 10 монет + 5 опыта

🎯 <b>Цель:</b> Развить интуицию и внимательность!
        """
        
        bot.send_message(message.chat.id, games_text, reply_markup=markup)
    
    def show_favorites(self, message):
        """Показ избранных советов"""
        user_id = message.from_user.id
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        cursor.execute('SELECT advice_text, saved_date FROM favorites WHERE user_id = ? ORDER BY saved_date DESC LIMIT 10', (user_id,))
        favorites = cursor.fetchall()
        conn.close()
        
        if not favorites:
            bot.send_message(message.chat.id, "💔 <b>У вас пока нет сохраненных советов.</b>", reply_markup=self.create_back_button())
            return
        
        favorites_text = "❤️ <b>Ваши избранные советы:</b>\n\n"
        for i, (advice, saved_date) in enumerate(favorites, 1):
            favorites_text += f"<b>{i}.</b> {advice}\n📅 {saved_date[:10]}\n\n"
        
        bot.send_message(message.chat.id, favorites_text, reply_markup=self.create_back_button())
    
    def show_achievements(self, message):
        """Показ достижений"""
        user_id = message.from_user.id
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT a.achievement_id, a.achieved_date 
            FROM achievements a 
            WHERE a.user_id = ?
        ''', (user_id,))
        
        achievements = cursor.fetchall()
        conn.close()
        
        if not achievements:
            bot.send_message(message.chat.id, "🎯 <b>У вас пока нет достижений. Продолжайте использовать бота!</b>", reply_markup=self.create_back_button())
            return
        
        achievements_text = "🏆 <b>Ваши достижения:</b>\n\n"
        total_rewards = 0
        
        for achievement_id, achieved_date in achievements:
            achievement = UltimateGamification.ACHIEVEMENTS.get(achievement_id, {})
            name = achievement.get('name', 'Неизвестно')
            description = achievement.get('description', '')
            reward = achievement.get('reward', 0)
            total_rewards += reward
            
            achievements_text += f"<b>{name}</b>\n💡 {description}\n💰 <b>Награда:</b> {reward} монет\n📅 {achieved_date[:10]}\n\n"
        
        achievements_text += f"💵 <b>Всего заработано:</b> {total_rewards} монет"
        
        bot.send_message(message.chat.id, achievements_text, reply_markup=self.create_back_button())
    
    def show_notifications(self, message):
        """Показ уведомлений"""
        user_id = message.from_user.id
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT type, message, created_at 
            FROM notifications 
            WHERE user_id = ? AND is_read = 0 
            ORDER BY created_at DESC LIMIT 10
        ''', (user_id,))
        
        notifications = cursor.fetchall()
        
        if not notifications:
            bot.send_message(message.chat.id, "🔔 <b>Нет новых уведомлений.</b>", reply_markup=self.create_back_button())
            conn.close()
            return
        
        notifications_text = "🔔 <b>Ваши уведомления:</b>\n\n"
        for i, (n_type, n_message, n_date) in enumerate(notifications, 1):
            notifications_text += f"<b>{i}.</b> {n_message}\n📅 {n_date[:16]}\n\n"
        
        # Помечаем как прочитанные
        cursor.execute('UPDATE notifications SET is_read = 1 WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()
        
        bot.send_message(message.chat.id, notifications_text, reply_markup=self.create_back_button())
    
    def show_help(self, message):
        """Показ помощи"""
        help_text = """
🆘 <b>PsixologiyaBot ULTIMATE PRO - Помощь</b>

🧠 <b>ОСНОВНЫЕ ФУНКЦИИ:</b>
• <b>Совет дня</b> - уникальные рекомендации каждый день
• <b>AI Анализ</b> - быстрый анализ настроения
• <b>Дневник настроения</b> - отслеживание эмоций
• <b>Медитации</b> - управляемые сессии для расслабления
• <b>Мини-игры</b> - психологические игры для развития

🎮 <b>ИГРОВАЯ СИСТЕМА:</b>
• <b>Угадай число</b> - тренировка интуиции
• <b>Уровни и опыт</b> - прогрессирующая система
• <b>Монеты и магазин</b> - система наград
• <b>Достижения</b> - цели и награды

📊 <b>АНАЛИТИКА:</b>
• Детальная статистика
• Анализ настроения
• Трекинг прогресса

💡 <b>СОВЕТЫ:</b>
• Используйте дневник регулярно для лучших результатов
• Практикуйте медитации для снижения стресса
• Играйте в игры для развития интуиции

<b>Для возврата в главное меню используйте кнопку "⬅️ Назад"</b>
        """
        bot.send_message(message.chat.id, help_text, reply_markup=self.create_back_button())
    
    def update_streak(self, user_id: int):
        """Обновление стрика пользователя"""
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        today = date.today().isoformat()
        cursor.execute('SELECT last_streak_date FROM users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        
        if result and result[0] == today:
            conn.close()
            return
            
        cursor.execute('''
            UPDATE users 
            SET streak = streak + 1, last_streak_date = ?, last_activity = ?
            WHERE user_id = ?
        ''', (today, datetime.now().isoformat(), user_id))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Updated streak for user {user_id}")

    def show_diary_entries(self, message):
        """Показ записей дневника"""
        user_id = message.from_user.id
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        cursor.execute('SELECT date, text, mood FROM diary_entries WHERE user_id = ? ORDER BY date DESC LIMIT 5', (user_id,))
        entries = cursor.fetchall()
        conn.close()
        
        if not entries:
            bot.send_message(message.chat.id, "📝 <b>У вас пока нет записей в дневнике.</b>", reply_markup=self.create_back_button())
            return
        
        entries_text = "📖 <b>Ваши последние записи:</b>\n\n"
        for date_str, text, mood in entries:
            mood_emoji = "😊" if mood == "positive" else "😐" if mood == "neutral" else "😔"
            entries_text += f"{mood_emoji} <b>{date_str}</b>\n{text[:100]}...\n\n"
        
        bot.send_message(message.chat.id, entries_text, reply_markup=self.create_back_button())

# ---------------- ENHANCED CALLBACK HANDLERS ----------------
@bot.callback_query_handler(func=lambda call: True)
def handle_enhanced_callbacks(call):
    """Обработка callback'ов для улучшенного бота"""
    user_id = call.from_user.id
    
    if call.data == "back_to_main":
        bot.send_message(call.message.chat.id, "Главное меню:", reply_markup=UltimatePsychologyBot().create_main_menu())
        return
        
    elif call.data == "more_advice":
        # Генерация дополнительного совета
        categories = list(AdvancedPsychologyAI.ADVICE_DATABASE.keys())
        random_category = random.choice(categories)
        advice = AdvancedPsychologyAI.get_advice_by_category(random_category)
        
        markup = types.InlineKeyboardMarkup()
        advice_hash = hashlib.md5(advice.encode()).hexdigest()[:8]
        markup.add(types.InlineKeyboardButton("❤️ Сохранить", callback_data=f"save_{advice_hash}"))
        markup.add(types.InlineKeyboardButton("💫 Еще совет", callback_data="more_advice"))
        markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="back_to_main"))
        
        bot.edit_message_text(
            f"🌟 <b>Дополнительный совет ({random_category}):</b>\n\n{advice}",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )
        
    elif call.data.startswith('meditation_'):
        meditation_type = call.data.replace('meditation_', '')
        AdvancedMeditationCoach.start_guided_meditation(meditation_type, call.message)
        
    elif call.data.startswith('save_'):
        advice_hash = call.data.replace('save_', '')
        
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        
        advice_text = "Сохраненный совет"
        if call.message and call.message.text:
            lines = call.message.text.split('\n')
            if len(lines) > 2:
                advice_text = '\n'.join(lines[2:])
        
        cursor.execute('SELECT COUNT(*) FROM favorites WHERE user_id = ? AND advice_text = ?', 
                      (user_id, advice_text))
        already_saved = cursor.fetchone()[0] > 0
        
        if not already_saved:
            cursor.execute(
                'INSERT INTO favorites (user_id, advice_text, category, saved_date) VALUES (?, ?, ?, ?)',
                (user_id, advice_text, "general", datetime.now().isoformat())
            )
            conn.commit()
            
            # Награда за сохранение
            UltimateGamification.add_experience(user_id, 5, "achievement")
            UltimateGamification.check_achievements(user_id)
            
            bot.answer_callback_query(call.id, "✅ Совет сохранен! +5 опыта")
        else:
            bot.answer_callback_query(call.id, "⚠️ Этот совет уже сохранен")
        
        conn.close()
    
    elif call.data.startswith('buy_'):
        item_id = call.data.replace('buy_', '')
        PsychologyShop.handle_purchase(user_id, item_id, call)

# ---------------- BACKGROUND TASKS ENHANCED ----------------
def schedule_enhanced_reminders():
    """Улучшенная система напоминаний"""
    logger.info("Starting enhanced background tasks...")
    
    while True:
        try:
            now = datetime.now()
            
            # Утреннее напоминание (9:00)
            if now.hour == 9 and now.minute == 0:
                send_motivational_reminders()
            
            # Вечернее напоминание (20:00)
            if now.hour == 20 and now.minute == 0:
                send_evening_reflection_reminders()
            
            time.sleep(60)
            
        except Exception as e:
            logger.error(f"Error in enhanced background task: {e}")
            time.sleep(60)

def send_motivational_reminders():
    """Утренние мотивационные напоминания"""
    try:
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute('SELECT user_id FROM users')
        users = cursor.fetchall()
        conn.close()
        
        motivational_messages = [
            "🌅 Доброе утро! Какой маленький шаг к счастью вы сделаете сегодня?",
            "☀️ Новый день - новые возможности! Что вас вдохновляет сегодня?",
            "💫 Помните: вы способны на большее, чем думаете. Хорошего дня!",
        ]
        
        for (user_id,) in users:
            try:
                message = random.choice(motivational_messages)
                bot.send_message(user_id, message)
                logger.info(f"Sent motivational reminder to user {user_id}")
            except Exception as e:
                logger.warning(f"Could not send reminder to {user_id}: {e}")
                
    except Exception as e:
        logger.error(f"Error sending motivational reminders: {e}")

def send_evening_reflection_reminders():
    """Вечерние напоминания для рефлексии"""
    try:
        conn = sqlite3.connect(DATA_FILE)
        cursor = conn.cursor()
        cursor.execute('SELECT user_id FROM users')
        users = cursor.fetchall()
        conn.close()
        
        reflection_questions = [
            "📝 Какие 3 хорошие вещи случились с вами сегодня?",
            "🌙 Чему вы научились о себе сегодня?",
            "💖 За что вы благодарны этому дню?",
        ]
        
        for (user_id,) in users:
            try:
                question = random.choice(reflection_questions)
                bot.send_message(
                    user_id,
                    f"{question}\n\n"
                    f"Используйте '📝 Дневник настроения' для записи мыслей"
                )
                logger.info(f"Sent reflection reminder to user {user_id}")
            except Exception as e:
                logger.warning(f"Could not send reflection to {user_id}: {e}")
                
    except Exception as e:
        logger.error(f"Error sending reflection reminders: {e}")

# ---------------- INITIALIZATION ----------------
def initialize_ultimate_bot():
    """Инициализация ультимативного бота"""
    logger.info("Initializing PsixologiyaBot ULTIMATE PRO...")
    
    # Инициализация базы данных
    init_db()
    
    # Запуск улучшенных фоновых задач
    reminder_thread = threading.Thread(target=schedule_enhanced_reminders, daemon=True)
    reminder_thread.start()
    
    # Создание экземпляра бота
    bot_instance = UltimatePsychologyBot()
    
    logger.info("Ultimate PRO bot initialized successfully!")
    return bot_instance

# ---------------- MAIN EXECUTION ----------------
if __name__ == "__main__":
    try:
        bot_instance = initialize_ultimate_bot()
        logger.info("Starting ultimate PRO bot polling...")
        bot.infinity_polling(timeout=60, long_polling_timeout=60)
        
    except Exception as e:
        logger.error(f"Ultimate PRO bot crashed: {e}")
        logger.info("Restarting in 10 seconds...")
        time.sleep(10)