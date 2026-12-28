# -*- coding: utf-8 -*-
"""Safety Quest | My Quest — Windows desktop widget.

Run: python SafetyQuest_MyQuest_Design.py
Preview fictional data: python SafetyQuest_MyQuest_Design.py --demo
Optional files beside this script: safetyquest_user_data.json,
safetyquest_user_settings.json. Python standard library only.
"""
import argparse
import datetime as dt
import json
import math
import os
import queue
import threading
import urllib.request
import tkinter as tk
from tkinter import ttk, font as tkfont
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "safetyquest_user_data.json"
SETTINGS = BASE / "safetyquest_user_settings.json"
API = "http://127.0.0.1:8765/api/status"
BG = "#102230"
BAR = "#24485d"
CARD = "#1c3449"
INNER = "#162c3d"
BORDER = "#36536a"
FG = "#eef4f8"
SOFT = "#91a4b2"
DIM = "#718594"
CYAN = "#4aab9d"
BLUE = "#2899d3"
AMBER = "#d4b37d"
RED = "#b4564b"
KST = dt.timezone(dt.timedelta(hours=9))
QUESTS = (
    ("education", "법정 안전보건교육", "정기안전보건교육 / MSDS 교육 / 특별안전보건교육"),
    ("drill", "비상대응훈련", ""),
    ("inspection", "월별 점검 현황", "산업환기장치 / 특별관리물질 취급일지 / AED"),
    ("risk", "위험성 평가 개정", ""),
    ("site", "현장 안전점검 등록", ""),
)
STATUS = {"complete": ("완 료", BLUE), "incomplete": ("미완료", AMBER),
          "partial": ("미완료", AMBER), "unlinked": ("미연동", SOFT)}
LOGO = "iVBORw0KGgoAAAANSUhEUgAAABsAAAAYCAMAAAA8nnbJAAAAAXNSR0IArs4c6QAAAARnQU1BAACxjwv8YQUAAADDUExURf///////////////////////wAAAP///////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////3DWoo8AAABBdFJOUymorayyYAAjsWY++/+ONZk8+YszlhIvPUMyHAOJJ5TZ8vj15Ks76Mj6/vHwpFYkIEKK1jgboy0IoTr8JZ6doppdcKLMXgAAAAlwSFlzAAAD2AAAA9gBbkdjNQAAAKRJREFUKFNjYGBkYmZmZmFlgwN2sAgHJxsDFzcPCPAi5PggIvxsDAKCYJYQQk4YIiJCazlRMXEJSSlpTDkZWTl5BUVuJWUVVT5FNDl5NTDFw8OjpK6BJocJqCOnqaUNCS4MOW0dXT19A0N5LHJGxhCfm5hiyMmbwYLF3AJdDinMLCGWYpWTRA8zAmFNPTkuKzALa1qy5rextbW100XI6duDRRzYACf8IxNtWJc1AAAAAElFTkSuQmCC"


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as stream:
            obj = json.load(stream)
            return obj if isinstance(obj, dict) else default
    except (OSError, ValueError):
        return default


def save_json(path, obj):
    try:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        pass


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
    return {"teams": {"예시 안전인프라팀": team, "예시 완료팀": done}}



class SlimScrollbar(tk.Canvas):
    """Compact, theme-independent scrollbar with working track and thumb drag."""
    def __init__(self, parent, command, bg=BG, width=8):
        super().__init__(parent, width=width, bg=bg, bd=0, highlightthickness=0,
                         cursor="hand2", takefocus=False)
        self.command = command
        self.first, self.last = 0., 1.
        self.drag_offset = 0.
        self.bind("<Configure>", self.redraw)
        self.bind("<ButtonPress-1>", self.press)
        self.bind("<B1-Motion>", self.drag)

    def extent(self):
        h = max(1, self.winfo_height())
        span = min(1., max(0., self.last - self.first))
        size = min(h, max(14., h * span))
        top = 0. if span >= 1. else (h - size) * self.first / (1. - span)
        return top, size, h, span

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self.redraw()

    def redraw(self, _event=None):
        self.delete("thumb")
        if self.last - self.first < .999:
            top, size, _, _ = self.extent()
            self.create_rectangle(0, top, max(1, self.winfo_width() - 1),
                                  top + size, fill="#87929a", outline="", tags="thumb")

    def press(self, event):
        top, size, _, span = self.extent()
        if span >= .999: return
        self.drag_offset = event.y - top if top <= event.y <= top + size else size / 2
        self.drag(event)

    def drag(self, event):
        _, size, h, span = self.extent()
        if h > size and span < .999:
            fraction = min(1., max(0., (event.y - self.drag_offset) / (h - size)))
            self.command("moveto", fraction * (1. - span))



