"""Policy options grounded in a common, fixed baseline, independent of filters."""
from engine import index
from outlook import coverage
from i18n import L,country
from presentation import data_url

def flag(co):
    return '<img alt="" src="'+data_url('ir.svg' if co=='IRN' else 'eg.svg')+'">'+country(co)

def coverage_cards(source):
    cards=[]
    for co,(n,total) in coverage(source).items():
        cards.append(f'<div class="cover-stat">{flag(co)}<b><bdi>{100*n/total:.2f}%</bdi></b><small>'+L(f'{n} مقدار از {total} مقدار',f'{n} of {total} values')+'</small></div>')
    return '<div class="coverage-grid">'+''.join(cards)+'</div>'

# All quantities below use the same rows and status flags as the annual comparison.
def _year(year):
    return L(str(year).translate(str.maketrans("0123456789","۰۱۲۳۴۵۶۷۸۹")), str(year))


def _number(value, digits=1):
    text = f'{value:,.{digits}f}'
    return L(text.translate(str.maketrans('0123456789,.','۰۱۲۳۴۵۶۷۸۹٬٫')), text)


def _published(row):
    return row['value'] is not None and not row.get('is_estimated') and not row.get('is_forecast')


def _comparison_year(ix, years):
    return max(y for y in years if all(
        _published(ix[co, code, y])
        for co in ('IRN', 'EGY') for code in ('PATENTS_PM', 'TX.VAL.TECH.CD')
    ))


def _chart(ix, co, code, title, digits=1, scale=None):
    rows = [ix[co, code, y] for y in (2024, 2025, 2026, 2027)]
    peak = scale or max(r['value'] for r in rows) or 1
    cells = []
    for r in rows:
        if r.get('is_forecast'):
            status, label = 'forecast', L('پیش‌بینی', 'Forecast')
        elif r.get('is_estimated'):
            status, label = 'estimated', L('تخمین', 'Estimate')
        elif r.get('status') == 'derived':
            status, label = 'reported', L('محاسبه از دادهٔ منبع', 'Calculated from source data')
        else:
            status, label = 'reported', L('دادهٔ منبع', 'Source value')
        y, v = r['year'], r['value']
        cells.append(
            f'<div class="policy-point" data-year="{y}" title="{label}">'
            f'<bdi class="{status}">{_number(v, digits)}</bdi>'
            f'<i aria-hidden="true"><em style="height:{100*v/peak:.3f}%"></em></i>'
            f'<bdi>{_year(y)}</bdi>'
            f'<span class="policy-sr">{label}</span></div>')
    return (f'<div class="policy-chart {co}" data-indicator="{code}">'
            f'<div class="policy-caption">{title}</div><div class="policy-bars">'
            + ''.join(cells) + '</div></div>')


