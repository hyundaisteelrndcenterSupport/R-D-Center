# -*- coding: utf-8 -*-
"""Safety Quest | My Quest — Windows desktop widget.

Preview (default): python SQ_Widget.py
Live: python SQ_Widget.py --live
Standard frame: --window. Ignore settings: --safe.
Shortcuts: Ctrl+wheel zoom, Shift+wheel opacity, Ctrl+0 reset zoom, F5 reload.
Preview fictional data: python SQ_Widget.py --demo --safe
Optional files beside this script: safetyquest_user_data.json,
safetyquest_user_settings.json. Python standard library only.
"""
import sys
import faulthandler
def stage(msg):
    if sys.stdout:
        print("[SQ] " + msg, flush=True)

stage("01 Python " + sys.version.split()[0])
if __name__ == "__main__" and sys.stderr:
    try:
        faulthandler.dump_traceback_later(10, file=sys.stderr)
    except Exception:
        pass
import argparse
import datetime as dt
import json
import math
import os
import queue
import threading
import time
import traceback
import tempfile
from functools import partial

def report_failure(kind, error, tb):
    trace = "".join(traceback.format_exception(kind, error, tb))
    location = ""
    try:
        import os
        directory = os.path.join(tempfile.gettempdir(), "SafetyQuest")
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, "error.log")
        with open(path, "w", encoding="utf-8") as f:
            f.write(sys.version + "\n" + trace)
        location = "\n\n" + path
    except Exception:
        pass
    if sys.stderr:
        try:
            print(trace, file=sys.stderr)
        except Exception:
            pass
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, kind.__name__ + " - " + str(error) + location,
                                         "Safety Quest 실행 오류", 0x10010)

if __name__ == "__main__":
    sys.excepthook = report_failure

stage("02 importing Tk")
import tkinter as tk
from tkinter import ttk, font as tkfont
from pathlib import Path


BASE = Path(__file__).resolve().parent
DATA = BASE / "safetyquest_user_data.json"
SETTINGS = BASE / "safetyquest_widget_settings.json"
OLD_SETTINGS = BASE / "safetyquest_user_settings.json"
API = "http://127.0.0.1:8765/api/status"
BG, BAR, CARD, INNER = "#0d1d2c", "#1b3a53", "#192f44", "#112538"
BORDER, FG, SOFT, DIM = "#2f4b63", "#f3f8ff", "#b2c6d7", "#90aabe"
CYAN, BLUE, AMBER, RED = "#58e6c8", "#79c6ff", "#ffc383", "#ff9894"
HOVER, TRACK = "#213e56", "#284358"
DEFAULT = dict(width=420, height=660, zoom=100, alpha=1.0, topmost=True,
               motion=True, team="", x=None, y=None)
KST = dt.timezone(dt.timedelta(hours=9))
QUESTS = (
    ("education", "법정 안전보건교육", "정기안전보건교육 / MSDS 교육 / 특별안전보건교육"),
    ("drill", "비상대응훈련", ""),
    ("inspection", "월별 점검 현황", "산업환기장치 / 특별관리물질 취급일지 / AED"),
    ("risk", "위험성 평가 개정", ""),
    ("site", "현장 안전점검 등록", ""),
)
STATUS = {"complete": ("완료", CYAN), "incomplete": ("미완료", AMBER),
          "partial": ("진행 중", BLUE), "unlinked": ("미연동", DIM)}
LOGO = "iVBORw0KGgoAAAANSUhEUgAAABsAAAAYCAMAAAA8nnbJAAAAAXNSR0IArs4c6QAAAARnQU1BAACxjwv8YQUAAADDUExURf///////////////////////wAAAP///////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////3DWoo8AAABBdFJOUymorayyYAAjsWY++/+ONZk8+YszlhIvPUMyHAOJJ5TZ8vj15Ks76Mj6/vHwpFYkIEKK1jgboy0IoTr8JZ6doppdcKLMXgAAAAlwSFlzAAAD2AAAA9gBbkdjNQAAAKRJREFUKFNjYGBkYmZmZmFlgwN2sAgHJxsDFzcPCPAi5PggIvxsDAKCYJYQQk4YIiJCazlRMXEJSSlpTDkZWTl5BUVuJWUVVT5FNDl5NTDFw8OjpK6BJocJqCOnqaUNCS4MOW0dXT19A0N5LHJGxhCfm5hiyMmbwYLF3AJdDinMLCGWYpWTRA8zAmFNPTkuKzALa1qy5rextbW100XI6duDRRzYACf8IxNtWJc1AAAAAElFTkSuQmCC"


def read_json(path, default):
    try:
        with open(path, encoding="utf-8-sig") as stream:
            obj = json.load(stream)
            return obj if isinstance(obj, dict) else default
    except (OSError, ValueError):
        return default


def clamp(value, low, high):
    return min(high, max(low, value))


def integer(value, fallback):
    try:
        return int(round(float(value)))
    except (ValueError, TypeError, OverflowError):
        return fallback


def write_settings(values):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False,
                                         dir=SETTINGS.parent, prefix="sq_", suffix=".tmp") as fp:
            tmp = fp.name
            json.dump(values, fp, indent=2, ensure_ascii=False)
        os.replace(tmp, SETTINGS)
        return True
    except OSError:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass
        return False


def status_of(obj):
    s = obj.get("status", "unlinked") if isinstance(obj, dict) else "unlinked"
    return s if isinstance(s, str) and s in STATUS else "unlinked"


def as_lines(value):
    if isinstance(value, str):
        return value.splitlines()
    if isinstance(value, list):
        return [str(item) for item in value]
    return []


def demo_data():
    """Explicitly fictional data; never mixed with actual records."""
    deadline = "2026.12.31"
    team = {
        "quarter": "4분기",
        "employee": "사용자",
        "role": "테스트 계정",
        "education": {"status": "incomplete", "deadline": deadline,
            "checkpoint": ["정기안전보건교육 (이수자/대상: 11/25) : 미완료",
                           "MSDS교육 (이수자/대상: 11/25) : 미완료",
                           "특별안전보건교육 (이수자/대상: 0/1) : 미완료"],
            "detail": ["정기안전보건교육 : 진행중 (이수자 / 교육대상 : 11 / 25, 이수율 : 44%)",
                       "[미이수자] 예시 대상자 14명", "[기한 : 2026.12.31]",
                       "MSDS교육 : 진행중 (이수자 / 교육대상 : 11 / 25, 이수율 : 44%)",
                       "[미이수자] 예시 대상자 14명", "[기한 : 2026.12.31]",
                       "특별안전보건교육 : 진행중 (이수자 / 교육대상 : 0 / 1, 이수율 : 0%)",
                       "[미이수자] 예시 대상자 1명", "1) 예시 대상자 : 공통 (4hr / 8hr), 작업 (16hr / 32hr)"]},
        "drill": {"status": "incomplete", "deadline": deadline,
            "checkpoint": ["비상대응훈련 실시 : 미실시"],
            "detail": ["계획/결과 등록 : 미등록", "참여인원 : 40% (참여자/대상 : 4/10)"]},
        "inspection": {"status": "incomplete", "deadline": deadline,
            "checkpoint": ["산업환기장치 점검 : 미등록", "특별관리물질 취급일지 등록 : 미등록"],
            "detail": ["산업환기장치 점검 : 미등록", "특별관리물질 취급일지 등록 : 미등록", "AED 점검 : 완료"]},
        "risk": {"status": "partial", "deadline": deadline,
            "checkpoint": ["위험성 평가 개정 현황 (개정/대상 : 1/3) : 진행중"],
            "detail": ["[전체 현황 : 개정완료 / 대상 위험성 평가 : 1 / 3, 진행률 : 33.3%]",
                       "R-EX-000001 : 개정완료", "R-EX-000002 [개정완료일 : 2026.12.31] : 진행중",
                       "R-EX-000003 [개정완료일 : 2026.12.31] : 진행중"]},
        "site": {"status": "partial", "deadline": deadline,
            "checkpoint": ["안전점검 등록 현황 (등록/기준 : 26/36) : 진행중"],
            "detail": ["Leader's Contact : 완료 (달성인원 / 대상인원 : 2 / 2, 진행률 : 100%)",
                       "일반/연구직 점검 : 진행중 (완료횟수 / 계획 : 26 / 36, 진행률 : 72.2%)"]},
    }
    done = {"quarter": "4분기", "employee": "사용자", "role": "테스트 계정"}
    for key, _, _ in QUESTS:
        done[key] = {"status": "complete", "detail": ["예시 업무 완료"]}
    done["education"]["detail"] = ["정기안전보건교육 : 완료 (이수자 / 교육대상 : 25 / 25, 100%)",
                                  "MSDS교육 : 완료 (이수자 / 교육대상 : 25 / 25, 100%)",
                                  "특별안전보건교육 : 완료 (이수자 / 교육대상 : 2 / 2, 100%)"]
    done["inspection"]["detail"] = ["산업환기장치 점검 : 완료", "특별관리물질 취급일지 등록 : 완료", "AED 점검 : 완료"]
    done["drill"]["detail"] = ["계획/결과 등록 : 완료", "참여인원 : 70% (참여자/대상 : 7/10)"]
    done["risk"]["detail"] = ["[전체 현황 : 개정완료 / 대상 위험성 평가 : 3 / 3, 진행률 : 100%]",
                            "R-EX-000001 : 개정완료", "R-EX-000002 : 개정완료", "R-EX-000003 : 개정완료"]
    done["site"]["detail"] = ["Leader's Contact : 완료 (2 / 2, 100%)", "일반/연구직 점검 : 완료 (36 / 36, 100%)"]
    mixed = {"quarter": "4분기", "employee": "예시 사용자", "role": "안전보건 담당"}
    for key, _, _ in QUESTS:
        mixed[key] = (done if key in ("drill", "risk") else team)[key]
    return {"teams": {"R&D안전인프라팀": mixed, "예시 안전인프라팀": team, "예시 완료팀": done}}


