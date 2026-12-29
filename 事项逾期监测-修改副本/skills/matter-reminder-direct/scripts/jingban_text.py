"""Preview and confirm one fixed-recipient matter reminder. No generic send CLI."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import sqlite3
import socket
import sys
import time
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from matter_reminder import DATA_AS_OF, TEST_RECIPIENT, load_records


LOGIN = 'http://41.0.0.64:9527/qsd/api-auth/oauth/user/appLogin'
USERS = 'http://41.0.0.64:9527/qsd/api-user/users/simple'
ORG = 'http://192.30.48.3:9250/api-user/organization/findOrganization'
SEND = 'http://192.30.48.3:9250/api-model/apiClient/send'
TTL = 15 * 60


class Stop(ValueError):
    pass


def request(url, *, token=None, params=None, body=None, method='GET', timeout=30, action='京办请求'):
    headers = {'Accept': 'application/json', 'User-Agent': 'OpenClaw/1.0'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    if params:
        url += '?' + urlencode(params)
    if body is not None:
        headers['Content-Type'] = 'application/json'
    req = Request(url, data=None if body is None else json.dumps(body).encode(), headers=headers, method=method)
    try:
        with urlopen(req, timeout=timeout) as response:
            raw = response.read()
    except HTTPError as exc:
        raise Stop(f'京办 HTTP {exc.code}；停止操作，不切换身份或请求路径。') from None
    except (URLError, OSError, socket.timeout):
        raise Stop(f'{action}网络请求失败或超时（{timeout} 秒）。结果可能不确定，先核对京办记录，禁止重试。') from None
    try:
        result = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise Stop(f'{action}接口响应不是有效 JSON，无法核验结果；先核对京办记录，禁止重试。') from None
    if not isinstance(result, dict):
        raise Stop('京办响应格式不符。')
    return result


def actor():
    # Accept only explicit caller identity injected by the platform runtime.
    value = os.environ.get('AGENT_ID')
    if value is not None:
        value = value.strip()
        if not value or '-' in value:
            raise Stop('运行时 AGENT_ID 格式异常，请平台核对身份配置。')
        return value

    value = os.environ.get('BRIDGE_OIDC_USER_ID', '').strip()
    if re.fullmatch(r'[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}', value):
        return value
    raise Stop('缺少可信运行时身份（AGENT_ID 或 BRIDGE_OIDC_USER_ID），请平台核对会话身份注入。')


def login(identity):
    result = request(LOGIN, params={'userId': identity}, method='POST', timeout=10, action='京办登录')
    if str(result.get('resp_code', 0)) != '0' or str(result.get('code', 0)) != '0':
        raise Stop('京办登录被拒绝，请平台核对运行身份。')
    data = result.get('data')
    token = result.get('access_token') or (data.get('access_token') if isinstance(data, dict) else None)
    if not isinstance(token, str) or not token.strip():
        raise Stop('京办登录未取得有效凭证。')
    return token


def recipient(token):
    name, dept = TEST_RECIPIENT['name'], TEST_RECIPIENT['department']
    found = set()
    for field in ('nickname', 'username'):
        params = {'page': 1, 'limit': 100, 'nickname': '', 'username': '', 'email': '', 'enabled': '', field: name}
        result = request(USERS, token=token, params=params, timeout=30, action='京办通讯录查询')
        candidates = result.get('data')
        if str(result.get('code')) != '0' or not isinstance(candidates, list):
            raise Stop('通讯录查询失败，无法核对收件人。')
        count = result.get('count')
        if (count is None and len(candidates) >= params['limit']) or (count is not None and int(count) != len(candidates)):
            raise Stop('通讯录结果不完整，无法确认唯一收件人。')
        for row in candidates:
            if not isinstance(row, dict):
                raise Stop('通讯录数据格式异常。')
            if (row.get('nickname') or row.get('username')) != name:
                continue
            uid = row.get('oidcUserId')
            if not isinstance(uid, str) or not re.fullmatch(r'[\w-]+', uid, re.ASCII):
                raise Stop('同名记录缺少有效的京办标识。')
            org = row.get('orgName')
            if not org:
                info = request(ORG, token=token, params={'obuserid': uid}, timeout=20, action='京办组织查询')
                if str(info.get('resp_code', 0)) != '0' or not isinstance(info.get('datas'), dict):
                    raise Stop('无法核对同名人员的部门。')
                org = info['datas'].get(uid)
            if not isinstance(org, str) or not org.strip():
                raise Stop('同名记录缺少部门，不能发送。')
            if re.split(r'[-/＞>]', org)[-1].strip() == dept:
                found.add(uid)
    if len(found) != 1:
        raise Stop('通讯录未唯一匹配王翰（综合处），不能发送。')
    return found.pop()


def reminder_records():
    # Use the same explicitly labelled estimate as this project's query view.
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from current_stats import enrich
    return enrich({'data_as_of': DATA_AS_OF, 'records': load_records()})


def compose(rows):
    snapshot = reminder_records()
    records = {r['source_row']: r for r in snapshot['records']}
    if not rows or len(rows) != len(set(rows)):
        raise Stop('请选择不重复的源表行号。')
    lines = [f"测试收件人：王翰（综合处）。统计截至 {snapshot['statistics_date']}（推算）。", snapshot['estimate_note']]
    for i in rows:
        r = records.get(i)
        if not r or r['display_status'] not in ('已逾期', '风险预警事项'):
            raise Stop(f'第 {i} 行不在可提醒的风险范围中。')
        elapsed, limit = r['estimated_elapsed'], r['completion_deadline_workdays']
        risk = f'已逾期 {elapsed-limit} 个工作日' if elapsed > limit else '今日到期' if elapsed == limit else f'即将逾期，剩余 {limit-elapsed} 个工作日'
        lines.append(f"第 {i} 行「{r['matter_name']}」｜{r['department']}｜{r['current_flow_node']}。"
                     f'申报结束后已过 {elapsed} 个工作日，办理期限 {limit} 个工作日，{risk}。')
    return {'title': '事项提醒（独立版测试）', 'content': '\n'.join(lines), 'isSendImage': False}


def state():
    root = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state') / 'matter-reminder-direct'
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(root / 'preview.sqlite3', timeout=5)
    db.execute('CREATE TABLE IF NOT EXISTS preview(id TEXT PRIMARY KEY, owner TEXT, until INTEGER, payload TEXT, used INTEGER)')
    db.execute('DELETE FROM preview WHERE until < ?', (time.time(),))
    db.commit()
    return db


def owner(identity):
    return hashlib.sha256(identity.encode()).hexdigest()


def preview(rows):
    body = compose(rows)
    identity = actor()
    body['toUsers'] = recipient(login(identity))
    key = secrets.token_hex(16)
    with closing(state()) as db, db:
        db.execute('INSERT INTO preview VALUES (?, ?, ?, ?, 0)',
                   (key, owner(identity), int(time.time()) + TTL, json.dumps(body)))
    return {'status': 'preview_only', 'preview_id': key, 'recipient': '王翰（综合处）',
            'title': body['title'], 'content': body['content'], 'expires_in_minutes': TTL // 60}


def send(key):
    identity = actor()
    with closing(state()) as db:
        args = (key, owner(identity), time.time())
        cond = 'id=? AND owner=? AND until>=? AND used=0'
        row = db.execute('SELECT payload FROM preview WHERE ' + cond, args).fetchone()
        if row is None:
            raise Stop('预览不存在、已过期、已使用或不属于当前身份。')
        body = json.loads(row[0])
        token = login(identity)
        # Claim before POST: two confirmations or an ambiguous timeout must never resend this preview.
        with db:
            if db.execute('UPDATE preview SET used=1 WHERE ' + cond, (key, owner(identity), time.time())).rowcount != 1:
                raise Stop('预览已失效，未发送。')
    try:
        result = request(SEND, token=token, method='POST', body=body, timeout=30, action='京办消息发送')
    except Stop as exc:
        raise Stop(f'{exc} 未确认受理，先核对回执，不要重发。') from None
    data = result.get('data')
    message_id = data.get('messageId') if isinstance(data, dict) else None
    if str(result.get('code')) != '0' or not isinstance(message_id, str) or not message_id.strip():
        raise Stop('未取得明确成功回执，不得报告成功或重发。')
    return {'status': 'accepted', 'message_id': message_id, 'recipient': '王翰（综合处）'}


def main():
    p = argparse.ArgumentParser()
    commands = p.add_subparsers(dest='command', required=True)
    commands.add_parser('preview').add_argument('--rows', nargs='+', type=int, required=True)
    s = commands.add_parser('send')
    s.add_argument('--preview-id', required=True)
    s.add_argument('--confirmed', action='store_true', required=True)
    a = p.parse_args()
    try:
        result = preview(a.rows) if a.command == 'preview' else send(a.preview_id)
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(json.dumps({'error': str(exc) if isinstance(exc, Stop) else '数据或预览存储异常，停止操作。'}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
