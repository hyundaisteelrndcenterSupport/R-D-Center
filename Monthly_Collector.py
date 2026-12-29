"""Current-month Safety Keeper collection. Run with --help for options."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

import SafetyKeeper_Collector as dbio

BASE = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))
COLLECT_SECONDS = 3600


def period(now=None):
    return (now or datetime.now(KST)).astimezone(KST).strftime('%Y%m')


def request_body(template, month):
    root = ET.parse(template).getroot()
    fields = {e.get('id'): e for e in root.findall('./{*}Parameters/{*}Parameter')}
    for name, node in fields.items():
        if name.lower() in {'jsessionid', 'scouter', 'gv_user_id', 'fsp_logid', 'authorization', 'cookie'}:
            raise ValueError('사용자 또는 세션 식별자가 포함된 양식입니다. 연계용 조회 양식을 사용하세요.')
    fields['arg_FROM_DATE'].text = fields['arg_TO_DATE'].text = month
    found = root.findall('./{*}Dataset[@id="ds_cond"]/{*}Rows/{*}Row')
    if len(found) != 1:
        raise ValueError('조회 조건은 한 행이어야 합니다.')
    cols = {e.get('id'): e for e in found[0]}
    if (cols['COMP_CODE'].text or '').strip():
        raise ValueError('선택된 양식이 전체 사업장 조회 양식인지 확인하세요.')
    cols['FROM_DATE'].text = cols['TO_DATE'].text = month
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def download(url, body, directory):
    # Use the current Windows identity only when the configured service supports it.
    u = urlsplit(url)
    if u.scheme != 'https' or not u.hostname or u.username or u.password or u.fragment:
        raise ValueError('연계 주소는 계정정보를 포함하지 않는 HTTPS 주소여야 합니다.')
    path = directory / 'response.xml'
    request = directory / 'query.xml'
    request.write_bytes(body)
    env = dict(os.environ, SQ_URL=url, SQ_REQ=str(request), SQ_OUT=str(path))
    script = """
$ErrorActionPreference = 'Stop'
try {
  Invoke-WebRequest -Uri $env:SQ_URL -Method Post -InFile $env:SQ_REQ -ContentType 'text/xml; charset=UTF-8' -UseDefaultCredentials -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 45 -OutFile $env:SQ_OUT
} catch {
  [Console]::Error.WriteLine('HTTP request failed. Check the approved URL and Windows authentication.')
  exit 1
}
"""
    subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
                   env=env, check=True, timeout=60)
    return path


def import_month(file, month, database):
    raw = dbio._read_xml_bytes(file)
    root = ET.fromstring(raw)
    codes = [p.text for p in root.findall('./{*}Parameters/{*}Parameter[@id="ErrorCode"]')]
    if codes != ['0']:
        raise ValueError('정상 조회 응답(ErrorCode=0)을 확인하지 못했습니다.')
    rows = dbio.extract_rows(file)
    if any(row['VENTILA_DATE'] != month for row in rows):
        raise ValueError('응답에 조회월 이외의 데이터가 있습니다.')
    keys = {(row['COMP_CODE'], row['LOC_VENTILA_ID']) for row in rows}
    if len(keys) != len(rows):
        raise ValueError('응답 안에 중복 점검 키가 있습니다.')
    # Preserve older months if a source unexpectedly reuses a key across months.
    con = dbio.connect(database)
    try:
        existing = con.execute('SELECT comp_code,inspection_id FROM ventilation_inspection WHERE reference_month <> ?', (month,))
        if any(key in keys for key in existing):
            raise ValueError('과거 월과 점검 키가 겹쳐 저장을 중단했습니다.')
    finally:
        con.close()
    dbio.import_xml(file, database)
    return len(rows), sorted({row['COMP_CODE'] for row in rows})


def write_state(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(path)


def main():
    ap = argparse.ArgumentParser(description='당월 국소배기장치 수집')
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument('--url', help='Windows 통합인증이 허용된 XML 조회 서비스')
    source.add_argument('--file', type=Path, help='저장된 당월 응답의 1회 검증·적재')
    ap.add_argument('--template', type=Path, default=BASE/'monthly_query.xml')
    ap.add_argument('--db', type=Path, default=BASE/'SafetyQuest.db')
    ap.add_argument('--hourly', action='store_true', help='첫 성공 후 매시간 반복')
    opt = ap.parse_args()
    if opt.hourly and opt.file:
        ap.error('--file은 동일 파일을 재수집하지 않도록 1회 실행만 지원합니다.')
    status = opt.db.with_suffix('.collection.json')
    try:
        state = json.loads(status.read_text(encoding='utf-8'))
        if not isinstance(state, dict):
            state = {}
    except (OSError, ValueError):
        state = {}
    clock = time.monotonic()
    started = False
    while True:
        month = period()
        stamp = lambda: datetime.now(KST).isoformat(timespec='seconds')
        state.update(month=month, last_attempt=stamp())
        try:
            with tempfile.TemporaryDirectory() as work:
                directory = Path(work)
                if opt.file:
                    # Take a stable copy for validation and import.
                    file = directory / 'response.xml'
                    file.write_bytes(opt.file.read_bytes())
                else:
                    file = download(opt.url, request_body(opt.template, month), directory)
                count, sites = import_month(file, month, opt.db)
            state.update(ok=True, last_success=stamp(), success_month=month, rows=count, sites=sites, error=None)
            started = True
            print(f'{month} 조회 성공 / {count}건 / 응답에 포함된 사업장 {len(sites)}곳', flush=True)
        except (OSError, ValueError, ET.ParseError, KeyError, sqlite3.Error, subprocess.SubprocessError) as exc:
            state.update(ok=False, error=type(exc).__name__)
            print(f'수집 실패: {exc}', file=sys.stderr, flush=True)
        write_state(status, state)
        if not opt.hourly or not started:
            return 0 if state['ok'] else 1
        clock += COLLECT_SECONDS
        while clock <= time.monotonic():
            clock += COLLECT_SECONDS
        time.sleep(max(0, clock - time.monotonic()))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('수집 종료')