ICONS = {
    'gear': 'iVBORw0KGgoAAAANSUhEUgAAABMAAAATCAYAAAByUDbMAAAABmJLR0QA/wD/AP+gvaeTAAACf0lEQVQ4ja2UT0hUURTGf+e90ZmRSG1w61QQCmlQi7Rl+7ZBEEiQULaTKJPaRJuohbsUQSghCJFWLoOWZS1E7C9henWnc69D0dw3OvNOi/mDNVYEfpsL597z3XO/754D+wj52+bXzagrEehjFWkS1Z1SLJeOdqQ+/+l88HtgzRV7lp3vBAhF+xROEPNC4UQo2gew7Hznmiv2/LWy1U1/VgLmQIqIPkC5CEg2k+4x1r9TtCwqzxC5AZrUmHOHO9IvGypbd8XeChEzoLMo9xAWYnQQIEYHRWQR4S7oLDAjAXPrrtjb8N5l5zuNjZyxfhJgY0MP7KVLLW6snzQ2cjVJGmByftRYv11PyOfbV3P+jnF+ei3nb5t8vr1GaKzfMa4w0qDZ182oKxTtU9HrIrKYPZQeMPl8O+XkQkUKmQftB0qExVPZtrYt4/w0ykmUh2WV+aMdqc8BQBjoFMK4IIGqjgNQSl4VEB+njmczqfPbpI4DCeLkFYBY9VG1nPEw0Km6AQoJFcaymXTv4UzLq+qhLkXednfId4BjGfkmyBuUboAjmZbX2Uy6V4UxhUSdTKAkyrCxfmnFFvqrZJ9AT3+xerBikLYqehrRjwCrtnDGWL8kyrBAqU5WjuUyyhBAIHINIJZoAig1E31Ys9HzhEbvge0S6QkAERlSNEYZKsdyudFNVxgx1u/U3FzZ2mozOT9qnH9inL+17LR1l5vbJudH9/wW+/HP6h3QTNAKmgSajPWTPoyccX66puGKLfQb56d9GG1VL2wCTVbyqMq8C7/0pupDFb0gSFjrTUARnqJyc6/ebMDuqWFyfsBY/8PkovuV1Q/UJPnn1Pgd/zvP9hU/AR5QjscUN8OlAAAAAElFTkSuQmCC',
    'pin': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAAABmJLR0QA/wD/AP+gvaeTAAABBklEQVQ4jc2TPU7DQBSEv7dQEDdIoYczcIAcIV0kBDegi0SBlBNQUIcqLQIpt3DJBVJmXWct0XitFPsoMOCsnWBFQeIrZ2Zn/+G/IbGQ5cW1Yu52DwqP5/3kpa4dx6GgWEEvUZ4xkkbmAOEmQNZpmcuVn1rn01i3zqfLlZ+2jTHtS5cFIknTkESQReeifWgvEu0D2uJo5f1eZF0xAiYCs0b/pzapMtuxeTm0zq+tK8ZbM64YW+fXNi+H0ST1kH8FRiDv3wHVEwAVKX+SegrML856V1/KxjsKhnsTdF4/HkVuK/dpMytvO7cXkzk/y5xvnFfMH1//HjT+WoxCOEiRHMlDl6KD8QFB6WBnABj+mwAAAABJRU5ErkJggg==',
    'pin_on': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAAABmJLR0QA/wD/AP+gvaeTAAAA30lEQVQ4jWNgGGyAEZtg9Itjuv//MbFh1cD079dSCavL6OIs2BT//cfsy8DwvxWrQf+YqhgYGDAMYsKm+IXkty4GBoaHWKQePpf83o1ND1aDDjA6/vnPwPAeXfw/A8P7A4yOf4g2iByA0yBGRkw5bGJ4DYp8dqKA4T+DHobEfwa98GcnKrBajM2Q/wwM/bhshpjHULlSyqIDp0Ghj49xsjAzLUTV9F8TopDxOrL4n7//4lfLWn3HZyEKiHh+Ym7E8xNzCamjfawNmEFY8xoy+P+f8R9VDGJg/tNBUA01AQC9lD/8tISqEQAAAABJRU5ErkJggg==',
    'min': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAAABmJLR0QA/wD/AP+gvaeTAAAAOklEQVQ4jWNgGAWjgHLACGM8+fRJ+M8vliZGRkYWYjT+////DwvbnzoZPr63DAwMDEy0cuEoGAXkAABxPgwEkexgzAAAAABJRU5ErkJggg==',
    'close': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAAABmJLR0QA/wD/AP+gvaeTAAAAtklEQVQ4jeWTQQ7CIBBFP40Lm9SNB/BudGWiBzLpxVwWdlKnSwejzbjQRtMEqCz1ryBD3vwPA/A/OnayyjlTfG6ck6pUvmuJ6xDEEuuy8CfnpIp2s8TaEN9t77fTWktcG+KbJdYp10FYrAEAqBhMgEYptYfIdVxv1svDLDdTmCUeDPEQcjKqiBUBQKK+31rE3Lzi7J7RpLG9x1fRci57FmTU7Od3TipzZp8aSEN8SQ5k7hf5YT0A5a+nifP+Hj0AAAAASUVORK5CYII=',
    'refresh': 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAABmJLR0QA/wD/AP+gvaeTAAABTklEQVQ4jb2SMUsDQRSE5+1tjFHCSVQQo4EgNkLa2Av+Axt/hEW0F+wVRfwRqey1tLPTwjJgLo1Fbk0QvdNcdizMxSMJ0YD4qtld5nvzdhf4qyIpJGVSn46FZ8LDnjyaBKBiIZAsIHnPDy8nSdIHkEgB2AFQExH+FtDvVPeDGxGsifNRsiQBoOC6rZ9gKqHXSSzbaMpHN23QTZuGCSqDBpLy2Ay24rXubSrPhItktCG6+xQfrrpuaxBQb74tiVJXAFJ9gIjYuh9Qi/OyMpd9Hhc5pURHidETr8CHCNgcZwaADlCGyP0QgCJVgVRIqtHWr/kFckDY6hDAtqfPACx45v1k1D8gKZ4JTgHknNfMxXfyRNVMUNDENQCf5LEibzuO0posA7IPIKfB7fz8TGMkAAAaDWbsbLAHql2AJQAKlDsoW7XtzHmxKOHYS/r3+gQTQovK299T+gAAAABJRU5ErkJggg==',
    'chev': 'iVBORw0KGgoAAAANSUhEUgAAAA8AAAAPCAYAAAA71pVKAAAABmJLR0QA/wD/AP+gvaeTAAAAcUlEQVQokWNgGAXkg0fvvk158O57NDa5B+++Rz96920KTs0P3vzUfPj2+9OHb77HoRj69lv4w7ffnz9+91MPr+3oBuDTyIjNgMfvfur9+/9vFwMDwyYGBgY/JkYmN1kh9kt4bUU34NHb78cJOnUUEA8AH/9GZ3ds2aQAAAAASUVORK5CYII=',
    'up': 'iVBORw0KGgoAAAANSUhEUgAAAA8AAAAPCAYAAAA71pVKAAAABmJLR0QA/wD/AP+gvaeTAAAAaUlEQVQokWNgGAXUAY/f/dR7+Pb7ycfvfurhUsOES+O///92MTAwXPz3/98ufAZgs/HFwzff4xgYGBgevf0W/uDN91cPX381JkkjDBBlwKN336Y8ePc9Gpvcg3ffox+9+zaFKOePAuwAAGBkS6jxgRqeAAAAAElFTkSuQmCC',
    'target': 'iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAAABmJLR0QA/wD/AP+gvaeTAAACXklEQVQ4jbWST2yMURTFf/ebdiEqEaE1409IJBaItqotKYll7WVeI2qL1HaIhE6mq2FlIWGpDZnGUqJ2/sZ806IqurPCfFMqkaCIMe9YdNDWVCLh7t69555377kH/lHYn4ppKXj+9lETwKaVO16nzfxfEbmo0GYoJegGGqrpjwYjBtmric5HC3uCeS/JXBQOgEaFNph0CtM+TPtMOiXY6GHMRWEGafFtXBQOuCj86qLCkZpAyXpK4TEXhWVXzKdrruaiQhtoFOxYLtFx0RVH14HPENBVBd4LKpy5srbzVbJY6DPTeeTbcmt2j89bzVAK9DAXb7904OWDNZh/jLEbGBQMSXRVAnvsXtxPDCfaLwDjEDs5T6O0FAi6pWAQM8ViwTng7Qx1Lbl458BwvDNTHyxpAb2zuvqzmAk0aKbutBT8JJqcHmsEGhRosvrBHoPB64m2T8lSPpss5bNDq7fPgF0W2gtgQfBMsKzau+Bqc2StnfS/HaBOXj+Jtqza+cbgQ8xr66xedhc4fGhqYulwfNeJ4fiuE4emJpYa1gvcBvBe24D3mxs7pn9pNOvYmzLrRTJ9K6eErSjr8xNXKvS7Yj5d9l8mgOWVuiCFZAa9GCM/3D7namSBHT1ThaO59V1RzKsV6Q7SQcx6BLcqFd96rbF9qicK+4BmvM/WFMZFYcZFYTlZLPQtashi/riLwrIrFfrnlmwh0EVhP2angXHBkIynMTPzXtsMeoFmzDK51e2ZWRvUIqpGMsq3mlnKxH7Bsirwg4wbeJ/94ebFJ6qxyoHpsSaAa6t2vp47wX+L7+/2GUSYdoJ8AAAAAElFTkSuQmCC',
    'complete26': 'iVBORw0KGgoAAAANSUhEUgAAABoAAAAaCAYAAACpSkzOAAAABmJLR0QA/wD/AP+gvaeTAAAENklEQVRIiaWWQWhcVRSG///c+96bTDqxEVJjFCwJ6MaFmnSVIC1UEEEs1Lp0WRcuXOhCF8K40UVduJN2K7iRIN0pjbZosnKahVCEQqdd1ElpoMFMM5n33r3nuEgzJu1MmtSzenDuPd/9z333nEPs085aIylutV1rvXAAMDGSxvRoLV7gTLmf/dzLOd04n0yOTlaDaRbF9V3rNFqbkodJv3GFJ8KBQHWry7XmbC0nKwDgu0F0OJ0Qh3GWYYQQ00TaEFvp5tLyFg0AOmbducmldp11fSzouF32tes4zCS6zCyDw5xFHFPRTYG/a7DO1kZWIfGImas4wR9W6lJO5lZxsdW6/s/VmQ/KgaDjdtmP3iiejuKYCqcAfdei3aZyWYUb/dSL2jCcTVNkokCcN3U3nEZbm0rv7Uyl7ExX7ToOR3FMJJkGwxmLtmCQ3wdBAECFG2rym0J+SQxnaDodxbG2gsN1q/fi9z6uNWdrTKJLhVNEcRKFXDTI6iDAw2ZRVxHkYuLtDUqcYje6xeZsbRfouF32OVnJzLIH6VrYS8Ve6sySSyncaWqSVsnKdON80gONNcMwAGxdvN0+iBIAEHJUSW4rM6CVpWEOAEZHJ6s9UDDNfDeIRRyjcvlAEGfv0eEnT/uwpyxgOYIzgY410wwA5Kw1kiiOOpxOqOjmQVIm3r1FyscACOG9noO4Twt5hToRxfGsNRIpbrUdAIjFcYG/u38leJ3QzwEQZvMa7PudflOuEhwHgOJW28l27fIiI9uPccfJXnCJfCsOb+6GyDGSXwJwgP2sFs89chBxGzB7CgBa64XzPU989NTO8yWYTZN8VbwNacCPInyZtHMAUoCLKOwLE/dIyfkv6NYL8hMjabxnEYG6LibPGKy3TGNYELoZkKcIfipiz5E4BaAK8moo+RkFfQupahyG+tugohhJo6RHaxEAlO4OJB7ZnWenpfIrA34AQArfBzECs78sj58QMe+vBKDjmDm7AwAvHq1FucCZMhtKtVD+bfQZDId25drMQsTXMDy4bLsJxUd7/p2GQwZkXZNWNpTqBc6UHgDWOnlRJSsObCCVV0Kpiw/DYsQ3cPjVAm+S1h4IASBi0xKt4Q221gkFsP1gJ/0GAFipS6b6PJ2M9Y0Q8efjIHByBF7G85gtAsDaWrPTA13hidAx6+ZkXiDOE/GkqA3vGbCfGQ6JlSej2rxJWXTMutt9qVe9575balvpoqm7UUZbgNd3BioboES8vV0qL0VF00oX5yaXeuoHNj5KnErhThvQ0oBlEPcHqvB4DcJno9p8VDT7Nb49Wzk1STOXz0XnZ2ghN+WqiNsAtt4JHccMyBC1EWK2aFIW+2rl21a3uiw2Z2vVB8NJoGOFOkHHcQYdAQDzsg5xK5uFrjzRcPKwOt8Mw6PVLM03C+m3JhtKda2TF080bvWz/ztA/gtk7lTGa3I6AwAAAABJRU5ErkJggg==',
    'complete32': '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',
    'complete40': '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',
    'partial26': 'iVBORw0KGgoAAAANSUhEUgAAABoAAAAaCAYAAACpSkzOAAAABmJLR0QA/wD/AP+gvaeTAAADnklEQVRIiaWWT2jcVRDHPzPv9ydNujVWKmHRIs3FS0Fp2ksC0lp7seDBXCyhiId46cWDheplT6LYuzQHe/HgpQUpKGhFPeRgCUFEPAhKoXVbmhprt8nu/n6/98bDZtfturvZtN/rzHuf38yb38wII2pxxeKshvMZDsAl+KSEX5qRfJTzMvTyCxZzgPF6IE1df9+mx3YpzXLERuWoFDsCVSqm1VlKQRgD0AJ1CWVgSox3xTiIsG7wC/ClU76qe3I1GuVlapWKhG1Ble8sqsJk8Dg1UgdzAQ5roE7EHTGOifIixiSwG0CMe0E4X+R8SkrOb/yz9PbDKZVeyO2MvYVDxoXpLDAvxk0TVr2w0ftRztivykmB+S3oahBOWc7fUwnr3ansgCoV0+pL7A0e52IO0eAVhG+CsjYo7x2gUFJ4T+BlhBu5cAK4W/6B9XYate1cnaUUPC4RpiXjuChfjAIB8EYtN84BFzGejQKf0SSuzlJq+2g7ZUEYUyMNgXkzrvZLFUACZxM428+WGZ8A3wocilNOB2Fs8YLFHVC1YALAwZwYN4dGIhxBODIwOvgAeGCBc7scMQcY74DqgVQLNMBhE1aHpWk7eaOGcEngidw4UQ+kALq4YnHqEJdQ1kB9UMp2BPNcAXDGydQhiysWa1ZrtRQ8U0TceVwIQK7cMNgEDgJkNZy2e1dQ9gRjc8S7Ss7YP8ioholxz2ASwGc4HeQ8RD8CTzrl81h4x8l/Jdwjr12/j7oED6CB+yqtChmmzPg4GGcQrgu84eCyE57v9TPhqQB3odXpNSm1QDhu43l6lJAKuJbDggU+BNbMSLrtkfCcwDjwK0BSwuvSjOQ+IdSFP4lIZatRbicLhFy4nBmnAvz8sJFXAYJwxSeEpRnJFSBukkUeE2MlUl4YBTRITig5YR5jPRa+jptksPVY5aj17xSBZQs8o8q+RwbB+wYTKOfrnpw/WpXc6nVHpVCjEYRm4bkknuPOWm1pJ4qVM8AxjJUN4aIajfZc6pRfeZmaOrw5fjfjqgVeGzUycaSx8JEYp024HpSFBIryMrWOT/eB7sGXeKbN8bpBNcCqwYO+ENgdwVsiLADXmhFvRg3+Gjj4umHtUZ7EJL7JnEbMUNA0YU1c6z3NM+GEfQFSK/gpSvCbBd9HMdm2o7wD61lOCockgbIIUxLYA2DKfXHcagRuRR4D2NFy8r/oCibylMRl9G1XPiHETbJHWrf66XEXyH8ByteaL0NI8vYAAAAASUVORK5CYII=',
    'partial32': 'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAABmJLR0QA/wD/AP+gvaeTAAAE8ElEQVRYhbWXTWxUVRTHf+feN29mSilDC0kbiSwAIRFjYlhU46ZKaOKSMIRoFNiQuJIFUTeaicaQGI0bNULQsDAQ24SlBjQpK2ME3JjgB+AnRAIW6Fg6M++9e4+LNzNOy8y0A/LfvXvveef37jvn3HOFnqVSmsJOV7BXZzEAw/34oTyuNIYD0V7eJkvzqVKcJLeqj5xmyCS2vV3g0HJMHM9RnSxSRRaHWRRgz5TmQuj3DrtwLmd40inrVbiu8LtGnPcBHsBY3LIst997Qip3BVCcUJsfpBBC0BizMBQIG1XZ4KBgDS+LzgO7LcJprxyKlG8BtI+4fJmZyZ3ilgyw76xm4msUbJj+Y/GMBDAulnVOuWGE3xDK4nlahM1AAXgQyLW85owm7I8sl1yIn73KzOROiRYF2HdWM6bGyqSCeI/NhowTM4rlYqycE+WfdtCBYr3wsDXsMMpWTXcuVuGVyHMsyKM+y83DWyTuCFCcUNs/zKCNMFkh52N2qWHEKSex/N3OcTsJPJARXgMeA1Tg3aryTn0nbrT+DtNqmB+kYCOM91gfs0stBVVO9OIcQOFKFV5U5ShpXh4IhedthBlYw4rWtU2A4teabwRcNmRcDSPq+cJbOkaxMaw2htVt5xSN4UOFT+u7cjAPD8kcmT1T2oyVFEBVVtZYBmnAETPqlJPdnAeKtcpxqxwP9M4UbShJeF+V74DAwdsAUmE5qtIEKE6Sa+R5AONYLi627YklKzAgMJBYsp3WqcU75S0gEWE0axi1IWbP6dTGAKzqS9PHhgyJZV2snOvmvFd54U8PX6YP7K0P5+oAKpohA2BrbPIw3SnV7lEnAETY5j02FxGCiilNYZu1XViP54/74ByX8D1QU8hnLOsTi5SmsGa68l8AKRTUcOt+AKjFK+nHZZRNANMVrGkcqQAI/aqdI7+TAs9TXpZwsiplAAf9AFdnMaa7RWdJTFWVXwGM8HoePrbKI12NDAmACGFzaLg/PT5J0WYx9C0FQC0+StiNchihorDZGo4E8KbUv/AOaE2LlheuQdrImKE8zbqshlvGzS+V3SQB1QiOJLADz+eAGmHcGrYuXBsoVoQRAKkH+lAeZ0pjuMCRdi6eCyKsXSpAQ95zPRJKKuxV+Mh5vrpjkWGzKnmF2ZrnfODQ0hjOgGg5Jq7vwE8iDFphea8QALHnh1j5RGF24Zwo2wEEThuDq4ZEIGoA4jmqAA6mUS6ibLkbgI4yjCBsA3DKofpoNZ0CJotUjU1jIfacEmWd8e1PuV7lBQmVNwQscCaBM8bijo5RawIgojevcxtADX8B3wiMG0f+XgFy8BLwqECkCfsBIphttO/NOjC5Uyral8ZCTTkJXMHyzN1CiMNkUufPAuotr0aWS5oQHx2TamPdvEJUvsyMi/DG4KzlM6NMi2V7p6ajozx9QYYPRHgOwAsHo4RjLsKXy8zMA11o29qUmhBjqoyL8LgKlxDOukVOSissF+UFI+wWiBwciJWJwKF+aJGmtBWitS23CcOBZZsaNijcUPgdpawmTTfx9CMMCKxVGMTzi8CyQDhVgZ97assbKk6oHVjDCplLewUAMgxmYjaibFChgDIAgFIW4RbCBWf50TtuNkw0IS6Xe7yYtKrb1ayb7vlqNk+qUu/hcrmIsNvlNK1wVNM8/x8up+1UmtKg/fVckl7f9S/XXygpSJd69gAAAABJRU5ErkJggg==',
    'partial40': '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',
    'incomplete26': 'iVBORw0KGgoAAAANSUhEUgAAABoAAAAaCAYAAACpSkzOAAAABmJLR0QA/wD/AP+gvaeTAAADXklEQVRIia2Wv09bVxTHP+fc+95zAZMSyalrFbUSG1NVyFSWSs3YVkpQh/wB7poxUhf/G2Fq10gZ0pVIVaVkqsPIFlop1ESxlCjYBPx4954ODqaAH5ikZzrSPed+7/d7dX4IE5q1mwm93PE8OADmXaCaBlleO5wkX869/F4zYY4p/H6Gy8bHhoFRfDSg1tiTb1rFpYCs1VIWO1WyWAGgUCWLDdA6IrNoNIL08OwQ8g6FNwAGesBmoyetVrwQyH5vefqdj4nRoZqRsELBdUT2EXtJlLcAqE0hco1oFVT+pLAnxDhANdDhjfx0UlI5A/L6xVVcIbh0ASlWQbaJsoGFvfGauGkcS5g1MPeAkD8jeGOu/uq/Uo6ArNVSljpXh0zcEmI3MFnHYrdM95OAWhvmxHUiT1ENPG28OpJRR4GLnSoxOpwsIPYtpg8nBgGw2MX0IaI3cOkCMToWO9WjYx1JlsUKqhkiq5g8KpXKuzt4d2c8WNjDZB0Jt6ikKVms2L1mcsyo25kGIGEFZPscJlMItxFuA1OlzEQ6xLACwNwwbgjk9zMKVQquE2WjVB5xMtY/bTFuAMv4QvD7GYBau5ngMiGLDUT2SyW7jEXrE3VATBu4TKzdTJRePmwpaB2xlx8MMjLrgtQB6OVOR73LyeyoGP8XHNtDuQLA8+D0gvBTycHG+hOYZ94FdoFguyifcKZLnbC3COsj/zwTmSbaNgDzLniqaWA3AvEF4r6GCx6ah58n4yA1iH8AUE2DyvLaIUmISPEPkGEyU57sHc7fxfm74F1pmMoMGjM075CEKMtrh8M/6ic5hTccbVL9svSCpPgCtZuo3cTHz8sfZEtAm8Ib/SSHo4KtNYa1M7AnRPsM0drY/IH8hfEr8Au5/V3C5hrq6qh7DMDr4V8ed+/7zStksYKTBZBVTH+7dPGazJDI94i/Tz7YYqAH8uPam2NGAJuNHqqBYM+w+AiJP5QyK2Pi9TtCWCcfbKEa2Gz0jo4vGHzhFiIdDuMGYv0SgBmUr0A/RewBedg6d/CdADsa5ZU0fdeFl4k6AOtiNpRTZBqkhsaMSBvvHnOQ5xON8hHY6eXEF0JMG3ipQ5x9R2UXkx3sYOe9lpMz7LqdaWYOUw5L2lUSIv0kf691ayzoBy6Q/wIQw5xPNUt3oQAAAABJRU5ErkJggg==',
    'incomplete32': 'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAABmJLR0QA/wD/AP+gvaeTAAAEi0lEQVRYhcWXT2+TRxDGf7P7vv4THMdxgpSoEqWlEXwAWoF6yqFY7aUSUlKOOfE5/A1676VcSUQlJNQq6SG9FCGV3oGkCBAoqNQhMSG283pnengdB7eJ7VDaPqdde3af592Z3ZkRjgkDYbXqadQ8O88dAIUpJT8RmK0GATvOfjIUqSEszeUYmcyxZzG+ffi6EBmZesJu0mR+qTmMmIEC7NuFHJOZAqp+GLFdOBdonHgt81833kqALc55onwJn4m6P8ZhAsmexZhBGcNRBECp49hGWCNq32OXze6arCXU69syvxSGFmB3r8b8npRIfOrjSKYxV8HJGbBNHI8IVifoawC8O4GXIsppkDKBddphBWcbHeHKzs62zC/tDRRgd6/G1Nw4zbaAeqJsBdELmK0T9FeQV0edWirWj4KeBzlD4A6aLIML5CJjQl/K+W+SIwXY4pynUCiTeEc7myPbvoIwTdBl4I++xH/7NHcSrILnGY34OlGr2TmJzTfd4XrV5zvHrj4ltxLt9nfHJgcwfYHKDZAymeQrUE/iHcXi2JtmXQG2OJfvBlyUrSBM0w4/IO7oKFZilPjI/0UbJHwPvIdkLgHQkthWF3I9AgyE/PiJlFymEb1A0OW+5DBJxt8i428Bk31FIMtEdhGVaQBeyKhZ6v70BBbnct17bq6C2TqDjj325xDGEcaJ/bm+tqYvUB6Siz4DIOsdPy1kDwSMTOY6m07g5Ewa7QOgJoeOj4KTXzCbwVMGYIscgDMQ9iz1o3AO0drAq/Y2aIdXYJvE8VkALJcxEMdq1XffdpOPCO7JOyffh8pj2mEGAN8WVqve0agdvPFmJcS2/jUBotuYK3XnjZp33ZQKIBRQ65s8/hGUXZyNduc7z53rY/6fwFGY0u7M2MExMtRK5QlYAAvpeAiIFNA3ArwwpRH5iUDydN9gC5UxODRz9sL0MW13pTseTnURkYMYy08Ex2w1EKK0cgmsgb0/3GYd4qHJgcidAnmQckXGbDU4gbSMAvCt+zgppyl1AJycJvY3if1NnJweTO5HUcpEdh8Aae4JWBqEu0kTgMTXCKyn+XyQAPcpMA1Md8YDYB+jPKCpLwEo0YT9p3h+qYlzqePbYQXkTJrP+0D1Z2AD2OiMj0a614fsJT92xAdmr7UAIgABs8bL12THijjbIHAHrIK5G2k2O0yAPULDl4O/nBGcVFC9jXfPASjs7exXzN13QOaXGmQtjQVNlvE8I+YLzOWHIDmaPHKfgz6lxQoAWUtk9lpz36D3IarXt4mDggs04uuY1Yi4PNAdh0HcSby/jFkN5TqRKnFQ6vXtHrO/ruspStvOEbsKkV0E+w3c3TSr9UHkRzH9BJEPULtNixUiVUJknBpQlPaIeJiUyHbKcueniNwlzGbANlF5jIU6zu0AoFpAfJHI3kcpY26NVmul6/PjlOVdEYtznmJxjJYc1HyeMi4+i4UZzJVwetCYCFuoXyMT7nWvGrxdY9Ij5P9qzXpEgLC6kGWLHJbL9G1OpblHiSaz11rvpDk9VNBqNTqsPZfZavu4e/0JOMIPgHWMpXUAAAAASUVORK5CYII=',
    'incomplete40': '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',
    'unlinked26': 'iVBORw0KGgoAAAANSUhEUgAAABoAAAAaCAYAAACpSkzOAAAABmJLR0QA/wD/AP+gvaeTAAADuUlEQVRIia2WQU8bVxDH/zPz3trFOC0VUECt1IZbpEhV41wKFyR6RFWV9DP4a/hr+DNUHHIOEqkUTrW4REqlSIlUheA2RE0TY7PefTPTQ4JLwLhAO7fdfTO//f/3vZ0hXDDanU7MHvXklRQCALOaaXGzrs1Go7xIPk0s3m7H1zPXpyS3Sgwydm2Z1LXKw3wu9Ftra+lSoFarxdUbK/VqoioAuCZmzpZixELydI2ZnZ17QwvdjHW/TOoAkAfP88c7vVarZf8Kam1vh+kuPglQoeAVhqyq+W0iPSKOL119AAAkNEWm8waukvgvbrbjiYYfQRS9J2+azWZ5Lqi1vR1qz4tPYxCKkZYt4a6R75n7LhH1x6l39xo53SLmJYhveulPy6Te/yL786SVctKu6cqXM5HBQeIts7ThZlvO9CsRnfvBiagE4Tci+oPMNmB+xCLdcMiVb29+lT948MABgI8TFm+s1ANUYqRlR1pXxz0XPjgPcFaZHajjHgl9R5GWA1SqN1bqx8/52LKjRFUKXrGEu5Z06zyrJgUR9Z3kPpTuxKmYVRNV2+12HIGqB6n27kJWjXzvMkrGKSOyfU1pFQBez1yfGoEkt4prYjW/be67V4WMYMAuTBoxCEluFQDgdqcTYxBizpaI9Ogqlp0BOQ5J07AwW4pBqN3pxJD1enIEgBgL4PjSVT9ICoHZzWuTChNTPyX74JAq+0EELyT4i+xRT8Kr54XEIADzNVcbnFwsxJkZfgJocaICQ1eIf1S3YgR36Rv5xwDwSgrh89P/j/jHnTCrmb4JCpi9pUCf+Qnn1K0Iwj9cxTonrQFhDzDMaqahuFlXPPkLbvidTVdOF3lfoDfxxc3P3BLQXHL/mQAURV252WiUHDILkV44hYoSpicWvUAQYdqdKxnzPofMms1GyQAwwLAok7o4Ohn46/8KgtEtkHfKpD7AsADeH9h8LvQBIFG5Y47PiXjuqgxmnifmBbHwEABmXj8bjECttbWUB8890RDim2y+7j55A4wLJUzDdZ1JN0svi7zn+XFfGm3v/PFOL0HUS39qpltC+P4yyph5PmPa8OT3U8KzBNG8uzPaROc2Poq0DKU7RLZfArviOBwHIMI0Qb4BsMikmynh2bjGN7GVx6mY6TCtgqRBmobKfkAufeDdORHQnDtXQKkjVnlYellcqJWPYKeGkxiECrOlSLQAtmsAAOO3YtI1se6VhpPT6qoHqTaFSmapGPu74pDZAMPiSuPWuGi3OzHLTg2QRV2bzYsNkH8DsFUdparC0oAAAAAASUVORK5CYII=',
    'unlinked32': 'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAABmJLR0QA/wD/AP+gvaeTAAAE30lEQVRYhcWXS09bRxTH/+fM3OsHNjiOkIKKSluC0g+QVkl3XjRWu4wUN1tW2fMJ/AmyZ0WXjVG7bAVdOKskUsk+CfRBShRUimPAYPvemXO6MLbM2zyk/nd3NGf+v7nzOodwflG5WjX5ZtO4RoMBwGYyUkulfLlQ8AD0XIMN1EuVHs/PJ9txOpnzQdC25ti42Hl1Jo4TwV5rpvSgBdCZMGcClOeqyUwCGQtvBoLdVwrG79rE7kzpq+aFACqVillp5nPpALbbxja8rohvQWlKRUYMmWEA8Oq3iXkLosuW7KtY4lo3Rmw6HsfaVqlU8gMDzM4uBe1r/+TEhQwAgZoxz1IkpkmF1hT8F0i3IX63Q2aGoDRMLJ+QUF68rIjKIhG/3weXGta3yqVSdCbA7NJSIG/b19qtJrVJTJrCItjd8bAr6vxLYt056a8BgDJlmfQ2KyZF9EVLdSGh7BPJlPJG4sOjR7fjEwEqlYpZx428uIitUlLYP1TDY0K0QF7/Pc34yMy8jBJzkRjvyNETR9piG8oNrNf6l4P7g1aa+Zy4iNskpmNuchr7n85rDgBqeIOZflRQ3pP/rk1ixEW8hvGR/n49gMeVZ6nuhktTWFTDYxq7X2DMqbv4NDnVJgM/E/FHKZh7AMBuL5irVpOHAJSGXHsI6Gw4sLsjRAuXMe+HUOYFMnpXVcYAYOfPZhaq1AN4XJlPNvfPubdS9LArF/ntJ0lVNrzSH8bYrwFAkiHPff800QNox+kk0DnnBJpU519elXlXhtxvRJhSDvIAUM8h2QWgnA8CAIC4z0G0edZRu4i8mB1lrVmJbwGA24lCAMTlatV073Yl3FSRt1dt3pNi1TNPAUBgDZWrVWPzzaYRhAAAFuQ4MH+Lc0djGRMWdHMQHwddIcHqUX/agsp49zvfbBrrGg1m5DstjEwUuSbxoUDGhAH/oMBAD5IBec/y8DCEONljw1n10gFtNPiAlQwy+hXL2kxGpN75YJEGLKdVDqKQYNWzPLzsEhCQUZHeBreZjNhaKuVz9c7VLMx1Eh05LosgwaqHHhn0OJ34xjMPA6hDOxOspVKey4WCj53veIoug3RiEJOLyBJ9TLBvgE72VC4UPANQZ+IYAMgErwmcV6bsVZsb9lmF5tn61wBgs2EEQBkAEsFeCwDERZviZYVJb181gKr9QkTf+Mh/AIBcHS1g/yqeKT1oORgPAKKyyIpJ8jJ6VeZEPEqkn5GLfwUAB+OnpwvtHgBAynZjd7/zexF9QcxFS5S6rDmLpAlSFMUzMXYdAK630cB++t67B2ZKpabYdAwALdUFYrwT4NvLQLBIGoH5BsprEoWLACDWxdPThVavT3/AONa22EaSUPbk6AlUNr3iPhGfezmIeBSG78PTZmLIPyETCdtInmN760C/w4Gzs0uBjHaSUvUhGxsXyehdIfwuSkskp7+Uhikrgi+Z9VNRPJMoXCQTSSLplTeun56U9kP0p+Xs3Q0E4b3Oe641KFa98DZDGwAgoIxhGWblCYXmVbGMOFrsrvm50vKuKpWKWcP4CLu9oNumHOStxLc88xRUckw0DACiug3VugEtIzSvukcN6Kz5c2xvzZ+nMOnX/1aaHZTS3NzTRD2HpNuJwuCU4tRmwyhXR2v/nF++OD1O5WrVnlCeH81kztB/x66cyKhrpWMAAAAASUVORK5CYII=',
    'unlinked40': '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',
}

