"""Safety Quest: XPlatform XML to SQLite collector (offline, read-only import).

Usage:
  python SafetyKeeper_Collector.py import path/to/response.xml
  python SafetyKeeper_Collector.py report --year 2026
  python SafetyKeeper_Collector.py report --year 2026 --team DRP기술연구팀

No credentials, network requests, employee names, or employee IDs are stored.
"""
import argparse
import csv
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

DB_DEFAULT = Path(__file__).with_name('SafetyQuest.db')
REQUIRED = {'LOC_VENTILA_ID', 'VENTILA_DATE', 'COMP_CODE', 'WRT_DEPTNM'}
FIELDS = ('LOC_VENTILA_ID', 'GUBUN', 'VENTILA_DATE', 'COMP_CODE',
          'WRT_DEPTNM', 'WRT_DEPTCD', 'VENTILA_YN', 'VEN_ITEM01',
          'VEN_ITEM02', 'VEN_ITEM03', 'FILE_NAME')


def local_name(tag):
    return tag.rsplit('}', 1)[-1]


def children(element, name):
    return [node for node in element if local_name(node.tag) == name]


def _dechunk(body):
    """Decode RFC 9112 chunked bytes, checking exact byte lengths.

    Never strip arbitrary hex-looking lines: they may be real XML content.
    """
    pos = 0
    result = bytearray()
    while True:
        line_end = body.find(b"\r\n", pos)
        if line_end < 0:
            raise ValueError("청크 크기 줄에 CRLF가 없습니다. Fiddler Raw 원본을 저장해 주세요.")
        size_line = body[pos:line_end].split(b";", 1)[0].strip()
        if not re.fullmatch(rb"[0-9a-fA-F]+", size_line):
            raise ValueError("유효하지 않은 HTTP 청크 크기입니다.")
        size = int(size_line, 16)
        pos = line_end + 2
        if size == 0:
            # Optional trailer fields end in a blank line; truncated capture
            # may end right after the zero-size chunk CRLF.
            tail = body[pos:]
            if tail and tail != b"\r\n" and not tail.endswith(b"\r\n\r\n"):
                raise ValueError("청크 종료 뒤에 예상치 못한 데이터가 있습니다.")
            return bytes(result)
        if pos + size + 2 > len(body):
            raise ValueError("청크 길이가 실제 데이터보다 큽니다. 복사 과정에서 바이트가 누락되었을 수 있습니다.")
        result.extend(body[pos:pos + size])
        pos += size
        if body[pos:pos + 2] != b"\r\n":
            raise ValueError("청크 경계가 맞지 않습니다. 줄바꿈이나 인코딩이 변경된 원본일 수 있습니다.")
        pos += 2


def _read_xml_bytes(path):
    data = Path(path).read_bytes()
    # A plain XML response is the preferred input.
    if data.lstrip(b"\xef\xbb\xbf\r\n\t ").startswith(b"<?xml") or data.lstrip(b"\xef\xbb\xbf\r\n\t ").startswith(b"<Root"):
        return data
    # Full HTTP message with headers: use the declared transfer encoding.
    if data.startswith(b"HTTP/"):
        boundary = data.find(b"\r\n\r\n")
        if boundary < 0:
            raise ValueError("HTTP 헤더 경계를 찾을 수 없습니다.")
        headers, body = data[:boundary].lower(), data[boundary + 4:]
        if b"transfer-encoding: chunked" in headers:
            return _dechunk(body)
        return body
    # Bare chunked body (e.g. Fiddler Raw without HTTP headers).
    if re.match(rb"^[0-9a-fA-F]+(?:;[^\r\n]*)?\r\n", data):
        return _dechunk(data)
    raise ValueError("XML 또는 정상적인 HTTP 청크 본문이 아닙니다. Raw 응답을 파일로 저장하세요.")


def extract_rows(path):
    # XML is parsed locally; request XML (ds_cond/fsp_ds_cmd) is not imported.
    raw_xml = _read_xml_bytes(path)
    root = ET.fromstring(raw_xml)
    datasets = [n for n in root.iter() if local_name(n.tag) == 'Dataset'
                and n.attrib.get('id') == 'ds_List']
    if not datasets:
        raise ValueError('Response XML에서 Dataset id="ds_List"를 찾지 못했습니다. Request XML인지 확인하세요.')
    output = []
    for ds in datasets:
        definitions = set()
        for info in children(ds, 'ColumnInfo'):
            definitions.update(c.attrib.get('id') for c in children(info, 'Column'))
        if not REQUIRED.issubset(definitions):
            raise ValueError('국소배기장치 필수 컬럼이 없습니다: ' + ', '.join(sorted(REQUIRED - definitions)))
        for rows_node in children(ds, 'Rows'):
            for row in children(rows_node, 'Row'):
                values = {col.attrib.get('id'): (col.text or '').strip()
                          for col in children(row, 'Col')}
                if not any(values.values()):
                    continue
                record = {key: values.get(key, '') for key in FIELDS}
                if not record['LOC_VENTILA_ID'] or not record['COMP_CODE']:
                    raise ValueError('점검 ID 또는 사업장 코드가 없는 행이 있습니다.')
                month = record['VENTILA_DATE']
                if len(month) != 6 or not month.isdigit() or not 1 <= int(month[4:]) <= 12:
                    raise ValueError(f'잘못된 기준월: {month!r}')
                output.append(record)
    return output


