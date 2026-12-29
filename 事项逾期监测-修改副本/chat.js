(()=>{
const root=document.getElementById('overdue-chat'), thread=document.getElementById('oc-thread'),input=document.getElementById('oc-input'),button=document.getElementById('oc-send');
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let activeScene='progress',lastResult=null,currentPage=1,pending=null,busy=false,scope={},catalog={departments:[],types:[],nodes:[]};
const token='__API_TOKEN__';
async function api(action,body){const r=await fetch('/api/'+action,{method:'POST',headers:{'Content-Type':'application/json','X-Skill-Token':token},body:JSON.stringify(body)});const d=await r.json();if(!r.ok||d.error)throw Error(d.error||'调用失败');return d;}
function msg(q){pending=null;thread.querySelectorAll('button,input,select').forEach(e=>e.disabled=true);const u=document.createElement('div');u.className='user';const mention=document.createElement('div');mention.className='question-mention';mention.textContent='@兑现计划管理';const question=document.createElement('div');question.className='question-content';question.textContent=q.replaceAll('@兑现计划管理','').trim();if(q.includes('@兑现计划管理'))u.append(mention);u.append(question);thread.append(u);const a=document.createElement('section');a.className='assistant';a.innerHTML='<div class="identity"><span class="mark">◎</span>小亦 · 兑现计划管理</div>';thread.append(a);return a;}
function note(a,s){const p=document.createElement('p');p.textContent=s;a.append(p);}
async function preview(rows,a){
 if(!rows.length){note(a,'请在对话中指定要提醒的源表行号，例如“预览第 5 行提醒”。');return;}
 const draft=await api('reminder-content',{rows});
 note(a,`已准备所选 ${draft.records.length} 项事项的提醒。请核对以下提醒范围，确认后再发送。`);
 renderReminder(a,draft,rows);

}
function renderReminder(a,draft,rows,requestedPage=1){
 const pages=Math.max(1,Math.ceil(draft.records.length/8));
 const page=Math.max(1,Math.min(requestedPage,pages));
 const visible=draft.records.slice((page-1)*8,page*8);
 a.insertAdjacentHTML('beforeend',`<details open class="reminder-review"><summary>核对提醒范围</summary>${visible.map(r=>`<div class="reminder-review-item"><strong>${esc(r.matter_name)}</strong><div class="reminder-review-meta"><span>风险状态：<span class="matter-status ${r.display_status==='已逾期'?'is-overdue':'is-unknown'}">${r.display_status==='已逾期'?'⚠':'◷'} ${esc(r.display_status)}</span> · ${r.remaining<0?'逾期 '+(-r.remaining)+' 个工作日':r.remaining===0?'今日应完成':'剩余 '+r.remaining+' 个工作日'}</span><span>所属部门：${esc(r.department)}</span><span>办理负责人：<strong style="color:#5277ef">王翰</strong></span></div></div>`).join('')}<p class="muted">提醒范围按 ${esc(draft.data_as_of)} 推算状态匹配。</p></details>`);
 if(draft.records.length>8) note(a,`第 ${page} / ${pages} 页 · 每页 8 项 · 共 ${draft.records.length} 项。${page<pages?'输入“@兑现计划管理 下一页”继续查看。':'已到最后一页。'}${page>1?'输入“@兑现计划管理 上一页”返回。':''}`);
 a.insertAdjacentHTML('beforeend',`<div class="send-status awaiting-confirmation"><strong>请确认发送提醒</strong><p>是否发送以上 ${draft.records.length} 项事项的提醒？</p><p>确认请回复：@兑现计划管理 确认发送</p><p>取消请回复：@兑现计划管理 取消</p><p class="muted">演示模式：仅展示发送流程，不会实际发送消息。</p></div>`);
 pending={mode:'demo',draft,rows,a,page};

}
function show(a,d,unknown=false,page=1,countOnly=false){
 const c=d.counts;note(a,'事项兑现进度监测 · 已逾期和风险预警均包含在在途事项中，不重复累加。');note(a,'预警规则待确认：暂按剩余 0–5 个工作日，含到期当天。');
 a.insertAdjacentHTML('beforeend',`<p>统计截止至今日（${esc(d.statistics_date)}）<span class="muted"> · 推算</span></p><div class="stat-cards">${[['在途事项','progress-active'],['已逾期','overdue'],['风险预警事项','progress-warning']].map(([label,cls])=>`<div class="stat-card ${cls}"><span>${label}</span><div><strong>${c[label]}</strong><span> 项</span></div></div>`).join('')}</div>`);
 if(countOnly){actions(a,d);return;}
 const records=d.records.filter(r=>unknown?r.display_status==='待核实':d.viewStatus?r.display_status===d.viewStatus:true);
 const pages=Math.max(1,Math.ceil(records.length/8));currentPage=Math.max(1,Math.min(page,pages));
 lastResult={d,unknown};
 if(!records.length){note(a,'没有符合条件的事项。');actions(a,d);return;}
 const visible=records.slice((currentPage-1)*8,currentPage*8);
 const icon=state=>state==='已逾期'?'<path d="M12 3 2 21h20L12 3Z"/><path d="M12 9v5m0 3v.01"/>':state==='今日到期'?'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 11h18m-9 3v3"/>':'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>';
 const box=document.createElement('div');box.className='result';a.append(box);
 box.innerHTML=`<div class="resulthead"><h3>${unknown?'待核实事项':d.viewStatus||'事项清单'} · ${records.length} 项</h3></div><div class="tablewrap"><table><thead><tr><th>事项名称</th><th>开始申报日期</th><th>结束申报日期</th><th>当前节点</th><th>已结束申报天数</th><th>完成期限</th><th>状态</th></tr></thead><tbody>${visible.map(r=>`<tr><td><strong>${esc(r.matter_name)}</strong><div class="muted" style="margin-top:6px">${esc(r.department)} · ${esc(r.matter_type)}</div></td><td>${esc(r.application_start_date||'—')}</td><td>${esc(r.application_end_date?String(r.application_end_date).slice(0,10):'—')}</td><td>${esc(r.current_flow_node)}</td><td>${esc(r.estimated_elapsed??'待核实')}</td><td>${esc(r.completion_deadline)}</td><td><span class="matter-status ${r.display_status==='已逾期'?'is-overdue':'is-unknown'}"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icon(r.display_status)}</svg><strong>${esc(r.display_status)}</strong></span><div class="status-duration">${r.remaining===null?'':r.remaining<0?'超出 '+(-r.remaining)+' 个工作日':r.remaining===0?'今日应完成':'剩余 '+r.remaining+' 个工作日'}</div></td></tr>`).join('')}</tbody></table></div><div class="foot"><span class="muted">第 ${currentPage} / ${pages} 页 · 每页 8 条 · 共 ${records.length} 条</span><span class="muted">${currentPage<pages?'在对话中输入“@兑现计划管理 下一页”继续查看':'已展示至最后一页'}${currentPage>1?'，也可输入“@兑现计划管理 上一页”':''}</span></div>`;
 actions(a,d);
}
let planResult=null,planPage=1;
function planStatusBadge(status){
 const config={'已上线':['live','<path d="m5 12 4 4L19 6"/>'],'逾期未上线':['late','<path d="M12 3 2 21h20L12 3Z"/><path d="M12 9v5m0 3v.01"/>'],'本月待上线':['due','<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>'],'尚未到计划月':['future','<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 11h18"/>']};
 const [color,icon]=config[status]||['future','<circle cx="12" cy="12" r="9"/>'];
 return '<span class="plan-status '+color+'"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icon+'</svg><strong>'+esc(status)+'</strong></span>';
}
function renderPlanReminder(a,items,requestedPage=1){
 const pages=Math.max(1,Math.ceil(items.length/8)),page=Math.max(1,Math.min(requestedPage,pages));
 note(a,'已准备所选 '+items.length+' 项计划事项的提醒。请核对以下提醒范围，确认后再发送。');
 a.insertAdjacentHTML('beforeend',`<details open class="reminder-review"><summary>核对提醒范围</summary>${items.slice((page-1)*8,page*8).map(r=>`<div class="reminder-review-item"><strong>${esc(r.matter_name)}</strong><div class="reminder-review-meta"><span>计划状态：${planStatusBadge(r.status)}</span><span>计划上线月份：${esc(r.planned_month)}</span><span>所属部门：${esc(r.department)}</span><span>办理负责人：<strong style="color:#5277ef">${esc(r.owner||'待补充')}</strong></span></div></div>`).join('')}</details>`);
 if(items.length>8)note(a,`第 ${page} / ${pages} 页 · 每页 8 项 · 共 ${items.length} 项。输入“@兑现计划管理 下一页”或“@兑现计划管理 上一页”翻页。`);
 a.insertAdjacentHTML('beforeend',`<div class="send-status awaiting-confirmation"><strong>请确认发送提醒</strong><p>是否发送以上 ${items.length} 项事项的提醒？</p><p>确认请回复：@兑现计划管理 确认发送</p><p>取消请回复：@兑现计划管理 取消</p><p class="muted">演示模式：仅展示发送流程，不会实际发送消息。</p></div>`);
 pending={plan:true,items,page,a};
}
async function planAsk(q,a,prior){
 if(/^(确认发送|确认提醒|确定发送|同意发送)[。！!]?\s*$/.test(q)){if(!prior?.plan){note(a,'请先提出计划提醒并核对范围。');return;}a.insertAdjacentHTML('beforeend',`<div class="send-status accepted"><strong>✓ 提醒已发送（演示）</strong><p>发送状态：模拟成功</p><p>提醒事项：${prior.items.length} 项</p><p class="muted">本次为页面演示，未实际发送消息。</p></div>`);return;}
 if(/取消|暂不提醒/.test(q)){note(a,'已取消计划提醒。');return;}
 if(prior?.plan&&/下一页|上一页|第\s*\d+\s*页/.test(q)){renderPlanReminder(a,prior.items,q.includes('下一页')?prior.page+1:q.includes('上一页')?prior.page-1:Number(q.match(/第\s*(\d+)\s*页/)[1]));return;}
 const d=await api('plan',{});note(a,'兑现计划执行监测 · 2027 年模拟数据 · 演示统计日 '+d.as_of);
 if(/规则|配置/.test(q)){note(a,'计划提醒规则：计划月份已过且未上线时提醒；本月未上线作为待跟进事项。此规则仅用于计划场景，不使用办理天数预警阈值。');return;}
 if(!/下一页|上一页|第\s*\d+\s*页/.test(q)){
 const planBase=/上述|以上|这些|只提醒/.test(q)?(prior?.items||planResult||d.records):d.records;const filtered=filterQuestion(q,planBase,'plan',d.as_of);note(a,filtered.description);const rows=filtered.rows;
 planResult=rows;planPage=1;
 }else planPage=q.includes('下一页')?planPage+1:q.includes('上一页')?planPage-1:Number(q.match(/第\s*(\d+)\s*页/)[1]);
 const rows=planResult||d.records;
 if(/提醒|督办|通知|催促|催办/.test(q)){
 const items=rows.filter(r=>['逾期未上线','本月待上线'].includes(r.status));if(!items.length){note(a,'当前范围没有需要提醒的计划事项。');return;}
 renderPlanReminder(a,items);return;
 }
 const counts=[['计划事项',rows.length],['本月待上线',rows.filter(r=>r.status==='本月待上线').length],['逾期未上线',rows.filter(r=>r.status==='逾期未上线').length]];
 a.insertAdjacentHTML('beforeend','<div class="stat-cards">'+counts.map(([k,v],i)=>'<div class="stat-card '+['plan-total','plan-due','plan-late'][i]+'"><span>'+k+'</span><div><strong>'+v+'</strong> 项</div></div>').join('')+'</div>');
 const pages=Math.max(1,Math.ceil(rows.length/8));planPage=Math.max(1,Math.min(pages,planPage));
 a.insertAdjacentHTML('beforeend','<div class="tablewrap"><table><thead><tr><th>事项 / 政策</th><th>主管部门</th><th>类型</th><th>兑现类型 / 方式</th><th>兑现年度</th><th>计划上线月份</th><th>实际日期 / 状态</th></tr></thead><tbody>'+rows.slice((planPage-1)*8,planPage*8).map(r=>'<tr><td>'+esc(r.matter_name)+'<div class="muted">'+esc(r.policy_name)+'</div></td><td>'+esc(r.department)+'</td><td>'+esc(r.type)+'</td><td>'+esc(r.redemption_type)+' / '+esc(r.method)+'</td><td>'+r.year+'</td><td>'+r.planned_month+'</td><td>'+'<div class="plan-actual-date">'+esc(r.actual_date||'—')+'</div>'+planStatusBadge(r.status)+'</td></tr>').join('')+'</tbody></table></div>');
 if(rows.length>8)note(a,'第 '+planPage+' / '+pages+' 页，每页 8 项。输入“@兑现计划管理 下一页”翻页。');
 const suggestions=document.createElement('div');suggestions.className='suggested-questions';suggestions.innerHTML='<div class="suggested-title">猜你想问</div>';a.append(suggestions);const box=document.createElement('div');box.className='row';suggestions.append(box);
 const b=document.createElement('button');b.textContent='提醒逾期未上线事项';b.onclick=()=>ask('@兑现计划管理 提醒逾期未上线事项');box.append(b);
 const exportButton=document.createElement('button');exportButton.textContent='导出计划明细';exportButton.onclick=async()=>{try{const response=await fetch('/api/export',{method:'POST',headers:{'Content-Type':'application/json','X-Skill-Token':token},body:JSON.stringify({rows,scene:'plan'})});if(!response.ok)throw Error('导出失败，请重试');const url=URL.createObjectURL(await response.blob());const link=document.createElement('a');link.href=url;link.download='2027年兑现计划明细（模拟）.xlsx';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){note(a,e.message)}};box.append(exportButton);

}
function actions(a,d){
 const suggestions=document.createElement('div');suggestions.className='suggested-questions';suggestions.innerHTML='<div class="suggested-title">猜你想问</div>';a.append(suggestions);const box=document.createElement('div');box.className='row';suggestions.append(box);
 for(const [label,q] of [['提醒已逾期事项负责人','提醒已逾期事项'],['提醒风险预警事项负责人','提醒风险预警事项']]){const b=document.createElement('button');b.textContent=label;b.onclick=()=>ask('@兑现计划管理 '+q);box.append(b);}
 const b=document.createElement('button');b.textContent='导出事项明细';b.onclick=async()=>{try{const rows=d.records.filter(r=>!d.viewStatus||r.display_status===d.viewStatus);const r=await fetch('/api/export',{method:'POST',headers:{'Content-Type':'application/json','X-Skill-Token':token},body:JSON.stringify({rows})});if(!r.ok)throw Error('导出失败');const u=URL.createObjectURL(await r.blob());const link=document.createElement('a');link.href=u;link.download='事项兑现进度明细.xlsx';link.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}catch(e){note(a,e.message)}};box.append(b);
}
function matchReminderName(q,records){
 const normalize=t=>t.replace(/[“”「」《》"'\s]/g,'');
 const text=normalize(q);
 let exact=records.filter(r=>text.includes(normalize(r.matter_name)));
 if(exact.length){const dept=catalog.departments.find(d=>q.includes(d));return dept?exact.filter(r=>r.department===dept):exact;}
 if(/风险预警|逾期|超期|即将到期|今日到期|今天到期|待核实|正常办理|当前.*状态|这个状态|该状态/.test(q))return null;
 let name=q.replace(/^[\s]*(?:请|帮我|请帮我)?\s*(?:给|对)?\s*/,'').replace(/^(?:发送提醒|提醒|催办|预览)\s*/,'').replace(/(?:发送提醒|进行提醒|发提醒|提醒|催办|预览)[。！!？?\s]*$/,'').replace(/(?:这个|这一个|该)事项$/,'').trim();
 name=normalize(name).replace(/[。！!？?]$/,'');
 if(!name||/^(?:事项|全部事项|所有事项|风险事项|逾期事项)$/.test(name))return null;
 return records.filter(r=>normalize(r.matter_name).includes(name));
}
function filterQuestion(q,records,scene,asOf){
 const norm=x=>String(x||'').replace(/[“”「」《》"\s]/g,'');
 const departments=[...new Set(records.map(r=>r.department))];const aliases={'科产局':'科技和产业促进局','商务局':'商务金融局','信息局':'信息技术产业局','社事局':'社会事业局','组织部':'组织人事部','建设局':'开发建设局'};
 const selected=departments.filter(d=>q.includes(d)||Object.entries(aliases).some(([alias,full])=>full===d&&q.includes(alias)));
 let rows=records.filter(r=>!selected.length||selected.includes(r.department)),labels=selected.length?[selected.join('、')]:[];
 const full=records.filter(r=>norm(q).includes(norm(r.matter_name)));
 const implicit=q.match(/(?:查询|查看)(.+?)事项(?:的)?(?:兑现进度|办理进度|兑现情况)/);
 const named=q.match(/(?:名称包含|名称为|关键词|搜索|查找)[：:为是\s]*[“「"]?(.+?)(?:[”」"]|[，,。？?]|的事项|且|并且|$)/);
 if(full.length){const names=new Set(full.map(r=>r.matter_name));rows=rows.filter(r=>names.has(r.matter_name));labels.push('事项名称匹配');}
 else if(named||implicit){const name=norm((named||implicit)[1]);rows=rows.filter(r=>norm(r.matter_name).includes(name));labels.push('名称包含：'+name);}
 const field=scene==='plan'?(/实际上线|上线日期/.test(q)?'actual_date':'planned_month'):(/开始申报|申报开始/.test(q)?'application_start_date':'application_end_date');
 let dates=[...q.matchAll(/(20\d{2})[-年\/](\d{1,2})(?:[-月\/](\d{1,2})日?)?/g)].map(m=>m[1]+'-'+m[2].padStart(2,'0')+(m[3]?'-'+m[3].padStart(2,'0'):''));
 if(!dates.length){const y=Number(asOf.slice(0,4)),m=Number(asOf.slice(5,7));const ym=(offset)=>{const d=new Date(Date.UTC(y,m-1+offset,1));return d.toISOString().slice(0,7)};
 const relativeYear=/去年/.test(q)?y-1:/明年/.test(q)?y+1:y;const explicitMonth=q.match(/(\d{1,2})月/);
 if(explicitMonth&&/今年|去年|明年/.test(q))dates=[relativeYear+'-'+explicitMonth[1].padStart(2,'0')];
 else if(/上月/.test(q))dates=[ym(-1)];else if(/下月/.test(q))dates=[ym(1)];else if(/近三个月|近3个月/.test(q))dates=[ym(-2),asOf.slice(0,7)];else if(/本季度/.test(q)){const start=Math.floor((m-1)/3)*3;dates=[y+'-'+String(start+1).padStart(2,'0'),y+'-'+String(start+3).padStart(2,'0')];}else if(/去年|明年/.test(q))dates=[String(relativeYear)];
 }
 if(!dates.length){const month=q.match(/(\d{1,2})月/);if(month)dates=[asOf.slice(0,4)+'-'+month[1].padStart(2,'0')];else if(/本月/.test(q))dates=[asOf.slice(0,7)];else if(/今年/.test(q))dates=[asOf.slice(0,4)];else {const year=q.match(/(20\d{2})年/);if(year&&!full.length)dates=[year[1]];}}
 // A year contained solely in a complete matter name is not a date condition.
 if(full.length&&!/日期|月份|上线|申报|从|至|到|期间/.test(q))dates=[];
 if(dates.length){rows=rows.filter(r=>{const value=String(r[field]||'');return dates.length>=2?value.slice(0,dates[0].length)>=dates[0]&&value.slice(0,dates[1].length)<=dates[1]:value.startsWith(dates[0]);});labels.push((scene==='plan'?(field==='actual_date'?'实际上线日期':'计划上线月份'):(field==='application_start_date'?'开始申报日期':'结束申报日期'))+'：'+dates.join(' 至 '));}
 let status='';if(scene==='progress'&&/已兑现|已办结/.test(q))throw Error('当前数据源仅包含兑现中事项，尚未接入已兑现、已办结记录。');
 if(scene==='plan'){
 if(/本月应上未上/.test(q))q+=' 本月待上线';else if(/未按期上线|延期执行/.test(q))q+=' 逾期未上线';else if(/按期执行/.test(q)){rows=rows.filter(r=>r.actual_date&&r.actual_date.slice(0,7)<=r.planned_month);labels.push('按期执行');}
 for(const x of ['逾期未上线','已上线','本月待上线','尚未到计划月'])if(q.includes(x)){status=x;break;}
 if(status)rows=rows.filter(r=>r.status===status);else if(/未上线/.test(q)){status='未上线';rows=rows.filter(r=>!r.actual_date);}else if(/已上线/.test(q)){status='已上线';rows=rows.filter(r=>!!r.actual_date);}
 }else{
 status=/风险预警|即将逾期|今日到期/.test(q)?'风险预警事项':/已逾期|超期/.test(q)?'已逾期':/正常办理/.test(q)?'正常办理':/待核实/.test(q)?'待核实':'';
 if(status)rows=rows.filter(r=>r.display_status===status);if(/今日到期/.test(q))rows=rows.filter(r=>r.remaining===0);
 }
 if(status)labels.push(status);
 return {rows,description:labels.length?'查询条件：'+labels.join(' · '):'查询范围：全部事项'};
}
function detectScene(q,current){
 if(/本月应上线|本月应上未上|未按期上线|按期执行|延期执行|计划事项|计划启动|计划执行|执行计划|上线计划|计划上线|计划月份|按计划|未上线|已上线|待上线|兑现计划.*(?:情况|查询|监测)|(?:\d{1,2}月).*计划/.test(q))return 'plan';
 if(/兑现情况|办理中|已兑现|未兑现|已办结|未办结|兑现进度|办理进度|办理时限|在途|已逾期|风险预警|即将逾期|今日到期|超期/.test(q))return 'progress';
 return current;
}
async function ask(q){if(busy||!q.trim())return;const mention='@兑现计划管理';if(!q.includes(mention)){const a=msg(q);note(a,'请在提问时添加 @兑现计划管理，例如：@兑现计划管理 今天逾期的事项有哪些？');return;}const displayQuestion=q;q=q.replaceAll(mention,'').trim();if(!q){const a=msg(displayQuestion);note(a,'请输入需要查询的问题，例如：@兑现计划管理 今天逾期的事项有哪些？');return;}busy=true;button.disabled=true;
 if(/第一页/.test(q))q='第1页';if(/最后一页/.test(q))q='第999999页';
 if(/起草政策|写政策|写诗|天气|讲笑话|翻译|写代码|旅游攻略|做饭|股票推荐/.test(q)||!(/事项|兑现|计划|上线|办理|在途|逾期|超期|预警|到期|办结|提醒|催办|催促|督办|通知|确认|取消|发送|导出|下载|Excel|上一页|下一页|第\s*\d+\s*页|部门|今年|去年|明年|本月|上月|下月|季度|个月|\d{1,2}月|名称|关键词|科产局|商务局|信息局|社事局|组织部|建设局/i.test(q)||catalog.departments.some(d=>q.includes(d)))){const a=msg(displayQuestion);const p=document.createElement('p');p.style.whiteSpace='pre-line';p.textContent='抱歉，您的问题暂不属于当前技能的服务范围。\n我可以协助您完成以下工作：\n查询事项兑现进度及逾期风险；\n查询兑现计划执行情况；\n向相关事项负责人发送办理提醒；\n查询及导出事项明细。\n请问您需要了解哪方面的情况？';a.append(p);busy=false;button.disabled=false;return;}
 if(/导出|下载|Excel/i.test(q)){const a=msg(displayQuestion);try{const rows=activeScene==='plan'?planResult:lastResult?.d.records;if(!rows)throw Error('请先查询需要导出的事项。');const r=await fetch('/api/export',{method:'POST',headers:{'Content-Type':'application/json','X-Skill-Token':token},body:JSON.stringify({rows,scene:activeScene})});if(!r.ok)throw Error('导出失败');const u=URL.createObjectURL(await r.blob());const link=document.createElement('a');link.href=u;link.download=activeScene==='plan'?'兑现计划明细.xlsx':'兑现进度明细.xlsx';link.click();setTimeout(()=>URL.revokeObjectURL(u),1000);note(a,'已导出当前查询全部 '+rows.length+' 项明细。');}catch(e){note(a,e.message)}finally{busy=false;button.disabled=false;}return;}
 const intent=detectScene(q,activeScene);
 if(intent!==activeScene){activeScene=intent;pending=null;lastResult=null;planResult=null;scope={};currentPage=1;planPage=1;}
 const prior=pending;const a=msg(displayQuestion);
 if(activeScene==='plan'){try{await planAsk(q,a,prior);}catch(e){note(a,e.message);}finally{busy=false;button.disabled=false;}return;}
 try{
 if(/^(确认发送|确认提醒|确定发送|同意发送)[。！!]?\s*$/.test(q)){
 if(!prior){note(a,'暂无可确认的提醒。请先提出发送提醒请求，完成预览核验，再回复“@兑现计划管理 确认发送”。');return;}
 if(prior.mode==='demo'){
 const stamp=new Date().toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false});
 a.insertAdjacentHTML('beforeend',`<div class="send-status accepted"><strong>✓ 提醒已发送（演示）</strong><p>发送状态：模拟成功</p><p>提醒事项：${prior.draft.records.length} 项</p><p>操作时间：${esc(stamp)}</p><p class="muted">本次为页面演示，未调用真实发送接口，未实际送达。</p></div>`);
 const previous=prior.a.querySelector('.awaiting-confirmation');if(previous)previous.innerHTML='<strong>已确认 · 演示流程已完成</strong>';
 return;
 }
 const d=await api('send',{preview_id:prior.id,confirmed:true});if(d.status!=='accepted')throw Error('未确认受理，请人工核对，不要重发。');a.insertAdjacentHTML('beforeend',`<div class="send-status accepted"><strong>✓ 提醒已发送（接口已受理）</strong><p>发送状态：已受理，尚未确认送达。</p><p>消息编号：${esc(d.message_id)}</p></div>`);return;
 }
 if(/^(取消|取消发送|暂不提醒)/.test(q)){note(a,'已取消，未发送提醒。');return;}
 if(/定时|每天|图文|自定义正文|更换收件人/.test(q)){note(a,'此 Skill 仅支持向王翰（综合处）发送经核对的京办普通测试消息，不支持定时、图文或自定义正文。');return;}
 if(/提醒|预览|发送|通知|催办|催促/.test(q)&&/上述|以上|这些|只提醒/.test(q)&& (prior?.draft||lastResult)){
 const base=prior?.draft?.records||lastResult.d.records;const date=lastResult?.d.statistics_date||prior.draft.data_as_of;
 const selected=filterQuestion(q,base,'progress',date).rows.filter(r=>['已逾期','风险预警事项'].includes(r.display_status));if(!selected.length){note(a,'当前范围没有符合条件的风险事项。');return;}await preview(selected.map(r=>r.source_row),a);return;
 }
 if(/提醒|预览|发送|通知|催办|催促/.test(q)){
 const m=q.match(/第?\s*(\d+(?:\s*[、,，和及\s]\s*\d+)*)\s*行/);
 if(!m){
 const all=await api('filter',{});
 const nameMatches=matchReminderName(q,all.records);
 if(nameMatches!==null){
 if(!nameMatches.length){note(a,'没有找到这个名称的事项，请提供完整事项名称。');return;}
 if(nameMatches.length>1){note(a,'找到多个匹配事项，请使用完整事项名称明确要提醒哪一个；同名事项请补充部门或源表行号。');a.insertAdjacentHTML('beforeend','<ul>'+nameMatches.map(r=>'<li>'+esc(r.matter_name)+' · '+esc(r.department)+'</li>').join('')+'</ul>');return;}
 const item=nameMatches[0];if(!['已逾期','风险预警事项'].includes(item.display_status)){note(a,'该事项当前为'+item.display_status+'，不在可提醒的风险范围内。');return;}
 note(a,'提醒范围：'+item.matter_name+'，共 1 项。');await preview([item.source_row],a);return;
 }
 const selectedStates=[];
 let remaining=q.replace(/风险预警事项|风险预警|即将逾期|即将到期|临近到期/g,()=>{selectedStates.push('风险预警事项');return ''}).replace(/今日到期|今天到期/g,()=>{selectedStates.push('风险预警事项');return ''}).replace(/已逾期|已经逾期|超期|逾期/g,()=>{selectedStates.push('已逾期');return ''});
 if(/待核实|正常办理/.test(q)){note(a,'待核实和正常办理事项不在风险提醒范围内，请选择已逾期、今日到期或即将逾期。');return;}
 if(!selectedStates.length&&/当前.*(?:状态|筛选)|这个状态|该状态/.test(q)&&lastResult?.d.viewStatus)selectedStates.push(lastResult.d.viewStatus);
 if(!selectedStates.length){note(a,'请指定风险状态或源表行号，例如“提醒已逾期事项”“提醒商务金融局今日到期的事项”或“第5行发送提醒”。');return;}
 const filters=/全部部门|所有部门|各部门/.test(q)?{}:{...scope};
 for(const [key,values] of Object.entries(catalog)){const v=values.find(x=>q.includes(x));if(v)filters[({departments:'department',types:'matter_type',nodes:'node'})[key]]=v;}
 const d=await api('filter',filters);const matched=d.records.filter(r=>selectedStates.includes(r.display_status));
 if(!matched.length){note(a,'当前条件下没有'+selectedStates.join('、')+'事项，未生成提醒。');return;}
 note(a,'提醒范围：'+(filters.department||'全部部门')+' · '+selectedStates.join('、')+'，共 '+matched.length+' 项（包含所有页）。');
 await preview(matched.map(r=>r.source_row),a);return;
 }
 await preview(m[1].match(/\d+/g).map(Number),a);return;
 }
 if(/下一页|上一页|第\s*\d+\s*页/.test(q)){
 if(prior?.draft){
 const page=q.includes('下一页')?prior.page+1:q.includes('上一页')?prior.page-1:Number(q.match(/第\s*(\d+)\s*页/)[1]);
 renderReminder(a,prior.draft,prior.rows,page);return;
 }
 if(!lastResult){note(a,'请先查询事项清单。');return;}
 const page=q.includes('下一页')?currentPage+1:q.includes('上一页')?currentPage-1:Number(q.match(/第\s*(\d+)\s*页/)[1]);
 show(a,lastResult.d,lastResult.unknown,page);return;
 }
 const countOnly=/多少|几项|数量|总数/.test(q)&&!/清单|明细|哪些/.test(q),unknown=/待核实/.test(q)&&!countOnly;
 const d=await api('filter',{});
 const filtered=filterQuestion(q,d.records,'progress',d.statistics_date);d.records=filtered.rows;note(a,filtered.description);
 d.counts={'在途事项':d.records.length,'已逾期':0,'风险预警事项':0,'正常办理':0,'待核实':0};d.records.forEach(r=>d.counts[r.display_status]++);d.viewStatus=null;
 show(a,d,unknown,1,countOnly);
 }catch(e){if(a.querySelector('.reminder-review')){const reason=/身份|AGENT_ID|BRIDGE_OIDC/.test(e.message)?'发送服务身份未配置，无法完成收件人核验。':/网络|超时/.test(e.message)?'收件人核验服务暂不可用。':'提醒预览核验未通过。';a.insertAdjacentHTML('beforeend',`<div class="send-status not-sent"><strong>提醒未发送</strong><p>发送状态：未提交</p><p>${esc(reason)}</p></div>`);}else{note(a,e.message+' 本次操作已停止。');}}finally{busy=false;button.disabled=false;a.scrollIntoView?.({block:'start',behavior:'smooth'});}
}
function submit(){const q=input.value.trim();if(!q||busy)return;input.value='@兑现计划管理 ';ask(q);}
input.value='@兑现计划管理 ';input.placeholder='@兑现计划管理 今天逾期的事项有哪些？';
button.onclick=submit;input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();submit()}};
document.getElementById('oc-new').onclick=()=>{if(busy)return;thread.replaceChildren();pending=null;scope={};lastResult=null;planResult=null;planPage=1;activeScene='progress';currentPage=1;input.value='@兑现计划管理 ';input.placeholder='@兑现计划管理 今天逾期的事项有哪些？';input.focus();};
// Catalog values are read from the same workbook at build time, never inferred from names.
catalog=__CATALOG__;
})();
