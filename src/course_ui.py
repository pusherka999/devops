from __future__ import annotations
from course_core import *
import random, asyncio, shlex
from rich.text import Text
from textual import events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Static, Input, OptionList, TextArea, RichLog
from textual.widgets.option_list import Option

MINT='#62f4b4'
BLUE='#83c8ff'
AMBER='#ffcf72'
DIM='#93aca8'
WHITE='#ebf5f2'
VIOLET='#c6a9ff'
COLORS=[BLUE,MINT,VIOLET,AMBER]
LOGO='''█▀▄ █▀▀ █ █  █▀█ █▀█ █▀▀
█ █ █▀▀ █ █  █ █ █▀▀ ▀▀█
▀▀  ▀▀▀  ▀   ▀▀▀ ▀   ▀▀▀'''
def line(s='',style=WHITE):
    return Text(str(s)+'\n',style,overflow='fold')
def block(s):return line('\n'.join('  '+x for x in s.splitlines()),MINT)
def bar(n,total,width=14):
    v=round(n/total*width)
    return Text('━'*v,MINT)+Text('━'*(width-v),'#315047')
def label(s):return line(s,'bold '+MINT)
def topic(w,t):return [w['title'],w['lab'],w['task']['name'],w['oral']][t]
def links(w):
    a=label('\nСПРАВКА')
    for s,url in w['links']:a+=line(s,WHITE)+line(url,BLUE)
    return a
def read_text(p):return p.read_text(encoding='utf-8') if p.is_file() else ''
class Command(Input):
    def __init__(self):
        super().__init__(id='cmd',placeholder='Введи команду Bash')
        self.past=[]
        self.pos=0
    def on_key(self,e):
        if e.key in ('up','down') and self.past:
            e.stop();e.prevent_default()
            self.pos=max(0,min(len(self.past),self.pos+(-1 if e.key=='up' else 1)))
            self.value=(self.past+[''])[self.pos]
            self.cursor_position=len(self.value)

