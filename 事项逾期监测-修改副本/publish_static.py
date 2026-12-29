from pathlib import Path
import json,sys
from datetime import date
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'skills/matter-reminder-direct/scripts'))
from matter_reminder import load_records,DATA_AS_OF
from current_stats import enrich
progress=enrich({'records':load_records(),'data_as_of':DATA_AS_OF})
plan=json.loads((ROOT/'plan-data.json').read_text())
for r in plan['records']:
 r['status']='已上线' if r['actual_date'] else '逾期未上线' if r['planned_month']<plan['as_of'][:7] else '本月待上线' if r['planned_month']==plan['as_of'][:7] else '尚未到计划月'
shim='''<script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script><script>
const publicProgress=PROGRESS,publicPlan=PLAN;const nativeFetch=window.fetch;
window.fetch=async function(url,options){if(!String(url).startsWith('/api/'))return nativeFetch(url,options);const body=JSON.parse(options.body||'{}');let result;
if(url==='/api/filter'){result=structuredClone(publicProgress);result.records=result.records.filter(r=>(!body.department||r.department===body.department)&&(!body.contains||r.matter_name.includes(body.contains)))}
else if(url==='/api/plan')result=structuredClone(publicPlan);
else if(url==='/api/reminder-content'){const records=publicProgress.records.filter(r=>body.rows.includes(r.source_row));result={records,data_as_of:publicProgress.statistics_date,title:'提醒预览',recipient:'王翰',content:''};}
else if(url==='/api/export'){if(!window.XLSX)return new Response('导出组件加载失败',{status:503});const fields=body.scene==='plan'?{'事项名称':'matter_name','政策名称':'policy_name','主管部门':'department','类型':'type','兑现类型':'redemption_type','兑现方式':'method','兑现年度':'year','计划上线月份':'planned_month','实际上线日期':'actual_date','状态':'status'}:{'事项名称':'matter_name','部门':'department','开始申报日期':'application_start_date','结束申报日期':'application_end_date','当前节点':'current_flow_node','已结束申报天数':'estimated_elapsed','完成期限':'completion_deadline','状态':'display_status'};const rows=body.rows.map(r=>Object.fromEntries(Object.entries(fields).map(([label,key])=>[label,r[key]??''])));const book=XLSX.utils.book_new();XLSX.utils.book_append_sheet(book,XLSX.utils.json_to_sheet(rows),'明细');return new Response(XLSX.write(book,{bookType:'xlsx',type:'array'}));}
else return new Response(JSON.stringify({error:'互联网演示版不提供真实发送接口'}),{status:400});return new Response(JSON.stringify(result),{headers:{'Content-Type':'application/json'}});};</script>'''.replace('PROGRESS',json.dumps(progress,ensure_ascii=False)).replace('PLAN',json.dumps(plan,ensure_ascii=False))
s=(ROOT/'index.html').read_text();s=s.replace('<script>',shim+'<script>',1)
s=s.replace('统计截止至今日（','统计快照日期（')
out=Path(sys.argv[1]);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(s)