def roadmap(data):
    ix = index(data)
    year = _comparison_year(ix, [y for y in data['years'] if y not in data.get('forecast_years',[])])
    def v(co, code, y):
        return ix[co,code,y]['value']
    def n(co, code, y, digits=0):
        return _number(v(co,code,y), digits)
    ip, ep = (v(co,'PATENTS_PM',year) for co in ('IRN','EGY'))
    ie, ee = (v(co,'TX.VAL.TECH.CD',year)/1e6 for co in ('IRN','EGY'))
    yr = _year(year)
    intro = L(
        f'در {yr}، آخرین سالی که برای هر دو شاخص در هر دو کشور دادهٔ منبع داریم، تعداد درخواست‌های ثبت اختراع مقیمان به‌ازای هر میلیون نفر در ایران <b>{_number(ip/ep)} برابر</b> مصر بود. در همان سال، ارزش صادرات فناوری پیشرفتهٔ مصر <b>{_number(ee/ie)} برابر</b> ایران بود.',
        f'In {year}, the latest year with published inputs for both indicators in both countries, Iran had <b>{_number(ip/ep)} times</b> as many resident patent applications per million people as Egypt. Egypt exported <b>{_number(ee/ie)} times</b> as much high-tech merchandise by value as Iran.')
    detail = L(
        f'درخواست مقیمان به‌ازای هر میلیون نفر در ایران {_number(ip)} و در مصر {_number(ep)} بود. صادرات فناوری پیشرفته به‌ترتیب {_number(ie)} و {_number(ee)} میلیون دلار جاری بود.',
        f'Resident applications per million people were {_number(ip)} in Iran and {_number(ep)} in Egypt. High-tech exports totaled USD {_number(ie)} million and USD {_number(ee)} million, respectively, at current prices.')
    lead = ('<div class="road-stage policy-intro"><strong>'
            + L('دو کشور، دو اولویت متفاوت', 'Two countries, two priorities')
            + '</strong>' + intro + '<small>' + detail + '</small></div>')

    def card(co, title, chart, reason, action, measure):
        return ('<div class="road-card"><div class="road-tag">'+flag(co)+'</div><strong>'+title+'</strong>'
                +chart+'<div class="policy-why">'+reason+'</div><div class="policy-action"><b>'
                +L('اقدام پیشنهادی', 'Proposed action')+'</b> '+action+'</div><small><b>'
                +L('معیار ارزیابی', 'How to evaluate')+'</b> '+measure+'</small></div>')

    iran = card('IRN', L('از نمونهٔ پژوهشی تا اولین سفارش صنعتی', 'Connect research projects to a first buyer'),
        _chart(ix,'IRN','PATENTS_PM',L('درخواست پتنت مقیمان به‌ازای هر میلیون نفر', 'Resident patent applications per million people')),
        L(f'تعداد درخواست‌های مقیمان از {n("IRN","IP.PAT.RESD",2024)} در ۲۰۲۴ به {n("IRN","IP.PAT.RESD",2025)} در ۲۰۲۵ رسید. مدل برای ۲۰۲۶ و ۲۰۲۷ کاهش درخواست به‌ازای هر میلیون نفر را پیش‌بینی می‌کند. با توجه به فاصلهٔ صادراتی در {yr}، پیشنهاد می‌شود علاوه بر شمار درخواست‌ها، رسیدن اختراع به اولین فروش را هم بسنجیم.',
          f'Resident filings rose from {n("IRN","IP.PAT.RESD",2024)} in 2024 to {n("IRN","IP.PAT.RESD",2025)} in 2025. The model projects fewer filings per person over the next two years. The {year} export gap makes it worth testing which inventions attract buyers.'),
        L('دانشگاه و یک خریدار صنعتی پیش از ساخت نمونه، معیار پذیرش محصول را ثبت کنند. پرداخت مرحلهٔ دوم به تأیید نمونه توسط خریدار وابسته باشد.',
          'Have a university and an industrial buyer agree on acceptance criteria before prototyping. Release the second payment when the buyer accepts the prototype.'),
        L('پس از ۱۲ ماه، سهم نمونه‌های دارای قرارداد فروش یا مجوز بهره‌برداری را با طرح‌های مشابه خارج از برنامه مقایسه کنید.',
          'After 12 months, compare the share of prototypes securing a sale or licence with similar projects outside the programme.'))

    egypt = card('EGY', L('مشارکت تأمین‌کنندگان مصری در طراحی محصول', 'Involve Egyptian suppliers in product design'),
        _chart(ix,'EGY','PATENT_NR_R',L('درخواست‌های پتنت غیرمقیمان به‌ازای هر درخواست مقیمان', 'Nonresident applications per resident application'),2),
        L(f'در ۲۰۲۵ غیرمقیمان {n("EGY","IP.PAT.NRES",2025)} و مقیمان مصر {n("EGY","IP.PAT.RESD",2025)} درخواست ثبت کردند. مدل برای ۲۰۲۷ حدود <bdi class="forecast">{n("EGY","IP.PAT.NRES",2027)}</bdi> درخواست غیرمقیم و <bdi class="forecast">{n("EGY","IP.PAT.RESD",2027)}</bdi> درخواست مقیم پیش‌بینی می‌کند. افزایش نسبت عمدتاً از افت درخواست‌های مقیمان می‌آید. سهم طراحان داخلی در صادرات را باید جداگانه سنجید.',
          f'In 2025, nonresidents filed {n("EGY","IP.PAT.NRES",2025)} applications in Egypt and residents filed {n("EGY","IP.PAT.RESD",2025)}. The 2027 forecast is about <bdi class="forecast">{n("EGY","IP.PAT.NRES",2027)}</bdi> nonresident and <bdi class="forecast">{n("EGY","IP.PAT.RESD",2027)}</bdi> resident filings. The rising ratio mainly reflects fewer projected resident filings. Local design contributions to exports need separate measurement.'),
        L('یک صادرکننده و یک تأمین‌کنندهٔ مصری برای بازطراحی یک قطعه قرارداد ببندند. پیش از شروع، سهم هر طرف از حقوق طرح و تعهد خرید در صورت قبولی آزمون را مشخص کنند.',
          'Pilot a component redesign with an exporter and a local supplier. Agree on design rights and a purchase commitment conditional on passing the product test.'),
        L('پس از ۱۲ ماه، سهم طرح‌هایی را بسنجید که هم برای شریک مصری حق بهره‌برداری و هم سفارش خرید ایجاد کرده‌اند.',
          'After 12 months, measure the share of projects that give the Egyptian partner both a licence and a purchase order.'))

    youth = 'SL.UEM.NEET.ZS'
    scale = max(v(co,youth,y) for co in ('IRN','EGY') for y in (2024,2025,2026,2027))
    jobs = ''.join(_chart(ix, co, youth, country(co), 2, scale=scale) for co in ('IRN','EGY'))
    common = ('<div class="road-stage"><strong>'
        + L('ورود جوانان به بازار کار در ایران، مصر و اقتصادهای مشابه', 'Helping young people enter work in comparable economies')
        + '</strong><div class="policy-caption">'
        + L('درصد جوانانی که نه شاغل‌اند، نه تحصیل می‌کنند و نه آموزش مهارتی می‌بینند',
            'Share of young people outside employment, education or training (%)')
        + '</div><div class="road-grid">'+jobs+'</div>'
        + L('در ۲۰۲۴، آخرین سال دارای دادهٔ منبع برای هر دو کشور، نزدیک به یک‌چهارم جوانان هر کشور در این گروه بودند. مدل تا ۲۰۲۷ برای ایران کاهش و برای مصر تغییر اندکی نسبت به تخمین ۲۰۲۵ نشان می‌دهد.',
            'In 2024, the latest published year for both countries, nearly a quarter of young people in each were in this group. Relative to the 2025 estimate, the model projects a decline in Iran and little change in Egypt by 2027.')
        + '<div class="policy-action"><b>'+L('شرط اجرای طرح', 'When to pilot')+'</b> '
        + L('در مناطقی با سهم بالا، ابتدا مهارت‌های موردنیاز فرصت‌های شغلی خالی را بررسی کنید. اگر کمبود مهارت مانع استخدام بود، با همان کارفرمایان دورهٔ کارآموزی باحقوق برگزار کنید.',
            'In areas with a high share, first check the skills required for local vacancies. Where employers identify a skills gap, pilot paid placements with those employers.')
        + '</div><small><b>'+L('معیار گسترش', 'When to expand')+'</b> '
        + L('شش ماه پس از پایان دوره، نرخ اشتغال مرتبط را با متقاضیان مشابه خارج از طرح مقایسه کنید. فقط در صورت بهبود این نرخ و قابل‌قبول بودن هزینهٔ هر شغل اضافه، طرح را گسترش دهید.',
            'Six months after training, compare employment in related jobs with similar nonparticipants. Expand only if placement improves at an acceptable cost per additional job.')
        + '</small></div>')
    return (_STYLE+'<div class="policy-view">'+lead+'<div class="road-grid">'+iran+egypt+'</div>'+common+
            '<div class="policy-note">'+L('پیش‌بینی‌ها ادامهٔ روند شاخص‌ها را نشان می‌دهند. اثر پیشنهادها باید با معیارهای بالا جداگانه سنجیده شود.',
            'Forecasts describe the projected paths of the indicators. The proposed measures require a separate evaluation of policy effects.')+'</div></div>')


