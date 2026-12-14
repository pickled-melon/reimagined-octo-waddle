import os

output_file = "merged_result.txt"
current_script = os.path.basename(__file__)

# Получаем отсортированный список только файлов в текущей папке
files = sorted(f for f in os.listdir('.') if os.path.isfile(f))

with open(output_file, 'w', encoding='utf-8') as outfile:
    for filename in files:
        # Пропускаем сам скрипт и файл с результатом
        if filename in (output_file, current_script):
            continue
        
        try:
            with open(filename, 'r', encoding='utf-8') as infile:
                outfile.write(infile.read() + '\n')
        except UnicodeDecodeError:
            print(f"Пропущен бинарный файл или другая кодировка: {filename}")

print(f"Готово! Все файлы объединены в {output_file}")
