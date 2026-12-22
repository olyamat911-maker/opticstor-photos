import json,re,collections,zlib
from xml.sax.saxutils import escape
d=json.load(open('/mnt/user-data/uploads/Downloads/fv_data.json'))
BASE='https://fast-vision.com.ua'
BRAND=re.compile(r'(версаче|том форд|рей бен|рэй бэн|прада|тифани|ray.?ban|prada|gucci|versace|tom ford|tiffany)',re.I)
GEN=re.compile(r'^(очки для зрения|очки для чтения|очки с диоптриями|очки для с компьютерной линзой|очки|готовые очки|женские очки с диоптриями|женские|мужские|универсальные очки|универсальные|унисекс)\s+',re.I)
COL={'fiol':('фіолетові','фиолетовые'),'korich':('коричневі','коричневые'),'chern':('чорні','чёрные'),'chorn':('чорні','чёрные'),'syniy':('сині','синие'),'roj':('рожеві','розовые'),'pudra':('пудрові','пудровые'),'bordo':('бордові','бордовые'),'grafit':('графітові','графитовые'),'bej':('бежеві','бежевые'),'chornnye':('чорні','чёрные')}
NICK={'стеклянными':'скляними','силиконовые':'силіконові','тонированными':'тонованими','полимерная':'полімерна','линза':'лінза','компьютерные':'комп\'ютерні','стильная':'Стильні','розовый':'рожевий','коричневый':'коричневий','линзами':'лінзами','лінзами':'лінзами','дед':'Дід','клеопатра':'Клеопатра','мистери':'Містері','афродита':'Афродита','лектор':'Лектор','шик':'Шик','мадам':'Мадам','классика':'Класика','социальные':'Соціальні','взлётные':'Злітні','неломайка':'Незламні','каприз':'Каприз','лолита':'Лоліта','диктатор':'Диктатор','маэстро':'Маестро','шарм':'Шарм','швея':'Швея','вietон':'Віетон','виетон':'Віетон','элеганс':'Елеганс','юлия':'Юлія','лейла':'Лейла','фёдоровна':'Федорівна','федоровна':'Федорівна','федорович':'Федорович','агент':'Агент','дила':'Діла','молодёжка':'Молодіжні','молодежка':'Молодіжні','молодежные':'Молодіжні','молодёжные':'Молодіжні','стандарт':'Стандарт','люкс':'Люкс','модные':'Модні','стильные':'Стильні','мужские':'Чоловічі','универсальные':'Універсальні','премиум':'PREMIUM','гарри':'Гаррі','поттер':'Поттер','круглые':'Круглі','ручка':'Ручка','китай':'Китай','широкий':'Широкий','широкие':'Широкі','флекс':'Флекс','изюмская':'Ізюмська','вставка':'вставка','минус':'мінус','тон':'тон','тонировка':'тонування','тонированные':'тоновані','высокие':'високі','иомз':'ІОМЗ','бабушкина':'Бабусина','радость':'радість','на':'на','пружинке':'пружинці','три':'три','цвета':'кольори','с':'з','цельным':'цільним','носоупором':'носоупором','дипломат':'Дипломат','хамелеоны':'хамелеони','фотохромные':'фотохромні','золотые':'золоті','золото':'золото','черные':'чорні','белые':'білі','фиолетовые':'фіолетові','расстояние':'відстань','мм':'мм','рмц':'РМЦ','в':'в','тонировке':'тонуванні','мистери':'Містері','мадам':'Мадам','метал':'метал','металл':'метал','пластик':'пластик','отцентрованный':'відцентровані','полуоправные':'напівобідкові','антиблик':'антиблік','линзой':'лінзою','с':'з','компьютерной':'комп\'ютерною','разворот':'розворот','градусов':'градусів','очки':'окуляри','синий':'синій'}
def vc(c):
    return 'FV-'+(c if re.fullmatch(r'[A-Za-z0-9._-]+',c) else 'x%08x'%zlib.crc32(c.encode()))
def tiers(w):
    if w<=45: return 350
    if w<=60: return 450
    if w<=100: return 600
    if w<=150: return 700
    return 800
def cases_price(w):
    return 200 if w<=50 else 300
