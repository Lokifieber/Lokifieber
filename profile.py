"""Generate local, script-free SVG profile cards with the GitHub API."""
import json, os, math, urllib.request
from html import escape
from pathlib import Path
from collections import Counter

titles = ['VoltDeck','Vereinbarungsmonitor','Hide YouTube Shorts','Kingsman']
subs = ['PowerShell project','Web app','Chrome extension','Discord bot']
palette = dict(PowerShell='#55baff',Python='#ffd570',Rust='#ff9975',JavaScript='#f4ef59',HTML='#ff7856')
lime='#58ff95'
white='#edfff1'
muted='#a3cebb'

def start(w,h):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
    <defs><radialGradient id="bg" cx="85%" cy="0%" r="104%">
    <stop stop-color="#094c35"/><stop offset=".58" stop-color="#06261a"/><stop offset="1" stop-color="#03150e"/></radialGradient></defs>
    <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="19" fill="url(#bg)" stroke="#187a4b" stroke-width="2"/>'''

def txt(x,y,s,size=18,c=white,mono=False):
    family='monospace' if mono else 'Arial, sans-serif'
    return f'<text x="{x}" y="{y}" fill="{c}" font-family="{family}" font-weight="bold" font-size="{size}">{escape(str(s))}</text>'

def save(name,s):
    Path(f'assets/{name}.svg').write_text(s+'</svg>',encoding='utf8')

def render(repos,stack,days,stamp):
    for i,(lang,p) in enumerate(repos):
        color=palette.get(lang,lime)
        s=start(480,176)+txt(23,33,f'0{i+1}  /  {subs[i].upper()}',16,lime,True)
        s+=txt(23,86,titles[i],28 if i==1 else 31)
        s+=f'<circle cx="30" cy="134" r="6" fill="{color}"/>'+txt(48,141,lang,20,muted)
        s+=f'''<g fill="none" stroke-width="9"><circle cx="407" cy="88" r="46" stroke="#1c4936"/>
        <circle cx="407" cy="88" r="46" stroke="{color}" stroke-dasharray="{p*2.890265:.3f} 290" transform="rotate(-90 407 88)"/></g>'''
        s+=txt(407-6.7*len(str(p)+'%'),96,str(p)+'%',22,white,True)
        save(i,s)
    s=start(980,310)+txt(32,49,'Language mix',32)+txt(656,46,'04 REPOS  /  '+stamp,16,lime,True)
    s+=txt(33,79,'Average share of code per repository',18,muted)
    for i,(lang,n) in enumerate(stack):
        y=114+i*40
        color=palette.get(lang,lime)
        s+=txt(34,y+10,lang[:16],21)+txt(211,y+10,f'{n:.0f}%',20,color,True)
        s+=f'<rect x="280" y="{y-3}" width="662" height="13" rx="6" fill="#204332"/><rect x="280" y="{y-3}" width="{n*6.62:.2f}" height="13" rx="6" fill="{color}"/>'
    save('stack',s)
    s=start(980,342)+txt(32,49,'Contribution city',32)+txt(645,46,'12 MONTHS  /  '+stamp,16,lime,True)
    s+=txt(34,112,sum(days),48,lime)+txt(34,141,'contributions',21,muted)
    peak=max(days,default=0)
    s+=txt(34,206,f'{sum(n>0 for n in days)} active days',20)+txt(34,240,f'Best day  /  {peak}',19,muted,True)
    def face(points,fill):
        pts=' '.join(f'{x:.1f},{y:.1f}' for x,y in points)
        return f'<polygon points="{pts}" fill="{fill}"/>'
    for k,n in enumerate(days):
        a,b=divmod(k,14)
        x=542+15*(a-b)
        y=110+5.25*(a+b)
        h=0 if not n else 9+49*math.sqrt(n/peak)
        t=y-h
        if n:
            s+=face([(x-14,t),(x,t+5),(x,y+5),(x-14,y)],'#159a58')
            s+=face([(x+14,t),(x,t+5),(x,y+5),(x+14,y)],'#39df80')
        s+=face([(x-14,t),(x,t-4.8),(x+14,t),(x,t+4.8)],'#baff88' if n else '#14503a')
    s+=txt(34,309,'1 TILE = 1 DAY' if stamp!='SNAPSHOT' else 'ILLUSTRATIVE LAYOUT',15,lime,True)
    save('city',s)

def refresh():
    query="""{user(login:"Lokifieber"){
      repositories(first:100,privacy:PUBLIC,ownerAffiliations:[OWNER]){
        nodes{name languages(first:100,orderBy:{field:SIZE,direction:DESC}){
          totalSize edges{size node{name}}}}}
      contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}
    }}"""
    req=urllib.request.Request('https://api.github.com/graphql',json.dumps({'query':query}).encode(),
        {'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=30) as resp:
        data=json.load(resp)
    if data.get('errors'):
        raise RuntimeError(data['errors'])
    user=data['data']['user']
    repos=[]
    stack=Counter()
    for name in ['VoltDeck','Vereinbarungsmonitor_Webseite','HideYouTubeShorts---Chrome-extensions','Kingsman_Discord_bot']:
        item=next((r for r in user['repositories']['nodes'] if r['name'].lower()==name.lower()),None)
        if not item:
            raise RuntimeError('Missing public repository: '+name)
        languages=item['languages']
        parts=[(e['node']['name'],100*e['size']/languages['totalSize']) for e in languages['edges']]
        repos.append((parts[0][0],round(parts[0][1])) if parts else ('No code',0))
        for lang,value in parts:
            stack[lang]+=value/4
    days=[d for w in user['contributionsCollection']['contributionCalendar']['weeks'] for d in w['contributionDays']]
    render(repos,stack.most_common(5),[d['contributionCount'] for d in days],days[-1]['date'])

if __name__=='__main__':
    refresh()
