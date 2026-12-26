"""Rebuild the local forecast without modifying any historical files."""
import sys,json,csv,pathlib,collections
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
from outlook import build,coverage

if __name__=='__main__':
    source=json.loads((ROOT/'data/panel_2005_2025/dashboard_data.json').read_text('utf8'))
    out=ROOT/'data/forecast_2026_2027'
    out.mkdir(exist_ok=True)
    f=build(source)
    (out/'outlook.json').write_text(json.dumps(f,ensure_ascii=False,allow_nan=False),encoding='utf8')
    for key in ['panel','decisions','scores']:
        with (out/('forecast_'+key+'.csv')).open('w',encoding='utf-8-sig',newline='') as file:
            writer=csv.DictWriter(file,list(f[key][0]))
            writer.writeheader()
            writer.writerows(f[key])
    print(coverage(source),len(f['panel']),collections.Counter(r['method'] for r in f['decisions']))
    print([x for x in f['decisions'] if x['match']!='matched'])
    print('Undefined',sum(r['value'] is None for r in f['panel']))
    for r in f['panel']:
        if r['year']!=2027:continue
        obs=[x for x in source['panel'] if x['indicator']==r['indicator'] and x['country']==r['country'] and x['value'] is not None]
        print(r['country'],r['indicator'],obs[-1]['year'],round(obs[-1]['value'],3),round(r['value'],3) if r['value']!=None else None,r['estimation_method'])