class Quest:
    def __init__(self, demo=False):
        self.root = tk.Tk()
        self.root.title("Safety Quest | My Quest")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.configure(bg=BG)
        self.root.overrideredirect(True)
        p = read_json(SETTINGS, {})
        self.prefs = {"alpha": 1.0, "topmost": True, "team": "", "demo": False, **p}
        # Preview is session-only: an ordinary launch always starts with live data.
        self.prefs.pop("demo", None)
        self.demo = bool(demo)
        try:
            self.root.attributes("-alpha", max(.65, min(1.0, float(self.prefs["alpha"]))))
        except (ValueError, TypeError, tk.TclError):
            self.prefs["alpha"] = 1.0
        self.root.attributes("-topmost", bool(self.prefs["topmost"]))
        self.width, self.height = 330, 486
        x = min(max(0, self.root.winfo_screenwidth() - self.width - 25), 1200)
        y = min(80, max(0, self.root.winfo_screenheight() - self.height))
        self.root.geometry(f"{self.width}x{self.height}+{x}+{y}")
        families = set(tkfont.families(self.root))
        self.font = next((f for f in ("현대하모니 M", "현대하모니", "Hyundai Harmony", "맑은 고딕", "Malgun Gothic", "Noto Sans CJK KR") if f in families), "TkDefaultFont")
        self.title_font = "Segoe UI" if "Segoe UI" in families else self.font
        self.data = read_json(DATA, {})
        self.remote = {}
        self.connected = False
        self.last_update = None
        self.opened = {}
        self.jobs = queue.Queue()
        self.fetching = False
        self.settings_window = None
        self.team = ""
        self._building = True
        self.build()
        self.render()
        self._building = False
        self.root.after(100, self.poll_results)
        self.root.after(60000, self.tick)
        self.fetch()

    def font_spec(self, size, bold=False, family=None):
        # Negative size means pixels, keeping the compact layout on Windows DPI changes.
        return (family or self.font, -size, "bold" if bold else "normal")

    def label(self, parent, text, size=11, fg=FG, bg=None, bold=False, **kw):
        return tk.Label(parent, text=text, fg=fg, bg=bg or parent.cget("bg"),
                        font=self.font_spec(size, bold), borderwidth=0, highlightthickness=0, **kw)

    def panel(self, parent, bg=CARD, **kw):
        return tk.Frame(parent, bg=bg, borderwidth=0, highlightthickness=1, highlightbackground=BORDER,
                        highlightcolor=BORDER, **kw)

    def title_button(self, parent, symbol, command):
        b = tk.Button(parent, text=symbol, command=command, fg=FG, bg=BAR, bd=0,
                      activeforeground="white", activebackground="#315a70", relief="flat",
                      cursor="hand2", font=self.font_spec(18, True, self.title_font),
                      highlightthickness=0, padx=0, pady=0, width=2, takefocus=False)
        b.pack(side="right", fill="y")
        return b

    def build(self):
        top = tk.Frame(self.root, bg=BAR, height=27)
        top.pack(fill="x"); top.pack_propagate(False)
        brand = tk.Frame(top, bg=BAR)
        brand.pack(side="left", fill="y", padx=(5, 0))
        try:
            self.logo = tk.PhotoImage(data=LOGO).subsample(2, 2)
            mark = tk.Label(brand, image=self.logo, bg=BAR, bd=0)
        except tk.TclError:
            mark = self.label(brand, "H", 18, bold=True)
        mark.pack(side="left", padx=(0, 4))
        name = self.label(brand, "Safety Quest | My Quest", 13, bold=True)
        name.pack(side="left", fill="y")
        self.title_button(top, "×", self.close)
        self.title_button(top, "−", self.minimize)
        gear = tk.Canvas(top, bg=BAR, width=26, height=27, bd=0, highlightthickness=0,
                         cursor="hand2")
        gear.pack(side="right", fill="y")
        points = []
        for tooth in range(8):
            for offset, radius in ((-.43, 6), (-.31, 8), (.31, 8), (.43, 6)):
                angle = math.tau * (tooth + offset) / 8
                points.extend((13 + math.cos(angle)*radius, 13.5 + math.sin(angle)*radius))
        gear.create_polygon(*points, fill=FG, outline="")
        gear.create_oval(10, 10.5, 16, 16.5, fill=BAR, outline="")
        gear.bind("<Button-1>", lambda _e: self.settings())
        for widget in (top, brand, mark, name):
            widget.bind("<ButtonPress-1>", self.drag_begin)
            widget.bind("<B1-Motion>", self.drag)
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, bg=BG, bd=0, highlightthickness=0, yscrollincrement=12)
        self.sb = SlimScrollbar(body, self.canvas.yview, BG, width=8)
        self.sb.pack(side="right", fill="y", padx=(0, 3), pady=4)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb = self.sb
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.canvas.configure(yscrollcommand=sb.set)
        self.content = tk.Frame(self.canvas, bg=BG)
        self.cid = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.content.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.cid, width=e.width))
        self.root.bind_all("<MouseWheel>", self.wheel, add="+")
        self.root.bind_all("<Button-4>", self.wheel, add="+")
        self.root.bind_all("<Button-5>", self.wheel, add="+")
        self.root.bind("<Escape>", lambda _e: self.close())

    def wheel(self, event):
        if event.widget.winfo_toplevel() != self.root:
            return
        direction = -1 if getattr(event, "num", None) == 4 else 1 if getattr(event, "num", None) == 5 else -int(event.delta / 120)
        target = event.widget
        while target and target != self.root:
            if getattr(target, "_quest_scroll", False):
                first, last = target.yview()
                if (direction < 0 and first > 0) or (direction > 0 and last < 1):
                    target.yview_scroll(direction, "units")
                    return "break"
                break
            target = getattr(target, "master", None)
        self.canvas.yview_scroll(direction * 2, "units")
        return "break"

    def drag_begin(self, event):
        self.dx = event.x_root - self.root.winfo_x()
        self.dy = event.y_root - self.root.winfo_y()

    def drag(self, event):
        self.root.geometry(f"+{event.x_root-self.dx}+{event.y_root-self.dy}".replace("+-", "-"))

    def minimize(self):
        self.root.overrideredirect(False)
        self.root.iconify()
        def restore(event):
            if event.widget == self.root:
                self.root.unbind("<Map>", bind_id)
                self.root.after(70, lambda: self.root.overrideredirect(True))
        bind_id = self.root.bind("<Map>", restore, add="+")

    def close(self):
        # Cancel our queued refresh/layout callbacks before destroying Tk.
        for token in self.root.tk.call("after", "info"):
            try:
                self.root.after_cancel(token)
            except tk.TclError:
                pass
        self.root.destroy()

    def all_teams(self):
        if self.demo:
            return demo_data()["teams"]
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
        obj = self.all_teams().get(self.team, {}).get(key, {})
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

    def get_checkpoint(self):
        lines = []
        for key, title, _ in QUESTS:
            obj = self.qinfo(key)
            if status_of(obj) not in ("incomplete", "partial"):
                continue
            details = as_lines(obj.get("checkpoint"))
            if not details:
                suffix = "진행중" if status_of(obj) == "partial" else "미완료"
                details = [title + " : " + suffix]
            for line in details:
                s = str(line)
                if obj.get("deadline") and "기한" not in s:
                    s += f" (기한 : {obj['deadline']})"
                lines.append(s)
        return lines

    def scroll_lines(self, parent, lines, bg, max_height, size=10, shade_completed=False, min_height=0):
        # Read-only, line-wrapped independent scroll pane.
        shell = tk.Frame(parent, bg=bg)
        shell.pack(fill="x")
        text = tk.Text(shell, bg=bg, fg=FG, font=self.font_spec(size), relief="flat",
                       bd=0, highlightthickness=0, wrap="word", padx=4, pady=0 if min_height else 3,
                       spacing1=0, spacing3=0, cursor="arrow", height=1, width=1,
                       selectbackground="#31566c", insertbackground=FG)
        text._quest_scroll = True
        scrollbar = SlimScrollbar(shell, text.yview, bg, width=7)
        scrollbar.pack(side="right", fill="y", padx=(0, 3), pady=3)
        text.pack(side="left", fill="both", expand=True)
        text.tag_configure("muted", foreground=DIM)
        inserted = False
        for line in lines:
            line = str(line)
            if not line:
                continue
            prefix = "" if line.startswith(("[", "·", "1)", "2)")) else "· "
            tag = "muted" if shade_completed and ("완료" in line and "미완료" not in line and "진행중" not in line and not line.startswith("[")) else None
            if inserted:
                text.insert("end", "\n")
            text.insert("end", prefix + line, tag or ())
            inserted = True
        text.configure(state="disabled")
        # Estimate wrapped rows, then use the actual display line count after width negotiation.
        def adjust():
            if not text.winfo_exists():
                return
            text.update_idletasks()
            try:
                count = text.count("1.0", "end-1c", "displaylines")
                rows = max(1, int(count[0]) + 1 if count else 1)
            except tk.TclError:
                rows = max(1, len(lines))
            line_h = max(12, tkfont.Font(font=text.cget("font")).metrics("linespace") + 1)
            px = max(min_height, min(max_height, rows * line_h + 10))
            shell.configure(height=px)
            shell.pack_propagate(False)
        text.configure(yscrollcommand=scrollbar.set)
        shell.configure(height=max(min_height, min(max_height, max(1,len(lines))*13+8)))
        shell.pack_propagate(False)
        self.root.after_idle(adjust)
        return shell

    def status_icon(self, parent, status):
        c = tk.Canvas(parent, bg=CARD, width=21, height=21, highlightthickness=0, bd=0)
        if status == "complete":
            colors = ["#2d454a", "#455f53", "#587460", "#6c886d"]
            glyph, fg = "✓", "#f1f7e9"
        elif status in ("incomplete", "partial"):
            colors = ["#2e4047", "#465355", "#535451", "#665650"]
            glyph, fg = "!", RED
        else:
            colors = ["#29404e", "#395361", "#435c66", "#50636a"]
            glyph, fg = "?", SOFT
        for i, color in enumerate(colors):
            c.create_oval(1+i, 1+i, 20-i, 20-i, fill=color, outline="")
        c.create_text(10.5, 10.5, text=glyph, fill=fg, font=self.font_spec(14, True, self.title_font))
        return c

    def render(self):
        previous = self.canvas.yview()[0]
        for widget in self.content.winfo_children():
            widget.destroy()
        teams = self.all_teams()
        desired = self.team or self.prefs.get("team", "")
        self.team = desired if desired in teams else next(iter(teams), "")
        meta = teams.get(self.team, {})
        label = (self.team + " 안전보건이행 현황") if self.team else "안전보건이행 현황"
        title_height = 22 if tkfont.Font(font=self.font_spec(15, True)).measure(label) <= 298 else 39
        header = tk.Frame(self.content, bg=BG, height=title_height + 21)
        header.pack(fill="x", padx=8)
        header.pack_propagate(False)
        heading = self.label(header, label, 15, bold=True, anchor="w", justify="left", wraplength=298)
        heading.place(x=0, y=2, relwidth=1, height=title_height)
        heading.bind("<Button-1>", lambda _e: self.settings())
        now = dt.datetime.now(KST)
        q = str(meta.get("quarter") or self.data.get("quarter") or f"{(now.month-1)//3+1}분기")
        sub = tk.Frame(header, bg=BG)
        sub.place(x=0, y=title_height + 1, relwidth=1, height=17)
        self.label(sub, q, 12, bold=True).pack(side="left", fill="y")
        who = " · ".join(str(meta[k]) for k in ("employee", "role") if meta.get(k))
        person = self.label(sub, who or ("팀 설정" if not self.team else ""), 9, fg=AMBER, cursor="hand2")
        person.pack(side="left", padx=(7,0), fill="y")
        person.bind("<Button-1>", lambda _e: self.settings())
        sub.bind("<Button-1>", lambda _e: self.settings())
        # No dashboard dropdown: team selection is available through the gear.
        cap = tk.Frame(self.content, bg=BG, height=23)
        cap.pack(fill="x", padx=8, pady=(4, 2))
        cap.pack_propagate(False)
        self.label(cap, "Check Point", 15, bold=True).pack(side="left", fill="y")
        if self.demo:
            connection = "· 시안 데이터 | DEMO"
        elif self.connected:
            connection = "· 서버 연결"
            if self.last_update:
                connection += " | " + self.last_update.strftime("%Y.%m.%d %H:%M KST")
        else:
            connection = "· 서버 미연결"
        self.label(cap, connection, 8, fg=CYAN if self.demo or self.connected else AMBER).pack(side="right", anchor="s", pady=1)
        cp = self.panel(self.content)
        cp.pack(fill="x", padx=8, pady=(0, 17))
        checkpoint = self.get_checkpoint()
        if checkpoint:
            self.scroll_lines(cp, checkpoint, CARD, 112, size=9, min_height=112)
        elif self.team and all(status_of(self.qinfo(k)) == "complete" for k,_,_ in QUESTS):
            self.scroll_lines(cp, [], CARD, 82, min_height=82)
        else:
            self.scroll_lines(cp, ["미연동 업무는 완료로 판정하지 않습니다."], CARD, 82, min_height=82)
        for key, title, subtitle in QUESTS:
            self.card(key, title, subtitle, self.qinfo(key))
        if not self.team:
            self.label(self.content, "설정에서 팀 또는 시안 미리보기를 선택하세요.", 10, fg=SOFT).pack(anchor="w", padx=8, pady=8)
        self.root.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.canvas.yview_moveto(previous)

    def card(self, key, title, subtitle, obj):
        status = status_of(obj)
        expanded = bool(self.opened.get(key))
        panel = self.panel(self.content)
        panel.pack(fill="x", padx=8, pady=(0, 10))
        top = tk.Frame(panel, bg=CARD, height=39)
        top.pack(fill="x"); top.pack_propagate(False)
        left = tk.Frame(top, bg=CARD)
        left.pack(side="left", fill="both", expand=True, padx=(4, 0))
        row = tk.Frame(left, bg=CARD, height=22)
        row.pack(fill="x", pady=(1, 0)); row.pack_propagate(False)
        icon = self.status_icon(row, status)
        icon.pack(side="left", padx=(0, 3))
        title_label = self.label(row, title, 12, bold=True, anchor="w")
        title_label.pack(side="left", fill="both", expand=True)
        second = tk.Frame(left, bg=CARD, height=14)
        second.pack(fill="x"); second.pack_propagate(False)
        cue = self.label(second, "▴ 접기" if expanded else "▾ 상세보기", 9, fg=CYAN, cursor="hand2")
        cue.pack(side="left", padx=(3, 7))
        if subtitle:
            sublabel = self.label(second, subtitle, 8, fg=DIM, anchor="w")
            sublabel.pack(side="left", fill="x", expand=True)
        text, color = STATUS[status]
        badge = self.label(top, text, 12, fg=color, bg=CARD, bold=True, width=5)
        badge.pack(side="right", fill="y", padx=(0, 6))
        def toggle(_event=None):
            self.opened[key] = not expanded
            self.render()
        for widget in (top, left, row, icon, title_label, second, cue, badge):
            widget.bind("<Button-1>", toggle)
        if subtitle:
            sublabel.bind("<Button-1>", toggle)
        if expanded:
            detail = []
            if key != "education" and obj.get("deadline"):
                detail.append("[기한 : " + str(obj["deadline"]) + "]")
            if obj.get("percent") is not None:
                p = f"[진행률 : {obj['percent']}%"
                if obj.get("target") is not None:
                    p += f" / 목표 : {obj['target']}%"
                detail.append(p + "]")
            detail += as_lines(obj.get("detail"))
            if not detail:
                detail = ["연동된 상세 데이터 없음"]
            frame = tk.Frame(panel, bg=INNER)
            frame.pack(fill="x", padx=5, pady=(0, 5))
            heights = {"education": 174, "drill": 65, "inspection": 82, "risk": 104, "site": 82}
            self.scroll_lines(frame, detail, INNER, heights[key], size=9, shade_completed=status != "complete")

    def settings(self):
        if self.settings_window is not None and self.settings_window.winfo_exists():
            self.settings_window.lift()
            return
        w = self.settings_window = tk.Toplevel(self.root, bg=BG)
        w.title("Safety Quest | 설정"); w.geometry("315x287")
        w.resizable(False, False)
        self.label(w, "위젯 설정", 17, bold=True).pack(anchor="w", padx=15, pady=(13, 10))
        self.label(w, "소속 팀", 11).pack(anchor="w", padx=15)
        team_var = tk.StringVar(value=self.team)
        chooser = ttk.Combobox(w, textvariable=team_var, values=list(self.all_teams()), state="readonly")
        chooser.pack(fill="x", padx=15, pady=(3, 8))
        def change_team(_e=None):
            self.team = team_var.get()
            if not self.demo:
                self.prefs["team"] = self.team
                save_json(SETTINGS, self.prefs)
            self.opened.clear()
            self.render()
        chooser.bind("<<ComboboxSelected>>", change_team)
        self.label(w, "불투명도", 11).pack(anchor="w", padx=15)
        alpha = tk.DoubleVar(value=float(self.prefs["alpha"])*100)
        def on_alpha(value):
            self.prefs["alpha"] = float(value)/100
            self.root.attributes("-alpha", self.prefs["alpha"])
            save_json(SETTINGS, self.prefs)
        tk.Scale(w, from_=65, to=100, variable=alpha, orient="horizontal", command=on_alpha,
                 bg=BG, fg=FG, highlightthickness=0, troughcolor=BAR, activebackground=CYAN,
                 relief="flat", font=self.font_spec(10)).pack(fill="x", padx=15)
        top = tk.BooleanVar(value=bool(self.prefs["topmost"]))
        demo = tk.BooleanVar(value=self.demo)
        def change_top():
            self.prefs["topmost"] = top.get()
            self.root.attributes("-topmost", top.get())
            save_json(SETTINGS, self.prefs)
        def change_demo():
            self.demo = demo.get()
            self.team = ""
            self.opened.clear()
            self.render()
            chooser.configure(values=list(self.all_teams()))
            team_var.set(self.team)
            if not self.demo:
                self.fetch()
        for text, var, command in (("항상 위에 표시", top, change_top), ("시안 미리보기 (가상 데이터)", demo, change_demo)):
            tk.Checkbutton(w, text=text, variable=var, command=command, bg=BG, fg=FG,
                           font=self.font_spec(11), activeforeground=FG, selectcolor=BAR,
                           activebackground=BG, highlightthickness=0).pack(anchor="w", padx=15, pady=2)
        buttons = tk.Frame(w, bg=BG)
        buttons.pack(fill="x", padx=15, pady=8)
        for title, action in (("새로고침", self.fetch), ("닫기", w.destroy)):
            tk.Button(buttons, text=title, command=action, bg=BAR, fg=FG, bd=0,
                      activebackground=CARD, activeforeground=FG, font=self.font_spec(11),
                      padx=12, pady=5).pack(side="left", padx=(0, 7))

    def fetch(self):
        if self.demo:
            self.render()
            return
        if self.fetching:
            return
        self.fetching = True
        def worker():
            try:
                with urllib.request.urlopen(API, timeout=3) as response:
                    obj = json.load(response)
                self.jobs.put((isinstance(obj, dict), obj if isinstance(obj, dict) else {}))
            except (OSError, ValueError):
                self.jobs.put((False, {}))
        threading.Thread(target=worker, daemon=True).start()

    def poll_results(self):
        try:
            while True:
                self.connected, self.remote = self.jobs.get_nowait()
                self.fetching = False
                self.data = read_json(DATA, {})
                if self.connected:
                    self.last_update = dt.datetime.now(KST)
                if not self.demo:
                    self.render()
        except queue.Empty:
            pass
        self.root.after(100, self.poll_results)

    def tick(self):
        self.fetch()
        self.root.after(60000, self.tick)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Safety Quest desktop widget")
    parser.add_argument("--demo", action="store_true", help="show a fictional preview")
    Quest(demo=parser.parse_args().demo).run()
