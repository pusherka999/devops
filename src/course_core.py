from __future__ import annotations
import json, os, re, sys, shutil, subprocess as sp, tempfile, time
from pathlib import Path
from course_data import W, FILES
WIN=os.name=='nt'
BASE=Path(os.environ.get("DEVOPS_HOME",Path.home()/'sre' )).resolve()
while BASE.exists() and not (BASE/'.devops-course').is_file() and any((BASE/key).exists() for key in ('pulse','labs')):
    BASE=BASE/'devops-course'
PULSE=BASE/'pulse'
STATE=BASE/'Прогресс.json'
MONTHS=['Linux, Bash и Git','Сети и Docker','Доставка и облака','Мониторинг и SRE','Инфраструктура','Подготовка к интервью']
SECTIONS=['Теория','Практика','Python','Собеседование']
def shell():
    if not WIN: return shutil.which('bash')
    git=shutil.which('git')
    paths=[Path(git).parent.parent] if git else []
    paths += [Path(os.getenv('ProgramFiles',r'C:\Program Files'))/'Git',Path(os.getenv('LocalAppData','.'))/'Programs/Git']
    return next((str(p/'bin/bash.exe') for p in paths if (p/'bin/bash.exe').is_file()),None)
BASH=shell()
def write_new(p,data):
    if p.exists():return
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8',newline='\n') as f:f.write(data)
def save(p,content):
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='progress-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as f:f.write(content)
        os.replace(tmp,p)
    finally:
        Path(tmp).unlink(missing_ok=True)
def setup():
    write_new(BASE/'.devops-course','DevOps / SRE')
    for k,data in FILES.items():write_new(PULSE/k,data)
    (PULSE/'answers').mkdir(exist_ok=True)
def validate(s):
    if not isinstance(s,dict) or 'done' not in s or 'notes' not in s:raise ValueError('Нужен JSON прогресса курса.')
    out={}
    for k,lim in [('done',96),('flags',24),('labs',24),('passed',24)]:
        a=s.get(k,[])
        if not isinstance(a,list) or any(type(n)!=int or not 0<=n<lim for n in a):raise ValueError('Некорректный список '+k)
        out[k]=sorted(set(a))
    if not isinstance(s['notes'],dict) or not all(str(k).isdigit() and isinstance(v,str) for k,v in s['notes'].items()):raise ValueError('Некорректные заметки')
    out['notes']=s['notes']
    for k,lim in [('last',95),('best',10)]:
        x=s.get(k,0)
        if type(x)!=int or not 0<=x<=lim:raise ValueError('Некорректное поле '+k)
        out[k]=x
    stages=s.get('stages',{})
    out['stages']={str(i):stages[str(i)] for i in range(24) if isinstance(stages,dict) and type(stages.get(str(i)))==int and 0<=stages[str(i)]<len(LABS[i])}
    out['list']=False
    return out
def load_state(path=STATE):
    if path==STATE and not path.exists():return validate({'done':[],'notes':{}})
    if path.stat().st_size>8_000_000:raise ValueError('Файл слишком большой')
    return validate(json.loads(path.read_text(encoding="utf-8-sig")))
def store(s):save(STATE,json.dumps(s,ensure_ascii=False,indent=2))
def import_state(f):
    v=load_state(f)
    if STATE.exists():save(BASE/'До импорта.json',STATE.read_text(encoding='utf8'))
    store(v)
    return v