def pairs(ch): return dict(p.split('\t',1) for p in ch.split('|') if '\t' in p)
def clean_core(h1):
    b=re.sub(r',?\s*[+-]\d+(\.\d+)?\s*$','',h1).strip()
    b=re.sub(r'\s*\|.*$','',b).strip()
    b=BRAND.sub('',b); b=re.sub(r'\s+',' ',b).strip()
    for _ in range(3):
        n=GEN.sub('',b)
        if n==b: break
        b=n
    return b.strip(' -')
def tr_ua(s):
    out=[]
    for w in re.split(r'(\s+)',s):
        k=w.lower().strip('.,')
        out.append(NICK.get(k,w) if not w.isspace() else w)
    return ''.join(out)
def pdinfo(h1):
    m=re.search(r'(?:РМЦ|PD|DP|расстояние)\s*-?\s*(\d{2})(?:\s*-\s*(\d{2}))?',h1,re.I)
    if m: return m.group(1)+('–'+m.group(2) if m.group(2) else '')
    return '62–64'
def kws(core,feats,plus):
    cu=['окуляри для зору','окуляри з діоптріями','окуляри для читання','плюсові окуляри' if plus else 'мінусові окуляри','готові окуляри з діоптріями','окуляри для корекції зору','окуляри для зору Україна','окуляри підібрати діоптрії','окуляри для близького зору' if plus else 'окуляри для далекого зору','окуляри для комп\'ютера']
    cr=['очки для зрения','очки с диоптриями','очки для чтения','плюсовые очки' if plus else 'минусовые очки','готовые очки с диоптриями','очки для коррекции зрения','очки для зрения Украина','очки подобрать диоптрии','очки для близи' if plus else 'очки для дали','очки для компьютера']
    fu=[f[0] for f in feats];fr=[f[1] for f in feats]
    suf_u=['купити','ціна','недорого','в наявності','замовити','інтернет магазин']
    suf_r=['купить','цена','недорого','в наличии','заказать','интернет магазин']
    def build(core,f,suf):
        L=list(core)+list(f)
        for x in (f+core[:3]):
            for s in suf: L.append(x+' '+s)
        o=[];seen=set()
        for q in L:
            if q not in seen: seen.add(q);o.append(q)
        return o[:36]
    return build(cu,fu,suf_u),build(cr,fr,suf_r)