class Meter(tk.Canvas):
    """Keyboard- and drag-adjustable visual slider."""
    def __init__(self, parent, lo, hi, res, action):
        super().__init__(parent, bg=BG, width=226, height=20, cursor="hand2",
                         bd=0,highlightthickness=0,takefocus=True)
        self.lo,self.hi,self.res,self.action=lo,hi,res,action
        self.value=lo
        self.hot=False
        self.bind("<Button-1>",self.drag)
        self.bind("<B1-Motion>",self.drag)
        self.bind("<Left>",lambda e:self.set(self.value-res))
        self.bind("<Right>",lambda e:self.set(self.value+res))
        self.bind("<Home>",lambda e:self.set(lo))
        self.bind("<End>",lambda e:self.set(hi))
        self.bind("<Enter>",lambda e:self.hover(True))
        self.bind("<Leave>",lambda e:self.hover(False))
        self.bind("<FocusIn>",lambda e:self.hover(True))
        self.bind("<FocusOut>",lambda e:self.hover(False))
        self.paint()

    def hover(self,state):
        self.hot=state
        self.paint()

    def paint(self):
        self.delete("all")
        x=9+round((self.value-self.lo)/max(1,self.hi-self.lo)*208)
        self.create_line(9,10,217,10,width=4,fill=TRACK,capstyle="round")
        self.create_line(9,10,x,10,width=4,fill=CYAN,capstyle="round")
        r=7 if self.hot else 6
        self.create_oval(x-r,10-r,x+r,10+r,fill=FG,outline=CYAN,width=2)

    def drag(self,e):
        self.focus_set()
        ratio=clamp((e.x-9)/208,0,1)
        self.set(self.lo+round((self.hi-self.lo)*ratio/self.res)*self.res)

    def set(self,val,notify=True):
        self.value=clamp(round(val),self.lo,self.hi)
        self.paint()
        if notify:
            self.action(self.value)

    def get(self):
        return self.value