_STYLE = """<style>
.policy-view{direction:var(--reading);text-align:var(--align);font-variant-numeric:tabular-nums}
.policy-view .policy-intro{margin:0 0 12px}
.policy-view .policy-intro strong{margin-top:0}
.policy-view .road-card{min-width:0;display:flex;flex-direction:column}
.policy-view .road-card small{margin-top:auto}
.policy-view .road-card .policy-action{margin-bottom:14px}
.policy-view .policy-action{margin-top:10px}
.policy-view .policy-action b,.policy-view small b{color:var(--accent);margin-inline-end:5px}
.policy-caption,.policy-note{color:var(--muted);font-size:12px;line-height:1.85}
.policy-note{margin-top:13px}
.policy-chart{margin:8px 0 14px;min-width:0;--ink:#249aca}
.policy-chart.EGY{--ink:#d39a3c}
.policy-view .road-card .policy-caption{min-height:44px}
.policy-bars{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));direction:ltr;gap:6px;align-items:end}
.policy-point{display:grid;justify-items:center;gap:4px;position:relative;font-size:12px;line-height:1.5;color:var(--muted)}
.policy-point bdi:first-child{color:var(--text);font-size:14px;font-weight:700}
.policy-point bdi.estimated{color:var(--red)!important}
.policy-point i{height:56px;width:100%;display:flex;align-items:end;justify-content:center;border-bottom:1px solid var(--line)}
.policy-point em{display:block;width:52%;max-width:38px;border-radius:4px 4px 0 0;background:var(--ink)}
.policy-point .forecast~i em{background:var(--future)}
.policy-point .estimated~i em{background:var(--red)}
.policy-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.policy-view .road-stage .policy-chart .policy-caption{font-weight:bold;color:var(--text);margin-bottom:6px}
@media(max-width:800px){.policy-view .road-card .policy-caption{min-height:0;margin-bottom:8px}.policy-view .road-stage .road-grid{gap:0}}
@media(max-width:390px){.policy-point bdi:first-child{font-size:12px}.policy-bars{gap:2px}}
</style>"""
