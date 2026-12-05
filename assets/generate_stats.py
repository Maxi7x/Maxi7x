import os, json, urllib.request, html
from pathlib import Path
user=os.environ['PROFILE_USER']
query="""query($login:String!){user(login:$login){repositories(privacy:PUBLIC,ownerAffiliations:OWNER){totalCount} followers{totalCount} contributionsCollection{contributionCalendar{totalContributions} totalCommitContributions totalPullRequestContributions}}}"""
req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':query,'variables':{'login':user}}).encode(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json','User-Agent':'midnight-cafe-profile'})
with urllib.request.urlopen(req,timeout=30) as r: data=json.load(r)
if data.get('errors'): raise RuntimeError(data['errors'])
u=data['data']['user']; c=u['contributionsCollection']
metrics=[('CONTRIBUTIONS',c['contributionCalendar']['totalContributions']),('COMMITS',c['totalCommitContributions']),('PULL REQUESTS',c['totalPullRequestContributions']),('PUBLIC REPOS',u['repositories']['totalCount'])]
s='<svg xmlns="http://www.w3.org/2000/svg" width="920" height="164" viewBox="0 0 920 164"><rect width="920" height="164" rx="12" fill="#211A17"/><rect x="10" y="10" width="900" height="144" rx="7" fill="none" stroke="#806047"/><text x="32" y="34" font-family="Georgia" font-size="12" letter-spacing="3" fill="#C9AB8B">THE DAILY BREW / GITHUB ACTIVITY</text><path d="M32 47H888" stroke="#604737"/>'
for i,(label,value) in enumerate(metrics):
 x=32+i*220
 s+=f'<text x="{x}" y="94" font-family="Georgia" font-size="35" fill="#F3E5CE">{value:,}</text><text x="{x}" y="116" font-family="Verdana" font-size="11" fill="#C9AB8B">{label}</text>'
s+='<text x="32" y="141" font-family="Verdana" font-size="10" fill="#A38360">Activity: past year · repositories: current public total</text></svg>'
Path('dist').mkdir(exist_ok=True); Path('dist/coffee-stats.svg').write_text(s)
