"""Current-date estimate over the skill's snapshot; never alters source records."""
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

def enrich(result, today=None):
    today=today or datetime.now(ZoneInfo('Asia/Shanghai')).date()
    source=date.fromisoformat(result['data_as_of'])
    added=sum((source+timedelta(days=i)).weekday()<5 for i in range(1,max(0,(today-source).days)+1))
    counts={'在途事项':0,'已逾期':0,'风险预警事项':0,'正常办理':0,'待核实':0}
    rows=[]
    for original in result['records']:
        if any(x in original['current_flow_node'] for x in ('无申报','已办结','已完成','办结归档')): continue
        r=dict(original)
        elapsed=r['elapsed_workdays_value']; limit=r['completion_deadline_workdays']
        if elapsed is None or limit is None:
            state='待核实'; remaining=None
        else:
            elapsed+=added;remaining=limit-elapsed
            state='已逾期' if remaining<0 else '风险预警事项' if remaining<=5 else '正常办理'
        r.update(display_status=state,estimated_elapsed=elapsed,remaining=remaining)
        counts[state]+=1;counts['在途事项']+=1;rows.append(r)
    return {**result,'records':rows,'statistics_date':today.isoformat(),'counts':counts,'estimate_note':f'基于 {source} 表内进度推算；新增工作日按周一至周五估算，未校正节假日调休，未同步最新办理进度。风险预警暂按剩余 0–5 个工作日（规则待确认），包含到期当天。'}
