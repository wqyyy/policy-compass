"""Local-only UI adapter; invokes the supplied skill without modifying it."""
import json, secrets, subprocess, sys
from current_stats import enrich
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / 'skills/matter-reminder-direct'
TOKEN = secrets.token_hex(32)
PORT = 8766
ORIGIN = f'http://127.0.0.1:{PORT}'

def run_script(name, args):
    p = subprocess.run([sys.executable, str(SKILL/'scripts'/name), *args], cwd=SKILL, capture_output=True, text=True, timeout=180)
    try:
        result = json.loads(p.stdout if p.returncode == 0 else p.stderr)
    except ValueError:
        raise ValueError('Skill 执行失败，未取得有效结果。')
    if p.returncode:
        raise ValueError(result.get('error', 'Skill 执行失败'))
    return result

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def reply(self, value, status=200):
        body=json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.headers.get('Host') != f'127.0.0.1:{PORT}': return self.reply({'error':'无效访问来源'},403)
        if self.path not in ('/', '/index.html'): return self.reply({'error':'不存在'},404)
        body=(ROOT/'index.html').read_text().replace('__API_TOKEN__', TOKEN).encode()
        self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('X-Frame-Options','DENY'); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        if self.headers.get('Host') != f'127.0.0.1:{PORT}' or self.headers.get('Origin') != ORIGIN or self.headers.get('X-Skill-Token') != TOKEN:
            return self.reply({'error':'请从本地页面发起操作。'},403)
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0 < length < 2000000: raise ValueError('请求长度异常')
            body=json.loads(self.rfile.read(length))
            if self.path == '/api/plan':
                result=json.loads((ROOT/'plan-data.json').read_text())
                month=result['as_of'][:7]
                for r in result['records']:
                    r['status']='已上线' if r['actual_date'] else '逾期未上线' if r['planned_month']<month else '本月待上线' if r['planned_month']==month else '尚未到计划月'
                self.reply(result);return
            if self.path == '/api/export':
                from export_xlsx import workbook
                rows=body.get('rows')
                if not isinstance(rows,list) or len(rows)>500 or any(not isinstance(r,dict) for r in rows): raise ValueError('导出数据异常')
                content=workbook(rows,body.get('scene','progress'))
                self.send_response(200);self.send_header('Content-Type','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');self.send_header('Content-Disposition','attachment; filename="progress.xlsx"');self.end_headers();self.wfile.write(content);return
            if self.path == '/api/filter':
                args=['filter','--all','--limit','500']
                for key, flag in [('department','--department'),('matter_type','--matter-type'),('node','--node'),('contains','--contains')]:
                    value=body.get(key)
                    if value:
                        if not isinstance(value,str) or len(value)>300: raise ValueError('筛选条件异常')
                        args += [flag,value]
                result=enrich(run_script('matter_reminder.py',args))
            elif self.path == '/api/reminder-content':
                rows=body.get('rows')
                if not isinstance(rows,list) or not rows or len(rows)>100 or any(type(x)!=int or x<1 for x in rows): raise ValueError('请明确指定源表行号。')
                sys.path.insert(0,str(SKILL/'scripts')) if str(SKILL/'scripts') not in sys.path else None
                from jingban_text import compose, reminder_records
                from matter_reminder import load_records, DATA_AS_OF
                message=compose(rows)
                snapshot=reminder_records()
                all_records={r['source_row']:r for r in snapshot['records']}
                result={'status':'draft_only','recipient':'王翰（综合处）','title':message['title'],'content':message['content'],'data_as_of':snapshot['statistics_date'],'records':[all_records[i] for i in rows]}
            elif self.path == '/api/preview':
                rows=body.get('rows')
                if not isinstance(rows,list) or not rows or len(rows)>100 or any(type(x)!=int or x<1 for x in rows): raise ValueError('请明确选择源表行号。')
                result=run_script('jingban_text.py',['preview','--rows',*map(str,rows)])
            elif self.path == '/api/send':
                key=body.get('preview_id')
                if body.get('confirmed') is not True or not isinstance(key,str) or len(key)!=32: raise ValueError('请先核对完整预览并确认。')
                result=run_script('jingban_text.py',['send','--preview-id',key,'--confirmed'])
            else: return self.reply({'error':'不存在'},404)
            self.reply(result)
        except subprocess.TimeoutExpired:
            self.reply({'error':'执行超时，结果不明确，请人工核对，禁止自动重试。'},400)
        except (ValueError, OSError) as exc:
            self.reply({'error':str(exc)},400)

if __name__=='__main__':
    print(f'事项提醒副本：{ORIGIN}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
