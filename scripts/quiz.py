"""学習正本の5問をローカル画面に表示し、回答を検証して保存する。"""
import argparse
import copy
import hmac
import json
import re
import secrets
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import study_log as study


# 確認テストの画面（HTML）
PAGE = r'''<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>確認テスト</title>
<style>
:root{color-scheme:light dark;font-family:system-ui,sans-serif;background:#f5f4f0;color:#262a2d}*{box-sizing:border-box}body{max-width:850px;margin:auto;padding:28px 22px 70px}header{position:sticky;top:0;background:#f5f4f0;padding:10px 0 16px;border-bottom:1px solid #d8d9d4;z-index:1}.eyebrow{color:#526356;font-size:13px}h1{font-size:25px;margin:8px 0}h2{font-size:18px;line-height:1.6;margin:12px 0 18px}p{line-height:1.7}fieldset{border:0;margin:0;padding:0}article{padding:28px 0;border-bottom:1px solid #d8d9d4}legend{font-size:13px;color:#526356}label{display:flex;gap:12px;align-items:flex-start;padding:14px;margin:9px 0;background:#fff;border:1px solid #d8d9d4;border-radius:8px;line-height:1.7;cursor:pointer}label:has(input:checked){border-color:#276147;background:#e9f3ed}input{margin-top:6px;accent-color:#276147;min-width:18px;min-height:18px}button{font:inherit;padding:13px 20px;background:#276147;color:white;border:0;border-radius:7px;cursor:pointer}button:disabled{opacity:.5;cursor:default}button:focus-visible,input:focus-visible{outline:3px solid #d59437;outline-offset:4px}.actions{margin-top:26px;display:flex;align-items:center;gap:16px;flex-wrap:wrap}.result{padding:15px;background:#e9f3ed;border-radius:8px;line-height:1.8;white-space:pre-wrap}.result.wrong{background:#fff0dc}#message{line-height:1.7}a{color:#225d79}.small{font-size:13px;color:#526356}.error{color:#9f2b25}details{margin-top:12px}summary{cursor:pointer}body[data-busy=true]{cursor:progress}
@media(prefers-color-scheme:dark){:root,header{background:#202522;color:#e6e9e5}label{background:#2b332e;border-color:#4b554e}label:has(input:checked),.result{background:#273f32;border-color:#77ba94}.result.wrong{background:#493c29}.eyebrow,.small,legend{color:#b0c4b5}a{color:#9ccae1}.error{color:#ffb5a4}}
</style>
<header><div class="eyebrow">INPUT LEARNING / CHECK</div><h1 id="title">確認テストを読み込み中</h1><div id="subtitle" class="small"></div><p id="progress" aria-live="polite"></p></header>
<main><form id="quiz"><div id="questions"></div><div class="actions"><button id="submit" type="submit" disabled>回答を保存して採点</button><span class="small">次の分野へ進むときはチャットで「次へ」</span></div></form><p id="message" role="status" aria-live="polite"></p></main>
<script>
const base=location.pathname.endsWith('/')?location.pathname:location.pathname+'/';
const form=document.querySelector('#quiz'), box=document.querySelector('#questions'), button=document.querySelector('#submit');
let quiz,submitted=false;
function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n}
function selected(){return quiz.questions.map((q,i)=>[...form.querySelectorAll(`input[name="q${i}"]:checked`)].map(x=>x.value))}
function update(){const values=selected();let count=0;quiz.questions.forEach((q,i)=>{const valid=values[i].length===q.count;count+=Number(valid);document.querySelector(`#count${i}`).textContent=`${values[i].length}/${q.count}個選択`});document.querySelector('#progress').textContent=`${count}/5問 回答済み`;button.disabled=submitted||count!==5;if(!submitted){try{localStorage.setItem('study:'+quiz.id,JSON.stringify(values))}catch{}}}
function results(data){submitted=true;data.results.forEach((r,i)=>{const a=document.querySelector(`#question${i}`);const detail=el('div',`${r.correct?'正解':'不正解'}　あなたの回答：${r.selected.join(', ')} / 正答：${r.answer.join(', ')}\n${r.explanation}`,'result'+(r.correct?'':' wrong'));a.append(detail);const more=el('details');more.append(el('summary','根拠を見る'));r.sources.forEach(s=>{const p=el('p');if(/^https:\/\//.test(s)){const link=el('a',s);link.href=s;link.target='_blank';link.rel='noopener noreferrer';p.append(link)}else p.textContent=s;more.append(p)});a.append(more)});form.querySelectorAll('input').forEach(x=>x.disabled=true);button.disabled=true;button.textContent='採点・保存済み';document.querySelector('#message').textContent=`${data.score}/5問正解。学習記録へ保存しました。補足や図解はチャットで質問できます。`;}
async function load(){const response=await fetch(base+'quiz');if(!response.ok)throw new Error('テストを取得できません');quiz=await response.json();document.querySelector('#title').textContent=quiz.domain;document.querySelector('#subtitle').textContent=quiz.exam+' / '+quiz.version+' / 確認テスト5問';let draft=[];try{draft=JSON.parse(localStorage.getItem('study:'+quiz.id)||'[]')}catch{}quiz.questions.forEach((q,i)=>{const article=el('article');article.id=`question${i}`;const field=el('fieldset');field.append(el('legend',`問${i+1}・${q.count}つ選択`));field.append(el('h2',q.prompt));Object.entries(q.choices).forEach(([key,text])=>{const label=el('label');const input=el('input');input.type=q.count===1?'radio':'checkbox';input.name=`q${i}`;input.value=key;input.checked=(q.selected||draft[i]||[]).includes(key);label.append(input,el('span',key+'　'+text));field.append(label)});const count=el('div',undefined,'small');count.id=`count${i}`;field.append(count);article.append(field);box.append(article)});form.addEventListener('change',update);update();if(quiz.result)results(quiz.result)}
form.addEventListener('submit',async e=>{e.preventDefault();button.disabled=true;document.body.dataset.busy='true';const message=document.querySelector('#message');message.className='';message.textContent='回答を保存しています…';try{const response=await fetch(base+'submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({selected:selected()})});const data=await response.json();if(!response.ok)throw new Error(data.error||'保存に失敗しました');results(data)}catch(error){message.className='error';message.textContent='保存できませんでした：'+error.message;update()}finally{document.body.dataset.busy='false'}});
load().catch(error=>{document.querySelector('#message').textContent=error.message;document.querySelector('#message').className='error'});
</script></html>
'''


