import os
import uuid
from pydub import AudioSegment
from pydub.effects import speedup
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class AudioProcessor:
    """Класс для обработки аудиофайлов"""
    
    def __init__(self, temp_dir: str = "temp"):
        self.temp_dir = temp_dir
        os.makedirs(temp_dir, exist_ok=True)
    
    async def change_speed(
        self, 
        input_path: str, 
        speed_factor: float
    ) -> Optional[str]:
        """
        Изменяет скорость аудиофайла без изменения тональности
        
        Args:
            input_path: путь к исходному файлу
            speed_factor: коэффициент ускорения ( > 0)
            
        Returns:
            путь к обработанному файлу или None в случае ошибки
        """
        try:
            # Генерируем уникальное имя для выходного файла
            output_filename = f"speedup_{uuid.uuid4().hex}.mp3"
            output_path = os.path.join(self.temp_dir, output_filename)
            
            # Загружаем аудиофайл
            logger.info(f"Загрузка аудиофайла: {input_path}")
            audio = AudioSegment.from_mp3(input_path)
            
            # Изменяем скорость
            logger.info(f"Изменение скорости в {speed_factor}x")
            
            # Используем pydub.effects.speedup для изменения скорости без изменения тона
            # Параметры подобраны для оптимального качества
            faster_audio = speedup(
                audio,
                playback_speed=speed_factor,
                chunk_size=150,  # размер фрагмента для обработки
                crossfade=25      # перекрестное затухание для плавности
            )
            
            # Экспортируем в MP3
            logger.info(f"Экспорт обработанного файла: {output_path}")
            faster_audio.export(
                output_path,
                format="mp3",
                parameters=["-q:a", "0"]  # максимальное качество
            )
            
            return output_path
            
        except Exception as e:
            logger.error(f"Ошибка при обработке аудио: {e}")
            return None
    
    def cleanup(self, file_path: str) -> None:
        """
        Удаляет временный файл
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Удален временный файл: {file_path}")
        except Exception as e:
            logger.error(f"Ошибка при удалении файла {file_path}: {e}")
