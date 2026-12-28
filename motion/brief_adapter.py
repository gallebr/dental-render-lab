"""Offline adapter: convert an AI-authored production brief to a validated episode.
No network, credentials, database or paid API. Run from repository root.
"""
import argparse,json,pathlib
from render import load,VISUALS
def compile_brief(brief):
    if brief.get('schema')!='cdg.motion.brief.v1':raise ValueError('Unsupported brief schema')
    scenes=brief['scenes']
    duration=brief['duration_seconds']
    if not isinstance(duration,int) or not scenes or duration%len(scenes):raise ValueError('Duration must divide evenly into scenes')
    d={'schema':1,'title':brief['title'],'brand':brief.get('brand','CDG / CIENCIA EN MOVIMIENTO'),'fps':brief.get('fps',30),'scene_seconds':duration//len(scenes),'theme':brief.get('theme',{'gold':'#F5CF85','ivory':'#FFF4DF','mint':'#8DDAC2','background':'#0B2224','light':'#265E4F'}),'scenes':[]}
    for i,s in enumerate(scenes):
        if s['visual'] not in VISUALS:raise ValueError('Unsupported visual: '+s['visual'])
        q={k:s[k] for k in ('visual','headline','accent','caption','label','narration')}
        q['layout']=s.get('layout',['hero','closeup','offset'][i%3])
        q['transition']=s.get('transition',['fade','wipe','iris'][i%3])
        if q['layout'] not in ('hero','closeup','offset') or q['transition'] not in ('fade','wipe','iris'):raise ValueError('Invalid layout or transition')
        for k in ('focus','values'):
            if k in s:q[k]=s[k]
        d['scenes'].append(q)
    return d
def main():
    p=argparse.ArgumentParser();p.add_argument('brief');p.add_argument('output');a=p.parse_args()
    d=compile_brief(json.loads(pathlib.Path(a.brief).read_text()))
    o=pathlib.Path(a.output)
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        q=pathlib.Path(t)/'episode.json';q.write_text(json.dumps(d,ensure_ascii=False));load(q)
    o.write_text(json.dumps(d,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
