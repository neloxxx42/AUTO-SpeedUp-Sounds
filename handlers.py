import os
import logging
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from config import MAX_FILE_SIZE_BYTES, SPEED_FACTORS
from keyboards import get_speed_keyboard
from utils.audio_processor import AudioProcessor

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создаем роутер
router = Router()

# Инициализируем процессор аудио
audio_processor = AudioProcessor()

# Определяем состояния для FSM
class AudioStates(StatesGroup):
    waiting_for_audio = State()
    waiting_for_speed = State()
    waiting_for_custom_speed = State()

@router.message(F.text == "/start")
async def cmd_start(message: Message, state: FSMContext):
    """
    Обработчик команды /start
    """
    await state.set_state(AudioStates.waiting_for_audio)
    await message.answer(
        "👋 Привет! Я бот для ускорения аудиофайлов.\n\n"
        "Отправь мне аудиофайл в формате MP3, и я помогу тебе ускорить его "
        "без изменения тональности."
    )

@router.message(AudioStates.waiting_for_audio)
async def handle_audio(message: Message, state: FSMContext, bot: Bot):
    """
    Обработчик получения аудиофайла
    """
    # Проверяем, что прислали файл
    if not message.audio and not message.document:
        await message.answer("❌ Пожалуйста, отправьте аудиофайл в формате MP3.")
        return
    
    # Определяем тип файла и получаем информацию
    file = message.audio or message.document
    
    # Проверяем формат
    if file.mime_type not in ['audio/mpeg', 'audio/mp3'] and not file.file_name.endswith('.mp3'):
        await message.answer("❌ Поддерживаются только файлы в формате MP3.")
        return
    
    # Проверяем размер файла
    if file.file_size > MAX_FILE_SIZE_BYTES:
        max_size_mb = MAX_FILE_SIZE_BYTES / (1024 * 1024)
        await message.answer(f"❌ Файл слишком большой. Максимальный размер: {max_size_mb} MB.")
        return
    
    # Отправляем сообщение о начале загрузки
    status_msg = await message.answer("⏳ Скачиваю файл...")
    
    try:
        # Скачиваем файл
        file_id = file.file_id
        file_info = await bot.get_file(file_id)
        
        # Создаем временный путь для сохранения
        temp_input = os.path.join(audio_processor.temp_dir, f"input_{file_id}.mp3")
        await bot.download_file(file_info.file_path, temp_input)
        
        # Сохраняем путь к файлу в состоянии
        await state.update_data(input_file=temp_input)
        
        # Обновляем сообщение
        await status_msg.edit_text(
            "✅ Файл успешно загружен!\n\n"
            "Теперь выбери коэффициент ускорения:"
        )
        
        # Предлагаем выбрать скорость
        await state.set_state(AudioStates.waiting_for_speed)
        await message.answer(
            "Выберите коэффициент ускорения:",
            reply_markup=get_speed_keyboard()
        )
        
    except Exception as e:
        logger.error(f"Ошибка при скачивании файла: {e}")
        await status_msg.edit_text("❌ Произошла ошибка при скачивании файла. Попробуйте еще раз.")
        await state.clear()

@router.callback_query(AudioStates.waiting_for_speed, F.data.startswith("speed_"))
async def process_speed_choice(callback: CallbackQuery, state: FSMContext):
    """
    Обработчик выбора скорости
    """
    speed_label = callback.data.replace("speed_", "")
    
    if speed_label == "свой":
        await state.set_state(AudioStates.waiting_for_custom_speed)
        await callback.message.edit_text(
            "🔢 Введите свой коэффициент ускорения (например: 1.75 или 2.5):"
        )
    else:
        speed_factor = SPEED_FACTORS[speed_label]
        await process_audio(callback.message, state, speed_factor)
    
    await callback.answer()

@router.message(AudioStates.waiting_for_custom_speed)
async def process_custom_speed(message: Message, state: FSMContext):
    """
    Обработчик ввода пользовательской скорости
    """
    try:
        speed_factor = float(message.text.replace(',', '.'))
        
        if speed_factor <= 0.5:
            await message.answer("❌ Скорость должна быть больше 0.5x. Попробуйте еще раз:")
            return
        if speed_factor > 3.0:
            await message.answer("❌ Скорость не должна превышать 3.0x. Попробуйте еще раз:")
            return
            
        await process_audio(message, state, speed_factor)
        
    except ValueError:
        await message.answer("❌ Пожалуйста, введите число (например: 1.75 или 2.5):")

async def process_audio(message: Message, state: FSMContext, speed_factor: float):
    """
    Обработка аудиофайла с заданной скоростью
    """
    data = await state.get_data()
    input_file = data.get('input_file')
    
    if not input_file or not os.path.exists(input_file):
        await message.answer("❌ Файл не найден. Отправьте аудио заново.")
        await state.clear()
        return
    
    # Отправляем сообщение о начале обработки
    status_msg = await message.answer(
        f"⏳ Обрабатываю аудио (скорость {speed_factor}x)...\n"
        f"Это может занять некоторое время."
    )
    
    try:
        # Обрабатываем аудио
        output_file = await audio_processor.change_speed(input_file, speed_factor)
        
        if output_file and os.path.exists(output_file):
            # Отправляем обработанный файл
            await status_msg.edit_text("✅ Обработка завершена! Отправляю файл...")
            
            audio_file = FSInputFile(output_file)
            await message.answer_audio(
                audio_file,
                caption=f"🎵 Ускорено в {speed_factor}x"
            )
            
            # Очищаем временные файлы
            audio_processor.cleanup(input_file)
            audio_processor.cleanup(output_file)
            
            # Возвращаемся в начальное состояние
            await state.set_state(AudioStates.waiting_for_audio)
            await message.answer(
                "✅ Готово! Можете отправить следующий файл или использовать /start"
            )
        else:
            await status_msg.edit_text(
                "❌ Произошла ошибка при обработке аудио. "
                "Пожалуйста, попробуйте другой файл."
            )
            
    except Exception as e:
        logger.error(f"Ошибка при обработке: {e}")
        await status_msg.edit_text(
            "❌ Произошла непредвиденная ошибка. Попробуйте позже."
        )
        # Очищаем временные файлы в случае ошибки
        audio_processor.cleanup(input_file)
    
    finally:
        # Сбрасываем состояние, если что-то пошло не так
        if await state.get_state() != AudioStates.waiting_for_audio:
            await state.clear()
