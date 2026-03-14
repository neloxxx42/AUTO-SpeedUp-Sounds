from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import SPEED_FACTORS

def get_speed_keyboard() -> InlineKeyboardMarkup:
    """
    Создает клавиатуру с коэффициентами ускорения
    """
    builder = InlineKeyboardBuilder()
    
    for label in SPEED_FACTORS.keys():
        builder.add(InlineKeyboardButton(
            text=label,
            callback_data=f"speed_{label}"
        ))
    
    # Настраиваем расположение кнопок (по 2 в ряд)
    builder.adjust(2)
    
    return builder.as_markup()
