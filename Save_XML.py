"""Archive Safety Keeper response exports from a local folder."""
import argparse
import hashlib
import os
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
FIELDS = {"LOC_VENTILA_ID", "VENTILA_DATE", "COMP_CODE", "WRT_DEPTNM"}


def archive(source, destination):
    raw = source.read_bytes()
    root = ET.fromstring(raw)
    code = root.find("./{*}Parameters/{*}Parameter[@id='ErrorCode']")
    ds = root.findall("./{*}Dataset[@id='ds_List']")
    if code is None or code.text != "0" or len(ds) != 1:
        raise ValueError("정상 조회 결과가 아닙니다")
    columns = {c.get("id") for c in ds[0].findall("./{*}ColumnInfo/{*}Column")}
    if not FIELDS <= columns:
        raise ValueError("국소배기장치 조회 결과가 아닙니다")
    # Keep only the success indicator and the matching result dataset.
    clean = ET.Element(root.tag)
    ns = root.tag.rpartition("}")[0] + "}" if "}" in root.tag else ""
    params = ET.SubElement(clean, ns + "Parameters")
    params.append(code)
    clean.append(ds[0])
    data = ET.tostring(clean, encoding="utf-8", xml_declaration=True)
    digest = hashlib.sha256(data).hexdigest()
    destination.mkdir(parents=True, exist_ok=True)
    if next(destination.glob("*_" + digest + ".xml"), None):
        return False
    final = destination / (datetime.now().strftime("ventilation_%Y%m%d_%H%M%S") + "_" + digest + ".xml")
    with tempfile.NamedTemporaryFile(dir=destination, delete=False, suffix=".part") as f:
        name = f.name
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            Path(name).unlink()
            raise
    try:
        os.replace(name, final)
    finally:
        if Path(name).exists():
            Path(name).unlink()
    print("저장:", final.name, flush=True)
    return True


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--inbox", type=Path, default=BASE/"incoming")
    cli.add_argument("--out", type=Path, default=BASE/"archive")
    arg = cli.parse_args()
    if arg.inbox.resolve() == arg.out.resolve():
        cli.error("입력과 보관 폴더는 다르게 지정하세요.")
    arg.inbox.mkdir(parents=True, exist_ok=True)
    seen = {}
    print("입력:", arg.inbox, "\n보관:", arg.out, "\n종료: Ctrl+C", flush=True)
    while True:
        try:
            for path in arg.inbox.glob("*.xml"):
                try:
                    stat = path.stat()
                    sig = stat.st_mtime_ns, stat.st_size
                    if seen.get(path) == sig:
                        continue
                    archive(path, arg.out)
                    seen[path] = sig
                except (ET.ParseError, ValueError) as exc:
                    if seen.get(path) != sig:
                        print("대기:", path.name, str(exc), flush=True)
                    seen[path] = sig
                except OSError as exc:
                    print("파일 접근 재시도:", exc, file=sys.stderr)
        except OSError as exc:
            print("폴더 접근 재시도:", exc, file=sys.stderr)
        time.sleep(3)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
