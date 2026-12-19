import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path


POLL_INTERVAL = 0.5


def start_process(command, cwd):
    kwargs = {}
    if os.name != 'nt':
        kwargs['start_new_session'] = True
    return subprocess.Popen(command, cwd=cwd, **kwargs)


def wait_after_terminate(process, timeout=5):
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            pass


def terminate_process_tree(process):
    if process is None or process.poll() is not None:
        return

    if os.name == 'nt':
        subprocess.run(
            ['taskkill', '/PID', str(process.pid), '/T', '/F'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        wait_after_terminate(process)
        return

    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return

    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            return
        wait_after_terminate(process)


def main():
    project_root = Path(__file__).resolve().parent
    client_dir = project_root / 'client'

    if not (project_root / 'manage.py').is_file():
        print(f"Ошибка: manage.py не найден в {project_root}", flush=True)
        return 1

    if not client_dir.is_dir():
        print(f"Ошибка: папка client не найдена в {project_root}", flush=True)
        return 1

    if not (client_dir / 'node_modules').is_dir():
        print(
            "Ошибка: не найдены зависимости frontend (client/node_modules).\n"
            f"Выполните: cd \"{client_dir}\" && npm install",
            flush=True,
        )
        return 1

    npm_path = shutil.which('npm.cmd' if os.name == 'nt' else 'npm') or shutil.which('npm')
    if npm_path is None:
        print("Ошибка: npm не найден в PATH. Установите Node.js и перезапустите терминал.", flush=True)
        return 1

    django_process = None
    npm_process = None
    exit_code = 0

    try:
        print("Запуск Django-сервера...", flush=True)
        django_process = start_process(
            [sys.executable, 'manage.py', 'runserver'],
            str(project_root),
        )

        print("Запуск Vue-клиента...", flush=True)
        npm_process = start_process(
            [npm_path, 'run', 'dev'],
            str(client_dir),
        )

        print(f"Django PID: {django_process.pid}", flush=True)
        print(f"npm PID:    {npm_process.pid}", flush=True)
        print("Нажмите Ctrl+C для остановки обоих серверов.\n", flush=True)

        while True:
            django_code = django_process.poll()
            npm_code = npm_process.poll()

            if django_code is not None:
                if django_code != 0:
                    print(f"Django-сервер завершился с ошибкой (код {django_code}).", flush=True)
                    exit_code = django_code
                else:
                    print("Django-сервер завершился.", flush=True)
                break

            if npm_code is not None:
                if npm_code != 0:
                    print(f"Vue-клиент завершился с ошибкой (код {npm_code}).", flush=True)
                    exit_code = npm_code
                else:
                    print("Vue-клиент завершился.", flush=True)
                break

            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        print("\nОстановка серверов...", flush=True)
    except OSError as error:
        print(f"Ошибка запуска процесса: {error}", flush=True)
        exit_code = 1
    finally:
        terminate_process_tree(npm_process)
        terminate_process_tree(django_process)
        if django_process is not None or npm_process is not None:
            print("Оба сервера остановлены.", flush=True)

    return exit_code


if __name__ == '__main__':
    sys.exit(main())
