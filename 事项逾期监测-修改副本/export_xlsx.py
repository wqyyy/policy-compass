import io,zipfile
from xml.sax.saxutils import escape

def workbook(rows, scene="progress"):
    fields=[('事项名称','matter_name'),('部门','department'),('类型','matter_type'),('开始申报日期','application_start_date'),('结束申报日期','application_end_date'),('当前节点','current_flow_node'),('已结束申报天数（推算）','estimated_elapsed'),('完成期限','completion_deadline'),('风险状态','display_status')]
    if scene=='plan':
        fields=[('事项名称','matter_name'),('政策名称','policy_name'),('主管部门','department'),('类型','type'),('兑现类型','redemption_type'),('兑现方式','method'),('兑现年度','year'),('计划上线月份','planned_month'),('实际上线日期','actual_date'),('状态','status')]
    data=[[x[0] for x in fields]]+[[r.get(k,'') for _,k in fields] for r in rows]
    sheet='<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
    for i,row in enumerate(data,1):
        sheet+=f'<row r="{i}">'+''.join(f'<c r="{chr(65+j)}{i}" t="inlineStr"><is><t>{escape(str(v if v is not None else ""))}</t></is></c>' for j,v in enumerate(row))+'</row>'
    sheet+='</sheetData></worksheet>'
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="明细" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml',sheet)
    return stream.getvalue()
