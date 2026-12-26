"""Server-owned timed quiz. Client sends one option index per numbered turn."""
import os
import random
import secrets
import sqlite3
import time
import unicodedata
from contextlib import closing
from pathlib import Path
from quiz_questions import BANK, QUESTION_YEARS

LIMIT = 60.0
PAUSE = 0.4
COUNT = len(BANK)
RNG = random.SystemRandom()


def player_name(raw):
    if not isinstance(raw, str) or len(raw)>100:
        return ''
    text = ' '.join(unicodedata.normalize('NFKC',raw).strip().lstrip('@').split())
    if not (1 <= len(text) <= 20 and any(c.isalnum() for c in text)):
        return ''
    return text if all(c.isalnum() or c in ' ._-\u200c' for c in text) else ''


def identity(name):
    return name.casefold().replace('ي','ی').replace('ك','ک').replace('\u200c','')


def database():
    base = Path(__file__).resolve().parents[1]
    folder = base/'outputs'/'game_state'
    return Path(os.getenv('INNOVATION_QUIZ_DB',str(folder/'scores.sqlite3')))


def standings(result=None, path=None, *, save=True):
    """Atomic best per handle. A tie favours fewer errors, then time to last point."""
    path = path or database()
    if not result and not path.exists():
        return [], None
    path.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path,timeout=4)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS best (
          handle TEXT PRIMARY KEY, name TEXT NOT NULL, score INTEGER NOT NULL,
          errors INTEGER NOT NULL, ms INTEGER NOT NULL, combo INTEGER NOT NULL,
          stamp INTEGER NOT NULL)""")
        db.execute("CREATE INDEX IF NOT EXISTS top_scores ON best(score DESC,errors,ms,stamp,handle)")
        if result and save:
            db.execute("""INSERT INTO best VALUES(?,?,?,?,?,?,?)
             ON CONFLICT(handle) DO UPDATE SET name=excluded.name, score=excluded.score,
              errors=excluded.errors, ms=excluded.ms, combo=excluded.combo, stamp=excluded.stamp
             WHERE (-excluded.score,excluded.errors,excluded.ms) < (-best.score,best.errors,best.ms)""",
             (identity(result['name']),result['name'],result['score'],result['errors'],
              result['ms'],result['combo'],time.time_ns()))
        rows = db.execute("SELECT handle,name,score,errors,ms,combo FROM best ORDER BY score DESC,errors,ms,stamp,handle LIMIT 20").fetchall()
        rank = None
        if result:
            rank = db.execute("""SELECT 1+count(*) FROM best AS a, best AS b WHERE b.handle=?
             AND (-a.score,a.errors,a.ms,a.stamp,a.handle)<(-b.score,b.errors,b.ms,b.stamp,b.handle)""",
             (identity(result['name']),)).fetchone()[0]
        return [dict(name=n,score=s,errors=e,ms=t,combo=k) for _,n,s,e,t,k in rows],rank


def start(name,previous=None,now=None):
    name=player_name(name)
    if not name:
        raise ValueError('name')
    order=list(range(COUNT))
    while True:
        RNG.shuffle(order)
        if not previous or all(a!=b for a,b in zip(order,previous)):break
    return dict(id=secrets.token_hex(12),name=name,order=order,
                options=[RNG.sample(range(4),4) for _ in order],picks=[],
                origin=time.monotonic() if now is None else now,score=0,streak=0,combo=0,
                last=0,done=False,delay=0)


def elapsed(game,now):
    return max(0,max(now,game.get('ready',now))-game['origin']-game['delay'])


def advance(g,event,now=None):
    """Only accept answers for the current round, before its deadline."""
    now = time.monotonic() if now is None else now
    turn=len(g['picks'])
    if g['done'] or event.get('id')!=g['id'] or event.get('turn')!=turn:return None
    used=elapsed(g,now)
    if used>=LIMIT:
        g['done']=True
        return {'timeout':True}
    if event.get('kind')!='pick':return None
    pick=event.get('choice')
    if type(pick)!=int or not 0<=pick<4 or now<g.get('ready',g['origin']):return None
    answer=g['options'][turn].index(0)
    g['picks'].append(pick)
    if pick==answer:
        g['score']+=1
        g['streak']+=1
        g['combo']=max(g['combo'],g['streak'])
        g['last']=round(used*1000)
    else:
        g['streak']=0
    g['done']=turn+1==COUNT
    if not g['done']:
        g['ready']=now+PAUSE
        g['delay']+=PAUSE
    return dict(correct=answer,choice=pick,turn=turn)


def summary(g):
    return dict(name=g['name'],score=g['score'],errors=len(g['picks'])-g['score'],
                ms=g['last'] if g['score'] else int(LIMIT*1000),combo=g['combo'])


def snapshot(g,lang,now=None):
    """No unrevealed answers are sent during play."""
    language=int(lang=='en')
    turn=len(g['picks'])
    out=dict(id=g['id'],turn=turn,score=g['score'],streak=g['streak'],name=g['name'])
    if g['done']:
        review=[]
        for i,k in enumerate(g['order']):
            prompt,*answers=BANK[k][language]
            if k in QUESTION_YEARS:
                prompt = f"{QUESTION_YEARS[k][language]} · {prompt}"
            choice=answers[g['options'][i][g['picks'][i]]] if i<turn else None
            review.append([prompt,choice,answers[0]])
        out.update(view='result',review=review,**summary(g))
    else:
        k=g['order'][turn]
        prompt,*answers=BANK[k][language]
        t=time.monotonic() if now is None else now
        out.update(view='play',topic=int(k>=10),text=prompt,
                   year=QUESTION_YEARS[k][language] if k in QUESTION_YEARS else None,
                   options=[answers[j] for j in g['options'][turn]],
                   remaining=max(0,LIMIT-elapsed(g,t)),wait=max(0,g.get('ready',t)-t))
    return out
