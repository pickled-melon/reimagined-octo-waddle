import subprocess
import sys
import os

def main():
    project_root = os.path.dirname(os.path.abspath(__file__))
    client_dir = os.path.join(project_root, 'client')

    if not os.path.isdir(client_dir):
        print(f"Ошибка: папка client не найдена в {project_root}")
        sys.exit(1)

    print("Запуск Django-сервера...")
    django_process = subprocess.Popen(
        [sys.executable, 'manage.py', 'runserver'],
        cwd=project_root,
    )

    print("Запуск Vue-клиента...")
    npm_process = subprocess.Popen(
        ['npm', 'run', 'dev'],
        cwd=client_dir,
    )

    print(f"Django PID: {django_process.pid}")
    print(f"npm PID:    {npm_process.pid}")
    print("Нажмите Ctrl+C для остановки обоих серверов.\n")

    try:
        django_process.wait()
    except KeyboardInterrupt:
        print("\nОстановка серверов...")
    finally:
        if npm_process.poll() is None:
            npm_process.terminate()
            try:
                npm_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                npm_process.kill()
        if django_process.poll() is None:
            django_process.terminate()
            try:
                django_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                django_process.kill()
        print("Оба сервера остановлены.")

if __name__ == '__main__':
    main()