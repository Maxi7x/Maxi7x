"""Generate a self-hosted SVG report using GitHub's own API. No dependencies."""
import collections
import datetime as dt
import html
import json
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

CREAM, LATTE, MUTED = '#F3E5CE', '#D5B18A', '#B89572'
PALETTE = ['#E8C49B','#C19A73','#9C7354','#79553D','#50382C']

def request(url, token, payload=None):
    headers = {'Authorization': 'Bearer '+token, 'Accept': 'application/vnd.github+json', 'User-Agent': 'midnight-cafe-profile'}
    if payload is not None:
        headers['Content-Type'] = 'application/json'
    req = Request(url, headers=headers, data=None if payload is None else json.dumps(payload).encode())
    with urlopen(req, timeout=45) as response:
        return json.load(response)

def collect(user, token):
    langs = collections.Counter()
    page=1
    while True:
        repos = request(f'https://api.github.com/users/{quote(user,safe="")}/repos?type=owner&per_page=100&page={page}',token)
        for repo in repos:
            if repo['fork'] or repo['private'] or repo['name'].lower()==user.lower():
                continue
            langs.update(request(repo['languages_url'],token))
        if len(repos)<100:
            break
        page+=1
    query='''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{weeks{firstDay contributionDays{date contributionCount}}}}}}'''
    data=request('https://api.github.com/graphql',token,{'query':query,'variables':{'login':user}})
    if data.get('errors'):
        raise RuntimeError(data['errors'])
    weeks=data['data']['user']['contributionsCollection']['contributionCalendar']['weeks'][-12:]
    counts=[sum(d['contributionCount'] for d in w['contributionDays']) for w in weeks]
    dates=[dt.date.fromisoformat(w['firstDay']).strftime('%b %d') for w in weeks]
    return langs, counts, dates

def render(langs, counts, dates, today):
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="360" viewBox="0 0 1000 360" role="img" aria-label="GitHub language mix and weekly contribution activity">', '<rect width="1000" height="360" rx="12" fill="#211A17"/>','<rect x="12" y="12" width="976" height="336" rx="6" fill="none" stroke="#806047"/>','<path d="M36 65H964M500 85V299M36 310H964" stroke="#604737"/>']
    def txt(x,y,value,size=13,color=CREAM,font='Verdana,sans-serif',extra=''):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-family="{font}" fill="{color}" {extra}>{html.escape(str(value))}</text>')
    txt(36,45,'THE ROAST REPORT  /  GITHUB ACTIVITY',14,LATTE,'Georgia,serif','letter-spacing="3"')
    txt(36,103,'The code blend',25,CREAM,'Georgia,serif')
    txt(36,125,'Language mix · original public projects',12,MUTED)
    total=sum(langs.values())
    if total:
        ordered=langs.most_common(); top=ordered[:4]; other=sum(v for _,v in ordered[4:]); top += [('Other languages',other)] if other else []
        x=36
        for i,(name,val) in enumerate(top):
            w=420*val/total
            parts.append(f'<rect x="{x:.2f}" y="144" width="{w:.2f}" height="18" fill="{PALETTE[i]}"/>'); x+=w
            y=187+i*24
            parts.append(f'<rect x="36" y="{y-10}" width="11" height="11" rx="2" fill="{PALETTE[i]}" stroke="#B89572" stroke-width=".4"/>')
            txt(56,y,name if len(name)<=29 else name[:26]+'...',13)
            txt(456,y,f'{val/total*100:.1f}%',13,LATTE,extra='text-anchor="end"')
    else:
        txt(36,177,'No detected public project languages yet.',13,MUTED)
    txt(536,103,'The weekly rhythm',25,CREAM,'Georgia,serif')
    txt(536,125,'Contributions · last 12 calendar weeks',12,MUTED)
    peak=max([1]+counts); base=260; step=34
    for tick in (0,.5,1):
        y=base-104*tick
        parts.append(f'<path d="M536 {y}H960" stroke="#604737" stroke-dasharray="3 5"/>')
    for i,count in enumerate(counts):
        h=104*count/peak; x=540+i*step
        parts.append(f'<g><title>{html.escape(dates[i])}: {count} contributions</title><rect x="{x}" y="{base-max(h,2):.2f}" width="22" height="{max(h,2):.2f}" rx="3" fill="{LATTE if count else "#50382C"}"/></g>')
        if count: txt(x+11,base-h-7,count,11,LATTE,extra='text-anchor="middle"')
    if dates:
        txt(540,282,dates[0],11,MUTED)
        txt(936,282,dates[-1],11,MUTED,extra='text-anchor="end"')
    if not any(counts): txt(748,204,'No visible activity in this period',12,MUTED,extra='text-anchor="middle"')
    txt(36,333,'Source: GitHub API · profile repository excluded from language mix · current week may be partial',11,MUTED)
    txt(964,333,today,11,MUTED,extra='text-anchor="end"')
    return ''.join(parts)+'</svg>'

if __name__=='__main__':
    langs, counts, dates = collect(os.environ['PROFILE_USER'],os.environ['GH_TOKEN'])
    Path('dist').mkdir(exist_ok=True)
    Path('dist/roast-report.svg').write_text(render(langs,counts,dates,dt.datetime.now(dt.timezone.utc).date().isoformat()),encoding='utf-8')
