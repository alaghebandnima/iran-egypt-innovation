"""Responsive navigation for the dashboard's native, accessible tabs."""
import streamlit as st
from i18n import L

def sections():
    entries=[
        ('monitoring','مقایسهٔ شاخص‌ها','Compare indicators','مقایسه','Compare'),
        ('route','پیشنهاد برای کشورها','Country recommendations','پیشنهادها','Roadmap'),
        ('experiment','آزمایش تخمین','Estimation experiment','آزمایش','Test'),
        ('forum','دستیار تحلیل','Analysis assistant','دستیار','Assistant'),
        ('menu_book','متودولوژی تخمین','Estimation methodology','روش تخمین','Method'),
        ('sports_esports','بازی','Game','بازی','Game'),
        ('groups','درباره ما','About us','درباره ما','About')]
    labels=[':material/'+icon+': '+L(fa,en) for icon,fa,en,*_ in entries]
    styles=''.join('.stTabs [role=tab]:nth-child(%s) p::after{content:"%s"}'%(i,L(fa,en)) for i,(*_,fa,en) in enumerate(entries,1))
    st.html('<style>'+CSS+'@media(max-width:1100px){'+styles+'}</style>')
    # Keep focus on the active tab and return to the beginning of a new section.
    st.html("""<script>
    (() => {
      const main=document.querySelector('[data-testid="stMain"]');
      if(!main || main.dataset.railBound) return;
      main.dataset.railBound='1';
      main.addEventListener('click',e=>{
        if(e.target.closest('.stTabs [role="tab"]')) main.scrollTop=0;
      },true);
      main.addEventListener('keydown',e=>{
        const tab=e.target.closest('.stTabs [role="tab"]');
        if(!tab || !['ArrowUp','ArrowDown'].includes(e.key)) return;
        e.preventDefault();
        const tabs=[...tab.parentElement.querySelectorAll('[role=tab]')];
        const target=tabs[(tabs.indexOf(tab)+(e.key==='ArrowDown'?1:-1)+tabs.length)%tabs.length];
        target.focus();target.click();
      },true);
    })()</script>""",unsafe_allow_javascript=True)
    return st.tabs(labels,key='sections')

