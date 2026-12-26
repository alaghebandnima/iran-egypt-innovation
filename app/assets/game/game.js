const glyphs = {
 sound:'<path d="M11 4 5 9H2v6h3l6 5zM15 8q4 4 0 8m3-11q7 7 0 14"/>',
 mute:'<path d="M11 4 5 9H2v6h3l6 5zM16 9l6 6m0-6-6 6"/>',
 trophy:'<path d="M6 3h12v5c0 10-12 10-12 0zM6 5H2q0 7 5 7m11-7h4q0 7-5 7m-5 4v5m-5 0h10"/>',
 user:'<circle cx="12" cy="7" r="4"/><path d="M4 21a8 7 0 0 1 16 0"/>',
 play:'<path fill="currentColor" d="M6 4v16l13-8z"/>',
 clock:'<circle cx="12" cy="13" r="9"/><path d="M12 8v5l3 2M10 1h4"/>',
 cards:'<path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z"/>',
 fire:'<path d="M12 2c1 6-7 7-7 13a7 7 0 0 0 14 0c0-2-1-5-3-7 0 3-2 4-2 4 2-5 0-8-2-10Z"/>',
 exit:'<path d="M5 5l14 14M19 5 5 19"/>',yes:'<path d="m4 12 5 5L20 6"/>',
 book:'<path d="M5 3h14v18H5zM9 8h6m-6 5h4"/>',
 replay:'<path d="M4 4v6h6M4 10a8 8 0 1 1 1 7"/>',
};
const icon=k=>'<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+glyphs[k]+'</svg>';
const esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));