def mix(a, b, t):
    return "#" + "".join(f"{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}"
                         for i in (1, 3, 5))


def ink(c, x, y, value, font, color=FG, anchor="nw", **options):
    return c.create_text(x, y, text=value, font=font, fill=color, anchor=anchor, **options)


def plate(c, x, y, x2, y2, r, color, outline="", **options):
    r = max(0, min(r, (x2-x)/2, (y2-y)/2))
    return c.create_polygon(x+r,y, x2-r,y, x2,y, x2,y+r, x2,y2-r, x2,y2,
                            x2-r,y2, x+r,y2, x,y2, x,y2-r, x,y+r, x,y,
                            smooth=True, splinesteps=15, fill=color, outline=outline, **options)


class Animator:
    """One frame timer for all transitions. No polling when the UI is still."""
    def __init__(self, app):
        self.app = app
        self.active = {}
        self.timer = None

    def play(self, key, start, end, ms, apply):
        self.stop(key)
        if not self.app.prefs["motion"] or start == end:
            apply(end)
            return
        self.active[key] = (time.monotonic(), ms / 1000, start, end, apply)
        if self.timer is None:
            self.timer = self.app.root.after(15, self.step)

    def stop(self, key):
        self.active.pop(key, None)

    def step(self):
        self.timer = None
        now = time.monotonic()
        for key, entry in tuple(self.active.items()):
            if self.active.get(key) is not entry:
                continue
            t0, duration, a, b, apply = entry
            t = min(1., (now-t0)/duration)
            if t >= 1:
                self.stop(key)
            apply(b if t >= 1 else a + (b-a)*(1-(1-t)**3))
        if self.active and self.timer is None:
            self.timer = self.app.root.after(15, self.step)

    def finish(self):
        for key, entry in list(self.active.items()):
            if self.active.get(key) is entry:
                self.stop(key)
                entry[-1](entry[-2])


class Rail(tk.Canvas):
    """A vertical slider with a generous hit area and a narrow visual track."""
    def __init__(self, owner):
        super().__init__(owner, width=11, bg=owner.cget("bg"), bd=0,
                         highlightthickness=0, cursor="hand2")
        self.owner = owner
        self.hot = False
        self.offset = 0
        self.bind("<Configure>", self.paint)
        self.bind("<Enter>", lambda e: self.hover(True))
        self.bind("<Leave>", lambda e: self.hover(False))
        self.bind("<Button-1>", self.press)
        self.bind("<B1-Motion>", self.drag)

    def hover(self, active):
        self.hot = active
        self.paint()

    def metrics(self):
        h = max(1,self.winfo_height()-4)
        size = min(h, max(20, round(h * self.owner.view_h / max(1, self.owner.total))))
        path = max(0, h-size)
        return path, size, 2 + path * self.owner.pos / max(1,self.owner.limit)

    def paint(self, event=None):
        self.delete("all")
        if self.owner.limit <= 0:
            return
        path, size, top = self.metrics()
        self.create_line(5, 2, 5, self.winfo_height()-2, fill=TRACK, width=2)
        self.create_line(5, top+3, 5, top+size-3, capstyle="round",
                         fill=CYAN if self.hot else "#7293ac", width=6 if self.hot else 4)

    def press(self, e):
        path, size, top = self.metrics()
        self.offset = e.y-top if top <= e.y <= top+size else size/2
        self.drag(e)

    def drag(self, e):
        path = self.metrics()[0]
        if path:
            self.owner.move_to((e.y-2-self.offset)/path * self.owner.limit)


