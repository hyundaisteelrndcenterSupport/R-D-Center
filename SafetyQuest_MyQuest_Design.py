# -*- coding: utf-8 -*-
"""Safety Quest | My Quest - screenshot-matched layout, Windows Tkinter.
Run: python SafetyQuest_MyQuest_Design.py
Optional local JSON: safetyquest_user_data.json (teams -> team -> quest keys).
"""
import tkinter as tk
from tkinter import ttk
import json,os,base64,urllib.request,threading
ICONS={'logo': 'iVBORw0KGgoAAAANSUhEUgAAABsAAAAYCAMAAAA8nnbJAAAAAXNSR0IArs4c6QAAAARnQU1BAACxjwv8YQUAAADDUExURf///////////////////////wAAAP///////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////3DWoo8AAABBdFJOUymorayyYAAjsWY++/+ONZk8+YszlhIvPUMyHAOJJ5TZ8vj15Ks76Mj6/vHwpFYkIEKK1jgboy0IoTr8JZ6doppdcKLMXgAAAAlwSFlzAAAD2AAAA9gBbkdjNQAAAKRJREFUKFNjYGBkYmZmZmFlgwN2sAgHJxsDFzcPCPAi5PggIvxsDAKCYJYQQk4YIiJCazlRMXEJSSlpTDkZWTl5BUVuJWUVVT5FNDl5NTDFw8OjpK6BJocJqCOnqaUNCS4MOW0dXT19A0N5LHJGxhCfm5hiyMmbwYLF3AJdDinMLCGWYpWTRA8zAmFNPTkuKzALa1qy5rextbW100XI6duDRRzYACf8IxNtWJc1AAAAAElFTkSuQmCC', 'setting': 'iVBORw0KGgoAAAANSUhEUgAAAGoAAABqCAMAAABj/zSlAAAAAXNSR0IArs4c6QAAAARnQU1BAACxjwv8YQUAAAKFUExURQAAAPLy8v////////////////////7+/v////////////////////////z8/P////7+/v////////////////39/f///////+Pj4/////7+/v////39/f////////////////////////////39/f////////////////////////7+/v////////////////////z8/P////////////////////////////////////////7+/v7+/v7+/v////////z8/P////39/f////////////39/f39/f////////////////////////7+/v////////////7+/v////////7+/v7+/v7+/v////////////////////////////////////7+/v////v7+/////////////////////////////////////////////////////////////////7+/v////39/f////////////////////////39/f////////7+/v////z8/P7+/v////////7+/v////////n5+fn5+f////////////////////7+/v7+/v7+/v////39/f39/f7+/v7+/v////////////////j4+Pn5+f////39/f39/f7+/v7+/v////////////39/f////////////////////////////////n5+fr6+v////7+/v////39/f////////7+/v////////////n5+f39/f////////7+/v7+/v////39/f7+/vz8/Pn5+f////39/f////7+/v////7+/v7+/v39/f39/f39/f///+jo6P////7+/v///////335qysAAADXdFJOUwAUNaP6/0TJEHHxCIb8TBn/Zu2A/oAY1wmysgqfK3eUl2wkB6SUAY/J3vv62cVLDLpd5fTszGciFRcWP73zzW1cW+SPjsbdd5WWH9j2SuvQaCHzwKTA5eLMA27iQ+CRLzGS4745De7qawa70zM51tEaINWhn+vvnhOxaXwCkHoUZN07ZP6Tlf1JhCku+f3Nb8jgtsGamaO0v99jcg4lKgmRZ+3ZN9qNZmrnLqAHpc/PLTPS5mVq6TK7QNsqLJA8ysvhtZrPSytbaD/0vPzfbKZ5LQuB7kyIeaF8xwAAAAlwSFlzAACSaAAAkmgBJSZxtwAABTJJREFUaEO92vlflEUcB/Bx2UFZQJBWsBQEtUV2ZUXkWBaMQjQ8kY1KUMqOLTWPSikoarWyssCw26Towu7bTju1g07L1L+n1+PuzjPz2eeZZ/c1T8/7x+f5zPcr+LA7M88QkqEpriw3pe4s1xS8Y7fsqTRhajbes9W0HE+yE6WenGl43z65efl6J0rz83IxYZvpfCPNdEzYpaAQWxUWYMYmM7ATpTMwY5MibERpEWbscZEXG1HqnYkpOxSXYB9NSTHm1M26GLvEXTILk6pmz8EeSXNmYzYTpWVzyyvm8VfmL8AOugXz+eS8ivJLy0r5K+Z8lQur/JQGFlUH2bXFNVifV7OYBYPViwKU+qsWVvrYNVNLatmDtrSuvqEx1BRubllm8PDpvMtamsNNocaGy+qWsmu1S7AyahWrqGjF2qLLMa/iCqwuqMW4ijaszluOaTXtWJ+zAsNqVmB9XelKDKtZaf73VZbyhaSm8ErswHRgVlUHdmBWYVTVKuzAVLgxq8ZdgR2Y1WswrGbNauygq8awmmqszwmuxbSKteuwPm89xlWsx+qCToyrqMfqgg0YV9GA1QWNGFfRhdUFTRhXEcbqAstWfk+k7aru7quviXj8eA+ptPJeu7G1x3dhguLz9fTWb5JOOSxabcY4r++668X0lhtuxAyvWUyDmzDOaXdhmpCbKzHFacE0L3oLxplbt27DtGZbr8H6JKFINu/djmnmth2YTdq5C7PMdswyktny7tsxrLvjTkwze4Q5ti66F5NMv+nPpNl5F+aZu6MY1gwMYk53D4ZFvZjXDRpsONwr+VpsH8K0qOc+HKHbdb8Q9cX29Qs7EqL9Bk+56IFNOEaX3//gAFuW5K57CO8LDoh1jTyMYwSPPJrYS4kelM9e+h7Dwqkel/xYlNLhg/HHI2cE74gOYV0jh3CUaCRHC2UP43WRX/4Nl/CE5P9aM5xNSHgUrwKPxeMX18NtqRkaDREXXkOeNFa1hPisWlEXMf8wSjicXivLRWAWCeAl9CRWNfYUjkMBgldSPI1FjXXjuBTWrZ7BosaexXEprH+Bz2FRY8/jOBSwfiyOpPdYtOE4lOXkw27Tn/CQVavRUBofTC9gWSNb0/hgIuSofOJIN2JZIxYft96jF1JjefIvkaoXsW6ql/pwlMCdNxbPjQflP9fLWDjVARwj8AbHk0Ff7JVXJb/r17aIdVO9XoVjdPlFG2LiQzxzAjO6YxbP+5BkOj1hsD0elkzO3sCw6E3M6wZDGNZE92COeettDPN21GGeecdwyknIu+9hknnf8B8XV7wb00y3+Vsn8+XBBx9iNumjjzHL1GCWM2a+6PnkuPGi59PPMMlIFz3SpdwxWDNqPm/HFOcLTAu+xDjvq8oTYvrrb6Tbot+KaSBfdo/0fbdvKLnsHjr+/Q/yyap82S1vpX2aeSJHTp46dfJwxCP/5FRvlQl5qy6Mq5Bv/Di4nfUjxlXIN+mc23q0eUP1J6zPcW6b2MHNbwe39B18UeHg6xcHXyrZ/qrsZ+ygc+4FoJOvNR18WWvvK+hfsLrIuRfrcFygc7IrFg7/2vKbdKnijfzeHA7HuiY7MzouQIhveeohiKj5XBQPQUy4Kf3jz7QOQWhOlM0t/0s82nEa6+tOi0c7Wss7/v6Hv5KpM6bb1XvPYFaVc8dwCCkw/DIracKcHf41eAz/nyNThJzFRpSexYxNJrERpZOYsYmDh/bIOWx1DhO2GT8vHrA8b77UVebcsVHtvad+GHYz3rPbQPKI7wDesfIfGIkqti4FfrEAAAAASUVORK5CYII=', 'done': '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', 'none': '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'}
BASE=os.path.dirname(os.path.abspath(__file__))
BG='#0d1e2d'; BAR='#234a64'; BOX='#1b354d'; INSIDE='#162c40'; FG='#f1f5f9'; SOFT='#98aebf'; CYAN='#20bba7'; BLUE='#4ca4d9'; AMBER='#e6aa68'
API='http://127.0.0.1:8765/api/status'
QUESTS=[('education','법정 안전보건교육','정기안전보건교육 / MSDS 교육 / 특별안전보건교육'),('drill','비상대응훈련','비상대응훈련'),('inspection','월별 점검 현황','산업안전보건 / 특별관리물질 취급일지 / AED'),('risk','위험성 평가 개정','개정 현황'),('site','현장 안전점검 등록','현장 안전점검')]
DATA=os.path.join(BASE,'safetyquest_user_data.json')
SETTINGS=os.path.join(BASE,'safetyquest_user_settings.json')
def read(path,default):
 try:
  with open(path,encoding='utf-8') as f:return json.load(f)
 except (OSError,ValueError):return default