class Course(App):
    TITLE='devops  /  Т-Старт'
    ENABLE_COMMAND_PALETTE=False
    CSS="""
    Screen {background: #091513; color:#e4f4ed;}
    #top {height: 3; background: #102721; color: #b9d6c9; padding: 1 2; text-style: bold;}
    #body {height:1fr; margin:0 1;}
    #left {width: 34; height:1fr; margin-right:1; border:round #34544b; border-title-color:#94b3aa; padding:0 1; background:#0d1d1b;}
    #left:focus-within {border:round #43be90; border-title-color:#62f4b4;}
    OptionList, OptionList:focus {height: 1fr; padding:0; background:#0d1d1b; border:none; background-tint:#0d1d1b 0%; scrollbar-size:1 1; scrollbar-color:#416356; scrollbar-background:#0d1d1b;}
    OptionList > .option-list--option {padding:0 0;}
    OptionList > .option-list--option-disabled {color:#81a79a;}
    OptionList:focus > .option-list--option-highlighted, OptionList > .option-list--option-highlighted {background:#15523f; color: #ffffff; text-style:bold;}
    OptionList > .option-list--option-hover {background:#193930;}
    #right {width:1fr; height:1fr; border:round #35554f; padding:0 1; border-title-color:#9fc2b4;}
    #right:focus-within {border:round #49c99a; border-title-color:#62f4b4;}
    #reading {height:1fr; scrollbar-color:#35584b; scrollbar-background:#091513; scrollbar-size:1 1;}
    #page {height:auto; color:#e4f5ef;}
    #find, #cmd {height:3; border: tall #48ca96; margin:0; background:#102a23; padding:0 1; color:#e0fff3;}
    #editor {height:1fr; border: round #437868; background:#091714; scrollbar-size:1 1; }
    #log {height:1fr; background:#091513; color:#e4f4ed; padding:0; scrollbar-color:#35584b; scrollbar-background:#091513; scrollbar-size:1 1;}
    #result {height:auto; max-height:8; color:#ffcf72; background:#102520; padding:0 1; overflow-y:auto; scrollbar-size:1 1;}
    #hint {height:auto; min-height:1; padding:0 2; color:#acd5c6; background:#102721;}
    #keys {height:auto; padding:0 2; color:#a0bcb2; background:#091513;}
    """
    BINDINGS=[Binding(k,'route("'+k+'")',show=False,priority=True) for k in ('escape','f1','f2','f3','f4','f5','f6','f7','f8','f9','f10','ctrl+s','ctrl+q')]
    def __init__(self,s,start='menu',idx=None):
        super().__init__()
        self.s=s;self.start=start;self.i=s['last']//4 if idx is None else idx
        self.t=s['last']%4 if idx is None else 0
        self.mode='menu';self.busy=False;self.reveal=False;self.step=0
        self.after_editor='menu';self.qmark=None;self.exam=None;self.hint=False
        self.graded=False;self.qindex=0;self.oral_idx=0;self.mock=False
        self.previous=('menu',0);self.note_key=None;self.order=[];self.last_width=0
    def compose(self)->ComposeResult:
        yield Static(id='top')
        with Horizontal(id='body'):
            with Vertical(id='left'):
                yield Input(placeholder='Название или номер',id='find')
                yield OptionList(id='weeks')
            with Vertical(id='right'):
                with VerticalScroll(id='reading',can_focus=True):
                    yield Static(id='page')
                yield RichLog(id='log',wrap=True,min_width=1,highlight=False,markup=False,max_lines=400)
                yield TextArea(id='editor',tab_behavior='indent',show_line_numbers=True)
                yield Static(id='result')
                yield Command()
        yield Static(id='hint')
        yield Static(id='keys')
    def on_mount(self):
        for x in ('top','body','left','weeks','right','reading','page','log','editor','result','cmd','hint','keys'):
            setattr(self,'ui_'+x,self.query_one('#'+x))
        self.search=self.query_one('#find',Input)
        self.ui_left.border_title=' НЕДЕЛИ '
        self.set_interval(0.5,self.tick)
        self.menulist()
        if self.start=='lab':self.t=1;self.lab()
        elif self.start=='python':self.t=2;self.edit('python')
        elif self.start in ('quiz','interview'):self.begin(self.start)
        elif self.start=='run':self.lesson(0)
        elif self.start in ('bank','project'):self.info(self.start)
        else:self.menu()
    @property
    def week(self):return W[self.i]
    @property
    def k(self):return self.i*4+self.t
    def sync(self):
        try:store(self.s)
        except OSError as err:self.notify('Не удалось сохранить: '+str(err),severity='error')
    def remember(self):
        self.s['last']=self.k;self.sync()
    def earn(self,key,n):
        if n not in self.s[key]:self.s[key].append(n)
        self.sync();self.header()
    def header(self):
        num=len(self.s['done'])
        h=Text('❯_  devops','bold '+MINT)+Text('   /   SRE   ',DIM)
        if self.size.width>=74:h+=Text('Т-Старт   ',AMBER)
        h+=bar(num,96,16 if self.size.width>=80 else 8)+Text(f'  {num}/96  ',WHITE)
        if self.size.width>=93:
            h+=Text(f'   Bash {len(self.s["labs"])}/24    Python {len(self.s["passed"])}/24',DIM)
        self.ui_top.update(h)
    def footer(self,s):
        def keys(t):
            r=Text()
            for item in t.split('|'):
                a,_,b=item.partition(' ')
                r+=Text(a,'bold '+MINT)+Text(' '+b+'   ',WHITE)
            return r
        self.foottext=s;self.ui_hint.update(keys(s))
        self.ui_keys.update(keys('F1 Помощь|F2 Заметки|F4 Тест|F6 Bash|F7 Pulse|F8 Т-Старт|F9 Прогресс|F10 Выход') if self.size.width>=89 else keys('F1 Помощь|F2 Записи|F4 Тест|F6 Bash|F8 Банк|F10 Выход'))
    def panel(self,mode,title,body,keys):
        self.mode=mode
        self.ui_right.border_title=' '+title+' '
        self.ui_left.display=mode=='menu'
        self.search.display=mode=='menu' and bool(self.search.value)
        self.ui_reading.display=mode!='lab'
        self.ui_cmd.display=self.ui_log.display=mode=='lab'
        self.ui_editor.display=mode in ('python','note')
        self.ui_result.display=False
        self.ui_reading.styles.height= '40%' if mode=='python' else ('3' if mode=='note' else '1fr')
        self.ui_page.update(body)
        self.ui_reading.scroll_home(animate=False)
        self.header();self.footer(keys)
        if mode not in ('lab','menu','python','note'):self.ui_reading.focus()
    def menulist(self,q=''):
        items=[];target=0
        for m,name in enumerate(MONTHS):
            group=[]
            for j in range(m*4,m*4+4):
                w=W[j]
                if q and q.lower() not in (' '.join([str(j+1),f'{j+1:02}']+[topic(w,t) for t in range(4)])).lower():continue
                n=sum(j*4+t in self.s["done"] for t in range(4))
                p=Text(f' {j+1:02} ',DIM)+Text(w['title'][:21],WHITE)+Text('  '+('✓' if n==4 else str(n)+'/4'),MINT if n else DIM)
                group.append(Option(p,id=str(j)))
            if group:
                items.append(Option(Text(f' {m+1}  {name.upper()}',style='bold '+MINT),disabled=True))
                for v in group:
                    if int(v.id)==self.i:target=len(items)
                    items.append(v)
        with self.ui_weeks.prevent(OptionList.OptionHighlighted):
            self.ui_weeks.clear_options().add_options(items or [Option('Нет совпадений',disabled=True)])
            if items:
                self.ui_weeks.highlighted=target or 1
                self.i=int(items[target or 1].id)
        self.call_after_refresh(self.ui_weeks.scroll_to_highlight)
    def menu(self):
        self.exam=None;self.mock=False;self.search.value=''
        self.menulist()
        self.panel('menu','НЕДЕЛЯ',Text(),'↑↓ Неделя|Enter Открыть|1-4 Раздел|/ Поиск|R Собес|Q Выход')
        self.preview();self.ui_weeks.focus()
    def preview(self):
        i=self.i;w=self.week
        x=Text()
        if self.size.height>=29 and self.size.width>=83:x+=line(LOGO,'bold '+MINT)+line()
        x+=line(f'МЕСЯЦ {i//4+1}   /   {MONTHS[i//4].upper()}',DIM)
        x+=line(f'{i+1:02}   {w["title"]}','bold '+WHITE)+line()
        for t in range(4):
            st='✓' if 4*i+t in self.s['done'] else '○'
            x+=Text(f'{t+1}  {st}  ',COLORS[t])+Text(SECTIONS[t]+'   ',style='bold '+COLORS[t])+line(topic(w,t),WHITE)
        if self.size.height>=24:
            x+=line()+line('BASH   /   '+str(len(LABS[i]))+' шага',MINT)+line(LABS[i][0][0])
        x+=line()+Text(' Enter ',style='bold #07251a on #62f4b4')+Text('  Открыть неделю      ',WHITE)+Text('L  Лабораторная',MINT)
        if self.size.height>=32:x+=line('\n')+line('План на неделю: 1 ч теории, 3 ч кода, 3 ч практики и 1 ч собеседования.',DIM)
        self.ui_reading.scroll_home(animate=False);self.ui_page.update(x);self.ui_right.border_title=f' НЕДЕЛЯ {i+1:02} / 24 '
    def on_option_list_option_highlighted(self,e):
        if self.mode=='menu' and e.option_id is not None:
            self.i=int(e.option_id);self.preview()
    def on_option_list_option_selected(self,e):
        if self.mode=='menu' and e.option_id is not None:
            self.i=int(e.option_id)
            t=next((x for x in range(4) if 4*self.i+x not in self.s['done']),0)
            if self.s['last']//4==self.i and self.s['last'] not in self.s['done']:t=self.s['last']%4
            self.lesson(t)
    def on_input_changed(self,e):
        if e.input is self.search and self.mode=='menu':
            self.menulist(e.value.strip());self.preview()
    def on_resize(self,e):
        if not hasattr(self,'ui_left'):return
        self.ui_left.styles.width=34 if e.size.width>=76 else 27
        self.header()
        if hasattr(self,'foottext'):self.footer(self.foottext)
        if self.mode=='menu':
            self.call_after_refresh(self.preview)
            self.footer('↑↓ Неделя|Enter Открыть|1-4 Раздел|/ Поиск|R Собес|Q Выход')
    def lesson(self,t):
        self.t=t;self.remember();self.mock=False;self.exam=None;self.reveal=False
        self.oral_idx=0;self.graded=False;self.qmark=None;self.hint=False
        self.order=random.sample([1,2,3],3)
        self.draw_lesson()
    def draw_lesson(self):
        w=self.week;t=self.t;task=w['task']
        x=Text()
        for j in range(4):x+=Text(f' {j+1} {SECTIONS[j]} ',style=('bold #091513 on '+COLORS[j]) if t==j else DIM)
        x+=line('\n')+line(topic(w,t),'bold '+WHITE)+line()
        keys='←→ Раздел|Пробел Отметка|Esc Карта'
        if t==0:
            if self.i==0:x+=line('Начни здесь. Прочти текст, нажми Enter, затем L для первого задания в Bash. Справка - F1.\n',MINT)
            for p in w['body'].split('||'):x+=line(p+'\n')
            x+=links(w);keys='Enter Завершить и далее|'+keys
        if t==1:
            x+=label('01   ЛАБОРАТОРНАЯ В BASH')+line(LABS[self.i][0][0])+line('L  Начать в отдельной рабочей папке. После каждой команды проверяется результат.\n',MINT)
            x+=label('02   САМОСТОЯТЕЛЬНАЯ ПРАКТИКА')+line(w['instr']+'\n')
            x+=line('PromQL' if self.i==13 else 'Команды для проекта · F6 открывает Bash в Pulse',DIM)+block(w['code'].replace('~/sre/pulse',shlex.quote(str(PULSE))))+line()
            x+=label('КАК ПРОВЕРИТЬ')+line(w['check'])+links(w)+line('\nПробел отмечает всю практику. Результат мини-лабораторной сохраняется отдельно.',AMBER)
            keys='L Лабораторная|F6 Проект|'+keys
        if t==2:
            x+=line(task['desc'])+line('\nЕсли не указано иное, от 1 до 100 000 элементов. Программа читает stdin и печатает только ответ.',DIM)
            x+=label('\nВВОД')+block(task['tests'][0][0])+label('\nВЫВОД')+block(task['tests'][0][1])
            x+=line('\nEnter открывает редактор. F5 запускает твоё решение на четырёх тестах от имени твоего пользователя. Запускай только свой код.',AMBER)
            if self.hint or self.reveal:x+=label('\nПОДСКАЗКА')+line(task['hint'])
            if self.reveal:x+=label('\nПРИМЕР РЕШЕНИЯ')+block(task['sol'])
            keys='Enter Редактор|H Подсказка|S Разбор|←→ Раздел|Esc Карта'
        if t==3:
            if self.oral_idx<2:
                q,a=w['qa'][self.oral_idx]
                x+=line('ВОПРОС '+str(self.oral_idx+1)+' / 2   ·   Сначала ответь вслух\n',AMBER)+line(q,'bold '+WHITE)
                if self.reveal:x+=label('\nРАЗБОР')+line(a)
                keys=('Enter Дальше' if self.reveal else 'Enter Показать ответ')+'|R Повторить позже|←→ Раздел|Esc Карта'
            else:
                x+=self.question(self.i)
                keys=('Enter Дальше' if self.graded else '1-3 Выбрать ответ')+'|R Повторить позже|Esc Карта'
        self.panel('lesson',f'{self.i+1:02} / 24    {w["title"]}   '+('✓' if self.k in self.s['done'] else '○'),x,keys)
    def next_lesson(self):
        self.earn('done',self.k)
        if self.k==95:self.menu();self.notify('Раздел пройден. Проверь прогресс по F9.');return
        self.i,t=divmod(self.k+1,4);self.lesson(t)
    def edit(self,kind):
        self.after_editor=self.mode
        if kind=='python':
            self.t=2;self.remember()
            a=self.week['task'];p=solution(self.i)
            body=line(a['desc'])+Text('Пример   ',MINT)+Text(a['tests'][0][0]+'   →   '+a['tests'][0][1],WHITE)
            if self.hint:body+=line('\n'+a['hint'],AMBER)
            self.panel('python',f' Python   /   {p.name}   /   {a["name"]} ',body,'F5 Проверить|Ctrl+S Сохранить|F3 Подсказка|Esc К задаче')
            self.ui_editor.load_text(read_text(p))
        else:
            self.note_key='100' if self.mode=='bank' else str(self.i)
            self.panel('note','Заметки','Черновик анкеты' if self.note_key=='100' else self.week['title'],'Ctrl+S Сохранить|Esc Сохранить и вернуться')
            self.ui_editor.load_text(self.s['notes'].get(self.note_key,''))
        self.ui_editor.focus()
    def save_editor(self):
        try:
            if self.mode=='python':save(solution(self.i),self.ui_editor.text)
            if self.mode=='note':
                self.s['notes'][self.note_key]=self.ui_editor.text;store(self.s)
        except OSError as e:self.notify(str(e),severity='error');return False
        return True
    async def grade(self):
        if not self.save_editor():return
        self.busy=True;self.ui_editor.read_only=True
        self.ui_result.display=True;self.ui_result.update('Запускаю тесты…')
        try:
            ok,r=await asyncio.to_thread(judge,self.i)
            self.ui_result.update(Text(r+('\nРешено! Esc к уроку, → к собеседованию.' if ok else '\nИсправь решение и повтори F5.'),MINT if ok else AMBER))
            if ok:self.earn('passed',self.i);self.earn('done',self.k)
        except OSError as e:self.ui_result.update(Text(str(e)))
        finally:self.busy=False;self.ui_editor.read_only=False;self.ui_editor.focus()

    def lab(self):
        self.t=1;self.remember();self.step=self.s['stages'].get(str(self.i),0);self.d=labdir(self.i)
        self.panel('lab',f'BASH   /   {self.i+1:02}   {self.week["lab"]}',Text(),'Enter Выполнить|↑↓ История|F5 Подсказка|F6 Полный Bash|Esc К уроку')
        self.ui_log.clear();self.ui_cmd.value='';self.ui_cmd.past=[];self.ui_cmd.pos=0
        self.out(str(self.d),BLUE)
        self.out('Настоящий Bash с правами твоего пользователя. Каждый ввод запускается из этой папки в новом процессе. Файлы сохраняются. Для cd, переменных и интерактивных команд нажми F6.',DIM)
        self.task_message();self.ui_cmd.focus()
    def task_message(self):
        if self.step==len(LABS[self.i]):
            self.s['stages'].pop(str(self.i),None);self.earn('labs',self.i)
            self.out('✓  Лабораторная пройдена. Esc вернёт к практике по проекту. Отметь её пробелом после самостоятельной работы.',MINT)
            self.ui_cmd.placeholder='Esc к практике   /   :again повторить'
        else:
            self.out(f'\nШАГ {self.step+1} / {len(LABS[self.i])}   {LABS[self.i][self.step][0]}',AMBER)
            self.ui_cmd.placeholder='Команда Bash   /   F5 подсказка'
    def out(self,s,c=WHITE):self.ui_log.write(Text(s,c,overflow='fold'))
    def labhint(self):
        if self.step<len(LABS[self.i]):self.out('Подсказка   $ '+LABS[self.i][self.step][1],BLUE)
    async def on_input_submitted(self,e):
        if self.busy:return
        if e.input is self.search:
            if self.ui_weeks.highlighted_option and self.ui_weeks.highlighted_option.id is not None:
                self.ui_weeks.focus();self.preview()
            else:self.notify('Измени запрос')
            return
        if self.mode!='lab':return
        cmd=e.value.strip();self.ui_cmd.value=''
        if not cmd:return
        if cmd in ('exit',':q'):self.lesson(1);return
        if cmd==':again':self.s['stages'].pop(str(self.i),None);self.lab();return
        if cmd in (':hint','?'):self.labhint();return
        if cmd=='clear':self.ui_log.clear();self.task_message();return
        self.ui_cmd.past.append(cmd);self.ui_cmd.pos=len(self.ui_cmd.past)
        self.out('$ '+cmd,MINT)
        self.busy=True;self.ui_cmd.disabled=True
        try:
            rc,out=await asyncio.to_thread(shell_cmd,self.d,cmd)
            if out:self.out(out[:4800],WHITE if rc==0 else AMBER)
            if self.step<len(LABS[self.i]):
                passed=await asyncio.to_thread(check_lab,self.d,LABS[self.i][self.step][2],rc,out)
                if passed:
                    self.out('✓  Верно',MINT);self.step+=1
                    if self.step<len(LABS[self.i]):self.s['stages'][str(self.i)]=self.step;self.sync()
                    self.task_message()
                else:self.out('Пока не совпало. Проверь результат или нажми F5.',DIM)
        except OSError as err:self.out(str(err),AMBER)
        finally:self.busy=False;self.ui_cmd.disabled=False;self.ui_cmd.focus()
    def console(self):
        if not BASH:self.notify('Bash не найден',severity='warning');return
        d=self.d if self.mode=='lab' else PULSE
        with self.suspend():
            print('\nDevOps  /  '+str(d)+'\nНастоящий Bash. Для возврата в курс введи exit или нажми Ctrl+D.\n',flush=True)
            if self.mode=='lab' and self.step<len(LABS[self.i]):print(LABS[self.i][self.step][0],flush=True)
            try:sp.run([BASH,'-i'],cwd=d,env=bash_env() if WIN else os.environ.copy())
            except KeyboardInterrupt:pass
        if self.mode=='lab':self.out('После работы в Bash повтори проверяемую команду. Для проверки файла введи true.',BLUE)
    def question(self,i):
        q=W[i]['quiz']
        x=line(q[0]+'\n','bold '+WHITE)
        for j,n in enumerate(self.order):
            x+=line(f' {j+1}   {q[n]}',MINT if self.graded and n==1 else AMBER if self.graded and self.qmark==n else WHITE)
        if self.graded:x+=line('\n'+('Верно. ' if self.qmark==1 else 'Верный ответ выделен. ')+q[4],MINT if self.qmark==1 else AMBER)
        return x
    def begin(self,name):
        if name=='interview':
            self.exam=None;self.mock=True;self.reveal=False
            self.pick=random.randrange(24);self.oral_idx=random.randrange(2);self.mockpage()
        else:
            self.exam=random.sample(range(24),10);self.answers=[];self.deadline=time.monotonic()+720;self.new_question()
    def mockpage(self):
        w=W[self.pick];q,a=w['qa'][self.oral_idx]
        x=label(w['title'])+line('\n'+q+'\n','bold '+WHITE)+line('Ответь за 60-90 секунд. Объясни, что проверишь и какого результата ждёшь.',DIM)
        if self.reveal:x+=label('\nРАЗБОР')+line(a)
        self.panel('interview','СОБЕСЕДОВАНИЕ',x,('Enter Ещё вопрос' if self.reveal else 'Enter Показать ответ')+'|R Повторить позже|Esc Карта')
    def new_question(self):
        self.qmark=None;self.graded=False;self.order=random.sample([1,2,3],3)
        if len(self.answers)==10:self.finish();return
        self.quizpage()
    def quizpage(self):
        i=len(self.answers)-int(self.graded)
        self.panel('quiz','ТЕСТ',label('ПРОФИЛЬНЫЙ ТЕСТ   /   '+str(i+1)+' из 10\n')+self.question(self.exam[i]),('Enter Дальше' if self.graded else '1-3 Выбрать ответ')+'|Esc Прервать')
        self.tick()
    def tick(self):
        if self.mode=='quiz' and self.exam:
            left=max(0,int(self.deadline-time.monotonic()+.99))
            if not left:self.finish()
            else:self.ui_right.border_title=f' ТЕСТ    {left//60:02}:{left%60:02} '
    def finish(self):
        score=sum(self.answers)
        wrong=[n for j,n in enumerate(self.exam) if j>=len(self.answers) or not self.answers[j]]
        self.s['best']=max(self.s['best'],score)
        self.sync();self.exam=None
        x=label(f'Результат   {score}/10    Лучший   {self.s["best"]}/10\n')
        if wrong:
            x+=line('Ошибки и пропущенные вопросы\n',AMBER)
            for i in wrong:x+=line(f'{i+1:02}   {W[i]["title"]}',BLUE)+line(W[i]['quiz'][4]+'\n')
        else:x+=line('Все ответы верны. Попробуй теперь объяснить их вслух.')
        self.panel('finished','ИТОГ',x,'F4 Новая попытка|R Устный собес|Esc Карта')
    def flag(self):
        i=self.pick if self.mode=='interview' else self.i
        if i in self.s['flags']:self.s['flags'].remove(i);self.notify('Убрано из повторения')
        else:self.s['flags'].append(i);self.notify('Добавлено в повторение. Смотри F9.')
        self.sync()
    def info(self,name):
        if name=='help':
            title='СПРАВКА'
            x=label('Первые шаги')+line('Выбери неделю стрелками, открой её через Enter. Урок разбит на четыре части. Листай текст стрелками ↑ ↓ или PgUp / PgDn. Стрелки ← → переключают разделы. Esc возвращает на уровень выше. В меню L запускает лабораторную, R - устный собес, / - поиск.')+label('\nУправление')+block('F2   заметки недели         F3   поиск в меню\nF4   тест из 10 вопросов    F5   подсказка в Bash / тесты кода\nF6   обычная консоль        F7   файлы проекта\nF8   стажировка             F9   прогресс и повторение\nF10  выход                  Ctrl+S   сохранить редактор')+line('\nЕсли клавиша занята терминалом, попробуй Fn с функциональной клавишей. В меню доступны буквы P (проект), B (банк), T (тест), N (заметки), G (прогресс), Q (выход).')+label('\nЗапуск из терминала')+block('devops run 2\ndevops lab 3\ndevops python 5\ndevops check 5\ndevops quiz\ndevops interview\ndevops doctor\ndevops status')+line('\nАвтопроверка оценивает результат мини-задач. Длинные лабораторные завершаются вручную. Запускай только доверенные команды и собственный код. Курс не изолирует файловую систему от остального компьютера.',AMBER)
        elif name=='project':
            title='ПРОЕКТ PULSE'
            x=label(str(PULSE))+line('\nФайлы уже здесь. F6 открывает полноценный Bash в папке проекта. Выйди командой exit. Существующие файлы при старте сохраняются. В другой вкладке терминала перейди в этот же каталог для запросов.')+block('python3 -m unittest -v\npython3 app.py')+line('\nВо второй вкладке')+block('curl -i http://127.0.0.1:8000/health\ncurl -i http://127.0.0.1:8000/fail\ncurl -s http://127.0.0.1:8000/metrics')+label('\nРазвитие проекта')+line('1. Добавь /ready и тест, который сначала падает.\n2. Упакуй приложение и повтори сбой 502 через Nginx.\n3. Настрой CI и зафиксируй SLO.\n4. Нарисуй дашборд, опиши простой и восстановление.\n5. Проверь бэкап, обнови сервис и отработай откат.\n6. В README отдели свои изменения от учебного шаблона.')+label('\nФайлы')+line('   '.join(sorted(FILES)),DIM)+label('\nСхема')+block('localhost:18080 → Nginx → api:8000\nlocalhost:18000 → api:8000\nGrafana → Prometheus → api:8000/metrics')+line('\nУчебный HTTPServer предназначен только для локального стенда. Для системных заданий понадобятся соответствующие инструменты. Не запускай сам курс через sudo.',AMBER)
        elif name=='bank':
            title='Т-СТАРТ   /   SRE'
            x=label('Системный инженер   •   цель на лето 2027')+line('Это самостоятельный курс. Подтверждённых дат летнего отбора в материалах нет. Раз в неделю проверяй страницу стажировки. Подай заявку, как только откроется подходящий набор. В опубликованном весеннем отборе порядок был таким: программирование, профильный тест, интервью с командой. Летом условия могут измениться.')+label('\nНа что сделать упор')+line('Программирование с первой недели, Git, HTTP/HTTPS, Docker, CI/CD, инфраструктура как код и облака. Плюсом будут SLA, метрики, логи и трассировка. По клавише R в меню тренируй устные ответы.')+label('\nПлан на 8 часов в неделю')+line('Пн   1 ч   Разбор темы и пересказ\nВт   1,5 ч Решение на Python и тесты\nЧт   1,5 ч Незнакомая задача из Т-Контеста\nСб   3 ч   Лабораторная и коммит в Pulse\nВс   1 ч   Собеседование, тест и разбор ошибок')+label('\nЕсли отбор уже близко')+line('За первые семь дней повтори задачи 1-7 и пройди Т-Контест. За следующие семь - Git, сети, Docker, CI/CD, IaC и SLO. Сделай две попытки F4 и расскажи о своём проекте за пять минут. Это учебные ориентиры.')+label('\nМатериалы Т-Банка')+block('https://education.tbank.ru/start/sre_engineer/\nhttps://education.tbank.ru/activities/contest/\nhttps://education.tbank.ru/study/conspectus/internship/\nhttps://www.youtube.com/watch?v=KrDsEl-cpU8')+label('\nАнкета   /   F2 открыть черновик')+line('Где ты учишься, когда готов работать, какой сбой воспроизвёл, что сделал сам, чем проверил результат, ссылка на код. Не добавляй в заметки секреты.')+line(self.s['notes'].get('100',''),DIM)
        else:
            title='МОЙ ПРОГРЕСС'
            x=label('ПРОЙДЕНО   '+str(len(self.s['done']))+'/96\n')
            for m,name_ in enumerate(MONTHS):
                n=sum(m*16<=k<m*16+16 for k in self.s['done'])
                x+=bar(n,16)+line(f'   {n:2}/16    {name_}')
            x+=line(f'\nBash   {len(self.s["labs"])}/24    Python   {len(self.s["passed"])}/24    Лучший тест   {self.s["best"]}/10',MINT)
            x+=label('\nПовторить')+line('\n'.join(f'{i+1:02}   '+W[i]['title'] for i in self.s['flags']) or 'R на вопросе собеседования добавит неделю сюда.')
            x+=label('\nПеренос данных')+line(str(STATE),DIM)+line('Для перехода из браузера сохрани JSON через «Мой прогресс». Выйди из курса и выполни в каталоге файла одну из команд. Импорт заменяет прогресс, сохраняя предыдущую копию. Решения Python и файлы проекта переноси отдельно.')+block('devops import "Прогресс DevOps.json"\ndevops export progress.json')
        self.panel(name,title,x,'↑↓ Прокрутка|Esc Вернуться|Q Выход')
    def back(self):
        if self.mode=='menu':
            if self.search.display:self.menu()
            else:self.exit()
        elif self.mode=='note':
            if self.after_editor=='bank':self.info('bank')
            elif self.after_editor=='lesson':self.lesson(self.t)
            else:self.menu()
        elif self.mode in ('python','lab'):self.lesson(self.t)
        elif self.mode in ('help','bank','project','status') and self.previous[0]=='lesson':self.lesson(self.previous[1])
        else:self.menu()
    async def action_route(self,k):
        if self.busy:return
        if k in ('ctrl+q','f10'):
            if self.save_editor():self.exit()
            return
        if k=='ctrl+s':
            if self.save_editor():self.sync();self.notify('Сохранено')
            return
        if k=='escape':
            if self.save_editor():self.back()
            return
        if k=='f5':
            if self.mode=='python':await self.grade()
            elif self.mode=='lab':self.labhint()
            return
        if k=='f3' and self.mode=='python':
            self.ui_result.display=True;self.ui_result.update(Text(self.week['task']['hint'],AMBER));return
        if not self.save_editor():return
        if self.mode=='quiz':return
        if k=='f6':self.console();return
        if k=='f3':
            if self.mode!='menu':self.menu()
            self.search.display=True;self.search.focus();return
        if k=='f2':
            if self.mode!='note':self.edit('note')
            return
        if k=='f4':self.begin('quiz');return
        if k in ('f1','f7','f8','f9'):
            self.previous=(self.mode,self.t)
            self.info({'f1':'help','f7':'project','f8':'bank','f9':'status'}[k])
    async def on_key(self,e:events.Key):
        if self.busy or self.mode in ('lab','note','python') or self.focused is self.search:return
        k=e.key
        if k=='q':self.exit();return
        if self.mode=='menu':
            if k in ('1','2','3','4'):self.lesson(int(k)-1)
            elif k=='l':self.lab()
            elif k=='r':self.begin('interview')
            elif k in ('slash','question_mark','b','g','t','p','n'):
                await self.action_route({'slash':'f3','question_mark':'f1','b':'f8','g':'f9','t':'f4','p':'f7','n':'f2'}[k])
            return
        if self.mode=='finished' and k=='r':self.begin('interview');return
        if self.mode=='interview':
            if k=='enter':
                if self.reveal:self.begin('interview')
                else:self.reveal=True;self.mockpage()
            if k=='r':self.flag()
            return
        if self.mode=='quiz':
            if k in ('1','2','3') and not self.graded:
                self.qmark=self.order[int(k)-1];self.answers.append(self.qmark==1);self.graded=True;self.quizpage()
            elif k=='enter' and self.graded:self.new_question()
            return
        if self.mode!='lesson':return
        if k in ('left','right'):
            self.hint=False;self.lesson((self.t+(1 if k=='right' else -1))%4);return
        if k=='space':
            if self.t==3 and self.oral_idx==2 and not self.graded:return
            if self.k in self.s['done']:self.s['done'].remove(self.k);self.sync();self.header()
            else:self.earn('done',self.k)
            self.draw_lesson();return
        if self.t==3 and self.oral_idx==2 and k in ('1','2','3'):
            if not self.graded:
                self.qmark=self.order[int(k)-1];self.graded=True;self.draw_lesson()
            return
        if k in ('1','2','3','4'):self.lesson(int(k)-1);return
        if self.t==1 and k in ('l','enter'):self.lab()
        elif self.t==0 and k=='enter':self.next_lesson()
        elif self.t==2:
            if k=='enter':self.edit('python')
            if k in ('h','s'):
                if k=='h':self.hint=not self.hint
                else:self.reveal=not self.reveal
                self.draw_lesson()
        elif self.t==3:
            if k=='r':self.flag()
            elif k=='enter':
                if self.oral_idx<2:
                    if self.reveal:self.oral_idx+=1;self.reveal=False
                    else:self.reveal=True
                    self.draw_lesson()
                elif self.graded:self.next_lesson()