def public_message(exc, fallback):
    """画面へ返す文。パス・区切りを含む例外の文は返さない（固定の短い文だけ通す）。"""
    text = str(exc)
    return text if text and len(text) <= 120 and not re.search(r'[/\\:]', text) else fallback


def same_route(route, expected):
    return hmac.compare_digest(str(route).encode('utf-8', 'replace'), expected.encode('utf-8'))


def outcome(session):
    if any(q['selected'] is None for q in session['questions']):
        return None
    results = [dict(correct=set(q['selected']) == set(q['answer']),
                    selected=q['selected'], answer=q['answer'], explanation=q['explanation'], sources=q['sources'])
               for q in session['questions']]
    return {'score': sum(r['correct'] for r in results), 'results': results}


def make_server(ledger, session_id, port=0):
    ledger = Path(ledger)
    token = secrets.token_urlsafe(24)
    prefix = '/' + token + '/'
    lock = threading.Lock()

    def read():
        raw = ledger.read_bytes()
        data = json.loads(raw)
        study.validate(data)
        session = next((s for s in data['sessions'] if s['id'] == session_id), None)
        if session is None:
            raise ValueError('指定の確認テストがありません')
        return raw, data, session

    read()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, value, content_type='application/json; charset=utf-8'):
            content = value.encode('utf-8') if isinstance(value, str) else json.dumps(value, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.send_header('Referrer-Policy', 'no-referrer')
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.headers.get('Host') != self.server.address:
                return self.send(403, {'error':'アクセス元が不正です'})
            path = urlsplit(self.path).path
            try:
                if same_route(path, prefix):
                    return self.send(200, PAGE, 'text/html; charset=utf-8')
                if same_route(path, prefix + 'quiz'):
                    _, data, session = read()
                    questions = [dict(prompt=q['prompt'], choices=q['choices'], count=len(q['answer']), selected=q['selected'])
                                 for q in session['questions']]
                    domains = list(dict.fromkeys(q['domain'] for q in session['questions']))
                    public = dict(id=session_id, exam=data['exam'], version=data['version'],
                                  domain=' / '.join(data['domains'][d] for d in domains), questions=questions)
                    result = outcome(session)
                    if result:
                        public['result'] = result
                    return self.send(200, public)
                self.send(404, {'error':'ページがありません'})
            except (ValueError, KeyError, OSError, TypeError):
                self.send(400, {'error': '確認テストを読み込めません。ファイルを確認してください'})

        def do_POST(self):
            origin = self.headers.get('Origin')
            if (self.headers.get('Host') != self.server.address
                    or origin not in (None, 'http://' + self.server.address)
                    or not same_route(self.path, prefix + 'submit')
                    or self.headers.get('Content-Type') != 'application/json'):
                return self.send(403, {'error':'アクセス元が不正です'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 8192:
                    raise ValueError('回答サイズが不正です')
                selected = json.loads(self.rfile.read(length))['selected']
                if not isinstance(selected, list) or len(selected) != 5:
                    raise ValueError('5問すべて回答してください')
                with lock:
                    raw, data, session = read()
                    updated = copy.deepcopy(session)
                    today = datetime.now().astimezone().date().isoformat()
                    for q, values in zip(updated['questions'], selected):
                        q['selected'] = values
                        q['answered_on'] = q.get('answered_on') or today
                    new = study.record(data, updated)
                    study.save(ledger, new, raw)
                    self.send(200, outcome(updated))
            except (ValueError, KeyError, TypeError, OSError) as exc:
                self.send(400, {'error': public_message(exc, '回答を保存できませんでした。内容を確認してもう一度お試しください')})

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.address = f'127.0.0.1:{server.server_port}'
    server.url = 'http://' + server.address + prefix
    return server


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ledger', type=Path)
    parser.add_argument('session_id')
    args = parser.parse_args()
    server = make_server(args.ledger, args.session_id)
    print(server.url, flush=True)
    server.serve_forever()