SEEN=collections.Counter()
items=[];skipped=collections.Counter();prices=[]
for x in d['glasses']:
    if not x['stock']: skipped['nostock']+=1;continue
    if not x['dio']: skipped['nodio']+=1;continue
    P=pairs(x['ch'])
    if P.get('Тип товара','')!='Готовые очки' and 'Фотохром' not in P.get('Тип товара','') and 'Компьютер' not in P.get('Тип товара',''): skipped['type']+=1;continue
    h1=x['h1']
    if re.search(r'глауком|polarized',h1,re.I): skipped['glauk']+=1;continue
    code=x['code']
    nums=[float(s) for s in x['dio']]
    plus=all(n>0 for n in nums); minus=all(n<0 for n in nums)
    core=clean_core(h1)
    col=None
    for k,v in COL.items():
        if re.search(r'[-\s]'+k+r'(?:$|[-\s])',code+' ',re.I) or re.search(r'\b'+k+r'\b',h1,re.I): col=v;break
    core=re.sub(r'\b('+'|'.join(COL)+r')\b','',core,flags=re.I).strip()
    core=re.sub(r'\bс([1-9])\b',r'C\1',core,flags=re.I); core=re.sub(r'\bc([1-9])\b',r'C\1',core)
    core=re.sub(r'\b(\d{3,5})-(C[1-9])\b',r'\1 \2',core)
    core=re.sub(r'\s+',' ',core).strip(' -')
    core=re.sub(r'^(очки|окуляри)\s*','',core,flags=re.I).strip(' -')
    if not core: core=code.upper()
    # features
    gender=P.get('Пол','Унисекс')
    g_u,g_r={'Женские очки':('жіночі','женские'),'Мужские очки':('чоловічі','мужские')}.get(gender,('унісекс','унисекс'))
    mat=P.get('Материал оправы','')
    m_u,m_r=('металеві','металлические') if 'Металл' in mat else (('пластикові','пластиковые') if 'Пластик' in mat else (('комбіновані','комбинированные') if 'Комбин' in mat else (None,None)))
    coat=P.get('Оптическое покрытие','')
    lens=P.get('Тип линз','')
    ex_u=[];ex_r=[];feats=[]
    if 'Антибл' in coat: ex_u.append('антибліки');ex_r.append('антиблик');feats.append(('окуляри з антибліком','очки с антибликом'))
    if 'Тонир' in coat: ex_u.append('тоновані лінзи');ex_r.append('тонированные линзы');feats.append(('тоновані окуляри','тонированные очки'))
    if 'Фотохром' in coat or 'Фотохром' in P.get('Тип товара',''): ex_u.append('фотохромні лінзи');ex_r.append('фотохромные линзы');feats.append(('фотохромні окуляри','фотохромные очки'))
    if 'Blue' in coat: ex_u.append('Blue Blocker');ex_r.append('Blue Blocker');feats.append(('окуляри Blue Blocker','очки Blue Blocker'))
    if lens=='Стекло': ex_u.append('скляні лінзи');ex_r.append('стеклянные линзы');feats.append(('окуляри зі скляними лінзами','очки со стеклянными линзами'))
    if P.get('Флекс')=='Да': feats.append(('окуляри з флексами','очки с флексами'))
    if m_u: feats.append(('окуляри в '+('металевій' if 'мет' in m_u else 'пластиковій' if 'пласт' in m_u else 'комбінованій')+' оправі','очки в '+('металлической' if 'мет' in m_r else 'пластиковой' if 'пласт' in m_r else 'комбинированной')+' оправе'))
    feats.append(({'жіночі':'жіночі окуляри','чоловічі':'чоловічі окуляри'}.get(g_u,'окуляри унісекс'),{'женские':'женские очки','мужские':'мужские очки'}.get(g_r,'очки унисекс')))
    sign_u='мінусові' if minus else ('плюсові' if plus else '')
    sign_r='минусовые' if minus else ('плюсовые' if plus else '')
    # names
    core_u=tr_ua(core)
    cu=(' '+col[0]) if col else ''; cr=(' '+col[1]) if col else ''
    bits_u=[b for b in [sign_u,m_u,g_u]+ex_u if b]; bits_r=[b for b in [sign_r,m_r,g_r]+ex_r if b]
    name_ua=re.sub(r'\s+',' ',f'Окуляри для зору {core_u}{cu}, '+', '.join(bits_u)).strip()
    name_ru=re.sub(r'\s+',' ',f'Очки для зрения {core}{cr}, '+', '.join(bits_r)).strip()
    SEEN[name_ua]+=1
    if SEEN[name_ua]>1: name_ua+=f' ({code})'; name_ru+=f' ({code})'
    wh=x['price']; p=tiers(wh); prices.append(p)
    ds=sorted(nums); dl=['%+.2f'%n for n in ds]
    pd=pdinfo(h1)
    rows_u=[];rows_r=[]
    rows_u.append(f'<li>Діоптрії в наявності: {", ".join(dl)}</li>'); rows_r.append(f'<li>Диоптрии в наличии: {", ".join(dl)}</li>')
    om_u={'Металлическая оправа':'металева','Пластиковая оправа':'пластикова','Комбинированная оправа':'комбінована'}.get(mat)
    om_r={'Металлическая оправа':'металлическая','Пластиковая оправа':'пластиковая','Комбинированная оправа':'комбинированная'}.get(mat)
    if om_u: rows_u.append(f'<li>Оправа: {om_u}</li>'); rows_r.append(f'<li>Оправа: {om_r}</li>')
    zr={'Пластиковый':'пластиковые','Металлический':'металлические','Силиконовый':'силиконовые','Комбинированный':'комбинированные'}.get(P.get('Заушник',''))
    if zr: rows_r.append(f'<li>Заушники: {zr}</li>')
    zu={'Пластиковый':'пластикові','Металлический':'металеві','Силиконовый':'силіконові','Комбинированный':'комбіновані'}.get(P.get('Заушник',''))
    if zu: rows_u.append(f'<li>Завушники: {zu}</li>')
    if P.get('Флекс')=='Да': rows_u.append('<li>Гнучкі завушники (флекс): так</li>'); rows_r.append('<li>Гибкие заушники (флекс): да</li>')
    ltu={'Полимер':'полімерні','Стекло':'скляні'}.get(lens); ltr={'Полимер':'полимерные','Стекло':'стеклянные'}.get(lens)
    if ltu: rows_u.append(f'<li>Лінзи: {ltu}</li>'); rows_r.append(f'<li>Линзы: {ltr}</li>')
    rows_u.append(f'<li>Відстань між зіницями (центрування лінз): {pd} мм</li>'); rows_r.append(f'<li>Расстояние между зрачками (центровка линз): {pd} мм</li>')
    desc_u=f'<p>{escape(name_ua)}.</p><p>Характеристики:</p><ul>'+''.join(rows_u)+'</ul><p>Діоптрію вкажіть у коментарі до замовлення. Відправляємо Укрпоштою.</p>'
    desc_r=f'<p>{escape(name_ru)}.</p><p>Характеристики:</p><ul>'+''.join(rows_r)+'</ul><p>Диоптрию укажите в комментарии к заказу. Отправляем Укрпочтой.</p>'
    ku,kr=kws(core,feats,plus)
    par=[('Тип','Очки с диоптриями'),('Пол',{'Женские очки':'Женский','Мужские очки':'Мужской'}.get(gender,'Унисекс')),('Производитель','Без бренда')]
    c=P.get('Страна производитель')
    if c in ('Китай','Украина'): par.append(('Страна производитель',c))
    if 'Металл' in mat: par.append(('Материал','Металл'))
    elif 'Пластик' in mat: par.append(('Материал','Пластик'))
    par+= [('Тип очковых линз','Монофокальные'),('Тип линз по материалу','Минеральные' if lens=='Стекло' else 'Органические')]
    if plus or minus:
        par.append(('Тип линз по оптическому действию','Собирающие' if plus else 'Рассеивающие')); par.append(('Положение главного фокуса','Ближний' if plus else 'Дальний'))
    par.append(('Минимальная оптическая сила (дптр)',str(min(ds)))); par.append(('Максимальная оптическая сила (дптр)',str(max(ds))))
    if 'Антибл' in coat: par.append(('Оптическое покрытие','Антибликовое'))
    if 'Белая' in coat: par.append(('Цвет линз','Прозрачные'))
    pdn=re.match(r'(\d+)',pd).group(1) if '–' not in pd else None
    par.append(('Межзрачковое расстояние (PD)','63' if pd=='62–64' else (pdn or pd.split('–')[0])))
    UK={'Минимальная оптическая сила (дптр)':('Мінімальна оптична сила','дптр'),'Максимальная оптическая сила (дптр)':('Максимальна оптична сила','дптр'),'Межзрачковое расстояние (PD)':('Міжзіницева відстань (PD)','мм'),'Тип линз по оптическому действию':('Тип лінз за оптичною дією',None),'Положение главного фокуса':('Положення головного фокуса',None)}
    VUK={'Собирающие':'Стигматичні','Рассеивающие':'Стигматичні','Ближний':'Позитивні','Дальний':'Негативні'}
    pars=''
    for a,b in par:
        if a in UK:
            n,u=UK[a]; b2=b
            if a=='Тип линз по оптическому действию': b2='Стигматичні'
            if a=='Положение главного фокуса': b2='Позитивні' if b=='Ближний' else 'Негативні'
            pars+=f'<param name="{escape(n)}"'+(f' unit="{u}"' if u else '')+f'>{escape(b2)}</param>'
        else: pars+=f'<param name="{escape(a)}">{escape(b)}</param>'
    pics='<picture>'+escape(BASE+x['big'])+'</picture>'
    items.append(f'<item id="{vc(code)}" selling_type="r" available="true"><presence_sure>true</presence_sure><categoryId>9301</categoryId><vendorCode>{vc(code)}</vendorCode><name>{escape(name_ru)}</name><name_ua>{escape(name_ua)}</name_ua><priceuah>{p}</priceuah>{pics}<description>{escape(desc_r)}</description><keywords>{escape(", ".join(kr))}</keywords><keywords_ua>{escape(", ".join(ku))}</keywords_ua><description_ua>{escape(desc_u)}</description_ua>{pars}</item>')