def save(path,obj):
 try:
  with open(path,'w',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
 except OSError:pass
class Quest:
 def __init__(self):
  self.root=tk.Tk();self.root.title('Safety Quest | My Quest');self.root.geometry('310x540+1000+100');self.root.overrideredirect(True);self.root.configure(bg=BG)
  self.prefs=read(SETTINGS,{'alpha':1.0,'topmost':True,'team':''});self.root.attributes('-alpha',self.prefs.get('alpha',1));self.root.attributes('-topmost',self.prefs.get('topmost',True))
  self.data=read(DATA,{});self.remote={};self.opened={};self.images={};self.font='현대하모니 M'
  for key,b64 in ICONS.items():
   try:self.images[key]=tk.PhotoImage(data=b64)
   except tk.TclError:pass
  self.make();self.fetch();self.root.after(60000,self.tick)
 def text(self,p,t,size=9,fg=FG,bold=False,bg=None,**kw):
  return tk.Label(p,text=t,fg=fg,bg=bg or p.cget('bg'),font=(self.font,size,'bold' if bold else 'normal'),**kw)
 def icon(self,key,factor):
  if key not in self.images:return None
  attr='i_'+key+str(factor)
  if not hasattr(self,attr):setattr(self,attr,self.images[key].subsample(factor,factor))
  return getattr(self,attr)
 def make(self):
  top=tk.Frame(self.root,bg=BAR,height=28);top.pack(fill='x');top.pack_propagate(False)
  im=self.icon('logo',1)
  if im:tk.Label(top,image=im,bg=BAR).pack(side='left',padx=(5,3))
  self.text(top,'Safety Quest | My Quest',10,bold=True,bg=BAR).pack(side='left')
  for label,command in [('×',self.root.destroy),('−',self.minimize)]:tk.Button(top,text=label,command=command,fg='white',bg=BAR,bd=0,relief='flat',activebackground=BAR,cursor='hand2').pack(side='right',padx=2)
  im=self.icon('setting',4)
  if im:tk.Button(top,image=im,command=self.settings,bg=BAR,bd=0,relief='flat',activebackground=BAR).pack(side='right',padx=4)
  top.bind('<ButtonPress-1>',self.drag_begin);top.bind('<B1-Motion>',self.drag)
  self.canvas=tk.Canvas(self.root,bg=BG,highlightthickness=0,bd=0)
  sb=ttk.Scrollbar(self.root,orient='vertical',command=self.canvas.yview);sb.pack(side='right',fill='y');self.canvas.pack(side='left',fill='both',expand=True)
  self.canvas.configure(yscrollcommand=sb.set)
  self.content=tk.Frame(self.canvas,bg=BG)
  self.cid=self.canvas.create_window((0,0),window=self.content,anchor='nw')
  self.content.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
  self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(self.cid,width=e.width))
  self.root.bind_all('<MouseWheel>',lambda e:self.canvas.yview_scroll(-int(e.delta/120),'units'))
  self.render()
 def drag_begin(self,e):self.x=e.x_root-self.root.winfo_x();self.y=e.y_root-self.root.winfo_y()
 def drag(self,e):self.root.geometry('+%d+%d'%(e.x_root-self.x,e.y_root-self.y))
 def minimize(self):
  self.root.overrideredirect(False);self.root.iconify();self.root.bind('<Map>',lambda e:self.root.after(80,lambda:self.root.overrideredirect(True)))
 def settings(self):
  w=tk.Toplevel(self.root,bg=BG);w.title('Safety Quest | 설정');w.geometry('290x210');w.resizable(False,False)
  self.text(w,'위젯 설정',13,bold=True).pack(anchor='w',padx=16,pady=14)
  self.text(w,'불투명도',10).pack(anchor='w',padx=16)
  def alpha(v):self.prefs['alpha']=float(v)/100;self.root.attributes('-alpha',self.prefs['alpha']);save(SETTINGS,self.prefs)
  tk.Scale(w,from_=65,to=100,orient='horizontal',command=alpha,bg=BG,fg=FG,highlightthickness=0,troughcolor=BAR).pack(fill='x',padx=16)
  top=tk.BooleanVar(value=self.prefs.get('topmost',True))
  def toggle():self.prefs['topmost']=top.get();self.root.attributes('-topmost',top.get());save(SETTINGS,self.prefs)
  tk.Checkbutton(w,text='항상 위에 표시',variable=top,command=toggle,bg=BG,fg=FG,selectcolor=BAR,activebackground=BG).pack(anchor='w',padx=16,pady=5)
 def tick(self):self.fetch();self.root.after(60000,self.tick)
 def fetch(self):
  def job():
   try:
    with urllib.request.urlopen(API,timeout=2) as r:obj=json.load(r)
   except Exception:obj={}
   self.root.after(0,lambda:self.received(obj))
  threading.Thread(target=job,daemon=True).start()
 def received(self,obj):
  self.remote=obj if isinstance(obj,dict) else {};self.data=read(DATA,{})
  self.render()
 def team_names(self):
  names=set(self.data.get('teams',{})) if isinstance(self.data.get('teams'),dict) else set()
  r=self.remote
  if isinstance(r.get('teams'),dict):names.update(r['teams'])
  for key in ('rows','records','data'):
   if isinstance(r.get(key),list):names.update(str(x.get('team') or x.get('team_name') or x.get('WRT_DEPTNM')) for x in r[key] if isinstance(x,dict) and (x.get('team') or x.get('team_name') or x.get('WRT_DEPTNM')))
  return sorted(names)
 def team_info(self):
  teams=self.data.get('teams',{})
  team=self.team.get()
  return teams.get(team,{}) if isinstance(teams,dict) else {}
 def qinfo(self,key):
  local=self.team_info().get(key,{})
  if isinstance(local,dict) and local:return local
  if key!='inspection':return {}
  team=self.team.get();r=self.remote
  for container in ('rows','records','data'):
   rows=r.get(container)
   if not isinstance(rows,list):continue
   for row in rows:
    if not isinstance(row,dict) or (row.get('team') or row.get('team_name') or row.get('WRT_DEPTNM'))!=team:continue
    val=row.get('record_exists',row.get('inspection'))
    if isinstance(val,bool):return {'status':'complete' if val else 'incomplete','detail':['국소배기 점검 기록: '+('확인' if val else '미확인')]}
    if isinstance(val,dict):return val
  return {}
 def render(self):
  for w in self.content.winfo_children():w.destroy()
  names=self.team_names();name=self.prefs.get('team','')
  if name not in names:name=names[0] if names else ''
  self.team=tk.StringVar(value=name)
  self.text(self.content,(name+' 안전보건이행 현황') if name else '안전보건이행 현황',12,bold=True).pack(anchor='w',padx=8,pady=(10,1))
  self.text(self.content,'My Quest  ·  연구개발본부',8,fg=AMBER).pack(anchor='w',padx=8)
  selector=ttk.Combobox(self.content,textvariable=self.team,values=names,state='readonly',width=29)
  selector.pack(fill='x',padx=8,pady=(7,10))
  def select(e):self.prefs['team']=self.team.get();save(SETTINGS,self.prefs);self.render()
  selector.bind('<<ComboboxSelected>>',select)
  head=tk.Frame(self.content,bg=BG);head.pack(fill='x',padx=8)
  self.text(head,'Check Point',11,bold=True).pack(side='left')
  self.text(head,'· 서버 연결' if self.remote else '· 서버 미연결',7,fg=CYAN if self.remote else AMBER).pack(side='right')
  check=tk.Frame(self.content,bg=BOX,height=75,highlightbackground='#41617b',highlightthickness=1)
  check.pack(fill='x',padx=8,pady=(5,13));check.pack_propagate(False)
  incomplete=[]
  for key,title,_ in QUESTS:
   q=self.qinfo(key)
   if q.get('status') in ('incomplete','partial'):incomplete.append('· '+title+('  [기한: '+str(q['deadline'])+']' if q.get('deadline') else ''))
  for t in (incomplete[:3] if incomplete else ['확인된 미이행 업무 없음','미연동 업무는 판정에서 제외']):self.text(check,t,8,fg=SOFT,bg=BOX,anchor='w',wraplength=255,justify='left').pack(fill='x',padx=8,pady=3)
  for key,title,subtitle in QUESTS:self.card(key,title,subtitle,self.qinfo(key))
  self.text(self.content,'※ 현재 확인 가능한 기록만 표시합니다.\n미연동 업무는 완료로 판정하지 않습니다.',8,fg=SOFT,justify='left').pack(anchor='w',padx=10,pady=12)
 def card(self,key,title,subtitle,q):
  status=q.get('status','unlinked')
  if status not in ('complete','incomplete','partial','unlinked'):status='unlinked'
  expanded=self.opened.get(key,False)
  outer=tk.Frame(self.content,bg=BOX,highlightbackground='#36556c',highlightthickness=1)
  outer.pack(fill='x',padx=8,pady=5)
  row=tk.Frame(outer,bg=BOX);row.pack(fill='x',padx=6,pady=(5,0))
  if status in ('complete','incomplete','partial'):
   im=self.icon('done' if status=='complete' else 'none',5)
   if im:tk.Label(row,image=im,bg=BOX).pack(side='left')
  else:self.text(row,'◇',12,fg=SOFT,bg=BOX).pack(side='left',padx=3)
  self.text(row,title,10,bold=True,bg=BOX).pack(side='left',padx=4)
  self.text(row,{'complete':'완료','incomplete':'미완료','partial':'진행 중','unlinked':'미연동'}[status],9,fg=BLUE if status=='complete' else AMBER if status in ('incomplete','partial') else SOFT,bg=BOX).pack(side='right')
  def toggle(e=None):self.opened[key]=not self.opened.get(key,False);self.render()
  link=self.text(outer,'▾ 상세보기' if not expanded else '▴ 접기',7,fg=CYAN,bg=BOX,cursor='hand2')
  link.pack(anchor='w',padx=10,pady=(0,5));link.bind('<Button-1>',toggle)
  if expanded:
   inner=tk.Frame(outer,bg=INSIDE);inner.pack(fill='x',padx=6,pady=(0,7))
   self.text(inner,subtitle,8,fg=SOFT,bg=INSIDE,wraplength=255,justify='left').pack(anchor='w',padx=6,pady=(5,2))
   if q.get('percent') is not None:self.text(inner,'진행률: '+str(q['percent'])+'%'+(' / 목표 '+str(q['target'])+'%' if q.get('target') is not None else ''),8,bg=INSIDE).pack(anchor='w',padx=6)
   if q.get('deadline'):self.text(inner,'기한: '+str(q['deadline']),8,fg=AMBER,bg=INSIDE).pack(anchor='w',padx=6)
   lines=q.get('detail',[])
   if isinstance(lines,str):lines=[lines]
   if not isinstance(lines,list):lines=[]
   if not lines:lines=['연동된 상세 데이터 없음']
   for line in lines:self.text(inner,'· '+str(line),8,fg=SOFT,bg=INSIDE,wraplength=245,justify='left').pack(anchor='w',padx=6,pady=2)
 def run(self):self.root.mainloop()
if __name__=='__main__':Quest().run()