class View(tk.Canvas):
    """Scrollable viewport in physical pixels, also used for each inner list."""
    def __init__(self, master, app, bg):
        super().__init__(master, bg=bg, bd=0, highlightthickness=0, width=1, height=1,
                         yscrollincrement=1, selectbackground="#286b81", selectforeground="white",
                         selectborderwidth=0)
        self.app = app
        self.total = self.view_h = 1
        self.limit = self.pos = self.goal = 0
        self.rail = Rail(self)
        self.bind("<Configure>", lambda e:self.metrics(e.height))

    def metrics(self, height=None):
        if height is not None:
            self.view_h = height
        self.limit = max(0, self.total - self.view_h)
        self.goal = clamp(self.goal, 0, self.limit)
        self.configure(scrollregion=(0,0,1,self.total))
        self.show_pos(self.pos)
        if self.limit:
            self.rail.place(relx=1, x=-1, y=1, anchor="ne", relheight=1, height=-2, width=11)
            self.rail.tk.call("raise", self.rail._w)
        else:
            self.rail.place_forget()

    def show_pos(self, value):
        self.pos = clamp(round(value), 0, self.limit)
        self.yview_moveto(self.pos / max(1, self.total))
        self.rail.paint()

    def move_to(self, value, animate=False):
        self.goal = clamp(round(value), 0, self.limit)
        self.app.anim.stop(self)
        if animate:
            self.app.anim.play(self, self.pos, self.goal, 128, self.show_pos)
        else:
            self.show_pos(self.goal)

    def advance(self, delta):
        goal = clamp(round(self.goal+delta), 0, self.limit)
        if self.goal == goal:
            return False
        self.move_to(goal, True)
        return True


class LineList(View):
    """Canvas only. No Text.count(), nested event loops, or speculative line counts."""
    def __init__(self, master, app, checkpoint=False):
        super().__init__(master, app, CARD if checkpoint else INNER)
        self.checkpoint = checkpoint
        self.rows = []
        self.items = {}
        self.selection = None
        self.bind("<Button-1>", self.start_select)
        self.bind("<B1-Motion>", self.select_range)
        self.bind("<ButtonRelease-1>", self.release)
        self.bind("<Button-3>", self.context)
        self.bind("<Control-c>", self.copy_selected)
        self.bind("<Control-C>", self.copy_selected)
        self.bind("<Motion>", self.hover)
        self.bind("<Leave>", lambda e:self.highlight(None))
        self.hovered = None

    def layout(self, width, rows, max_height, min_height=0, reset=False):
        old = 0 if reset else self.pos
        self.delete("all")
        self.selection = self.hovered = None
        self.items.clear()
        self.rows = rows
        self.bands = []
        y = 5
        font = self.app.f(11)
        small = self.app.f(10)
        right = width-17
        for i,(key, text, due, tone) in enumerate(rows):
            y0 = y
            gap = 2 if self.checkpoint else 3
            y += gap
            band = self.create_rectangle(5, y0, right+2, y0+2, fill="", outline="")
            start = 21 if key else 11
            avail = max(44, right-start)
            if key:
                cy = y+font.metrics("linespace")//2
                self.create_oval(10, cy-2, 14, cy+2, fill=tone, outline="")
            pad = small.measure(due)+14 if due else 0
            same_line = due and font.measure(text)+pad <= avail
            t = ink(self, start, y, text, font, SOFT if key else tone,
                    width=avail, justify="left")
            self.items[t] = i
            end = self.bbox(t)[3]
            if due:
                date = ink(self, right, y+1 if same_line else end+1, due, small, AMBER,
                           anchor="ne", width=avail)
                self.items[date] = i
                end = max(end,self.bbox(date)[3])
            y = end + gap
            self.coords(band, 5, y0, right+2, y)
            self.bands.append((y0, y, band))
        self.total = y+5
        # Align the checkpoint viewport to a row boundary whenever it fits.
        if self.checkpoint and self.total>max_height:
            fits=[end+4 for _,end,_ in self.bands if end+4<=max_height]
            if fits and fits[-1] >= max_height*.76:
                max_height=fits[-1]
        self.natural = max(min_height, min(max_height,self.total))
        self.metrics(self.natural)
        self.move_to(old)
        return self.natural

    def row_at(self, event):
        y = self.canvasy(event.y)
        return next((i for i,(a,b,_) in enumerate(self.bands) if a <= y < b), None)

    def highlight(self, index):
        if self.hovered == index:
            return
        if self.hovered is not None:
            self.itemconfigure(self.bands[self.hovered][2], fill="")
        self.hovered = index
        if index is not None and self.rows[index][0]:
            self.itemconfigure(self.bands[index][2], fill="#233f56")

    def hover(self, event):
        idx = self.row_at(event)
        self.highlight(idx)
        self.configure(cursor="hand2" if idx is not None and self.rows[idx][0] else "xterm")

    def start_select(self, e):
        self.focus_set()
        self.select_clear()
        self.selection = None
        self.press_at = (e.x, e.y, self.row_at(e))
        ids = self.find_overlapping(e.x-1,self.canvasy(e.y)-1,e.x+1,self.canvasy(e.y)+1)
        for item in reversed(ids):
            if item in self.items:
                self.selection = item
                self.select_from(item, "@%d,%d" % (e.x,self.canvasy(e.y)))
                break

    def select_range(self, e):
        if self.selection is not None:
            self.select_to(self.selection, "@%d,%d" % (e.x,self.canvasy(e.y)))

    def release(self, e):
        x,y,i = getattr(self,"press_at",(0,0,None))
        if i is not None and abs(e.x-x)+abs(e.y-y)<4 and i < len(self.rows):
            key = self.rows[i][0]
            if key:
                self.app.go_to(key)

    def copy_selected(self, event=None):
        item = self.selection
        if item is not None and self.select_item() == item:
            lo, hi = self.index(item,"sel.first"), self.index(item,"sel.last")
            self.app.copy(self.itemcget(item,"text")[lo:hi+1])
        return "break"

    def context(self, e):
        i = self.row_at(e)
        if hasattr(self,"menu"):
            self.menu.destroy()
        menu = self.menu = tk.Menu(self, tearoff=False, bg=CARD, fg=FG, activebackground=HOVER,
                       activeforeground=CYAN, font=self.app.f(12))
        def row(r):
            return "  ".join(v for v in r[1:3] if v)
        if self.selection is not None and self.select_item() == self.selection:
            menu.add_command(label="선택한 글자 복사", command=self.copy_selected)
        if i is not None:
            menu.add_command(label="이 항목 복사", command=lambda:self.app.copy(row(self.rows[i])))
        menu.add_command(label="목록 전체 복사", command=lambda:self.app.copy("\n".join(map(row,self.rows))))
        try:
            menu.tk_popup(e.x_root,e.y_root)
        finally:
            menu.grab_release()