def connect(db):
    con = sqlite3.connect(db)
    con.execute('''CREATE TABLE IF NOT EXISTS ventilation_inspection (
        comp_code TEXT NOT NULL,
        inspection_id TEXT NOT NULL,
        reference_month TEXT NOT NULL,
        source_team_name TEXT NOT NULL,
        source_team_code TEXT,
        gubun TEXT,
        status_code TEXT,
        item01 TEXT,
        item02 TEXT,
        item03 TEXT,
        attachment_name TEXT,
        collected_at TEXT NOT NULL,
        PRIMARY KEY (comp_code, inspection_id)
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS import_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_name TEXT NOT NULL,
        imported_at TEXT NOT NULL,
        row_count INTEGER NOT NULL
    )''')
    return con


def import_xml(path, db):
    rows = extract_rows(path)
    timestamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
    con = connect(db)
    try:
        with con:
            for r in rows:
                con.execute('''INSERT INTO ventilation_inspection (
                    comp_code, inspection_id, reference_month, source_team_name,
                    source_team_code, gubun, status_code, item01, item02, item03,
                    attachment_name, collected_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(comp_code, inspection_id) DO UPDATE SET
                    reference_month=excluded.reference_month,
                    source_team_name=excluded.source_team_name,
                    source_team_code=excluded.source_team_code,
                    gubun=excluded.gubun,
                    status_code=excluded.status_code,
                    item01=excluded.item01,
                    item02=excluded.item02,
                    item03=excluded.item03,
                    attachment_name=excluded.attachment_name,
                    collected_at=excluded.collected_at''',
                    (r['COMP_CODE'], r['LOC_VENTILA_ID'], r['VENTILA_DATE'],
                     r['WRT_DEPTNM'], r['WRT_DEPTCD'], r['GUBUN'],
                     r['VENTILA_YN'], r['VEN_ITEM01'], r['VEN_ITEM02'],
                     r['VEN_ITEM03'], r['FILE_NAME'], timestamp))
            con.execute('INSERT INTO import_log (file_name, imported_at, row_count) VALUES (?, ?, ?)',
                        (Path(path).name, timestamp, len(rows)))
    finally:
        con.close()
    print(f'가져온 행: {len(rows)} / DB: {db}')
    print('주의: 등록 건수만 집계하며 점검 완료 여부는 상태 코드 정의 확인 전까지 판정하지 않습니다.')


def report(db, year, team, output):
    con = connect(db)
    try:
        query = '''SELECT source_team_name, reference_month, COUNT(*)
                   FROM ventilation_inspection WHERE substr(reference_month,1,4)=?'''
        params = [str(year)]
        if team:
            query += ' AND source_team_name=?'
            params.append(team)
        query += ' GROUP BY source_team_name, reference_month ORDER BY source_team_name, reference_month'
        rows = con.execute(query, params).fetchall()
    finally:
        con.close()
    print('팀명 | 기준월 | 등록 건수')
    for row in rows:
        print(' | '.join(map(str, row)))
    print(f'집계 행: {len(rows)}')
    if output:
        with open(output, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['팀명', '기준월', '등록 건수'])
            writer.writerows(rows)
        print(f'CSV 저장: {output}')


def main():
    parser = argparse.ArgumentParser(description='Safety Keeper 국소배기장치 XML 수집기')
    parser.add_argument('--db', type=Path, default=DB_DEFAULT, help='SQLite 저장 위치')
    sub = parser.add_subparsers(dest='command', required=True)
    imp = sub.add_parser('import', help='Response XML 가져오기')
    imp.add_argument('xml', type=Path)
    rep = sub.add_parser('report', help='팀별 월간 등록 건수')
    rep.add_argument('--year', type=int, required=True)
    rep.add_argument('--team', default=None)
    rep.add_argument('--csv', type=Path, default=None)
    args = parser.parse_args()
    try:
        if args.command == 'import':
            import_xml(args.xml, args.db)
        else:
            report(args.db, args.year, args.team, args.csv)
    except (OSError, ET.ParseError, ValueError, sqlite3.Error) as exc:
        print(f'오류: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