function create(root,dialog) {
 let data,g,notify,fa,muted=false,audio,frame,timer,watch,deadline,nextTick,locked=false,screen='',serial=-1;
 const L=(a,b)=>fa?a:b;
 const n=v=>fa?String(v).replace(/\d/g,d=>'۰۱۲۳۴۵۶۷۸۹'[d]):String(v);
 const $=s=>dialog.querySelector(s);
 const button=(act,txt,ic,cls='secondary')=>`<button type="button" class="${cls}" data-act="${act}">${icon(ic)}${txt}</button>`;
 const tiny=(act,txt,ic)=>`<button type="button" class="tiny" title="${txt}" aria-label="${txt}" data-act="${act}">${icon(ic)}</button>`;
 const volume=()=>tiny('sound',muted?L('وصل صدا','Unmute'):L('قطع صدا','Mute'),muted?'mute':'sound');
 const close=()=>tiny('close',L('بستن','Close'),'exit');
 const msg=()=>data.error==='storage'?L('ثبت یا دریافت رکورد ممکن نشد. دوباره تلاش کن.','Scores unavailable. Please retry.'):data.error==='name'?L('یک نام معتبر با حروف یا اعداد وارد کن.','Use a name with letters or numbers.'):'';
 function send(kind,fields={}) {
   if(locked)return;
   locked=true;
   notify('move',{kind,id:g?.id||'',turn:g?.turn??0,...fields});
   clearTimeout(watch);
   watch=setTimeout(()=>{
     locked=false;
     const target=dialog.open?dialog:root;
     const message=target.querySelector('.notice');
     if(screen==='play' && performance.now()>=deadline)frame=requestAnimationFrame(tick);
     if(message)message.textContent=L('اتصال کند است. دوباره امتحان کن.','Connection is slow. Please retry.');
   },6000);
 }
 function soundOn(){
   if(muted)return;
   try{audio??=new (window.AudioContext||window.webkitAudioContext)();if(audio.state!=='running')audio.resume().catch(()=>{});}catch{}
 }
 function tone(hz,len=.08,wait=0,level=.07,type='sine'){
   if(!audio||muted||audio.state!=='running')return;
   const o=audio.createOscillator(),v=audio.createGain(),t=audio.currentTime+wait;
   o.type=type;o.frequency.value=hz;o.connect(v);v.connect(audio.destination);
   // Keep the attack audible on phone speakers, with headroom for overlapping notes.
   const peak=Math.min(.40,level*3.6);
   v.gain.setValueAtTime(.0001,t);v.gain.exponentialRampToValueAtTime(peak,t+.008);
   v.gain.setValueAtTime(peak,t+.024);
   v.gain.exponentialRampToValueAtTime(.0001,t+len);
   o.start(t);o.stop(t+len+.01);
 }
 function lobby(){
   const name=root.querySelector('input')?.value||'';
   root.innerHTML=`<section class="lobby">
     <div class="art">${data.art}</div>
     <div class="entry">
       <div class="eyebrow"><i></i>${L('ایران × مصر','IRAN × EGYPT')}</div>
       <h2>${L('نبرد <em>نوآوری</em>','Innovation <em>Battle</em>')}</h2>
       <div class="rules"><span>${icon('cards')}${L('۲۰ سؤال چهارگزینه‌ای','20 questions')}</span><span>${icon('clock')}${L('۶۰ ثانیه','60 seconds')}</span></div>
       <p>${L('هر جواب درست یک امتیاز دارد. از سومین جواب درستِ پیاپی، زنجیره‌ات شعله‌ور می‌شود!','Each correct answer earns one point. Get three in a row to ignite your streak!')}</p>
       <form><label for="handle">${L('نام یا هندل بازیکن','Player name or handle')}</label>
       <div class="field">${icon('user')}<input id="handle" dir="auto" autocomplete="off" spellcheck="false" maxlength="20" required placeholder="${L('مثلاً نیما یا ‎@Nima','e.g. Maya or @Maya')}" value="${esc(name)}"></div>
       <div class="notice" role="status">${msg()}</div>
       <button class="primary" type="submit">${icon('play')}${L('شروع بازی','Start game')}</button>
       <div class="actions">${button('board',L('جدول ۲۰ نفر برتر','Top 20 players'),'trophy')}${volume()}</div>
       </form>
     </div></section>`;
 }
 function show(html,cls){
   dialog.className=cls;
   dialog.innerHTML=html;
   if(!dialog.open)dialog.showModal();
   dialog.scrollTop=0;dialog.focus({preventScroll:true});
 }
 function tick(){
   if(!dialog.isConnected||!dialog.open||screen!=='play')return;
   const left=Math.max(0,(deadline-performance.now())/1000);
   const dial=$('.dial');
   dial.querySelector('b').textContent=n(Math.ceil(left));
   dial.style.setProperty('--arc',String(1-left/data.limit));
   dial.classList.toggle('warn',left<=30);dial.classList.toggle('danger',left<=10);
   if(left<=0){if(!locked){send('end');return;}frame=requestAnimationFrame(tick);return;}
   if(left<=nextTick){
     tone(left<=10?1020:left<=30?820:620,.085,0,left<=10?.085:.045);
     nextTick=left-(left<=10?.18+.043*left:left<=30?.6+(left-10)*.042:1.55+(left-30)*.055);
   }
   frame=requestAnimationFrame(tick);
 }
 function play(){
   screen='play';locked=false;
   const steps=Array.from({length:20},(_,i)=>'<i class="'+(i<g.turn?'passed':i===g.turn?'now':'')+'"></i>').join('');
   show(`<section class="round">
      <header><div>${close()}${volume()}</div><strong>${L('نبرد نوآوری','Innovation Battle')}</strong><bdi>${esc(g.name)}</bdi></header>
      <div class="steps" aria-hidden="true">${steps}</div>
      <div class="status">
        <div class="points">${icon('trophy')}<b>${n(g.score)}</b><small>${L('امتیاز','Score')}</small></div>
        <div class="dial"><svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="54"/><circle class="arc" cx="60" cy="60" r="54" pathLength="1"/></svg><b>${n(Math.ceil(g.remaining))}</b><small>${L('ثانیه','seconds')}</small></div>
        <div class="chain ${g.streak>=3?'lit':''}">${icon('fire')}<b>${n(g.streak)}</b><small>${L('درست پیاپی','Streak')}</small></div>
      </div>
      <div class="category">${g.topic?L('تحلیل داده','Applied'):L('مفاهیم نوآوری','Concepts')} · ${L('سؤال ','Question ')}${n(g.turn+1)}${L(' از ۲۰',' of 20')}${g.year?'<small class="question-year">'+esc(g.year)+'</small>':''}</div>
      <h3 id="prompt" aria-live="polite">${esc(g.text)}</h3>
      <div class="choices">${g.options.map((opt,i)=>`<button class="choice" data-choice="${i}"><span>${fa?['الف','ب','ج','د'][i]:'ABCD'[i]}</span><b>${esc(opt)}</b></button>`).join('')}</div>
      <div class="notice" role="status"></div>
    </section>`,'inplay');
   deadline=performance.now()+g.remaining*1000;
   tick();
 }
 function burst(count,combo=false) {
   const box=document.createElement('div');
   box.className=combo?'burst sparks':'burst';
   if(combo)box.innerHTML='<strong>'+icon('fire')+n(g.streak)+L(' پیاپی!',' in a row!')+'</strong>';
   for(let i=0;i<count;i++){
     const piece=document.createElement('i');
     piece.style.cssText='--x:'+Math.random()*100+'%;--spin:'+Math.random()*720+'deg;--delay:'+Math.random()*.25+'s;--h:'+Math.random()*360;
     box.append(piece);
   }
   dialog.append(box);
   setTimeout(()=>box.remove(),2000);
 }
 function feedback(f){
   const cards=dialog.querySelectorAll('.choice');
   const ok=f.choice===f.correct;
   cards.forEach((card,i)=>{
     card.disabled=true;
     if(i===f.correct||i===f.choice){
       card.classList.add(i===f.correct?'right':'wrong');
       card.querySelector('span').innerHTML=icon(i===f.correct?'yes':'exit');
     }
   });
   $('.points b').textContent=n(g.score);$('.chain b').textContent=n(g.streak);
   $('.chain').classList.toggle('lit',g.streak>=3);
   if(ok){
     tone(600);tone(880,.14,.065);
     if(g.streak>=3){
       const level=Math.min(8,g.streak-3);
       burst(14+level*5,true);tone(1080+level*70,.18,.13);tone(1350+level*80,.12,.19);
     }
   }else{tone(165,.14,0,.11,'triangle');tone(112,.18,.07,.1,'triangle');}
 }
 function result(celebrate=false){
   screen='result';
   const tier=[20,18,15,10,5,0].findIndex(x=>g.score>=x);
   const title=L(['فرمانروای نوآوری','نابغهٔ نوآوری','مدیر نوآوری','تحلیلگر فناوری','پژوهشگر','نوآموز'],['Innovation champion','Innovation genius','Innovation manager','Technology analyst','Researcher','Rookie'])[tier];
   show(`<section class="panel finish">
     <header>${close()}<bdi>${esc(g.name)}</bdi>${volume()}</header>
     <div class="award">${data.art}</div>
     <div class="category">${g.turn<20?L('زمان تمام شد','Time’s up'):L('پایان بازی','Round complete')}</div>
     <h2>${title}</h2><div class="scoreline">${n(g.score)} ${L('از ۲۰','of 20')}</div>
     <div class="stats">${[[g.score,L('درست','Correct')],[g.errors,L('غلط','Wrong')],[20-g.turn,L('بی‌پاسخ','Skipped')],[g.combo,L('بهترین زنجیره','Best streak')]].map(([v,k])=>`<div><b>${n(v)}</b><small>${k}</small></div>`).join('')}</div>
     <p>${data.rank?L('رتبهٔ بهترین رکوردت','Your best rank')+' · '+n(data.rank):''}</p>
     <div class="notice" role="status">${msg()}</div>
     ${button('again',L('بازی دوباره','Play again'),'replay','primary')}
     <div class="actions">${button('board',L('جدول برترین‌ها','Top 20'),'trophy')}${button('review',L('مرور پاسخ‌ها','Review'),'book')}</div>
    </section>`,'summary');
   if(celebrate){
     [440,660,880,1100].forEach((v,i)=>tone(v,.28,i*.085));
     if(g.score>0&&(g.score===20||data.rank&&data.rank<=3))burst(58);
   }
 }
 function list(type){
   screen=type;
   const board=type==='board';
   const items=board?Array.from({length:20},(_,i)=>{
     const r=data.rows[i];
     return `<div class="row ${data.rank===i+1?'mine':''}"><span>${n(i+1)}</span><bdi>${r?esc(r.name):'—'}</bdi><b>${r?n(r.score):'—'}</b><span>${r?n(r.errors):'—'}</span><span>${r&&r.score?n((r.ms/1000).toFixed(2)):'—'}</span></div>`;
   }).join(''):g.review.map(([q,a,c],i)=>`<div class="review ${a===c?'good':''}"><b>${n(i+1)}. ${esc(q)}</b><div>${a===c?'':(a?L('انتخاب تو','Your pick')+' · '+esc(a):L('بی‌پاسخ','Skipped'))+'  ' }<strong>✓ ${esc(c)}</strong></div></div>`).join('');
   show(`<section class="panel records">
     <header>${close()}<strong>${board?L('۲۰ بازیکن برتر','Top 20 players'):L('مرور پاسخ‌ها','Answer review')}</strong>${board?tiny('refresh',L('تازه‌سازی','Refresh'),'replay'):icon('book')}</header>
     ${board?`<p>${L('بهترین رکورد هر نام ثبت می‌شود. در امتیاز برابر، خطای کمتر و سپس زمان کمتر تا آخرین پاسخ درست اولویت دارد.','Best per name. Ties favor fewer errors, then less time to the last correct answer.')}</p>
     <div class="row labels"><span>#</span><span>${L('بازیکن','Player')}</span><span>${L('امتیاز','Pts')}</span><span>${L('خطا','Miss')}</span><span>${L('ثانیه','Sec')}</span></div>`:''}
     <div class="notice" role="status">${msg()}</div>${items}
     ${button('close',L('برگشت','Back'),'exit')}</section>`,'summary');
 }
 function leave(){
   if(screen==='board'||screen==='review'){
     if(g?.view==='result')result();
     else{dialog.close();screen='';}
   }else if(screen==='play'&&!$('.confirm')){
     const node=document.createElement('div');node.className='confirm';
     node.innerHTML=`<div><strong>${L('از بازی خارج می‌شوی؟','Leave the game?')}</strong><p>${L('زمان ادامه دارد. با خروج، امتیاز این دور ثبت نمی‌شود.','The clock keeps running. Leaving discards this round.')}</p><div class="actions">${button('resume',L('ادامه','Resume'),'play','primary')}${button('quit',L('خروج','Leave'),'exit')}</div></div></div>`;
     dialog.append(node);node.querySelector('button').focus();
   }else if($('.confirm'))$('.confirm').remove();
   else exit();
 }
 function exit(){
   cancelAnimationFrame(frame);clearTimeout(timer);
   screen='';dialog.close();send('home');
 }
 function click(e){
   const el=e.target.closest('button');
   if(!el)return;
   const act=el.dataset.act;
   if(act==='sound'){
     muted=!muted;
     if(!muted){soundOn();tone(650);}
     for(const parent of [root,dialog])parent.querySelectorAll('[data-act=sound]').forEach(x=>x.outerHTML=volume());
     return;
   }
   if(locked)return;
   if(el.hasAttribute('data-choice')&&!$('.confirm')&&screen==='play'){
     soundOn();el.classList.add('pending');
     send('pick',{choice:Number(el.dataset.choice)});
   }else if(act==='again'){soundOn();send('start',{name:g.name});}
   else if(act==='board'||act==='review'){list(act);if(act==='board')send('board');}
   else if(act==='refresh')send('board');
   else if(act==='close')leave();
   else if(act==='quit')exit();
   else if(act==='resume')$('.confirm')?.remove();
 }
 root.onclick=dialog.onclick=click;
 dialog.oncancel=e=>{e.preventDefault();if(!locked)leave();};
 root.onsubmit=e=>{
   e.preventDefault();if(locked)return;
   const name=root.querySelector('input').value.trim();
   if(!name){root.querySelector('.notice').textContent=L('نامت را وارد کن.','Enter your name.');return;}
   soundOn();send('start',{name});
 };
 function update(component){
   notify=component.setTriggerValue;
   const d=component.data;
   if(serial===d.seq&&data?.lang===d.lang&&data?.dark===d.dark)return;
   const prev=g;
   data=d;fa=d.lang==='fa';g=d.game;serial=d.seq;
   for(const node of [root,dialog]){
     node.dir=fa?'rtl':'ltr';node.lang=d.lang;node.dataset.theme=d.dark?'dark':'light';
   }
   dialog.setAttribute('aria-label',L('نبرد نوآوری','Innovation Battle'));
   clearTimeout(watch);clearTimeout(timer);cancelAnimationFrame(frame);locked=false;
   if(!g){
     lobby();
     if(screen==='board')list('board');
     else{screen='';dialog.close();}
     return;
   }
   root.querySelector('.art')?.replaceChildren();
   if(!prev||g.id!==prev.id){nextTick=data.limit;tone(540);tone(810,.11,.08);}
   if(screen==='board'&&g.view==='result'){list('board');return;}
   const f=d.feedback;
   if(f&&!f.timeout&&screen==='play'&&prev?.id===g.id&&prev.turn===f.turn&&$('.choice')){
     locked=true;feedback(f);
     timer=setTimeout(()=>{locked=false;if(g.view==='play')play();else result(true);},data.pause*1000);
   }else if(g.view==='play')play();
   else result(prev?.view==='play');
 }
 return {update,stop(){cancelAnimationFrame(frame);clearTimeout(timer);clearTimeout(watch);dialog.close();audio?.close().catch(()=>{});}};
}

export default function(component){
 const parent=component.parentElement,root=parent.querySelector('#arena');
 const ctrl=root.battle??=create(root,parent.querySelector('#battle'));
 ctrl.update(component);
 return ()=>{queueMicrotask(()=>{if(!root.isConnected)ctrl.stop();});};
}