CSS="""
:root{--rail:166px;--gutter:24px;--future:var(--green)}
.stTabs>div:has(>[role=tablist]){display:flex!important;flex-direction:row-reverse!important;direction:ltr;align-items:flex-start!important;gap:var(--gutter);width:100%;min-width:0}
[data-testid=stAppViewContainer]{flex-direction:row-reverse!important}
[data-testid=stSidebar],[data-testid=stSidebar][data-collapsed="false"]{right:0!important;left:auto!important;border-right:0!important;border-left:1px solid var(--line)!important}
[data-testid=stSidebarCollapsedControl],[data-testid=stExpandSidebarButton]{right:16px!important;left:auto!important}
.road-stage strong.forecast{display:inline-block;padding:0 8px;border-radius:7px}
.stTabs [role=tabpanel]{text-align:start!important;min-width:0!important;flex:1 1 0!important;width:0!important;padding:0!important;direction:var(--reading)!important}
.stTabs [role=tablist]{position:sticky!important;top:66px;display:flex!important;flex-direction:column!important;flex:0 0 var(--rail)!important;width:var(--rail)!important;max-height:calc(100dvh - 78px);overflow:auto!important;scrollbar-width:thin;align-items:stretch!important;gap:5px!important;padding:7px!important;border-radius:20px!important;background:color-mix(in srgb,var(--panel) 95%,transparent)!important;backdrop-filter:blur(16px);border:1px solid var(--line)!important;box-shadow:0 14px 36px #07162517;z-index:5}
.stTabs [role=tab]{direction:var(--reading);flex:0 0 auto!important;min-height:56px!important;padding:10px 9px!important;height:auto!important;white-space:normal!important;border-radius:13px!important;border:1px solid transparent!important;justify-content:flex-start!important;color:var(--muted)!important;background:none!important}
.stTabs [role=tab] p{font-size:12px!important;font-weight:600;display:flex!important;gap:9px;align-items:center;line-height:1.55!important;color:inherit!important;white-space:normal!important;margin:0!important}
.stTabs [role=tab] [data-testid=stMarkdownContainer]{color:inherit!important}
.stTabs [role=tab] span{font-size:21px!important;flex-shrink:0}
.stTabs [role=tab] .react-aria-SelectionIndicator{display:none!important}
.stTabs [role=tab]:hover{background:var(--panel2)!important;color:var(--text)!important}
.stTabs [role=tab][aria-selected=true]{color:var(--accent)!important;background:color-mix(in srgb,var(--accent) 15%,var(--panel))!important;border-color:color-mix(in srgb,var(--accent) 34%,transparent)!important;box-shadow:inset -3px 0 var(--accent)}
.stTabs [role=tab]:focus-visible{outline:2px solid var(--accent)!important}
[data-testid=stMainBlockContainer]{padding-inline:clamp(16px,2.1vw,36px)!important;padding-top:20px!important}
.st-key-topbar{min-height:102px!important;height:102px!important}
[data-testid=stMainBlockContainer]>[data-testid=stVerticalBlock]{gap:6px!important}
.metrics-grid .kpi{direction:var(--reading);text-align:start}
.st-key-topbar+div:empty{display:none}
.forecast,.forecast bdi{color:var(--future)!important;font-weight:700!important}

span.forecast,b.forecast,.kpi .forecast{border-radius:6px;padding:1px 6px;display:inline-block}
.period-note{font-size:13px;line-height:2;color:var(--muted)}
.status-key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12px;line-height:1.9;align-items:center;margin:8px 0 4px}
.status-key .estimated:before,.status-key .forecast:before{content:'●';padding-inline-end:6px}
.hero-lead,.country-row,.eyebrow{margin:0!important}
.metrics-grid,.coverage-grid,.road-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.metrics-grid{grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.metrics-grid .kpi{padding:12px;margin:0;min-height:0}
.metrics-grid .value{font-size:clamp(14px,1.35vw,22px);max-width:100%;overflow-wrap:anywhere;line-height:1.45}
.cover-stat,.road-card,.road-stage{border:1px solid var(--line);border-radius:17px;background:var(--panel);padding:20px;line-height:1.95}
.cover-stat,.cover-stat b,.cover-stat small{text-align:center!important}.cover-stat b{font-size:clamp(26px,3vw,42px);display:block;text-align:start;direction:ltr;line-height:1.5}
.cover-stat small,.road-card small,.road-stage small{color:var(--muted);font-size:12px;display:block}
.cover-stat img,.road-card img{width:26px;height:17px;object-fit:cover;vertical-align:middle;border-radius:3px;margin-inline-end:8px}
.road-card,.road-stage{font-size:14px}
.road-card,.road-stage,.mini-chart,.period-note,.eyebrow,.hero-lead,.road-card strong,.road-tag,.status-key,.road-card small,.road-stage small{direction:var(--reading)!important;text-align:var(--align)!important}
.metrics-grid .kpi{text-align:var(--align)!important}
.metrics-grid{margin-bottom:10px}
.bar-line{text-align:center}
.road-card .forecast,.road-stage .forecast{padding-inline:5px;border-radius:6px}
[data-testid=stSliderTickBar]{direction:ltr!important}
.road-card strong,.road-stage strong{display:block;font-size:17px;margin:6px 0;color:var(--text)}
.road-card small,.road-stage small{margin-top:12px;border-top:1px solid var(--line);padding-top:10px}
.road-stage{background:var(--panel2);margin-top:12px}
.road-tag{color:var(--accent);font-weight:700}
.st-key-analytical_pdf_download button{background:var(--panel2)!important;border-color:var(--accent)!important}
@media(max-width:1250px){:root{--rail:150px;--gutter:14px}.metrics-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:1100px){
:root{--rail:76px;--gutter:12px}
.stTabs [role=tablist]{padding:4px!important;gap:3px!important;border-radius:16px!important}
.stTabs [role=tab]{padding:8px 1px!important;justify-content:center!important;min-height:58px!important}
.stTabs [role=tab] p{flex-direction:column;justify-content:center;gap:1px;font-size:0!important;text-align:center!important;line-height:1.25!important}
.stTabs [role=tab] p::after{font-size:11px!important;line-height:1.45;display:block}
.road-grid{grid-template-columns:1fr}
}
@media(max-width:800px){
:root{--rail:67px;--gutter:0px}
[data-testid=stMainBlockContainer]{padding:12px calc(var(--rail) + 15px) 12px 10px!important}
.stTabs [role=tablist]{position:fixed!important;top:68px;right:5px;max-height:calc(100dvh - 80px);box-shadow:0 6px 20px #0001}
.stTabs [role=tab] p::after{font-size:10px!important}
.stTabs [role=tab]{min-height:54px!important;padding:7px 0!important}
.stTabs [role=tabpanel]{width:100%!important}
.brand-mark{width:91px!important;height:68px!important}
.brand-mark img{width:91px!important;height:91px!important;transform:translateY(-8px)!important}
.st-key-theme_control{inset-inline-end:101px!important;inset-inline-start:auto!important;width:125px!important;padding:3px 7px!important;top:0!important}
.st-key-topbar{min-height:79px!important;height:79px!important}
.cover-stat,.road-card,.road-stage{padding:12px}
.cover-stat small{font-size:10px}.coverage-grid{gap:7px}
.metrics-grid .kpi{padding:9px}.metrics-grid .label{margin-bottom:5px}
h1{font-size:1.5rem!important}.hero-lead{font-size:12px}
.data-table td,.data-table th{padding:9px 10px}
}
@media(max-height:520px){.stTabs [role=tablist]{top:56px;max-height:calc(100dvh - 60px);gap:1px!important}.stTabs [role=tab]{padding:4px 1px!important;min-height:40px!important}.stTabs [role=tab] span{font-size:16px!important}}
"""
