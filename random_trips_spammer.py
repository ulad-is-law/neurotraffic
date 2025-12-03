import sys
import shutil
import os
import random
import time
from datetime import datetime

# Настройка путей для импорта randomTrips
def setup_environment():
    """Настраивает окружение для импорта SUMO tools"""
    # Определяем путь к SUMO
    if 'SUMO_HOME' in os.environ:
        sumo_home = os.environ['SUMO_HOME']
    else:
        # Путь по умолчанию для Windows
        sumo_home = 'C:\\Program Files (x86)\\Eclipse\\Sumo'
    
    tools_path = os.path.join(sumo_home, 'tools')
    if os.path.exists(tools_path) and tools_path not in sys.path:
        sys.path.append(tools_path)
    
    try:
        import randomTrips
        return randomTrips
    except ImportError:
        print(f"Ошибка: Не удалось импортировать randomTrips из {tools_path}")
        print("Убедитесь, что переменная окружения SUMO_HOME установлена корректно")
        sys.exit(1)

# Импортируем randomTrips
randomTrips = setup_environment()
import subprocess

def run_random_trips(net_file, output_file, begin=0, end=3600, period=2.0, seed=None, additional_args=None):
    args = [
        "python",  # или путь к python.exe
        '..\\..\\tools\\randomTrips.py',
        "-n", net_file,
        "-o", output_file,
        "-e", str(end),
        "-p", str(period),
        "--validate"
    ]
    
    if seed is not None:
        args.extend(["--seed", str(seed)])
    
    if additional_args:
        args.extend(additional_args)

    print(f"\nИспользуемая команда для запуска randomTrips.py:\n{' '.join(args)}\n")
    
    try:
        result = subprocess.run(args, check=True, capture_output=True, text=True)
        print(result.stdout)
        print(f"✓ Маршруты сгенерированы: {output_file}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Ошибка при генерации маршрутов:\n{e.stderr}")
        return False

def generate_multiple_trips(net_file, output_dir, num_runs=1000):
    """
    Генерирует несколько наборов маршрутов с разными параметрами
    
    Args:
        net_file: путь к .net.xml файлу
        output_dir: директория для сохранения файлов маршрутов
        num_runs: количество запусков
    """

    # Создаем директорию для результатов, если не существует
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Создана директория: {output_dir}")
    
    # Статистика успешных/неудачных запусков
    successful_runs = 0
    failed_runs = 0
    
    # Параметры для вариации
    base_begin = 0  # Начальное время
    base_end = 3600  # 1 час симуляции
    min_period = 0.5  # Минимальный период
    max_period = 2.0  # Максимальный период
    
    # Время начала выполнения
    start_time = time.time()
    
    for i in range(1, num_runs + 1):
        print(f"\n{'='*60}")
        print(f"Запуск #{i}/{num_runs}")
        print(f"{'='*60}")
        
        # Генерируем различные параметры
        seed = random.randint(1, 1000000)  # Случайный seed
        
        # Варьируем параметры
        period = random.uniform(min_period, max_period)
        
        # Варьируем длительность симуляции
        end_time = random.randint(1800, 7200)  # От 30 минут до 2 часов
        
        # Варьируем дополнительные параметры
        fringe_factor = random.uniform(2.0, 10.0)
        
        # Формируем имя выходного файла
        output_file = os.path.join(output_dir, f"trips_{i:04d}.xml")
        
        # Дополнительные аргументы (можно добавить больше)
        additional_args = [
            '--fringe-factor', 'max',
            '-a', 'vtypes.xml', '-t', 'type="mix"',
        ]
        
        # Информация о текущем запуске
        print(f"Параметры запуска #{i}:")
        print(f"  Seed: {seed}")
        print(f"  Период: {period:.2f} сек")
        print(f"  Время симуляции: {end_time} сек")
        print(f"  Выходной файл: {output_file}")
        
        # Запускаем генерацию
        success = run_random_trips(
            net_file=net_file,
            output_file=output_file,
            begin=base_begin,
            end=end_time,
            period=period,
            seed=seed,
            additional_args=additional_args
        )

        if success:
            os.rename('routes.rou.xml', 'routes_' + str(i) + '.rou.xml')
            shutil.move('routes_' + str(i) + '.rou.xml', 'generated_trips\\routes_' + str(i) + '.rou.xml')
            successful_runs += 1
            print(f"✓ Успешно завершено ({successful_runs} успешных)")
        else:
            failed_runs += 1
            print(f"✗ Неудача ({failed_runs} неудачных)")
        
        # Выводим статистику каждые 10 запусков
        if i % 10 == 0:
            elapsed_time = time.time() - start_time
            avg_time = elapsed_time / i
            remaining_time = avg_time * (num_runs - i)
            
            print(f"\n{'='*60}")
            print(f"ПРОМЕЖУТОЧНАЯ СТАТИСТИКА:")
            print(f"  Выполнено: {i}/{num_runs} ({i/num_runs*100:.1f}%)")
            print(f"  Успешно: {successful_runs}")
            print(f"  Неудачно: {failed_runs}")
            print(f"  Прошедшее время: {elapsed_time/60:.1f} мин")
            print(f"  Оставшееся время: {remaining_time/60:.1f} мин")
            print(f"  Среднее время на запуск: {avg_time:.1f} сек")
            print(f"{'='*60}")

    
    
    print(f"\n{'='*60}")
    print(f"ИТОГОВАЯ СТАТИСТИКА")
    print(f"{'='*60}")
    print(f"Всего запусков: {num_runs}")
    print(f"Успешных: {successful_runs} ({successful_runs/num_runs*100:.1f}%)")
    print(f"Неудачных: {failed_runs} ({failed_runs/num_runs*100:.1f}%)")
    print(f"Директория с результатами: {output_dir}")
    print(f"{'='*60}")
    
    # Создаем файл с метаданными
    metadata_file = os.path.join(output_dir, "metadata.txt")
    with open(metadata_file, 'w', encoding='utf-8') as f:
        f.write(f"Метаданные генерации маршрутов\n")
        f.write(f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Всего запусков: {num_runs}\n")
        f.write(f"Успешных: {successful_runs}\n")
        f.write(f"Неудачных: {failed_runs}\n")
        f.write(f"Сетевой файл: {net_file}\n")
        f.write(f"\nПараметры генерации:\n")
        f.write(f"  Диапазон периода: {min_period}-{max_period} сек\n")
        f.write(f"  Диапазон времени симуляции: {base_begin}-{end_time} сек\n")
        f.write(f"  Использован seed: случайный для каждого запуска\n")
    
    print(f"Метаданные сохранены в: {metadata_file}")





def main():
    """Основная функция"""
    NET_FILE = 'Novgorod1.net.xml'
    OUTPUT_DIR = 'generated_trips'
    NUM_RUNS = 10
    
    print("Генерация множества наборов маршрутов")
    print("=" * 60)
    print(f"Сетевой файл: {NET_FILE}")
    print(f"Выходная директория: {OUTPUT_DIR}")
    print(f"Количество запусков: {NUM_RUNS}")
    print("=" * 60)
    
    # Подтверждение
    response = input(f"\nВы уверены, что хотите начать генерацию {NUM_RUNS} наборов маршрутов? (y/n): ")
    if response.lower() != 'y':
        print("Отменено пользователем")
        return
    
    # Запускаем генерацию
    generate_multiple_trips(NET_FILE, OUTPUT_DIR, NUM_RUNS)
    
    print("\nГенерация завершена!")

if __name__ == "__main__":
    main()