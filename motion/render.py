"""CDG Motion Engine v0.1: deterministic SVG scene templates, no paid API."""
import argparse, json, math, pathlib, subprocess as sp, wave
from xml.sax.saxutils import escape
import cairosvg
import numpy as np
W,H=720,1280
PI=math.pi
VISUALS={'tooth','microbes','section','pulp','brush','check','diagram','text'}
TOOTH='M0 -128 C-62 -178 -132 -145 -145 -80 C-158 -20 -126 20 -113 66 C-98 115 -92 174 -64 179 C-35 184 -39 65 -3 65 C32 65 30 184 61 179 C90 175 92 110 113 65 C131 20 160 -25 145 -80 C128 -148 63 -177 0 -128 Z'
PULP='M-55 -65 C-73 -8 -37 18 -31 46 C-22 90 -57 139 -59 161 C-38 132 -12 64 0 54 C15 59 35 143 60 161 C45 120 21 75 32 42 C42 12 78 -16 58 -65 C27 -92 -25 -92 -55 -65 Z'
def clamp(t):return max(0,min(1,t))
def ease(t):t=clamp(t);return t*t*(3-2*t)
def spring(t):t=clamp(t)-1;return 1+2.7*t**3+1.7*t*t
def circle(x,y,r,c,a=1,stroke=False):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{max(.01,r):.2f}" opacity="{a:.3f}" '+(f'fill="none" stroke="{c}" stroke-width="2"' if stroke else f'fill="{c}"')+'/>'
def line(x,y,X,Y,c,w=2,a=1):return f'<path d="M{x:.2f} {y:.2f} L{X:.2f} {Y:.2f}" stroke="{c}" stroke-width="{w}" opacity="{a}" stroke-linecap="round" fill="none"/>'
def text(t,x,y,s,c,italic=False,a=1):
    return f'<text x="{x}" y="{y}" fill="{c}" opacity="{a:.3f}" text-anchor="middle" font-family="DejaVu {"Serif" if italic else "Sans"}" font-weight="{"normal" if italic else "bold"}" font-style="{"italic" if italic else "normal"}" font-size="{min(s, 1000/max(1,len(t)))}">{escape(t)}</text>'
def rect(x,y,w,h,c,r=0,a=1):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" opacity="{a}"/>'
def group(content,transform):return f'<g transform="{transform}">{content}</g>'

NEW_VISUALS={'gingivitis','calculus','implant','braces','floss','root_canal','restoration','bone_loss'}
VISUALS.update(NEW_VISUALS)
def dental_art(kind,u,g,iv,m,l):
    a=ease(u/2); q=math.sin(u*4); art=[]
    for x in [-155,0,155]:
        tooth=f'<path d="{TOOTH}" fill="url(#enamel)" stroke="{iv}" stroke-width="2"/>'
        if kind=='root_canal' and x==0:
            tooth+=group(f'<path d="{TOOTH}" fill="#e4b16c"/>','scale(.82)')+f'<path d="{PULP}" fill="#c77d70"/>'
            tooth+=line(0,-170,0,65*a,m,7)
        if kind=='restoration' and x==0:
            tooth+=f'<ellipse cx="35" cy="-124" rx="34" ry="19" fill="#694331"/><ellipse cx="35" cy="-124" rx="{34*a}" ry="{19*a}" fill="#b9d7d1"/>'
        if kind=='implant' and x==0:
            tooth=rect(-70,-145,140,120,iv,40)+rect(-32,-25,64,180,'#a5b8bf',15)
            for j in range(9):tooth+=line(-36,0+j*17,36,-10+j*17,'#617e89',5)
        art.append(group(tooth,f'translate({x} -25) scale(.49)'))
    gum='#d88b8c' if kind not in ('gingivitis','calculus') else '#d95b62'
    y=12+ (55*a if kind=='bone_loss' else 0)
    art.append(f'<path d="M-250 {y} Q-155 {y-40} -78 {y} Q0 {y-40} 78 {y} Q155 {y-40} 250 {y} L250 115 Q0 155 -250 115 Z" fill="{gum}" opacity=".92"/>')
    if kind=='gingivitis':
        for x in [-155,0,155]:
            art.append(circle(x,-1,43+5*q,'#ff8b80',.55,True))
        art.append(f'<path d="M190 22 Q210 {52+8*q} 190 65 Q170 52 190 22" fill="#b92e42"/>')
    if kind=='calculus':
        for x in [-155,0,155]:
            for j in range(5):art.append(circle(x-32+j*15,-12+5*math.sin(j),9*a,'#c7a35b'))
    if kind=='braces':
        art.append(line(-190,-72,190,-72,'#aabac3',5))
        for x in [-155,0,155]:art.append(rect(x-18,-90,36,36,'#b8c9d0',6)+rect(x-10,-80,20,10,'#536a75',3))
    if kind=='floss':
        x=-78+12*q
        art.append(f'<path d="M-225 -145 Q{x} {-10+20*q} {x} 25 Q{x+15} -10 225 -145" fill="none" stroke="{m}" stroke-width="5"/>')
    if kind=='bone_loss':
        art.append(line(-235,15,-235,y+70,g,3)+line(-245,15,-225,15,g)+line(-245,y+70,-225,y+70,g))
    return ''.join(art)

