import plotly.graph_objects as go
from engine import series
from i18n import L,country,method_name
from outlook import CUTOFF

def trend_figure(data,code,start,end,tokens,unit,world=False,events=True):
    fig=go.Figure()
    colors={'IRN':'#68c7ef','EGY':'#e8b264','WLD':'#9eacc0'}
    future=end>CUTOFF and code!='GII.RANK'
    for co in ['IRN','EGY']+(['WLD'] if world else []):
        rows=series(data,code,co,start,end)
        symbol={'IRN':'circle','EGY':'diamond','WLD':'square'}[co]
        label=L('برآورد سوئید','SWIID estimate') if code=='SWIID.GINI.DISP' else L('مقدار منبع','Source value')
        observed=[r['value'] if not (r.get('is_estimated') or r.get('is_forecast')) else None for r in rows]
        if any(v is not None for v in observed):
            fig.add_trace(go.Scatter(x=[r['year'] for r in rows],y=observed,name=country(co),
                mode='lines+markers',connectgaps=False,line=dict(color=colors[co],width=2.5),
                marker=dict(size=6,symbol=symbol),hovertemplate='%{x} · '+label+'<br>%{y:,.3f}<extra>%{fullData.name}</extra>'))
        for flag,color,kind,dash in [
            ('is_estimated',tokens['red'],L('تخمین','Estimate'),'dot'),
            ('is_forecast',tokens['green'],L('پیش‌بینی','Forecast'),'dash' if co=='IRN' else 'dashdot')]:
            points=[r for r in rows if r.get(flag) and r['value'] is not None]
            if not points: continue
            xs,ys=[],[]
            for a,b in zip(rows,rows[1:]):
                draw=b.get(flag) if flag=='is_forecast' else (a.get(flag) or b.get(flag)) and b['year']<=CUTOFF
                if draw and None not in [a['value'],b['value']]:
                    xs.extend([a['year'],b['year'],None]);ys.extend([a['value'],b['value'],None])
            if xs:
                fig.add_trace(go.Scatter(x=xs,y=ys,mode='lines',line=dict(color=color,width=2,dash=dash),
                    showlegend=False,hoverinfo='skip',name=kind))
            fig.add_trace(go.Scatter(x=[r['year'] for r in points],y=[r['value'] for r in points],
                name=country(co)+' · '+kind,mode='markers',
                marker=dict(color=color,size=9,symbol=symbol,line=dict(width=1,color='#194436' if flag=='is_forecast' else tokens['panel'])),
                customdata=[method_name(r.get('estimation_method','')) for r in points],
                hovertemplate='%{x} · '+kind+'<br>%{y:,.3f}<br>%{customdata}<extra>%{fullData.name}</extra>'))
    if events:
        for year in sorted(set(e['year'] for e in data['events'] if start<=e['year']<=end)):
            fig.add_vline(x=year,line_dash='dot',line_color=tokens['muted'],line_width=1,opacity=.38)
    years=list(range(start,end+1, 4 if end-start>=20 else 2 if end-start>=9 else 1))
    if future and start<=CUTOFF and CUTOFF not in years and end-CUTOFF==2:
        years=[y for y in years if y<=CUTOFF-2]+[CUTOFF]
    if years[-1]!=end:
        if end-years[-1]==1 and len(years)>1:years.pop()
        years.append(end)
    def tick(y):return str(y)
    fig.update_layout(template='plotly_dark' if tokens['mode']=='dark' else 'plotly_white',
        height=445,margin=dict(l=12,r=22,t=20,b=22),font=dict(family='Vazirmatn',size=11,color=tokens['text']),
        legend=dict(orientation='h',y=-.16,x=.5,xanchor='center',yanchor='top',font=dict(size=11)),
        xaxis=dict(range=[start-.35,end+.35],tickmode='array',tickvals=years,ticktext=[tick(y) for y in years],gridcolor=tokens['grid'],zerolinecolor=tokens['line']),
        yaxis=dict(gridcolor=tokens['grid'],zerolinecolor=tokens['line'],automargin=True),
        paper_bgcolor=tokens['panel'],plot_bgcolor=tokens['panel'],hovermode='x unified',
        hoverlabel=dict(bgcolor=tokens['panel2'],font=dict(color=tokens['text'],family='Vazirmatn')))
    if code=='GII.RANK':fig.update_yaxes(autorange='reversed')
    return fig