def solution(i):return PULSE/'answers'/f'{i+1:02}.py'
def execute(args,cwd,timeout=8,inp='',env=None):
    opts={'creationflags':sp.CREATE_NEW_PROCESS_GROUP} if WIN else {'start_new_session':True}
    with tempfile.TemporaryFile() as output:
        p=sp.Popen(args,cwd=cwd,stdin=sp.PIPE,stdout=output,stderr=sp.STDOUT,env=env,**opts)
        try:
            p.communicate(input=inp.encode('utf8'),timeout=timeout)
        except sp.TimeoutExpired:
            if WIN:sp.run(['taskkill.exe','/PID',str(p.pid),'/T','/F'],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            else:
                import signal
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
            p.kill();p.wait()
            return 124,'Время вышло. Для долгих команд используй F6.'
        output.seek(0)
        data=output.read(32769)
        text=data[:32768].decode('utf-8','replace')
        if len(data)>32768:text+='\n… вывод сокращён'
        return p.returncode,re.sub(r'[\x00-\x08\x0b-\x1f\x7f-\x9f]','',text).rstrip()
def judge(i):
    lines=[]
    for n,(data,want) in enumerate(W[i]['task']['tests'],1):
        code,out=execute([sys.executable,'-X','utf8',str(solution(i))],PULSE,3,data+'\n')
        if code==0 and out.split()==want.split():lines.append(f'{n}  OK')
        else:
            lines.append(f'{n}  Ошибка  |  Ввод: {data}  |  Ожидалось: {want}\n   Получено: {out[:450] or "(пусто)"}')
    return all(x.endswith('  OK') for x in lines),'\n'.join(lines)
# A stage verifies the resulting output or a file, independent of the command used.
LABS=[
[('Узнай текущий каталог. Путь должен оканчиваться на 01.','pwd','@path'),
 ('Выведи список файлов. Найди events.txt.','ls','@list'),
 ('Покажи только две первые строки events.txt.','head -n 2 events.txt','10:00 api 200\n10:01 api 503')],
[('Выведи все строки со статусом 503 из events.txt.',"grep ' 503$' events.txt",'10:01 api 503\n10:03 api 503'),
 ('Посчитай их через конвейер. Выведи одно число.',"grep ' 503$' events.txt | wc -l",'2'),
 ('Запиши это количество в файл bad.txt.',"grep ' 503$' events.txt | wc -l > bad.txt",'file:bad.txt:2')],
[('Создай в этой лабораторной локальный репозиторий с веткой main.','git init -b main','@git'),
 ('Помести events.txt в индекс.','git add events.txt','@index'),
 ('Сохрани первый коммит. Данные автора задай только для этой команды.','git -c user.name=Student -c user.email=lab@example.invalid commit -m "Track events"','@commit')],
[('Сделай копию events.txt с именем sample.log.','cp events.txt sample.log','file:sample.log:'+FILES['events.txt']),
 ('Выведи только размер sample.log в байтах.',"wc -c < sample.log",str(len(FILES['events.txt'].encode())))],
[('Файл routes.txt содержит адрес и длину префикса CIDR. Выведи из первой строки только адрес.',"head -1 routes.txt | cut -d/ -f1",'10.1.2.0'),
 ('Вычисли число адресов в этой подсети. Используй арифметику Bash.','echo $((2 ** (32 - 24)))','256')],
[('Прочти http.txt. Покажи коды всех ответов по одному на строку.',"awk '/^HTTP/ {print $2}' http.txt",'200\n404\n503'),
 ('Выведи только значение заголовка X-Request-ID.',"awk '/^X-Request-ID:/ {print $2}' http.txt",'r77')],
[('Запусти реальные тесты app.py через unittest. Проверь четыре HTTP-маршрута.','python3 -m unittest -v','@unit'),
 ('Выведи значение ключа version из response.json через Python.',"""python3 -c 'import json; print(json.load(open("response.json"))["version"])'""",'dev')],
[('По Dockerfile определи базовый образ. Выведи только его тег вместе с именем.',"awk '/^FROM/ {print $2}' Dockerfile",'python:3.13-slim'),
 ('Выведи пользователя контейнера в формате UID:GID.',"awk '/^USER/ {print $2}' Dockerfile",'10001:10001')],
[('В nginx.conf сломан адрес upstream. Запиши исправленную конфигурацию в fixed.conf. Цель - api:8000.',"sed 's/localhost:8000/api:8000/' nginx.conf > fixed.conf",'file:fixed.conf:'+FILES['nginx.conf']),
 ('Найди в compose.yaml публикацию порта Nginx и выведи строку целиком.',"grep 18080 compose.yaml",'ports: ["127.0.0.1:18080:80"]')],
[('Запусти тестовую стадию ci.sh.','bash ci.sh','@ci'),
 ('Создай архив build.zip с app.py и Dockerfile средствами Python.','python3 -m zipfile -c build.zip app.py Dockerfile','@zip')],
[('Найди в main.tf начальное число реплик. Выведи только число.',"awk '/default/ {print $3}' main.tf",'2'),
 ('Подготовь в next.tf копию с тремя репликами, не меняя исходник.',"sed 's/default = 2/default = 3/' main.tf > next.tf",'file:next.tf:'+FILES['infra/main.tf'].replace('default = 2','default = 3'))],
[('В events.txt посчитай хорошие запросы. Любой код ниже 500 считаем хорошим. Выведи одно число.',"""awk '$3 < 500 {n++} END {print n}' events.txt""",'4'),
 ('Вычисли остаток бюджета при 100000 запросов, цели 99,9% и 73 ошибках.',"echo $((100000 / 1000 - 73))",'27')],
[('Из metrics.txt выведи только счётчик с кодом 503, без метки.',"""awk '/503/ {print $2}' metrics.txt""",'7'),
 ('Посчитай сумму всех счётчиков, исключив комментарий.',"""awk '!/^#/ {n+=$2} END {print n}' metrics.txt""",'100')],
[('Достань из alerts.yml время ожидания правила, включая единицу измерения.',"awk '/for:/ {print $2}' alerts.yml",'30s'),
 ('Создай fast.yml с интервалом 15s вместо 30s.',"sed 's/30s/15s/' alerts.yml > fast.yml",'file:fast.yml:'+FILES['alerts.yml'].replace('30s','15s'))],
[('По ID r77 в trace.log найди и выведи оба связанных события.',"grep 'r77 ' trace.log",'r77 edge 502 380\nr77 api 503 350'),
 ('Выведи длительность внутреннего запроса r77 к api в мс, без единиц.',"""awk '$1=="r77" && $2=="api" {print $4}' trace.log""",'350')],
[('В events.txt определи время первой ошибки 5xx.',"""awk '$3>=500 {print $1;exit}' events.txt""",'10:01'),
 ('Найди первый успешный ответ api после этого сбоя. Выведи время.',"""awk '$2=="api" && $3>=500 {bad=1} bad && $2=="api" && $3==200 {print $1;exit}' events.txt""",'10:05')],
[('Выполни SQL-запрос к учебной SQLite через python3 sql.py "запрос". Таблица events(t,svc,code). Выведи количество строк.',"""python3 sql.py "SELECT COUNT(*) FROM events" """,'6'),
 ('Сгруппируй ответы с кодом от 500 по svc. Выведи имя и количество.',"""python3 sql.py "SELECT svc,COUNT(*) FROM events WHERE code>=500 GROUP BY svc" """,'api 2')],
[('В local.yml найди и выведи значение параметра connection.',"awk '/connection:/ {print $2}' local.yml",'local'),
 ('Дважды запиши release=v1 в release.txt так, чтобы осталась одна строка.',"for i in 1 2; do echo release=v1 > release.txt; done",'file:release.txt:release=v1')],
[('Выведи виды объектов из deploy.yaml по порядку, без слова kind.',"awk '/^kind:/ {print $2}' deploy.yaml",'Deployment\nService'),
 ('Найди число реплик в манифесте.',"awk '/replicas:/ {print $2}' deploy.yaml",'2')],
[('Собери v2.yaml из deploy.yaml. Измени только VERSION c v1 на v2, оставив образ pulse:v1.',"sed 's/value: v1/value: v2/' deploy.yaml > v2.yaml",'file:v2.yaml:'+FILES['deploy.yaml'].replace('value: v1','value: v2')),
 ('Сделай обратную замену из v2.yaml и сохрани результат в rollback.yaml.',"sed 's/value: v2/value: v1/' v2.yaml > rollback.yaml",'file:rollback.yaml:'+FILES['deploy.yaml'])],
[('В latency.txt 20 измерений. Найди p95 методом ближайшего ранга, одно число в мс.',"sort -n latency.txt | sed -n '19p'",'352'),
 ('Найди максимальную задержку.',"sort -n latency.txt | tail -1",'371')],
[('Упакуй app.py, README.md, Dockerfile в release.zip.','python3 -m zipfile -c release.zip app.py README.md Dockerfile','@release'),
 ('Запусти ci.sh для контроля релиза.','bash ci.sh','@ci')],
[('По events.txt выведи наиболее частое имя сервиса, без числа.',"awk '{print $2}' events.txt | sort | uniq -c | sort -rn | head -1 | awk '{print $2}'",'api'),
 ('Выведи в порядке возрастания уникальные коды без повторений.',"awk '{print $3}' events.txt | sort -nu",'200\n404\n503')],
[('Сопоставь сбой 502 в trace.log с ID запроса. Выведи только ID.',"awk '$3==502 {print $1}' trace.log",'r77'),
 ('Установи адрес назначения Nginx из nginx.conf. Выведи URL без точки с запятой.',"awk '/proxy_pass/ {print $2}' nginx.conf | tr -d ';'",'http://api:8000'),
 ('Сохрани в evidence.txt обе строки trace.log для найденного ID в исходном порядке.',"grep 'r77 ' trace.log > evidence.txt",'file:evidence.txt:r77 edge 502 380\nr77 api 503 350')]
]
EXTRAS={'routes.txt':'10.1.2.0/24\n10.1.3.0/25\n','http.txt':'HTTP/1.1 200 OK\nHTTP/1.1 404 Not Found\nHTTP/1.1 503 Service Unavailable\nX-Request-ID: r77\n',
'response.json':'{"version":"dev","status":"ok"}\n','metrics.txt':'# TYPE pulse_requests_total counter\npulse_requests_total{code="200"} 90\npulse_requests_total{code="404"} 3\npulse_requests_total{code="503"} 7\n',
'trace.log':'r77 edge 502 380\nr69 api 200 4\nr77 api 503 350\n','latency.txt':'\n'.join(str(x) for x in [9,352,7,5,14,9,10,19,23,1,1,1,20,10,19,12,11,12,371,9])+'\n',
'sql.py':'''import sqlite3,sys
db=sqlite3.connect(":memory:")
db.execute("create table events(t text,svc text,code integer)")
with open("events.txt") as f:
    db.executemany("insert into events values(?,?,?)",[line.split() for line in f])
for row in db.execute(sys.argv[1]): print(*row)
'''}
NEED=['','','','','routes.txt','http.txt','app.py test_app.py response.json','Dockerfile','nginx.conf compose.yaml','ci.sh app.py test_app.py Dockerfile','infra/main.tf','','metrics.txt','alerts.yml','trace.log','','sql.py','local.yml','deploy.yaml','deploy.yaml','latency.txt','app.py test_app.py ci.sh Dockerfile README.md','','trace.log nginx.conf']
def labdir(i):
    d=BASE/'labs'/f'{i+1:02}'
    for name in ['events.txt']+NEED[i].split():
        s=EXTRAS.get(name,FILES.get(name))
        if i==8 and name=='nginx.conf':s=s.replace('api:8000','localhost:8000')
        write_new(d/Path(name).name,s)
    return d
def bash_env():
    env=os.environ.copy()
    env.update(PYTHONUTF8='1',LC_ALL='C.UTF-8',LANG='C.UTF-8',TERM='xterm-256color',GIT_TERMINAL_PROMPT='0',COURSE_PY=Path(sys.executable).as_posix())
    return env
PRE='function python3() { "$COURSE_PY" "$@"; }; export -f python3\n'
def shell_cmd(d,command):
    if not BASH:return 1,'Не найден Bash. Поставь Git for Windows или открой курс в Ubuntu.'
    return execute([BASH,'--noprofile','--norc','-c',PRE+command],d,12,env=bash_env())
def compact(s):return ' '.join(s.split())
def check_lab(d,token,code,out):
    if code and token!='@commit':return False
    if token=='@path':return out.strip().replace('\\','/').endswith('/01')
    if token=='@list':return 'events.txt' in out.split()
    if token=='@unit':return 'test_api' in out and out.endswith('OK') and '503' in out
    if token=='@ci':return 'Pulse tests passed' in out and 'OK' in out
    if token in ('@git','@index','@commit'):
        if not (d/'.git').is_dir():return False
        command,expected={'@git':('git branch --show-current','main'),'@index':('git ls-files --cached -- events.txt','events.txt'),'@commit':('git show HEAD:events.txt',FILES['events.txt'])}[token]
        rc,r=shell_cmd(d,command)
        return rc==0 and compact(r)==compact(expected)
    if token in ('@zip','@release'):
        import zipfile
        try:
            with zipfile.ZipFile(d/('release.zip' if token=='@release' else 'build.zip')) as z:
                return all(z.read(n)==(d/n).read_bytes() for n in ['app.py','Dockerfile']+(['README.md'] if token=='@release' else []))
        except (OSError,ValueError,KeyError,zipfile.BadZipFile):return False
    if token.startswith('file:'):
        _,n,want=token.split(':',2)
        p=d/n
        if not p.is_file() or p.is_symlink() or p.stat().st_size>100_000:return False
        return p.read_text(encoding='utf-8',errors='replace').strip()==want.strip()
    return out.strip()==token.strip()