# cases
CU={'серый':'сірий','голубой':'блакитний','белый':'білий','чорный':'чорний','черный':'чорний','синий':'синій','коричневый':'коричневий','зеленый':'зелений','красный':'червоний','светло-коричневый':'світло-коричневий','розовый':'рожевий','желтый':'жовтий','бордовый':'бордовий','фиолетовый':'фіолетовий','оранжевый':'помаранчевий','бежевый':'бежевий'}
csk=0;ncase=0
for x in d['cases']:
    if not x['stock'] or not x['price']: csk+=1;continue
    t=re.sub(r'\s+',' ',x['title']).strip(); t=t.replace('чорный','черный')
    low=t.lower()
    sub=x['sub']
    kind_u={'na-mahniti':'на магніті','khlopavka':'«хлопавка»','vyrobnytstvo-izium':'виробництво Ізюм','dlia-sontsezakhysnykh':'для сонцезахисних'}[sub]
    kind_r={'na-mahniti':'на магните','khlopavka':'«хлопушка»','vyrobnytstvo-izium':'производство Изюм','dlia-sontsezakhysnykh':'для солнцезащитных очков'}[sub]
    cw=None
    for k in sorted(CU,key=len,reverse=True):
        if low.endswith(k): cw=k;break
    num=re.findall(r'\b\d{2,}\b',t); num=' '+num[0] if num else ''
    col_r=cw or ''; col_u=CU.get(cw,'') if cw else ''
    name_ru=re.sub(r'\s+',' ',(f'Футляр для солнцезащитных очков{num} {col_r}' if sub=='dlia-sontsezakhysnykh' else f'Футляр для очков {kind_r}{num} {col_r}')).strip()
    name_ua=re.sub(r'\s+',' ',(f'Футляр для сонцезахисних окулярів{num} {col_u}' if sub=='dlia-sontsezakhysnykh' else f'Футляр для окулярів {kind_u}{num} {col_u}')).strip()
    SEEN[name_ua]+=1
    if SEEN[name_ua]>1: name_ua+=f' №{SEEN[name_ua]}'; name_ru+=f' №{SEEN[name_ua]}'
    p=300; prices.append(p)
    desc_u=f'<p>{escape(name_ua)}. Захищає окуляри від подряпин і пошкоджень під час зберігання та перенесення.</p>'
    desc_r=f'<p>{escape(name_ru)}. Защищает очки от царапин и повреждений при хранении и переноске.</p>'
    ku=['футляр для окулярів','чохол для окулярів','футляр для окулярів '+kind_u,'футляр для окулярів купити','футляр для окулярів ціна','чохол для окулярів недорогий','жорсткий футляр для окулярів','футляр для окулярів для зору','футляр для окулярів в наявності','футляр для окулярів замовити','футляр для окулярів Україна','футляр для окулярів інтернет магазин','кейс для окулярів','футляр для окулярів '+col_u if col_u else 'футляр для окулярів чорний','футляр для окулярів жіночий','футляр для окулярів чоловічий','футляр для діоптрійних окулярів','футляр для окулярів з діоптріями','чохол для окулярів з Нова пошта','чохол для окулярів з доставкою']
    kr=['футляр для очков','чехол для очков','футляр для очков '+kind_r,'футляр для очков купить','футляр для очков цена','чехол для очков недорогой','жесткий футляр для очков','футляр для очков для зрения','футляр для очков в наличии','футляр для очков заказать','футляр для очков Украина','футляр для очков интернет магазин','кейс для очков','футляр для очков '+col_r if col_r else 'футляр для очков чёрный','футляр для очков женский','футляр для очков мужской','футляр для диоптрийных очков','футляр для очков с диоптриями','чехол для очков с доставкой','чехол для очков Новая почта']
    ku=[k for k in dict.fromkeys(ku) if k.strip()];kr=[k for k in dict.fromkeys(kr) if k.strip()]
    items.append(f'<item id="{vc(x["code"])}" selling_type="r" available="true"><presence_sure>true</presence_sure><categoryId>9301</categoryId><vendorCode>{vc(x["code"])}</vendorCode><name>{escape(name_ru)}</name><name_ua>{escape(name_ua)}</name_ua><priceuah>{p}</priceuah><picture>{escape(BASE+x["big"])}</picture><description>{escape(desc_r)}</description><keywords>{escape(", ".join(kr))}</keywords><keywords_ua>{escape(", ".join(ku))}</keywords_ua><description_ua>{escape(desc_u)}</description_ua></item>'); ncase+=1
open('/home/claude/ko/fv_import.xml','w',encoding='utf8').write('<?xml version="1.0" encoding="UTF-8"?>\n<shop><catalog><category id="9301">Окуляри для зору</category></catalog><items>\n'+'\n'.join(items)+'\n</items></shop>\n')
print(len(items),'cases',ncase,'skipped',dict(skipped),csk,'price range',min(prices),max(prices),collections.Counter(prices))