def load(path):
    d=json.loads(pathlib.Path(path).read_text())
    assert d['schema']==1 and d['fps'] in (24,30)
    assert isinstance(d['scene_seconds'],int) and 4<=d['scene_seconds']<=8
    assert 3<=len(d['scenes'])<=12
    import re
    assert all(re.fullmatch(r'#[0-9a-fA-F]{6}',v) for v in d['theme'].values())
    for s in d['scenes']:
        assert s['visual'] in VISUALS and 1<=len(s['caption'])<=3
        assert all(isinstance(s[k],str) and 0<len(s[k])<=180 for k in ('headline','accent','label','narration'))
        assert all(isinstance(x,str) and 0<len(x)<=46 for x in s['caption'])
    return d
def frame(n,d):
    fps=d['fps']; sec=d['scene_seconds']; scenes=d['scenes']; t=n/fps
    i=min(len(scenes)-1,int(t/sec)); u=t-i*sec; v=u/sec; s=scenes[i]; kind=s['visual']
    g,iv,m,b,l=[d['theme'][k] for k in ('gold','ivory','mint','background','light')]
    defs=f'''<defs><radialGradient id="bg"><stop stop-color="{l}"/><stop offset="1" stop-color="{b}"/></radialGradient><linearGradient id="enamel" x2="1" y2="1"><stop stop-color="#fffff4"/><stop offset=".55" stop-color="#f0e8d0"/><stop offset="1" stop-color="#a5c1b2"/></linearGradient><radialGradient id="lesion"><stop stop-color="#38190e"/><stop offset=".6" stop-color="#8e4e29"/><stop offset="1" stop-color="#8e4e29" stop-opacity="0"/></radialGradient><clipPath id="cut"><path d="{TOOTH}"/></clipPath><radialGradient id="glow"><stop stop-color="{g}" stop-opacity=".2"/><stop offset="1" stop-color="{g}" stop-opacity="0"/></radialGradient></defs>'''
    out=[defs,rect(0,0,W,H,'url(#bg)')]
    for j in range(15):
        pts=' '.join(f'{x*72},{j*95+17*math.sin(x*.82+j):.1f}' for x in range(-1,12))
        out.append(f'<polyline points="{pts}" stroke="{m}" stroke-opacity=".06" fill="none"/>')
    for j in range(75):out.append(circle((j*137.73)%W,(j*211.31+5*math.sin(t*.6+j))%H,1+(j%4)*.35,m,.09))
    out+=[text(d['brand'],360,92,19,m),line(48,115,672,115,m,1,.3)]
    step=624/len(scenes)
    for k in range(len(scenes)):out.append(rect(48+k*step,129,step-8,4,g if k<=i else m,2,.85 if k<=i else .18))
    a=ease((u+.12)/.55)
    out+=[text(s['headline'],360,218+16*(1-a),47,iv,a=a),text(s['accent'],360,284+16*(1-a),47,g,True,a)]
    art=[circle(0,0,235,'url(#glow)')]
    for k in range(3):art.append(circle(0,0,173+k*36,m,.18-k*.035,True))
    for k in range(24):
        ang=k*PI/12+t*.09
        art.append(line(259*math.cos(ang),259*math.sin(ang),265*math.cos(ang),265*math.sin(ang),m,1,.25))
    if kind not in ('diagram','text') and kind not in NEW_VISUALS:
        cross=kind in ('section','pulp')
        body=f'<path d="{TOOTH}" fill="url(#enamel)" stroke="#fff8db" stroke-width="2"/>'
        if cross:
            body+=group(f'<path d="{TOOTH}" fill="#e4b16c"/>','scale(.82 .83)')+f'<path d="{PULP}" fill="#c77d70"/>'
            grow=ease((u-.6)/2.7);r=15+grow*(18 if kind=='section' else 34)
            body+=f'<g clip-path="url(#cut)"><ellipse cx="45" cy="{-129+grow*20}" rx="{r}" ry="{r*(1.7 if kind=="section" else 2.7)}" fill="url(#lesion)"/></g>'
        else:body+='<path d="M-105 -75 Q-112 -126 -43 -120" stroke="white" stroke-opacity=".75" stroke-width="8" stroke-linecap="round" fill="none"/>'
        scale=(.84+.16*spring(u/.85))*(1+.025*math.sin(t*2))*1.15
        art.append(group(body,f'translate(0 {8*math.sin(t*1.8):.2f}) rotate({-5*math.sin(PI*clamp(u/.35))+3*math.sin(t*1.7):.2f}) scale({scale:.4f})'))
    if kind in NEW_VISUALS:
        art.append(dental_art(kind,u,g,iv,m,l))
    elif kind=='microbes':
        for j in range(7):
            a=j*2*PI/7+t*.25;r=218-35*ease((u-.4)/2)+8*math.sin(t*3+j);z=16+3*math.sin(t+j)
            micro=circle(0,0,z,'#82b89a')+circle(-z*.2,-z*.2,z*.32,'#cbe7a9')
            for k in range(8):
                q=k*PI/4;micro+=line(z*.8*math.cos(q),z*.8*math.sin(q),z*1.4*math.cos(q),z*1.4*math.sin(q),m,3)
            art.append(group(micro,f'translate({r*math.cos(a):.2f} {r*math.sin(a):.2f}) rotate({t*50+j*45:.1f})'))
        for j in range(15):
            z=(u*.65+j*.173)%1;a=j*2.4;r=220-82*ease(z);art.append(circle(r*math.cos(a),r*math.sin(a),3+3*math.sin(PI*z),g,.25+.55*math.sin(PI*z)))
    elif kind in ('section','pulp'):
        x,y=(56,-148) if kind=='section' else (0,-20)
        art.extend([circle(x,y,25+8*math.sin(t*3),g,.8,True),line(x+25,y,165,y-35,g),line(165,y-35,240,y-35,g),text(s['label'],222,y-47,19,g)])
        if kind=='pulp':
            for j in range(3):
                q=(u*40+j*35)%90;art.append(circle(0,-15,48+q,'#ef9a83',.35*(1-q/90),True))
    elif kind=='brush':
        brush=rect(-104,-13,250,27,m,13)+rect(-126,-22,94,42,iv,12)
        for j in range(9):brush+=line(-119+j*10,16,-119+j*10,36+3*math.sin(t*8+j),m,4)
        art.append(group(brush,f'translate({35+110*math.sin(u*3.8):.2f} {-185+8*math.sin(u*7.6):.2f}) rotate({-12+5*math.sin(u*3.8):.2f})'))
        for j in range(10):
            z=(u*.6+j*.13)%1;art.append(circle(-100+j*23+8*math.sin(t*2+j),-120-z*85,3+z*7,iv,(1-z)*.6,True))
    elif kind=='check':
        mark=circle(0,0,54,l)+circle(0,0,52,g,.9,True)+line(-23,0,-6,17,g,7)+line(-6,17,25,-21,g,7)
        art.append(group(mark,f'translate(130 126) scale({max(.01,spring((u-.4)/.8)):.3f})'))
    elif kind=='diagram':
        values=s.get('values',[.25,.45,.8]); assert 1<=len(values)<=5
        for j,val in enumerate(values):
            h=210*clamp(float(val))*spring((u-j*.18)/.8)
            art.append(rect(-200+j*82,110-h,55,h,g,8))
        art.append(line(-220,120,220,120,m))
    elif kind=='text':
        art.append(text(s.get('focus',s['label']),0,20,62,g,True,a))
    else:
        a=-PI/2+2*PI*ease(u/3.3);art.append(circle(224*math.cos(a),224*math.sin(a),5,g))
    layout=s.get('layout','hero')
    assert layout in ('hero','closeup','offset')
    cx,cy,zoom={'hero':(360,600,1),'closeup':(360,620,1.18),'offset':(320,575,.88)}[layout]
    zoom*=1+.045*ease(v)
    out.append(group(''.join(art),f'translate({cx} {cy}) scale({zoom:.4f})'))
    transition=s.get('transition','fade')
    assert transition in ('fade','wipe','iris')
    k=1-ease(u/.38)
    if i>0 and k>0:
        if transition=='wipe':out.append(rect(0,320,720*k,550,b,0,.95))
        elif transition=='iris':out.append(f'<path d="M0 320 H720 V870 H0 Z M360 {595-330*(1-k)} A{max(1,330*(1-k))} {max(1,330*(1-k))} 0 1 0 360 {595+330*(1-k)} A{max(1,330*(1-k))} {max(1,330*(1-k))} 0 1 0 360 {595-330*(1-k)}" fill="{b}" fill-rule="evenodd"/>')
        else:out.append(rect(0,320,720,550,b,0,k))
    out+=[text(f'{i+1:02d} / {s["label"]}',360,917,19,g),line(115,945,605,945,m,1,.25)]
    pts=[(115+j*4.9,945-19*math.sin(j/100*PI)*math.sin(j/100*3*PI)) for j in range(101)]
    out.append(f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x,y in pts)}" fill="none" stroke="{g}" stroke-width="2" opacity=".65"/>')
    out.append(circle(*pts[min(100,int(v*100))],4,iv))
    for j,caption in enumerate(s['caption']):
        out.append(text(caption,360,1010+j*44,32,iv,a=ease((u+.12-j*.10)/.36)))
    out.extend([text('ILUSTRACIÓN EDUCATIVA · NO A ESCALA',360,1190,17,m,a=.75),text('CDG MOTION ENGINE / EXPERIMENTAL',360,1223,15,m,a=.6)])
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'+''.join(out)+'</svg>'
def effects(path,d):
    sr=48000; sec=d['scene_seconds']; duration=sec*len(d['scenes']);t=np.arange(sr*duration)/sr
    y=.008*(np.sin(2*PI*110*t)+.45*np.sin(2*PI*164.81*t))
    for i,s in enumerate(d['scenes']):
        for offset,length,freq in [(0,.44,280),(.8,.17,650),(2.3,.17,520)]:
            q=np.arange(int(sr*length))/sr;z=.025*np.sin(2*PI*(freq*q+600*q*q))*np.sin(PI*q/length)**2
            j=int((i*sec+offset)*sr);y[j:j+len(q)]+=z
    y*=np.minimum(1,np.minimum(t/.2,(duration-t)/.35))
    with wave.open(str(path),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((y*32767).astype('<i2').tobytes())
def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',required=True);p.add_argument('--voice',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    d=load(a.episode);fps=d['fps'];duration=d['scene_seconds']*len(d['scenes']);o=pathlib.Path(a.output);o.parent.mkdir(parents=True,exist_ok=True);fx=o.with_suffix('.sfx.wav');effects(fx,d)
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','png','-framerate',str(fps),'-i','-','-i',a.voice,'-i',str(fx),'-filter_complex','[1:a]apad[v];[v][2:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]','-map','0:v','-map','[a]','-t',str(duration),'-c:v','libx264','-threads','4','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(o)]
    proc=sp.Popen(cmd,stdin=sp.PIPE)
    try:
        for n in range(fps*duration):
            svg=frame(n,d)
            if n%(fps*d['scene_seconds'])==fps*2: (o.parent/f'scene-{n//(fps*d["scene_seconds"])+1:02d}.svg').write_text(svg)
            proc.stdin.write(cairosvg.svg2png(bytestring=svg.encode()))
    finally:proc.stdin.close()
    assert proc.wait()==0
    j=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(o)]))
    assert abs(float(j['format']['duration'])-duration)<.01
    assert {q['codec_type'] for q in j['streams']} >= {'video','audio'}
    assert int(next(q for q in j['streams'] if q['codec_type']=='video')['nb_frames'])==fps*duration
    sp.run(['ffmpeg','-v','error','-xerror','-i',str(o),'-f','null','-'],check=True)
    o.with_suffix('.json').write_text(json.dumps(j,indent=2));fx.unlink()
if __name__=='__main__':main()
