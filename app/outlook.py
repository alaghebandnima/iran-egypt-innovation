"""Frozen source panel + a distinct, reproducible projection layer."""
import re
from estimation import select_method, fit_predict

COUNTRIES = ('IRN','EGY')
YEARS = tuple(range(2026,2028))
CUTOFF = YEARS[0]-1

def coverage(data):
    codes = {m['code'] for m in data['catalog'] if m['kind']=='source'}
    total = len(codes)*len(data['years'])
    return {co: (sum(r['country']==co and r['indicator'] in codes and
                     r['year'] in data['years'] and r.get('original_value',r['value']) is not None
                     for r in data['panel']),total) for co in COUNTRIES}

def derive(formula,values):
    a,b = (values[c] for c in re.findall(r'[A-Z][A-Z0-9.]+',formula))
    if ' - ' in formula: return a-b
    if ' / ' in formula: return float(formula.split('*')[0])*a/b if b else None
    raise ValueError(formula)

def build(source):
    rows,decisions,scores = [],[],[]
    for co in COUNTRIES:
        predictions = {y:{} for y in YEARS}
        for m in sorted(source['catalog'],key=lambda x:x['kind']=='derived'):
            code=m['code']
            if code=='GII.RANK': continue
            if m['kind']=='source':
                values={r['year']:r['value'] for r in source['panel'] if r['country']==co
                        and r['indicator']==code and r['year']<=CUTOFF and r['value'] is not None
                        and not r.get('is_estimated') and not r.get('is_forecast')}
                horizon=YEARS[-1]-max(values)
                test=select_method(values,'trailing',horizon,code)
                method=test['method']
                best_unrestricted=min(test['scores'],key=lambda s:s['MAE'])['method']
                winner=next(s for s in test['scores'] if s['method']==method)
                info=dict(country=co,indicator=code,last_source_year=max(values),horizon=horizon,
                          validated_length=test['validated_length'],match=test['match'],folds=test['folds'],
                          stability_fallback=method!=best_unrestricted)
                decisions.append(dict(**info,method=method,validation_MAE=winner['MAE']))
                scores.extend(dict(**info,**{k:v for k,v in s.items() if k!='folds'},selected=s['method']==method) for s in test['scores'])
                # Predict all horizons directly, never feed filled history back into a fit.
                pred=fit_predict(values,YEARS,method,code)
            else:
                method='derived'
                pred={y:derive(m['formula'],predictions[y]) for y in YEARS}
            for y,v in pred.items():
                predictions[y][code]=v
                rows.append(dict(country=co,indicator=code,year=y,value=v,original_value=None,
                    status='forecast' if v is not None else 'undefined_ratio',is_estimated=False,
                    is_forecast=v is not None,estimation_method=method,source_url=m['source_url']))
    return dict(years=list(YEARS),cutoff=CUTOFF,panel=rows,decisions=decisions,scores=scores)

def extend(history,outlook):
    if max(history['years'])!=outlook['cutoff']: raise ValueError('Historical cutoff mismatch')
    return dict(history,panel=history['panel']+history.get('published_after_cutoff',[])+outlook['panel'],years=history['years']+outlook['years'],
                forecast_years=outlook['years'])
