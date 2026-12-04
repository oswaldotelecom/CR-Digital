"""Comparação SQL/HTTP e equivalência funcional; stdlib, sem conexão ao banco."""
import csv, json, pathlib, statistics, re, sys
HERE=pathlib.Path(__file__).resolve().parent
AS=HERE.parents[1]/'as-is'
D=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE
def read(path, delim=','):
    with path.open(newline='') as f: return list(csv.DictReader(f,delimiter=delim))
def write(name,rows):
    with (D/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n'); w.writeheader(); w.writerows(rows)
def gain(a,b):
    return round((float(a)-float(b))/float(a)*100,2) if float(a) else None
def join_three(old,control,new,key):
    a={r[key]:r for r in old}; b={r[key]:r for r in control}
    return [(a[r[key]],b[r[key]],r) for r in new]
def index_names(directory, label):
    def walk(n):
        if 'Index Name' in n: yield n['Index Name']
        for c in n.get('Plans',[]): yield from walk(c)
    plan=json.loads((directory/f'{label}-6.json').read_text())[0]['Plan']
    return ';'.join(walk(plan))
sql=[]
for a,b,c in join_three(read(AS/'database/resultados/resumo.tsv','\t'),read(D/'sql-controle/resumo.tsv','\t'),read(D/'sql-otimizado/resumo.tsv','\t'),'consulta'):
    key='mediana_2a6_ms'
    sql.append(dict(consulta=c['consulta'],historico_ms=a[key],controle_ms=b[key],otimizado_ms=c[key],
        ganho_historico_pct=gain(a[key],c[key]),ganho_controle_pct=gain(b[key],c[key]),
        primeira_historico_ms=a['primeira_ms'],primeira_controle_ms=b['primeira_ms'],primeira_otimizado_ms=c['primeira_ms'],
        blocos_historico=int(a['hits'])+int(a['reads']),blocos_controle=int(b['hits'])+int(b['reads']),blocos_otimizado=int(c['hits'])+int(c['reads']),
        descartes_controle=b['removidas'],descartes_otimizado=c['removidas'],linhas_controle=b['linhas'],linhas_otimizado=c['linhas'],plano_controle=b['varredura'],plano_otimizado=c['varredura'],indice_controle=index_names(D/'sql-controle',c['consulta']),indice_otimizado=index_names(D/'sql-otimizado',c['consulta'])))
write('comparacao-sql.csv',sql)
http=[]
for a,b,c in join_three(read(AS/'backend/summary.csv'),read(D/'controle-http/summary.csv'),read(D/'otimizado-http/summary.csv'),'route'):
    row={'rota':c['route']}
    for k in ('p50_ms','p95_ms','api_cpu_seconds','api_cpu_core_pct','api_rss_peak_mib','sql_median','success','requests'):
        row.update({k+'_historico':a[k],k+'_controle':b[k],k+'_otimizado':c[k]})
    for k in ('p50_ms','p95_ms','api_cpu_seconds','api_rss_peak_mib'):
        row.update({k+'_ganho_historico_pct':gain(a[k],c[k]),k+'_ganho_controle_pct':gain(b[k],c[k])})
    http.append(row)
write('comparacao-http.csv',http)
def parse_mem(s):
    x,u=re.match(r'([\d.]+)\s*(\w+)',s).groups()
    return float(x)*{'B':1/1048576,'KiB':1/1024,'MiB':1,'GiB':1024}[u]
db=[]
for path,phase in [(AS/'backend','historico'),(D/'controle-http','controle'),(D/'otimizado-http','otimizado')]:
    rows=read(path/'resources-db.csv')
    for r in http:
        vals=[x for x in rows if x['route_start']==x['route_end']==r['rota'] and x['phase_start']==x['phase_end']=='measure']
        cp=[float(x['cpu'].rstrip('%')) for x in vals]; mem=[parse_mem(x['memory'].split('/')[0].strip()) for x in vals]
        db.append(dict(fase=phase,rota=r['rota'],amostras=len(vals),cpu_media_pct=round(statistics.mean(cp),2) if cp else None,cpu_pico_pct=max(cp,default=None),memoria_pico_mib=max(mem,default=None)))
write('comparacao-recursos-db.csv',db)
def normalize(x):
    return {k:v for k,v in x.items() if k not in {'tempo_ms','ultimaRequisicaoEm','consultasAcumuladas','consultas_sql'}}
def differences(a,b,path='$'):
    if type(a)!=type(b): return [path+': tipo']
    if isinstance(a,dict):
        out=[path+'.'+k+': ausente' for k in sorted(a.keys()^b.keys())]
        for k in sorted(a.keys()&b.keys()): out+=differences(a[k],b[k],path+'.'+k)
        return out
    if isinstance(a,list):
        out=[] if len(a)==len(b) else [path+': comprimento']
        for i,(x,y) in enumerate(zip(a,b)): out+=differences(x,y,f'{path}[{i}]')
        return out
    return [] if a==b else [path+': valor']
eq=[]
for phase,path in [('historico',AS/'backend'),('controle',D/'controle-http')]:
    baseline={r['request']['route']:normalize(r['response']) for r in map(json.loads,(path/'responses.jsonl').open()) if r['request']['phase']=='measure' and r['request']['iteration']==1 and r['request']['ok']}
    for line in (D/'otimizado-http/responses.jsonl').open():
        r=json.loads(line); req=r['request']
        if req['phase']!='measure': continue
        dif=differences(baseline[req['route']],normalize(r['response']))
        eq.append(dict(baseline=phase,rota=req['route'],iteracao=req['iteration'],equivalente=not dif and req['ok'],diferencas='; '.join(dif)))
write('equivalencia-http.csv',eq)
for phase in ['historico','controle']:
    print(phase, sum(r['equivalente'] for r in eq if r['baseline']==phase),'/ 180 respostas equivalentes')

sizes=[]
for line in (D/'integridade/reaplicado-indices.txt').read_text().splitlines():
    table,index,valid,ready,size,definition=line.split('|',5)
    sizes.append(dict(tabela=table,indice=index,bytes=int(size),mib=round(int(size)/1048576,5),novo=index.startswith('idx_')))
write('tamanho-indices.csv',sizes)
