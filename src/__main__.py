"""DevOps / SRE. Run using Python 3.10+."""
import sys
if sys.version_info < (3,10):
    raise SystemExit('Нужен Python 3.10 или новее. Проверь python3 --version.')
import os, argparse, shutil, tempfile, zipfile, stat
from pathlib import Path
from course_core import *
def install(bashrc=False):
    if WIN:raise SystemExit('Установка команды devops рассчитана на Ubuntu. Для Windows можно запустить python DevOps.pyz.')
    src=Path(sys.argv[0]).resolve()
    dest=Path.home()/'.local/bin/devops'
    if not zipfile.is_zipfile(src):raise SystemExit('Для установки используй файл DevOps.pyz.')
    if dest.is_symlink():raise SystemExit(f'Путь занят ссылкой: {dest}')
    if dest.exists():
        if not zipfile.is_zipfile(dest):raise SystemExit(f'Сохрани существующую программу {dest} под другим именем.')
        with zipfile.ZipFile(dest) as z:
            if not {'course_core.py','course_data.py','course_ui.py'}<=set(z.namelist()):raise SystemExit(f'Путь уже занят: {dest}')
    dest.parent.mkdir(parents=True,exist_ok=True)
    if src!=dest.resolve():
        with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as t:
            with src.open('rb') as f:shutil.copyfileobj(f,t)
        p=Path(t.name)
        p.chmod(0o755)
        os.replace(p,dest)
    print(f'Установлено: {dest}')
    if bashrc:
        rc=Path.home()/'.bashrc'
        snippet='case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac'
        if not rc.exists() or snippet.encode() not in rc.read_bytes():
            with rc.open('a',encoding='utf-8',newline='\n') as f:
                f.write('\n# DevOps / SRE - local commands\n'+snippet+'\n')
            print('Путь ~/.local/bin добавлен в ~/.bashrc для новых сеансов Bash.')
    if shutil.which('devops')!=str(dest):
        print('Для текущей консоли выполни: export PATH="$HOME/.local/bin:$PATH"')
        print('В стандартной Ubuntu путь добавляется при следующем входе в систему.')
    print('Запуск: devops   |   Справка: devops --help')
def summary(s):
    print(f"DevOps / SRE    {len(s['done'])}/96 занятий    {len(s['labs'])}/24 лабораторных    {len(s['passed'])}/24 Python    Тест {s['best']}/10")
    for i,w in enumerate(W):
        print(f"{i+1:02}  "+''.join('●' if k in s['done'] else '·' for k in range(i*4,i*4+4))+'  '+w['title'])
def main():
    parser=argparse.ArgumentParser(prog='devops',description='DevOps и SRE • 24 недели • Т-Старт',formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument('action',nargs='?',default='menu',metavar='команда',help='menu           открыть курс\ninstall        установить для текущего пользователя\nrun N          открыть неделю N\nlab N          лабораторная Bash\npython N       редактор решения\ncheck N        проверить собственный файл answers/NN.py\nquiz           тест на время\ninterview      устный вопрос\nproject        учебный проект Pulse\nbank           отбор в Т-Банк\nstatus         прогресс по неделям\nimport ФАЙЛ    загрузить прогресс из JSON\nexport ФАЙЛ    сохранить прогресс для браузера\ndoctor         проверить окружение')
    parser.add_argument('arg',nargs='?',metavar='номер/файл')
    parser.add_argument('--bashrc',action='store_true',help='при установке добавить ~/.local/bin в PATH для новых сеансов Bash')
    args=parser.parse_args()
    a,v=args.action,args.arg
    if a=='install':install(args.bashrc);return
    if a=='doctor':
        print('Python',sys.version.split()[0],'\nПапка курса:',BASE)
        for k in ['bash','git','curl','awk','docker','terraform','ansible','kind','kubectl']:
            print(f'{k:12}',(BASH if k=='bash' else shutil.which(k)) or 'не найдено')
        print('Для начала нужны Python и Bash. Остальные программы изучаются по ходу курса.')
        return
    if a not in ['menu','run','lab','python','quiz','interview','check','bank','project','status','import','export']:
        parser.error('Неизвестная команда. Смотри devops --help.')
    i=None
    if a in ['lab','run','python','check']:
        if not v or not v.isdecimal() or not 1<=int(v)<=24:parser.error('Укажи номер недели от 1 до 24.')
        i=int(v)-1
    elif a in ['import','export']:
        if not v:parser.error('Укажи путь к JSON.')
        path=Path(v).expanduser().resolve()
        if a=='import':
            import_state(path)
            print('Данные загружены. Предыдущий прогресс, если он был, сохранён в',BASE/'До импорта.json')
        else:
            if path.exists():parser.error('Такой файл уже существует. Выбери другое имя.')
            save(path,json.dumps(load_state(),ensure_ascii=False,indent=2));print(path)
        return
    elif v:parser.error('Лишний аргумент.')
    s=load_state()
    if a=='status':summary(s);return
    setup()
    if a=='check':
        if not solution(i).is_file():parser.error(f'Напиши решение: devops python {i+1}')
        ok,report=judge(i);print(report)
        if ok:
            for name,val in [('passed',i),('done',i*4+2)]:
                if val not in s[name]:s[name].append(val)
            store(s)
        sys.exit(0 if ok else 1)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        summary(s)
        print('Для интерактивного меню открой программу в терминале.')
        return
    from course_ui import Course
    Course(s,a,i).run()
if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as err:raise SystemExit(f'Ошибка: {err}')


