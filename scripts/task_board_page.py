"""タスクボードの画面（HTML）。task_board.py が配る。"""
PAGE = r'''<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>タスクと予定</title>
<style>
:root{font-family:"Yu Gothic UI",Meiryo,sans-serif;color:#243334;background:#f4f6f4;font-size:15px}*{box-sizing:border-box}body{margin:0}main{max-width:1440px;margin:auto;padding:32px 4vw}header,.heading,.tools,.actions{display:flex;align-items:center;gap:12px;flex-wrap:wrap}header{justify-content:space-between;margin-bottom:28px}h1{font-size:27px;margin:0}h2{font-size:20px;margin:0}p{line-height:1.6}.sub,.stamp{color:#66716d;font-size:13px}section{background:white;border:1px solid #dbe2dc;border-radius:14px;padding:24px;margin:20px 0}.heading{justify-content:space-between}.stamp{margin:10px 0 20px}.error{color:#a73424;background:#fff1eb;border-radius:6px;padding:12px}.event{padding:14px 0;border-top:1px solid #e6eae6}.event strong{display:block;margin:5px 0 10px}a{color:#12675b}a.link{display:inline-block;border:1px solid #a8c7bb;border-radius:6px;padding:6px 12px;margin:0 8px 5px 0;text-decoration:none}button,input,select{font:inherit;border:1px solid #bfcac3;border-radius:7px;background:white;padding:9px 12px;color:inherit}button{cursor:pointer}button.primary{background:#165f50;color:white;border-color:#165f50}button:disabled{opacity:.5;cursor:wait}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #78b5a1;outline-offset:2px}.tools{margin:18px 0}.tools input{flex:1;min-width:160px}.task{display:flex;gap:15px;padding:18px 0;border-top:1px solid #e6eae6;align-items:center}.task-body{flex:1;min-width:0}.task-title{font-weight:600;overflow-wrap:anywhere}.meta{font-size:13px;color:#66716d;margin-top:8px;display:flex;gap:14px;flex-wrap:wrap}.badge{color:#165f50}.overdue{color:#a73424}.empty{color:#66716d;padding:18px 0}dialog{border:1px solid #cbd5cd;border-radius:12px;width:min(550px,95vw);padding:25px}dialog::backdrop{background:#17281e66}label{display:block;margin:15px 0}label input,label select{display:block;width:100%;margin-top:6px}#editError{white-space:pre-line}#notice{min-height:24px;color:#165f50}footer{font-size:12px;color:#66716d;padding:12px 0}@media(max-width:600px){main{padding:22px 16px}section{padding:18px}.task{align-items:flex-start}.actions{gap:7px}}
.calendar-scroll{overflow:auto;max-height:610px;border:1px solid #dfe4eb;border-radius:8px;scroll-padding-top:125px;background:white}.calendar-grid{display:grid;grid-template-columns:58px repeat(7,minmax(0,1fr));min-width:980px}.calendar-head{position:sticky;top:0;z-index:5;background:white}.day-head{text-align:center;padding:10px 4px;border-left:1px solid #e4e8ef;border-bottom:1px solid #dfe4eb;color:#526078;font-size:12px}.day-head strong{display:block;font-size:24px;font-weight:500;margin-top:3px}.day-head.today strong{background:#0f6cbd;color:white;border-radius:50%;width:35px;height:35px;line-height:35px;margin:3px auto 0}.calendar-label{font-size:11px;color:#66716d;text-align:center;padding:12px 2px;border-bottom:1px solid #dfe4eb}.all-day{padding:4px;min-height:36px;border-left:1px solid #e4e8ef;border-bottom:1px solid #dfe4eb}.hours{position:relative;height:1536px;background:white}.hour{position:absolute;right:8px;transform:translateY(-50%);font-size:11px;color:#657187}.day-track{position:relative;height:1536px;border-left:1px solid #e4e8ef;background:repeating-linear-gradient(to bottom,transparent 0,transparent 31px,#f0f2f6 31px,#f0f2f6 32px,transparent 32px,transparent 63px,#e1e6ee 63px,#e1e6ee 64px)}.day-track.today{background-color:#f5f9ff}.calendar-appointment{display:flex;flex-direction:column;text-align:left;justify-content:flex-start;gap:2px;padding:4px 6px;border:1px solid #b4d6fa;border-left:3px solid #0f6cbd;border-radius:4px;background:#deedff;color:#164d80;font-size:12px;line-height:1.3;overflow:hidden;width:100%;margin:1px 0}.calendar-appointment:hover{background:#c8e2ff}.calendar-appointment:focus-visible{outline:2px solid #0f6cbd;outline-offset:1px;z-index:4}.calendar-appointment>span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:10px}.calendar-appointment strong{font-weight:600;overflow-wrap:anywhere}.timed-appointment{position:absolute;margin:0}.compact-appointment{padding-top:2px;padding-bottom:2px;gap:0}.compact-appointment span{font-size:10px;line-height:12px}.compact-appointment strong{font-size:11px;line-height:12px}.now-line{position:absolute;left:0;right:0;height:2px;background:#c4314b;z-index:3;pointer-events:none}.now-line:before{content:'';position:absolute;width:7px;height:7px;background:#c4314b;border-radius:50%;left:-4px;top:-3px}#eventDetails{max-height:80vh;overflow:auto}#eventDetails h2{overflow-wrap:anywhere}#eventDetails .actions{margin-top:20px}.calendar-caption{margin:10px 0 0;font-size:12px;color:#66716d}
</style>
<main><header><div><h1>タスクと予定</h1><div class="sub">タスクは保存済みの正本から。予定は{{CAL}}から。</div></div><button id="refresh" class="primary">最新の情報を読む</button></header>
<div id="notice" role="status" aria-live="polite"></div>
<section aria-labelledby="eventsTitle"><div class="heading"><h2 id="eventsTitle">カレンダー</h2><div class="actions"><span id="calendarRange" class="sub"></span>{{CAL_LINK}}</div></div><div id="calendarStamp" class="stamp" role="status">未確認</div><div id="calendarError" role="alert" hidden></div><div id="events"></div><p class="calendar-caption">日本時間 · 予定を選択すると、詳細と参加リンクを開けます。時間は上下、日付は左右にスクロールできます。</p></section>
<section aria-labelledby="tasksTitle"><div class="heading"><h2 id="tasksTitle">タスク</h2><button id="add" class="primary" disabled>タスクを追加</button></div><div id="tasksStamp" class="stamp" role="status">未確認</div><div id="tasksError" role="alert" hidden></div><div class="tools"><input id="search" aria-label="タスクを検索" placeholder="タスク・案件を検索"><select id="filter" aria-label="状態で絞り込み"><option value="active">未完了</option><option value="all">すべて</option><option value="doing">進行中</option><option value="waiting">待ち</option><option value="done">完了</option></select></div><div id="tasks"></div></section>
<footer>画面を開く・更新する時に読み直します。予定の変更は{{CAL}}で行ってください。このPCで画面の起動が必要です。</footer></main>
<dialog id="editor"><form id="editForm"><h2 id="editHeading">タスクを編集</h2><label>タスク名<input name="title" required maxlength="300"></label><label>状態<select name="status"><option value="todo">未着手</option><option value="doing">進行中</option><option value="waiting">待ち</option><option value="done">完了</option><option value="cancelled">中止</option></select></label><label>優先度<select name="priority"><option value="normal">通常</option><option value="high">高</option><option value="low">低</option></select></label><label>期限<input type="date" name="due"></label><label>案件<input name="project" maxlength="300"></label><p id="editError" role="alert"></p><div class="actions"><button class="primary" id="save" type="submit">正本へ保存</button><button type="button" id="cancel">キャンセル</button></div></form></dialog>
<dialog id="eventDetails" aria-labelledby="eventDetailTitle"><h2 id="eventDetailTitle"></h2><p id="eventWhen"></p><div id="eventLinks"></div><div class="actions"><button id="closeEvent" type="button">閉じる</button></div></dialog>
<script>
'use strict';
const $=id=>document.getElementById(id), states={todo:'未着手',doing:'進行中',waiting:'待ち',done:'完了',cancelled:'中止'}, priorities={high:'高',normal:'通常',low:'低'};
const calendarOnly=new URLSearchParams(location.search).get('view')==='calendar';
const tasksOnly=new URLSearchParams(location.search).get('view')==='tasks';
let taskData=null, current=null, busyTasks=false, busyCalendar=false;
const fmt=value=>new Date(value).toLocaleString('ja-JP',{timeZone:'Asia/Tokyo',month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'});
function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function error(id,message){$(id).hidden=!message;$(id).className=message?'error':'';$(id).textContent=message||'';}
async function api(route,body){const r=await fetch(new URL(route,location.href),{cache:'no-store',...(body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})});const data=await r.json();if(!r.ok)throw new Error(data.error||'取得できませんでした');return data;}
function link(text,url){const p=new URL(url);if(!['https:','http:'].includes(p.protocol))return el('span','');const a=el('a',text,'link');a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;}
function renderTasks(){const root=$('tasks');root.replaceChildren();if(!taskData)return;const q=$('search').value.trim().toLowerCase(),f=$('filter').value;const tasks=taskData.tasks.filter(t=>(f==='all'||(f==='active'?!['done','cancelled'].includes(t.status):t.status===f))&&`${t.title} ${t.project||''}`.toLowerCase().includes(q));
if(tasksOnly)$('tasksStamp').textContent=`正本の確認 ${fmt(taskData.checked_at)} · 未完了 ${taskData.tasks.filter(t=>!['done','cancelled'].includes(t.status)).length}件 · 表示 ${tasks.length}件`;
tasks.sort((a,b)=>({doing:0,todo:1,waiting:2,done:3,cancelled:4}[a.status]-{doing:0,todo:1,waiting:2,done:3,cancelled:4}[b.status])||(a.due||'9999').localeCompare(b.due||'9999'));
for(const t of tasks){const row=el('div',undefined,'task'),body=el('div',undefined,'task-body');body.append(el('div',t.title,'task-title'));const meta=el('div',undefined,'meta');meta.append(el('span',t.paused?'中断':states[t.status],'badge'),el('span',t.project||'案件未設定'),el('span',`優先度 ${priorities[t.priority]}`));const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date());meta.append(el('span',t.due?`期限 ${t.due}`:'期限未設定',t.due&&t.due<today&&!['done','cancelled'].includes(t.status)?'overdue':''));body.append(meta);for(const note of t.annotations||[])body.append(el('div',note,'sub'));const actions=el('div',undefined,'actions');if(!tasksOnly){const edit=el('button','編集');edit.onclick=()=>openEditor(t);actions.append(edit);}if(!['done','cancelled'].includes(t.status)){const done=el('button','今日完了');done.onclick=async()=>{done.disabled=true;try{await api('save',{...t,status:'done',completed_on:today,version:taskData.version});$('notice').textContent='正本への保存と読戻しを確認しました';await loadTasks();}catch(e){error('tasksError',e.message);done.disabled=false;}};actions.append(done);}row.append(body,actions);root.append(row);}if(!tasks.length)root.append(el('div','該当するタスクはありません','empty'));}
async function loadTasks(){if(busyTasks||$('editor').open)return;busyTasks=true;$('add').disabled=true;$('tasksStamp').textContent='正本を読み直しています…';$('tasks').replaceChildren();taskData=null;try{taskData=await api('tasks');error('tasksError','');$('tasksStamp').textContent=`正本の確認 ${fmt(taskData.checked_at)} · ${taskData.tasks.length}件`;$('add').disabled=false;renderTasks();}catch(e){$('tasksStamp').textContent='読取り失敗・現在の状態は未確認';error('tasksError',e.message);}finally{busyTasks=false;}}
const clock=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
const dayLabel=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',month:'numeric',day:'numeric',weekday:'short'});
function showEvent(e){
  $('eventDetailTitle').textContent=e.title;
  $('eventWhen').textContent=e.all_day?`${dayLabel.format(new Date(e.start))} 〜 ${dayLabel.format(new Date(new Date(e.end).getTime()-1))} · 終日`:`${fmt(e.start)} 〜 ${fmt(e.end)}`;
  const links=$('eventLinks');links.replaceChildren();const participation=e.links.find(l=>l.kind==='join');if(participation)links.append(link(participation.label,participation.url));
  if(e.event_url||e.outlook_url)links.append(link('{{CAL}}で予定を開く',e.event_url||e.outlook_url));
  const related=e.links.filter(l=>l!==participation);if(related.length){const details=el('details');details.append(el('summary',`関連リンク（${related.length}件）`));for(const l of related)details.append(link(l.kind==='join'?`別の参加リンク：${l.label}`:l.label,l.url));links.append(details);}
  if(!e.links_checked)links.append(el('p','リンク情報は一部未確認','sub'));else if(!e.links.length)links.append(el('p','本文・場所・参加情報にリンクなし','sub'));
  $('eventDetails').showModal();
}
function appointment(e,time){const b=el('button',undefined,'calendar-appointment');b.type='button';b.title=`${e.title} · ${fmt(e.start)} 〜 ${fmt(e.end)}`;b.setAttribute('aria-label',b.title);b.append(el('span',time),el('strong',e.title));b.onclick=()=>showEvent(e);return b;}
function calendarSegments(events,start,end){
  const segments=events.filter(e=>!e.all_day&&new Date(e.start)<end&&new Date(e.end)>start).map(event=>({event,begin:Math.max(start,new Date(event.start).getTime()),finish:Math.min(end,new Date(event.end).getTime())})).sort((a,b)=>a.begin-b.begin||b.finish-a.finish);
  let group=[],groupEnd=0;
  function place(){const lanes=[];for(const s of group){let lane=lanes.findIndex(finish=>finish<=s.begin);if(lane<0)lane=lanes.length;lanes[lane]=s.visibleEnd;s.lane=lane;}for(const s of group)s.columns=lanes.length;}
  for(const s of segments){s.visibleEnd=Math.max(s.finish,s.begin+22/64*3600000);if(group.length&&s.begin>=groupEnd){place();group=[];groupEnd=0;}group.push(s);groupEnd=Math.max(groupEnd,s.visibleEnd);}if(group.length)place();return segments;
}
function renderCalendar(d){
  const root=$('events');root.replaceChildren();const scroll=el('div',undefined,'calendar-scroll');scroll.tabIndex=0;scroll.setAttribute('role','region');scroll.setAttribute('aria-label','今日から7日間の週カレンダー、日本時間');
  const head=el('div',undefined,'calendar-grid calendar-head'),grid=el('div',undefined,'calendar-grid');scroll.append(head,grid);root.append(scroll);
  const start=new Date(d.start).getTime(),days=Array.from({length:7},(_,i)=>({start:start+i*86400000,end:start+(i+1)*86400000})),today=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date());
  $('calendarRange').textContent=`${dayLabel.format(new Date(start))} 〜 ${dayLabel.format(new Date(start+6*86400000))}`;
  head.append(el('div','JST','calendar-label'));
  for(const day of days){const local=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date(day.start));day.today=local===today;const cell=el('div',undefined,'day-head'+(day.today?' today':''));cell.append(el('span',new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',weekday:'short'}).format(new Date(day.start))),el('strong',Number(local.slice(-2))));head.append(cell);}
  head.append(el('div','終日','calendar-label'));
  for(const day of days){const cell=el('div',undefined,'all-day');for(const e of d.events.filter(e=>e.all_day&&new Date(e.start)<day.end&&new Date(e.end)>day.start))cell.append(appointment(e,'終日'));head.append(cell);}
  const hours=el('div',undefined,'hours');for(let h=1;h<24;h++){const label=el('span',`${String(h).padStart(2,'0')}:00`,'hour');label.style.top=h*64+'px';hours.append(label);}grid.append(hours);
  for(const day of days){const track=el('div',undefined,'day-track'+(day.today?' today':''));
    for(const s of calendarSegments(d.events,day.start,day.end)){const e=s.event,time=(new Date(e.start).getTime()<day.start?'前日から':clock.format(new Date(s.begin)))+'–'+(s.finish===day.end?'24:00':clock.format(new Date(s.finish)));const b=appointment(e,time);b.classList.add('timed-appointment');if(s.finish-s.begin<50/64*3600000)b.classList.add('compact-appointment');b.style.top=(s.begin-day.start)/3600000*64+'px';b.style.height=Math.max(22,(s.finish-s.begin)/3600000*64)+'px';b.style.left=`calc(${100*s.lane/s.columns}% + 2px)`;b.style.width=`calc(${100/s.columns}% - 4px)`;track.append(b);}
    const current=Date.now();if(current>=day.start&&current<day.end){const marker=el('div',undefined,'now-line');marker.style.top=(current-day.start)/3600000*64+'px';track.append(marker);}grid.append(track);
  }
  if(!d.events.length)root.append(el('p','この期間の予定はありません','empty'));
  scroll.scrollTop=8*64-12;
}
async function loadCalendar(){if(busyCalendar)return;busyCalendar=true;$('calendarStamp').textContent='{{CAL}}を読み直しています…';$('events').replaceChildren();$('calendarRange').textContent='';try{const d=await api('calendar');error('calendarError','');renderCalendar(d);$('calendarStamp').textContent=`{{CAL}}の確認 ${fmt(d.checked_at)} · ${d.events.length}件（日本時間）`;}catch(e){$('calendarStamp').textContent='取得失敗・予定とリンクは未確認';error('calendarError',e.message);}finally{busyCalendar=false;}}
function openEditor(t){if(!taskData)return;current=t;$('editForm').reset();$('editHeading').textContent=t?'タスクを編集':'タスクを追加';for(const key of ['title','status','priority','due','project'])if(t)$('editForm').elements[key].value=t[key]||'';$('editError').textContent='';$('editor').showModal();}
$('editForm').onsubmit=async e=>{e.preventDefault();$('save').disabled=true;const data=Object.fromEntries(new FormData(e.target));data.due=data.due||null;data.version=taskData.version;data.id=current?.id||null;try{await api('save',data);$('editor').close();$('notice').textContent='正本への保存と読戻しを確認しました';await loadTasks();}catch(err){$('editError').textContent=err.message;}finally{$('save').disabled=false;}};
$('cancel').onclick=()=>$('editor').close();$('add').onclick=()=>openEditor(null);$('search').oninput=renderTasks;$('filter').onchange=renderTasks;
$('closeEvent').onclick=()=>$('eventDetails').close();
if(tasksOnly){
  document.title='タスク';
  document.querySelector('h1').textContent='タスク';
  document.querySelector('header .sub').textContent='未着手・進行中・待ちのタスクを表示します。';
  document.querySelector('[aria-labelledby="eventsTitle"]').hidden=true;
  $('add').hidden=true;
  $('filter').replaceChildren(...['active','todo','doing','waiting'].map(value=>{const option=el('option',value==='active'?'未完了':states[value]);option.value=value;return option;}));
  document.querySelector('footer').textContent='「最新の情報を読む」でタスクの正本を読み直します。このPCで画面の起動が必要です。';
}
if(calendarOnly){
  document.title='カレンダー';
  document.querySelector('h1').textContent='カレンダー';
  document.querySelector('header .sub').textContent='{{CAL}}の予定を今日から7日間、日本時間で表示します。';
  document.querySelector('[aria-labelledby="tasksTitle"]').hidden=true;
  $('notice').hidden=true;
  $('refresh').textContent='{{CAL}}から更新';
  document.querySelector('footer').textContent='開いたときと「{{CAL}}から更新」を押したときに再取得します。予定の変更は{{CAL}}で行ってください。このPCで画面の起動が必要です。';
}
function refresh(){if(!calendarOnly){loadTasks();}if(!tasksOnly)loadCalendar();}
$('refresh').onclick=refresh;document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
refresh();
</script></html>
'''
