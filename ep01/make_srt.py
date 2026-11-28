import json,re
d=json.load(open('/home/claude/Noor_Al-Risalah_Ep01_Deep_Ocean_Darkness_v2.json'))
import sys
durs=json.loads(sys.argv[1]) if len(sys.argv)>1 else [33.8,39.2,34.3,34.6,31.3]
GAP=float(sys.argv[2]) if len(sys.argv)>2 else 0.0
SEG4=json.loads(sys.argv[3]) if len(sys.argv)>3 else None
texts=[s.get('narration_ar') or s['narration']['ar'] for s in d['scenes']]
def ts(t):
    h=int(t//3600);m=int(t%3600//60);s=t%60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s-int(s))*1000))%1000:03d}"
out=[];n=1;off=0
for si,(txt,dur) in enumerate(zip(texts,durs)):
    if si==3 and SEG4:
        a,mm,b=SEG4
        cues=[(0,a,'الآن، اسمع هذه الآية من القرآن الكريم، وتأمل كل كلمة فيها:'),
              (a,a+mm/2,'﴿أَوْ كَظُلُمَاتٍ فِي بَحْرٍ لُّجِّيٍّ يَغْشَاهُ مَوْجٌ مِّن فَوْقِهِ مَوْجٌ مِّن فَوْقِهِ سَحَابٌ ۚ ظُلُمَاتٌ بَعْضُهَا فَوْقَ بَعْضٍ'),
              (a+mm/2,a+mm,'إِذَا أَخْرَجَ يَدَهُ لَمْ يَكَدْ يَرَاهَا ۗ وَمَن لَّمْ يَجْعَلِ اللَّهُ لَهُ نُورًا فَمَا لَهُ مِن نُّورٍ﴾'),
              (a+mm,a+mm+b*0.45,'سبحان الله! موج.. من فوقه موج.. من فوقه سحاب!'),
              (a+mm+b*0.45,a+mm+b,'وصف دقيق لأعماق البحار لم يُكتشف إلا بأحدث الغواصات والأقمار الصناعية!')]
        for s0,s1,tx in cues:
            out.append(f"{n}\n{ts(off+s0)} --> {ts(off+s1-0.05)}\n{tx}\n");n+=1
        off+=dur+GAP; continue
    parts=[p.strip() for p in re.split(r'(?<=[\.!؟\?،:])\s+|\.\.\s*',txt) if p.strip()]
    # merge tiny parts
    merged=[]
    for p in parts:
        if merged and len(merged[-1])<25: merged[-1]+=' '+p
        else: merged.append(p)
    total=sum(len(p) for p in merged); t=off
    for p in merged:
        dd=dur*len(p)/total
        out.append(f"{n}\n{ts(t)} --> {ts(t+dd-0.05)}\n{p}\n");n+=1;t+=dd
    off+=dur+GAP
open('/home/claude/ep01/Deep_Ocean_Darkness_Quran_Miracle_AR.srt','w',encoding='utf-8').write('\n'.join(out))
print(n-1,'cues, total',round(off,1),'s')
