from pathlib import Path
import json,re,subprocess,sys
root=Path(__file__).resolve().parent
skill=root/'skills/matter-reminder-direct'
p=subprocess.run([sys.executable,str(skill/'scripts/matter_reminder.py'),'summary'],check=True,capture_output=True,text=True)
d=json.loads(p.stdout)
catalog={'departments':d['departments'],'types':list(d['matter_types']),'nodes':list(d['current_flow_nodes'])}
s=(root/'overdue-chat.before-skill.html').read_text()
s=re.sub(r'<script\b[^>]*>.*?</script>','',s,flags=re.S)
s=s.replace('事项逾期监测 · 对话版','事项提醒独立版')
s=s.replace('只看信息技术产业局的已逾期事项','商务金融局超期事项有哪些？')
s+='''<style>#overdue-chat .matter-status{display:inline-flex;align-items:center;gap:6px;padding:5px 9px;border-radius:6px;white-space:nowrap;font-size:13px}#overdue-chat .matter-status svg{flex-shrink:0}#overdue-chat .is-overdue{color:#b42318;background:#fef3f2;border:1px solid #fecdca}#overdue-chat .is-unknown{color:#92400e;background:#fffbeb;border:1px solid #fde68a}#overdue-chat .status-duration{margin-top:5px;color:#b42318;font-size:12px;white-space:nowrap}</style>'''
s+='''<style>#overdue-chat .stat-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:16px 0}#overdue-chat .stat-card{padding:16px;border-radius:10px;border:1px solid #e4e7ec;background:#f9fafb}#overdue-chat .stat-card strong{font-size:32px;line-height:1.4;font-weight:750}#overdue-chat .stat-card.overdue{color:#b42318;background:#fff5f4;border-color:#fecdca}#overdue-chat .stat-card.today{color:#b54708;background:#fff8ed;border-color:#fed7aa}#overdue-chat .stat-card.soon{color:#175cd3;background:#eff8ff;border-color:#b2ddff}@media(max-width:500px){#overdue-chat .stat-card{padding:10px}#overdue-chat .stat-card strong{font-size:27px}}</style>'''
s+='''<style>
#overdue-chat .tablewrap{padding:0 20px;overflow-x:auto}
#overdue-chat table{table-layout:fixed;min-width:1100px;width:100%}
#overdue-chat th,#overdue-chat td{padding:15px 12px;line-height:1.65;vertical-align:top}
#overdue-chat th{white-space:normal;font-size:12px}
#overdue-chat td:nth-child(1),#overdue-chat th:nth-child(1){width:64px;text-align:center;padding-left:4px;padding-right:4px}
#overdue-chat td:nth-child(2),#overdue-chat th:nth-child(2){width:auto;min-width:240px;padding-left:14px;padding-right:22px;overflow-wrap:anywhere}
#overdue-chat td:nth-child(2) strong{font-size:13px;font-weight:600;line-height:1.7}
#overdue-chat td:nth-child(2) .muted{font-size:11px;line-height:1.6}
#overdue-chat td:nth-child(3),#overdue-chat th:nth-child(3),#overdue-chat td:nth-child(4),#overdue-chat th:nth-child(4){width:96px;padding-left:8px;padding-right:8px;font-variant-numeric:tabular-nums}
#overdue-chat td:nth-child(5),#overdue-chat th:nth-child(5){width:88px}
#overdue-chat td:nth-child(6),#overdue-chat th:nth-child(6){width:100px;text-align:center}
#overdue-chat td:nth-child(7),#overdue-chat th:nth-child(7){width:82px;text-align:center}
#overdue-chat td:nth-child(8),#overdue-chat th:nth-child(8){width:138px;padding-left:16px;padding-right:4px}
#overdue-chat td:nth-child(6){font-variant-numeric:tabular-nums;font-weight:600}
@media(max-width:760px){#overdue-chat .tablewrap{padding:0 12px}#overdue-chat th,#overdue-chat td{padding-top:12px;padding-bottom:12px}}
</style>'''
s+='''<style>
#overdue-chat .tablewrap{padding:0 10px;overflow-x:visible;min-width:0}
#overdue-chat .result,#overdue-chat .thread,#overdue-chat main{min-width:0;max-width:100%;box-sizing:border-box}
#overdue-chat table{width:100%;min-width:0;table-layout:fixed;font-size:11px}
#overdue-chat th,#overdue-chat td{box-sizing:border-box;padding:10px 5px!important;min-width:0!important;white-space:normal!important;overflow-wrap:anywhere;line-height:1.5}
#overdue-chat th{font-size:11px}
#overdue-chat th:nth-child(1),#overdue-chat td:nth-child(1){width:6%}
#overdue-chat th:nth-child(2),#overdue-chat td:nth-child(2){width:29%}
#overdue-chat th:nth-child(3),#overdue-chat td:nth-child(3),#overdue-chat th:nth-child(4),#overdue-chat td:nth-child(4){width:11%}
#overdue-chat th:nth-child(5),#overdue-chat td:nth-child(5){width:10%}
#overdue-chat th:nth-child(6),#overdue-chat td:nth-child(6){width:9%}
#overdue-chat th:nth-child(7),#overdue-chat td:nth-child(7){width:9%}
#overdue-chat th:nth-child(8),#overdue-chat td:nth-child(8){width:15%}
#overdue-chat td:nth-child(2) strong{font-size:12px;line-height:1.6}
#overdue-chat td:nth-child(2) .muted{font-size:10px}
#overdue-chat .matter-status{font-size:11px;padding:3px 5px;gap:3px;white-space:normal;max-width:100%;box-sizing:border-box}
#overdue-chat .matter-status svg{width:13px;height:13px}
#overdue-chat .status-duration{font-size:10px;white-space:normal;overflow-wrap:anywhere}
@media(max-width:600px){#overdue-chat .tablewrap{padding:0 4px}#overdue-chat th,#overdue-chat td{padding:8px 2px!important;font-size:10px}#overdue-chat td:nth-child(2) strong{font-size:11px}#overdue-chat .matter-status{flex-wrap:wrap;padding:2px}}
</style>'''
s=s.replace('✧ 事项逾期监测　·　Enter 发送','@事项逾期提醒　·　Enter 发送')
s+='''<style>#overdue-chat .user{display:block;width:fit-content;max-width:min(85%,620px);box-sizing:border-box;margin:24px 0 24px auto;padding:14px 20px 16px;border:0;border-radius:16px 16px 3px 16px;background:#edf1ff;color:#344054;text-align:left;box-shadow:none}#overdue-chat .question-mention{display:block;margin:0 0 7px;color:#5277ef;font-size:12px;font-weight:400;line-height:1.5}#overdue-chat .question-content{font-size:14px;font-weight:400;line-height:1.7;white-space:pre-wrap;overflow-wrap:anywhere}</style>'''
s+='''<style>#overdue-chat details.reminder-review{margin:16px 0;padding:16px;border:1px solid #dfe5f4;border-radius:12px;background:#f5f7fc;color:#344054;font-size:13px}#overdue-chat .reminder-review summary{font-weight:600;font-size:14px}#overdue-chat .reminder-review-item{padding:16px 0;border-bottom:1px solid #e3e8f2}#overdue-chat .reminder-review-item>strong{font-size:14px}#overdue-chat .reminder-review-meta{display:flex;flex-wrap:wrap;gap:8px 24px;margin-top:10px;align-items:center;font-size:12px}#overdue-chat .reminder-body{padding:16px;border:1px solid #e3e8f2;border-radius:10px;margin:12px 0}#overdue-chat .reminder-body pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;line-height:1.8;margin-bottom:0}</style>'''
s+='''<style>
#overdue-chat th:nth-child(1),#overdue-chat td:nth-child(1){width:32%;text-align:left}
#overdue-chat th:nth-child(2),#overdue-chat td:nth-child(2),#overdue-chat th:nth-child(3),#overdue-chat td:nth-child(3){width:11%;text-align:left}
#overdue-chat th:nth-child(4),#overdue-chat td:nth-child(4){width:10%;text-align:left}
#overdue-chat th:nth-child(5),#overdue-chat td:nth-child(5){width:10%;text-align:center}
#overdue-chat th:nth-child(6),#overdue-chat td:nth-child(6){width:10%;text-align:center;font-weight:400}
#overdue-chat th:nth-child(7),#overdue-chat td:nth-child(7){width:16%;text-align:left}
#overdue-chat td:nth-child(1) strong{font-size:12px;font-weight:600;line-height:1.6}
#overdue-chat td:nth-child(1) .muted{font-size:10px}
</style>'''
s+='''<style>#overdue-chat .reminder-toggle{display:block;margin:12px auto 0;padding:7px 16px;border:1px solid #d4ddf6;border-radius:7px;background:#fff;color:#5277ef;font-size:12px;cursor:pointer}#overdue-chat .reminder-toggle:hover{background:#edf1ff}</style>'''
s+='''<style>#overdue-chat .send-status{margin-top:16px;padding:14px 16px;border:1px solid #e4e7ec;border-radius:10px;font-size:13px}#overdue-chat .send-status p{margin:6px 0 0;overflow-wrap:anywhere}#overdue-chat .send-status.accepted{color:#067647;background:#ecfdf3;border-color:#abefc6}#overdue-chat .send-status.not-sent{color:#92400e;background:#fffbeb;border-color:#fde68a}</style>'''
s=s.replace('事项逾期监测','兑现计划管理').replace('事项提醒独立版','兑现计划管理').replace('@事项逾期提醒','@兑现计划管理')
s+='''<style>#overdue-chat .suggested-questions{margin-top:22px;padding-top:16px;border-top:1px solid #edf0f5}#overdue-chat .suggested-title{font-size:12px;color:#98a2b3;margin-bottom:10px}#overdue-chat .suggested-questions .row{gap:8px}#overdue-chat .suggested-questions button{border:1px solid #e5eaf5;background:#f8faff;color:#5277ef;border-radius:16px;padding:7px 12px;font-size:12px}#overdue-chat .suggested-questions button:hover{background:#edf1ff}</style>'''
s+='''<style>#overdue-chat .stat-card.plan-total{color:#175cd3;background:#eff8ff;border-color:#b2ddff}#overdue-chat .stat-card.plan-live{color:#067647;background:#ecfdf3;border-color:#abefc6}#overdue-chat .stat-card.plan-late{color:#b42318;background:#fff5f4;border-color:#fecdca}</style>'''
s+='''<style>#overdue-chat .plan-status{display:inline-flex;align-items:center;gap:4px;max-width:100%;padding:4px 6px;border:1px solid;border-radius:6px;box-sizing:border-box;line-height:1.5;font-size:11px}#overdue-chat .plan-status svg{flex-shrink:0}#overdue-chat .plan-status.live{color:#067647;background:#ecfdf3;border-color:#abefc6}#overdue-chat .plan-status.late-live,#overdue-chat .plan-status.due{color:#b54708;background:#fffaeb;border-color:#fedf89}#overdue-chat .plan-status.late{color:#b42318;background:#fef3f2;border-color:#fecdca}#overdue-chat .plan-status.future{color:#475467;background:#f2f4f7;border-color:#d0d5dd}#overdue-chat .plan-actual-date{margin-bottom:6px;color:#667085;font-variant-numeric:tabular-nums}</style>'''
s+='''<style>#overdue-chat .stat-card.progress-active{color:#175cd3;background:#eff8ff;border-color:#b2ddff}#overdue-chat .stat-card.progress-warning{color:#b54708;background:#fff8ed;border-color:#fed7aa}#overdue-chat .stat-card.overdue{color:#b42318;background:#fff5f4;border-color:#fecdca}</style>'''
s+='''<style>#overdue-chat .stat-card.plan-due{color:#b54708;background:#fff8ed;border-color:#fed7aa}</style>'''
js=(root/'chat.js').read_text().replace('__CATALOG__',json.dumps(catalog,ensure_ascii=False))
page='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>事项提醒 · 修改副本</title><style>body{margin:0;background:#fff;color:#20242b;font-family:system-ui,sans-serif} :root{--color-background-primary:#fff;--color-background-secondary:#f6f8fa;--color-text-primary:#20242b;--color-text-secondary:#667085;--color-border-secondary:#e4e7ec}</style>'+s+'<script>'+js+'</script></html>'
(root/'overdue-chat.html').write_text(s+'<script>'+js+'</script>')
(root/'index.html').write_text(page)
print('Built page using Skill workbook catalog.')