class Card:
    def __init__(self, app, key, title, subtitle):
        self.app = app
        self.view = app.view
        self.key, self.title, self.subtitle = key, title, subtitle
        self.fraction = self.glow = 0.
        self.open = False
        self.top = self.height = self.header_h = 0
        self.frame = self.view.create_rectangle(0,0,1,1,fill=CARD,outline=BORDER)
        self.face = tk.Canvas(self.view, bg=CARD, bd=0, highlightthickness=0, cursor="hand2",
                              takefocus=True, width=1, height=1)
        self.face_id = self.view.create_window(0,0,anchor="nw",window=self.face)
        self.details = LineList(self.view,app)
        self.detail_id = self.view.create_window(0,0,anchor="nw",window=self.details,state="hidden")
        self.face.bind("<Button-1>", lambda e:self.toggle())
        self.face.bind("<Return>", lambda e:self.toggle())
        self.face.bind("<space>", lambda e:self.toggle())
        self.face.bind("<Enter>",lambda e:self.hover(True))
        self.face.bind("<Leave>",lambda e:self.hover(False))
        self.face.bind("<FocusIn>",self.focus)
        self.face.bind("<FocusOut>",lambda e:self.hover(False))

    def focus(self, event):
        self.hover(True)
        self.app.reveal(self.top,self.header_h)

    def hover(self, active):
        def paint(step):
            self.glow = step
            self.face.configure(bg=mix(CARD,HOVER,step))
            self.view.itemconfigure(self.frame,outline=mix(BORDER,"#5385a0",step) if not self.open else "#408e92")
        self.app.anim.play((self,"hover"),self.glow,int(active),125,paint)

    def layout(self, w, reset=False):
        a = self.app
        self.w = w
        data = a.info[self.key]
        self.status = status_of(data)
        label, tone = STATUS[self.status]
        f = self.face
        a.anim.stop((self,"arrow"))
        f.delete("all")
        title, minor, status = a.f(14,True), a.f(10), a.f(12,True)
        icon_size = 26 if a.scale < .96 else 32 if a.scale < 1.32 else 40
        left = icon_size+19
        badge_width = status.measure(label)+16
        right = w-35
        badge_left = right-badge_width
        y = 7
        compact = title.measure(self.title)+5 > badge_left-left
        end = right if compact else badge_left-7
        t = ink(f,left,y,self.title,title,width=max(40,end-left))
        bottom = f.bbox(t)[3]
        cue = "접기" if self.open else "상세보기"
        cue_width = minor.measure("상세보기")
        line_w = w-12-left
        self.cue_id = ink(f,left,bottom+1,cue,minor,CYAN)
        bottom2 = f.bbox(self.cue_id)[3]
        center = (y+bottom)//2
        badge_y = center
        if compact:
            badge_y=bottom+2+status.metrics("linespace")//2
            badge_left+=17
            right+=17
            bottom2=max(bottom2,bottom+status.metrics("linespace")+5)
        if self.subtitle:
            separate=compact or minor.measure(self.subtitle)>line_w-cue_width-10
            desc = ink(f, left if separate else left+cue_width+10,
                       bottom2+3 if separate else bottom+1, self.subtitle,minor,DIM,
                       width=max(40,line_w if separate else line_w-cue_width-10))
            bottom2 = max(bottom2,f.bbox(desc)[3])
        self.header_h = max(icon_size+15, bottom2+7)
        pill_h = status.metrics("linespace")+3
        plate(f,badge_left,badge_y-pill_h/2,right,badge_y+pill_h/2,6,mix(CARD,tone,.105))
        ink(f,(badge_left+right)//2,badge_y,label,status,tone,"center")
        self.arrow_center=center
        self.arrow = f.create_image(w-19,center,image=a.images["up" if self.open else "chev"])
        f.create_image(9+icon_size//2,min(self.header_h//2,8+icon_size//2) if compact else self.header_h//2,image=a.images[self.status+str(icon_size)])
        self.view.itemconfigure(self.face_id,width=w-2,height=self.header_h)
        detail = []
        lines = as_lines(data.get("detail"))
        deadline = data.get("deadline")
        if deadline and not (self.key=="education" and any("기한" in x for x in lines)):
            detail.append((None, "기한  " + str(deadline),"",AMBER))
        if data.get("percent") is not None:
            p = f"진행률  {data['percent']}%"
            if data.get("target") is not None:
                p += f"    목표  {data['target']}%"
            detail.append((None,p,"",BLUE))
        for line in lines:
            if not line.strip():
                continue
            muted = ("완료" in line and not any(word in line for word in ("미완료","진행중","진행 중","완료일")))
            text = line if line.startswith(("[","·")) or line[1:2]==")" else "·  "+line
            detail.append((None,text,"",DIM if muted and self.status!="complete" else SOFT))
        if not detail:
            detail = [(None,"연동된 상세 데이터 없음","",DIM)]
        cap = min(max(92,round(a.h*.37)), round(230*a.scale))
        self.full = self.details.layout(w-16, detail, cap, reset=reset)
        self.view.itemconfigure(self.detail_id,width=w-16)
        self.view.itemconfigure(self.frame,outline="#408e92" if self.open else BORDER)

    def place(self,y):
        self.top = y
        x = self.app.margin
        visible = round(self.fraction * (self.full+8))
        self.height = self.header_h+2+visible
        self.view.coords(self.frame,x,y,x+self.w-1,y+self.height-1)
        self.view.coords(self.face_id,x+1,y+1)
        if visible >= 2:
            self.view.coords(self.detail_id,x+8,y+1+self.header_h)
            self.view.itemconfigure(self.detail_id,state="normal",height=max(1,round(self.full*self.fraction)))
        else:
            self.view.itemconfigure(self.detail_id,state="hidden")
        return y+self.height+9

    def toggle(self):
        a = self.app
        self.open = not self.open
        self.face.itemconfigure(self.arrow,image=a.images["up" if self.open else "chev"])
        if a.prefs["motion"]:
            self.face.move(self.arrow,0,3 if self.open else -3)
            dest=self.arrow_center
            def slide(y):
                if self.face.type(self.arrow):
                    self.face.coords(self.arrow,self.w-19,y)
            a.anim.play((self,"arrow"),self.face.coords(self.arrow)[1],dest,170,slide)
        self.face.itemconfigure(self.cue_id,text="접기" if self.open else "상세보기")
        self.view.itemconfigure(self.frame,outline="#408e92" if self.open else BORDER)
        a.auto_follow = self if self.open else None
        a.view.move_to(a.view.pos)
        def frame(value):
            self.fraction = value
            a.arrange()
            if a.auto_follow is self:
                a.reveal(self.top,self.height,animate=False)
                if value == 1:
                    a.auto_follow = None
        a.anim.play(self,self.fraction,int(self.open),220,frame)

    def reset(self):
        self.app.anim.stop(self)
        self.app.anim.stop((self,"hover"))
        self.open = False
        self.fraction = self.glow = 0.
        self.face.configure(bg=CARD)


class Quest:
    def __init__(self, demo=True, safe=False, widget=True):
        stage("03 creating window")
        self.safe, self.widget = safe, widget and not safe
        self.root = r = tk.Tk()
        r.title("Safety Quest | My Quest")
        r.report_callback_exception = report_failure
        r.protocol("WM_DELETE_WINDOW",self.close)
        r.configure(bg=BG)
        self.sw,self.sh = r.winfo_screenwidth(),r.winfo_screenheight()
        self.max_w,self.max_h = max(320,self.sw-20),max(300,self.sh-80)
        self.min_w,self.min_h = min(320,self.max_w),min(300,self.max_h)
        self.prefs = DEFAULT.copy()
        if safe:
            self.prefs["topmost"] = False
        else:
            old = read_json(SETTINGS,read_json(OLD_SETTINGS,{}))
            for k in ("team","motion","topmost"):
                if isinstance(old.get(k),type(DEFAULT[k])):
                    self.prefs[k] = old[k]
            for k in ("width","height","zoom","x","y"):
                self.prefs[k] = integer(old.get(k),DEFAULT[k])
            try:
                self.prefs["alpha"] = clamp(float(old.get("alpha",1)),.30,1.)
            except (ValueError,TypeError):
                pass
        p = self.prefs
        p["zoom"] = clamp(p["zoom"],80,180)
        self.w = p["width"] = clamp(p["width"],self.min_w,self.max_w)
        self.h = p["height"] = clamp(p["height"],self.min_h,self.max_h)
        self.x = clamp(p["x"] if p["x"] is not None else (self.sw-self.w)//2,0,max(0,self.sw-self.w))
        self.y = clamp(p["y"] if p["y"] is not None else 60,0,max(0,self.sh-self.h-55))
        r.minsize(self.min_w,self.min_h)
        r.maxsize(self.max_w,self.max_h)
        if self.widget:
            r.overrideredirect(True)
        r.geometry(f"{self.w}x{self.h}+{self.x}+{self.y}")
        self.demo = demo
        self.samples = demo_data()
        self.data,self.remote,self.teams,self.info = {},{},{},{}
        self.team = ""
        self.last_update = self.settings_window = self.auto_follow = None
        self.jobs = queue.Queue()
        self.epoch = 0
        self.connected = self.fetching = self.initialized = self.closed = False
        self.timers = {}
        self.anim = Animator(self)
        self.fonts = {}
        self.scale = p["zoom"]/100
        self.message = ""
        self.persist_error = False
        self.progress = 0
        self.resize_state = self.drag_state = None
        self.loading = tk.Label(r, text="Safety Quest", bg=BG, fg=CYAN)
        self.loading.pack(expand=True)
        self.later("init",75,self.initialize)
        stage("04 waiting for first paint")

    def later(self, name, delay, function):
        if self.closed:
            return
        if name in self.timers:
            self.root.after_cancel(self.timers.pop(name))
        def call():
            self.timers.pop(name,None)
            if not self.closed:
                function()
        self.timers[name] = self.root.after(delay,call)

    def initialize(self):
        stage("05 mapped=" + str(self.root.winfo_viewable()))
        self.loading.destroy()
        self.apply_display()
        stage("06 fonts")
        self.family = "Malgun Gothic" if sys.platform=="win32" else "Noto Sans CJK KR"
        self.latin = "Segoe UI" if sys.platform=="win32" else "DejaVu Sans"
        if not self.safe:
            try:
                families = set(tkfont.families(self.root))
                self.family = next((f for f in ("현대하모니 M","현대하모니","Hyundai Harmony",
                                    "맑은 고딕","Malgun Gothic","Noto Sans CJK KR") if f in families), self.family)
            except tk.TclError:
                pass
        self.images = {k:tk.PhotoImage(data=v) for k,v in ICONS.items()}
        try:
            self.images["logo"] = tk.PhotoImage(data=LOGO).subsample(2,2)
        except tk.TclError:
            pass
        self.data = {} if self.demo else read_json(DATA,{})
        stage("07 building controls")
        self.build()
        stage("08 drawing cards (Canvas)")
        self.initialized = True
        self.load(reset=True)
        self.root.lift()
        self.root.focus_set()
        self.later("ready",380,self.ready)
        if not self.demo:
            self.later("fetch",130,self.fetch)
        self.later("tick",60000,self.tick)

    def ready(self):
        stage("09 READY visible=%s geometry=%s" % (self.root.winfo_viewable(),self.root.winfo_geometry()))
        if __name__=="__main__" and self.root.winfo_viewable():
            faulthandler.cancel_dump_traceback_later()

    def f(self, size, bold=False, latin=False, fixed=False):
        key = (self.latin if latin else self.family, max(9,round(size*(1 if fixed else self.scale))),bold)
        if key not in self.fonts:
            self.fonts[key] = tkfont.Font(root=self.root,family=key[0],size=-key[1],
                                          weight="bold" if bold else "normal")
        return self.fonts[key]

    def apply_display(self):
        for attribute, value in (("-alpha",self.prefs["alpha"]),("-topmost",self.prefs["topmost"])):
            try:
                self.root.attributes(attribute,value)
            except tk.TclError:
                stage("Window setting unavailable: "+attribute)

    def build(self):
        r = self.root
        self.margin = 13
        self.bar = tk.Canvas(r,bg=BAR,bd=0,highlightthickness=0,height=38)
        self.bar.pack(side="top",fill="x")
        self.foot = tk.Canvas(r,bg=BG,bd=0,highlightthickness=0,height=29)
        self.foot.pack(side="bottom",fill="x")
        self.view = View(r,self,BG)
        self.view.pack(fill="both",expand=True)
        self.header = tk.Canvas(self.view,bg=BG,bd=0,highlightthickness=0)
        self.head_id = self.view.create_window(self.margin,0,anchor="nw",window=self.header)
        self.cp = LineList(self.view,self,True)
        self.cp_box = self.view.create_rectangle(0,0,1,1,fill=CARD,outline=BORDER)
        self.cp_id = self.view.create_window(0,0,anchor="nw",window=self.cp)
        self.cards = {k:Card(self,k,title,sub) for k,title,sub in QUESTS}
        self.buttons = {}
        for name,action in [("close",self.close),("min",self.minimize),("gear",self.settings),("pin",self.pin)]:
            b = tk.Label(self.bar,bg=BAR,bd=0,highlightthickness=0,image=self.images[name],cursor="hand2")
            b.bind("<Button-1>",lambda e,fn=action:fn())
            b.bind("<Enter>",lambda e,n=name:e.widget.configure(bg="#a54053" if n=="close" else "#2d546d"))
            b.bind("<Leave>",lambda e:e.widget.configure(bg=BAR))
            self.buttons[name]=b
        self.bar.bind("<Button-1>",self.begin_drag)
        self.bar.bind("<Double-Button-1>",lambda e:self.reset_display())
        self.bar.bind("<B1-Motion>",self.drag)
        self.bar.bind("<ButtonRelease-1>",self.finish_drag)
        self.header.tag_bind("team","<Button-1>",lambda e:self.settings())
        self.header.tag_bind("team","<Enter>",lambda e:self.header.configure(cursor="hand2"))
        self.header.tag_bind("team","<Leave>",lambda e:self.header.configure(cursor=""))
        self.foot.bind("<Button-1>",self.footer_click)
        self.foot.bind("<Motion>",self.footer_hover)
        self.foot.bind("<B1-Motion>",self.resize)
        self.foot.bind("<ButtonRelease-1>",self.finish_drag)
        if self.widget:
            for kind in ("right","bottom"):
                edge = tk.Frame(r,bg=BG,cursor="sb_h_double_arrow" if kind=="right" else "sb_v_double_arrow")
                if kind=="right":
                    edge.place(relx=1,x=-3,y=38,width=3,relheight=1,height=-62)
                else:
                    edge.place(x=0,rely=1,y=-3,relwidth=1,width=-24,height=3)
                edge.bind("<ButtonPress-1>",lambda e,k=kind:self.begin_resize(e,k))
                edge.bind("<B1-Motion>",self.resize)
                edge.bind("<ButtonRelease-1>",self.finish_drag)
        r.bind("<Configure>",self.on_configure)
        r.bind("<ButtonPress-1>",self.focus_widget,add="+")
        r.bind("<MouseWheel>",self.wheel)
        if r.tk.call("tk","windowingsystem")=="x11":
            r.bind("<Button-4>",self.wheel)
            r.bind("<Button-5>",self.wheel)
        for key in ("Home","End","Prior","Next","Up","Down"):
            r.bind("<"+key+">",self.key_scroll)
        for key,fn in [("F5",self.fetch),("Control-0",lambda:self.zoom(100)),
                       ("Control-plus",lambda:self.zoom(self.prefs["zoom"]+5)),
                       ("Control-equal",lambda:self.zoom(self.prefs["zoom"]+5)),
                       ("Control-minus",lambda:self.zoom(self.prefs["zoom"]-5)),
                       ("Control-comma",self.settings),("Escape",self.close)]:
            r.bind("<"+key+">",lambda e,action=fn:action())

    def focus_widget(self,e):
        if not isinstance(e.widget,LineList) and self.settings_window is None:
            self.view.focus_set()

    def on_configure(self,e):
        if e.widget is not self.root or not self.initialized or self.closed:
            return
        if e.width<self.min_w or e.height<self.min_h or self.root.state() in ("iconic","withdrawn"):
            return
        if (e.width,e.height)!=(self.w,self.h):
            self.w,self.h=e.width,e.height
            self.prefs.update(width=self.w,height=self.h)
            self.later("layout",16,self.layout)
            self.sync_controls()
        self.prefs.update(x=self.root.winfo_x(),y=self.root.winfo_y())
        self.save_later()

    def save_later(self):
        if not self.safe:
            self.later("save",350,self.persist)

    def persist(self):
        if self.safe:
            return
        if not write_settings(self.prefs):
            self.persist_error=True
            if self.settings_window is not None:
                self.panel.itemconfigure("saved",text="저장 실패",fill=RED)
            if self.initialized and not self.closed:
                self.notice("설정 저장 실패 · 폴더 권한 확인")
        else:
            if self.persist_error and self.settings_window is not None:
                self.panel.itemconfigure("saved",text="자동 저장",fill=CYAN)
            self.persist_error=False

    def close(self):
        if self.closed:
            return
        self.closed=True
        if self.initialized:
            self.persist()
        for token in list(self.timers.values())+[self.anim.timer]:
            if token is not None:
                try:
                    self.root.after_cancel(token)
                except tk.TclError:
                    pass
        self.root.destroy()

    def minimize(self):
        if self.settings_window is not None:
            self.dismiss()
        if self.widget:
            self.root.overrideredirect(False)
            def restore(event):
                if event.widget is self.root and self.root.state()=="normal":
                    self.root.unbind("<Map>",ident)
                    self.later("widget",80,lambda:self.root.overrideredirect(True))
            self.root.iconify()
            ident=self.root.bind("<Map>",restore,add="+")
        else:
            self.root.iconify()

    def pin(self):
        self.prefs["topmost"]=not self.prefs["topmost"]
        self.apply_display()
        self.buttons["pin"].configure(image=self.images["pin_on" if self.prefs["topmost"] else "pin"])
        self.sync_controls()
        self.save_later()
        self.notice("항상 위에 표시 " + ("켬" if self.prefs["topmost"] else "끔"))

    def begin_drag(self,e):
        self.drag_state=(e.x_root-self.root.winfo_x(),e.y_root-self.root.winfo_y())

    def drag(self,e):
        if not self.drag_state:
            return
        dx,dy=self.drag_state
        x,y=e.x_root-dx,e.y_root-dy
        if abs(x)<9: x=0
        if abs(y)<9: y=0
        if abs(self.sw-x-self.w)<9: x=self.sw-self.w
        # Keep the title bar reachable on the primary desktop.
        if sys.platform=="win32":
            try:
                import ctypes
                metric=ctypes.windll.user32.GetSystemMetrics
                vx,vy=metric(76),metric(77)
                x=clamp(x,vx-self.w+100,vx+metric(78)-100)
                y=clamp(y,vy,vy+metric(79)-38)
            except Exception:
                pass
        self.root.geometry(f"+{x}+{y}")

    def begin_resize(self,e,mode="both"):
        self.resize_state=(e.x_root,e.y_root,self.w,self.h,mode)

    def resize(self,e):
        if self.resize_state:
            x,y,w,h,mode=self.resize_state
            self.set_size(w+(e.x_root-x if mode!="bottom" else 0),h+(e.y_root-y if mode!="right" else 0))

    def finish_drag(self,e):
        self.resize_state=self.drag_state=None
        self.save_later()

    def set_size(self,w,h):
        w,h=clamp(int(w),self.min_w,self.max_w),clamp(int(h),self.min_h,self.max_h)
        x,y=self.root.winfo_x(),self.root.winfo_y()
        if self.widget and 0<=x<self.sw and 0<=y<self.sh:
            x,y=min(x,self.sw-w),min(y,self.sh-h-48)
            self.root.geometry(f"{w}x{h}+{max(0,x)}+{max(0,y)}")
        else:
            self.root.geometry(f"{w}x{h}")

    def footer_click(self,e):
        if e.x>=self.w-28:
            self.begin_resize(e)
        elif e.x<105:
            self.fetch()
        elif e.x>self.w-125:
            self.settings()

    def footer_hover(self,e):
        cur="size_nw_se" if sys.platform=="win32" else "bottom_right_corner"
        try:
            self.foot.configure(cursor=cur if e.x>=self.w-28 else "hand2" if e.x<105 or e.x>self.w-125 else "arrow")
        except tk.TclError:
            self.foot.configure(cursor="hand2")

    def zoom(self,percent):
        new=clamp(integer(percent,100),80,180)
        if new==self.prefs["zoom"]:
            return
        self.prefs["zoom"]=new
        self.scale=new/100
        self.later("layout",14,self.layout)
        self.sync_controls()
        self.save_later()

    def opacity(self,percent):
        self.prefs["alpha"]=clamp(integer(percent,100),30,100)/100
        self.apply_display()
        self.sync_controls()
        self.draw_footer()
        self.save_later()

    def wheel(self,e):
        if not self.initialized:
            return
        num=getattr(e,"num",None)
        units = -1 if num==4 else 1 if num==5 else -e.delta/120
        if not units:
            return
        self.auto_follow=None
        step = 5 if units<0 else -5
        if e.state & 4:
            self.zoom(self.prefs["zoom"]+step)
        elif e.state & 1:
            self.opacity(self.prefs["alpha"]*100+step)
        else:
            try:
                target = self.root.winfo_containing(e.x_root,e.y_root) or e.widget
            except (KeyError,tk.TclError):
                target = e.widget
            if isinstance(target,Rail):
                target=target.owner
            amount = (1 if units>0 else -1)*max(1,round(abs(units)*self.scale*38))
            if not isinstance(target,LineList) or not target.advance(amount):
                self.view.advance(amount)
        return "break"

    def key_scroll(self,e):
        self.auto_follow=None
        v=self.view
        step=max(30,v.view_h-45)
        pos={"Home":0,"End":v.limit,"Prior":v.goal-step,"Next":v.goal+step,
             "Up":v.goal-38,"Down":v.goal+38}
        v.move_to(pos[e.keysym],True)
        return "break"

    def all_teams(self):
        if self.demo:
            return self.samples["teams"]
        local = self.data.get("teams", {})
        remote = self.remote.get("teams", {})
        result = {}
        for src in (remote, local):
            if not isinstance(src, dict):
                continue
            for name, info in src.items():
                if isinstance(info, dict):
                    result[str(name)] = {**result.get(str(name), {}), **{k: v for k, v in info.items() if v not in ({}, None, "")}}
        for container in ("rows", "records", "data"):
            rows = self.remote.get(container)
            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, dict):
                        name = row.get("team") or row.get("team_name") or row.get("WRT_DEPTNM")
                        if name:
                            result.setdefault(str(name), {})
        return result

    def qinfo(self, key):
        obj = self.teams.get(self.team, {}).get(key, {})
        if isinstance(obj, dict) and obj:
            return obj
        if self.demo or key != "inspection":
            return {}
        found = []
        for container in ("rows", "records", "data"):
            rows = self.remote.get(container)
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                name = row.get("team") or row.get("team_name") or row.get("WRT_DEPTNM")
                if str(name) != self.team:
                    continue
                value = row.get("record_exists", row.get("inspection"))
                if isinstance(value, dict):
                    return value
                if isinstance(value, bool):
                    found.append(value)
        if found:
            # A ventilation record alone cannot establish completion of all monthly checks.
            ok = all(found)
            return {"status": "unlinked" if ok else "incomplete",
                    "detail": ["산업환기장치 점검 : " + ("기록 확인" if ok else "미등록"),
                               "특별관리물질 취급일지 등록 : 미연동",
                               "AED 점검 : 미연동"],
                    "checkpoint": [] if ok else ["산업환기장치 점검 : 미등록"]}
        return {}

    def load(self, reset=False):
        self.teams=self.all_teams()
        want=self.team or ("" if self.demo else self.prefs["team"])
        if want and want not in self.teams and not self.demo:
            # Keep the chosen team when its source goes offline.
            self.team=want
        else:
            self.team=want if want in self.teams else next(iter(self.teams),"")
        self.info={k:self.qinfo(k) for k,_,_ in QUESTS}
        self.checkpoint=[]
        for k,title,_ in QUESTS:
            obj=self.info[k]
            st=status_of(obj)
            if st not in ("incomplete","partial"):
                continue
            lines=as_lines(obj.get("checkpoint")) or [title+"  ·  "+STATUS[st][0]]
            for text in lines:
                deadline=str(obj.get("deadline") or "")
                if "기한" in text:
                    deadline=""
                self.checkpoint.append((k,text,deadline,STATUS[st][1]))
        if reset:
            self.auto_follow=None
            self.view.move_to(0)
            self.progress=0
            for card in self.cards.values():
                card.reset()
        self.layout(reset)
        completed=sum(status_of(obj)=="complete" for obj in self.info.values())
        self.anim.play("progress",self.progress,completed,520,self.paint_progress)
        self.sync_controls()

    def layout(self, reset=False):
        if not self.initialized:
            return
        self.margin=13 if self.w>=370 else 11
        width=self.w-2*self.margin-2
        self.draw_toolbar()
        self.draw_footer()
        self.draw_header(width)
        lines=self.checkpoint
        if not lines:
            unlinked=sum(status_of(obj)=="unlinked" for obj in self.info.values())
            if not self.teams and not self.demo:
                msg="연결된 팀 데이터가 없습니다. 설정에서 데이터 연결을 확인하세요."
            elif unlinked:
                msg=f"확인된 미이행 업무 없음  ·  미연동 {unlinked}건은 제외"
            else:
                msg="이번 분기 업무 5건을 모두 완료했습니다."
            lines=[(None,msg,"",SOFT if unlinked else CYAN)]
        cap=clamp(round(self.h*.21),86,round(178*self.scale))
        cp_h=self.cp.layout(width-2,lines,cap,min(48,cap),reset)
        y=self.head_h
        self.view.coords(self.cp_box,self.margin,y,self.margin+width-1,y+cp_h+1)
        self.view.coords(self.cp_id,self.margin+1,y+1)
        self.view.itemconfigure(self.cp_id,width=width-2,height=cp_h)
        self.card_y=y+cp_h+16
        for card in self.cards.values():
            card.layout(width,reset)
        self.arrange()

    def arrange(self):
        y=self.card_y
        for card in self.cards.values():
            y=card.place(y)
        self.view.total=y
        self.view.metrics()

    def reveal(self,top,height,animate=True):
        v=self.view
        pos=v.pos
        if top<pos+5 or height>v.view_h-12:
            pos=top-6
        elif top+height>pos+v.view_h-6:
            pos=top+height-v.view_h+6
        if pos!=v.pos:
            v.move_to(pos,animate)

    def go_to(self,key):
        card=self.cards[key]
        if not card.open:
            card.toggle()
        else:
            self.reveal(card.top,card.height)
        card.hover(True)
        self.later("flash-"+key,550,lambda:card.hover(False))

    def draw_toolbar(self):
        c=self.bar
        c.delete("all")
        for y in range(38):
            c.create_line(0,y,self.w,y,fill=mix("#203f58",BAR,y/37))
        c.create_line(0,37,self.w,37,fill="#34576c")
        if "logo" in self.images:
            c.create_image(20,19,image=self.images["logo"])
        else:
            ink(c,20,19,"H",self.f(17,True,True,True),FG,"center")
        step=32 if self.w>=370 else 28
        pos=self.w-5
        for name,b in self.buttons.items():
            pos-=step
            b.place(x=pos,y=1,width=step,height=36)
        self.buttons["pin"].configure(image=self.images["pin_on" if self.prefs["topmost"] else "pin"])
        title=self.f(13,True,True,True)
        ink(c,36,19,"Safety Quest",title,FG,"w")
        x=36+title.measure("Safety Quest")+10
        if pos-x>self.f(12,False,True,True).measure("My Quest")+14:
            c.create_line(x,12,x,26,fill="#628098")
            ink(c,x+10,19,"My Quest",self.f(12,False,True,True),SOFT,"w")

    def draw_header(self,w):
        c=self.header
        c.delete("all")
        meta=self.teams.get(self.team,{})
        quarter=str(meta.get("quarter") or self.data.get("quarter") or
                    f"{(dt.datetime.now(KST).month-1)//3+1}분기")
        label=(self.team+" " if self.team else "")+"안전보건이행 현황"
        title=ink(c,1,10,label,self.f(18,True),width=w-4,tags="team")
        y=c.bbox(title)[3]+2
        who="  ·  ".join([quarter]+[str(meta[k]) for k in ("employee","role") if meta.get(k)])
        if self.demo:
            source="DEMO"
        elif self.connected:
            source="서버 연결"
        elif self.fetching:
            source="연결 중"
        else:
            source="서버 미연결"
        tone=CYAN if self.connected and not self.demo else AMBER if not self.fetching else SOFT
        f=self.f(11)
        m=self.f(10,True,self.demo)
        avail=w-m.measure(source)-28
        info=ink(c,2,y,who,f,SOFT,width=max(65,avail))
        sy=y+f.metrics("linespace")//2
        ink(c,w-2,sy,source,m,tone,"e")
        sx=w-11-m.measure(source)
        c.create_oval(sx-3,sy-3,sx+3,sy+3,fill=tone,outline=tone)
        y=c.bbox(info)[3]+10
        count=sum(status_of(obj)=="complete" for obj in self.info.values())
        fs=self.f(11,True)
        score=f"{count} / {len(QUESTS)}  완료"
        progress_y=y+fs.metrics("linespace")//2
        ink(c,w-2,progress_y,score,fs,CYAN if count else SOFT,"e")
        self.segment_w=(w-fs.measure(score)-18-4*5)/5
        self.segment_y=progress_y
        for n in range(5):
            x=2+round(n*(self.segment_w+5))
            plate(c,x,progress_y-3,x+self.segment_w,progress_y+3,3,TRACK)
        self.paint_progress(self.progress)
        y+=fs.metrics("linespace")+11
        self.heading_y=y+self.f(15,True,True).metrics("linespace")//2
        c.create_image(10,self.heading_y,image=self.images["target"])
        ink(c,26,self.heading_y,"Check Point",self.f(15,True,True),FG,"w")
        caption=f"확인 필요  {len(self.checkpoint)}건" if self.checkpoint else "확인 필요  0건"
        if not self.checkpoint and any(status_of(o)=="unlinked" for o in self.info.values()):
            caption="미연동 포함"
        capfont=self.f(11,True)
        if self.f(15,True,True).measure("Check Point")+capfont.measure(caption)+42>w:
            caption=str(len(self.checkpoint))+"건" if self.checkpoint else "—"
        ink(c,w-2,self.heading_y,caption,capfont,AMBER if self.checkpoint else DIM,"e")
        self.head_h=y+self.f(15,True,True).metrics("linespace")+8
        self.view.coords(self.head_id,self.margin,0)
        self.view.itemconfigure(self.head_id,width=w,height=self.head_h)

    def paint_progress(self,n):
        self.progress=n
        c=self.header
        c.delete("fillbar")
        for i in range(len(QUESTS)):
            width=round(self.segment_w*clamp(n-i,0,1))
            if width>1:
                x=2+round(i*(self.segment_w+5))
                plate(c,x,self.segment_y-3,x+width,self.segment_y+3,3,
                      mix("#41bdc8",CYAN,i/4),tags="fillbar")

    def draw_footer(self):
        c=self.foot
        c.delete("all")
        c.create_line(0,0,self.w,0,fill="#233c50")
        c.create_image(21,14,image=self.images["refresh"])
        if self.demo:
            status="데모 데이터"
        elif self.fetching:
            status="새로고침 중…"
        elif self.last_update and self.connected:
            status=self.last_update.strftime("%Y.%m.%d  %H:%M  KST")
        elif self.data:
            status="로컬 데이터"
        else:
            status="새로고침"
        font=self.f(10,fixed=True)
        if self.safe:
            status+="  ·  기본 설정"
        if self.persist_error:
            status="설정 저장 실패"
        if self.message:
            status=self.message
        if font.measure(status)>self.w-177:
            status=status.split("  ·  ")[0]
        ink(c,36,14,status,font,CYAN if self.message else DIM,"w")
        percent=round(self.prefs["alpha"]*100)
        ink(c,self.w-30,14,f"{percent}%",self.f(10,False,True,True),SOFT,"e")
        x=self.w-72
        c.create_oval(x-5,9,x+5,19,outline=SOFT)
        c.create_arc(x-5,9,x+5,19,start=90,extent=180,fill=SOFT,outline="")
        ink(c,x-14,14,f"Aa  {self.prefs['zoom']}%",self.f(10,False,True,True),SOFT,"e")
        for i in (0,4,8):
            c.create_line(self.w-17+i,23,self.w-5,11+i,fill="#82a9bc",width=1.4)

    def notice(self,text):
        self.message=text
        self.draw_footer()
        def clear():
            self.message=""
            self.draw_footer()
        self.later("notice",2000,clear)

    def copy(self,text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.notice("클립보드에 복사했습니다")

    def fetch(self):
        if self.demo:
            self.load()
            self.notice("데모 데이터 새로고침")
            return
        if self.fetching:
            return
        self.fetching=True
        self.draw_footer()
        epoch=self.epoch
        def worker():
            try:
                import urllib.request
                with urllib.request.urlopen(API,timeout=3) as response:
                    obj=json.load(response)
                ok=isinstance(obj,dict)
            except Exception:
                ok,obj=False,{}
            self.jobs.put((epoch,ok,obj if ok else {},read_json(DATA,{})))
        threading.Thread(target=worker,daemon=True).start()
        self.later("poll",80,self.poll)

    def poll(self):
        while True:
            try:
                epoch,ok,remote,local=self.jobs.get_nowait()
            except queue.Empty:
                break
            if self.demo or epoch!=self.epoch:
                continue
            self.fetching=False
            changed=(self.connected!=ok or self.remote!=remote or self.data!=local)
            self.connected,self.data,self.remote=ok,local,remote
            if ok:
                self.last_update=dt.datetime.now(KST)
            if changed:
                self.load()
            else:
                self.draw_footer()
        if self.fetching:
            self.later("poll",90,self.poll)

    def tick(self):
        if not self.demo:
            self.fetch()
        self.later("tick",60000,self.tick)

    def set_demo(self,value):
        if self.demo==value:
            return
        self.epoch+=1
        self.demo=value
        self.team=""
        self.data={} if value else read_json(DATA,{})
        self.remote={}
        self.connected=self.fetching=False
        self.last_update=None
        self.load(reset=True)
        if not value:
            self.fetch()

    def change_team(self,name):
        if name not in self.teams:
            return
        self.team=name
        if not self.demo:
            self.prefs["team"]=name
            self.save_later()
        self.load(reset=True)

    def run(self):
        self.root.mainloop()

    def settings(self):
        if self.settings_window is not None:
            self.settings_window.lift()
            self.settings_window.focus_set()
            return
        panel=self.settings_window=tk.Toplevel(self.root,bg=BG)
        panel.title("Safety Quest  |  위젯 설정")
        panel.resizable(False,False)
        panel.protocol("WM_DELETE_WINDOW",self.dismiss)
        panel.bind("<Escape>",lambda e:self.dismiss())
        panel.transient(self.root)
        panel.attributes("-topmost",bool(self.prefs["topmost"]))
        win_w = 336
        win_h = min(548,self.sh-65)
        x=self.root.winfo_rootx()+self.w+12
        if x+win_w>self.sw-7:
            x=max(0,self.root.winfo_rootx()-win_w-12)
        y=clamp(self.root.winfo_rooty(),35,max(35,self.sh-win_h-48))
        panel.geometry(f"{win_w}x{win_h}+{x}+{y}")
        surface=tk.Canvas(panel,bg=BG,highlightthickness=0,bd=0)
        surface.pack(side="left",fill="both",expand=True)
        if win_h<548:
            sb=ttk.Scrollbar(panel,orient="vertical",command=surface.yview)
            sb.place(relx=1,x=-14,y=0,width=14,relheight=1)
            surface.configure(yscrollcommand=sb.set)
            panel.bind("<MouseWheel>",lambda e:surface.yview_scroll(-int(e.delta/120),"units"))
        surface.configure(scrollregion=(0,0,336,548))
        self.panel=surface
        fixed=lambda n,b=False:self.f(n,b,fixed=True)
        ink(surface,18,13,"위젯 설정",fixed(18,True))
        if self.safe:
            ink(surface,315,26,"이번 실행에만 적용",fixed(11),AMBER,"e")
        else:
            ink(surface,315,26,"저장 실패" if self.persist_error else "자동 저장",fixed(11),RED if self.persist_error else CYAN,"e",tags="saved")
        surface.create_line(18,49,316,49,fill=BORDER)
        self.controls={}
        self.values={}
        self.switches={}
        self.updating=False
        self.team_var=tk.StringVar(value=self.team)
        style=ttk.Style(panel)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("SQ.TCombobox",foreground=FG,fieldbackground=CARD,background=CARD,
                        arrowcolor=CYAN,bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER,padding=5)
        style.map("SQ.TCombobox",fieldbackground=[("readonly",CARD)],
                  selectforeground=[("readonly",FG)],selectbackground=[("readonly",CARD)])
        ink(surface,18,78,"소속 팀",fixed(12,True),SOFT,"w")
        self.combo=ttk.Combobox(surface,style="SQ.TCombobox",font=fixed(12),state="readonly",textvariable=self.team_var)
        self.combo.bind("<<ComboboxSelected>>",lambda e:self.change_team(self.team_var.get()))
        surface.create_window(88,78,window=self.combo,width=228,height=31,anchor="w")

        def button(parent,caption,command,accent=False):
            return tk.Button(parent,text=caption,bg=CYAN if accent else CARD,
                             fg=BG if accent else FG,activebackground="#83efd7" if accent else HOVER,
                             activeforeground=BG if accent else CYAN,relief="flat",bd=0,
                             font=fixed(12,True),cursor="hand2",highlightthickness=0,command=command)

        def slider(name,label,y,lo,hi,res,command):
            ink(surface,18,y,label,fixed(12,True),FG,"w")
            self.values[name]=ink(surface,315,y,"",fixed(12,True),CYAN,"e")
            scale=Meter(surface,lo,hi,res,lambda v:self.adjust_control(name,v,command))
            surface.create_window(166,y+23,window=scale,width=226,height=20)
            for x,sign in ((31,-1),(302,1)):
                btn=button(surface,"−" if sign<0 else "+",lambda d=sign:scale.set(scale.get()+d*res))
                surface.create_window(x,y+23,window=btn,width=26,height=23)
            self.controls[name]=scale


        slider("zoom","글자 크기",119,80,180,5,self.zoom)
        slider("alpha","불투명도",172,30,100,1,self.opacity)
        slider("width","창 너비",225,self.min_w,self.max_w,1,lambda v:self.set_size(v,self.h))
        slider("height","창 높이",278,self.min_h,self.max_h,1,lambda v:self.set_size(self.w,v))
        surface.create_line(18,329,316,329,fill=BORDER)
        for name,label,y,fn in [("topmost","항상 위에 표시",351,self.pin),
                                ("motion","애니메이션",384,self.toggle_motion),
                                ("demo","데모 데이터 사용",417,lambda:self.set_demo(not self.demo))]:
            control=tk.Canvas(surface,width=300,height=30,bg=BG,bd=0,highlightthickness=0,
                              cursor="hand2",takefocus=True)
            ink(control,1,15,label,fixed(12,True),FG,"w")
            control.bind("<Button-1>",lambda e,cb=fn:cb())
            control.bind("<space>",lambda e,cb=fn:cb())
            self.switches[name]=control
            surface.create_window(18,y,window=control,anchor="w")
        self.source_text=ink(surface,18,443,"",fixed(11),DIM,width=298)
        surface.create_line(18,487,316,487,fill=BORDER)
        for x,width,caption,action in [(18,100,"화면 초기화",self.reset_display),
                                       (126,90,"새로고침",self.fetch),(224,92,"닫기",self.dismiss)]:
            surface.create_window(x,516,anchor="w",width=width,height=32,
                                  window=button(surface,caption,action,caption=="닫기"))
        self.sync_controls()
        panel.lift()
        panel.focus_set()

    def adjust_control(self,name,raw,callback):
        if self.settings_window is None or self.updating:
            return
        val=integer(raw,0)
        current=round(self.prefs["alpha"]*100) if name=="alpha" else self.prefs[name]
        if val!=current:
            callback(val)

    def sync_controls(self):
        if self.settings_window is None or not hasattr(self,"controls"):
            return
        self.updating=True
        try:
            if self.team_var.get()!=self.team:
                self.team_var.set(self.team)
            self.combo.configure(values=list(self.teams))
            for name,control in self.controls.items():
                value=round(self.prefs["alpha"]*100) if name=="alpha" else self.prefs[name]
                if control.get()!=value:
                    control.set(value,notify=False)
                suffix="%" if name in ("zoom","alpha") else " px"
                self.panel.itemconfigure(self.values[name],text=str(value)+suffix)
            for name,c in self.switches.items():
                state=self.demo if name=="demo" else self.prefs[name]
                c.delete("switch")
                plate(c,260,5,298,25,10,CYAN if state else BORDER,tags="switch")
                x=288 if state else 270
                c.create_oval(x-7,8,x+7,22,fill=BG if state else SOFT,outline="",tags="switch")
            if self.demo:
                note="가상 데이터로 표시 중입니다. 끄면 로컬 파일과 서버에서 실제 기록을 읽습니다."
            elif self.connected:
                note="서버 연결됨  ·  60초마다 자동 갱신"
            elif self.data:
                note="로컬 파일 사용 중  ·  서버 미연결"
            else:
                note="연결 대기 중  ·  127.0.0.1:8765/api/status\nsafetyquest_user_data.json"
            self.panel.itemconfigure(self.source_text,text=note)
            self.settings_window.attributes("-topmost",bool(self.prefs["topmost"]))
        finally:
            self.updating=False

    def toggle_motion(self):
        self.prefs["motion"]=not self.prefs["motion"]
        if not self.prefs["motion"]:
            self.anim.finish()
        self.sync_controls()
        self.save_later()

    def reset_display(self):
        self.zoom(DEFAULT["zoom"])
        self.opacity(100)
        self.set_size(DEFAULT["width"],DEFAULT["height"])
        self.view.move_to(0)
        self.sync_controls()
        self.save_later()

    def dismiss(self):
        window=self.settings_window
        self.settings_window=None
        if window is not None:
            window.destroy()
        self.root.focus_set()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Safety Quest | My Quest")
    data=parser.add_mutually_exclusive_group()
    data.add_argument("--demo",action="store_true",help="fictional data (default)")
    data.add_argument("--live",action="store_true",help="use local JSON and loopback API")
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--window",action="store_true",help="keep the operating system title bar")
    mode.add_argument("--widget",action="store_true",help="frameless widget (default)")
    parser.add_argument("--safe",action="store_true",help="standard window, skip reading and writing preferences")
    args=parser.parse_args()
    Quest(demo=not args.live,safe=args.safe,widget=not args.window).run()
