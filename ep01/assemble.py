#!/usr/bin/env python3
"""Assemble ZAD X Ep01 (Deep Ocean Darkness) from Dreamina clips/stills + Hamdan narration.

Usage: python3 assemble.py <media_dir>
<media_dir> holds whatever was downloaded: Dreamina .mp4 clips and .png/.jpg/.webp stills
(any names) and the five narration files ZADX_Ep01_sceneN_Hamdan.mp3.
Media are matched to shots with match.json (shot -> file name) written by hand/auto.
"""
import json, os, subprocess, sys, glob
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'fonts', 'noto-naskh-arabic-arabic-700-normal.woff')
MEDIA = sys.argv[1]
OUT = os.path.join(HERE, 'build'); os.makedirs(OUT, exist_ok=True)
match = json.load(open(os.path.join(MEDIA, 'match.json')))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-1500:]); raise SystemExit('ffmpeg failed: ' + ' '.join(cmd[:6]))

def dur(path):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',path]).strip())

# shot list: (scene, shot key, share of the scene's narration time)
PLAN = {
 1: [('desert',.30),('transition',.25),('surface',.23),('abyss',.22)],
 2: [('submarine',.22),('m100',.20),('m500',.20),('hand',.38)],
 3: [('waves',.20),('internal',.27),('storm',.23),('cross_still',.30)],
 4: None,  # built from the real segment lengths below
 5: [('rising',.27),('breaking',.25),('meteor',.48)],
}
OVERLAYS = {  # shot -> (text lines, start offset in shot, y position)
 'verse_bg': (['أَوْ كَظُلُمَاتٍ فِي بَحْرٍ لُّجِّيٍّ يَغْشَاهُ مَوْجٌ مِّن فَوْقِهِ مَوْجٌ',
               'مِّن فَوْقِهِ سَحَابٌ ۚ ظُلُمَاتٌ بَعْضُهَا فَوْقَ بَعْضٍ إِذَا أَخْرَجَ يَدَهُ',
               'لَمْ يَكَدْ يَرَاهَا ۗ وَمَن لَّمْ يَجْعَلِ اللَّهُ لَهُ نُورًا فَمَا لَهُ مِن نُّورٍ',
               'سورة النور، الآية ٤٠، بصوت الشيخ ماهر المعيقلي'], 0.4, 'center'),
 'meteor': (['تأمل في عظمة الخالق', '﴿أَفَلَا يَتَدَبَّرُونَ الْقُرْآنَ﴾', 'سورة النساء، الآية ٨٢'], 2.0, 'lower'),
}

def text_png(lines, path):
    img = Image.new('RGBA', (W, H), (0,0,0,0)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 56, layout_engine=ImageFont.Layout.RAQM); fs = ImageFont.truetype(FONT, 36, layout_engine=ImageFont.Layout.RAQM)
    lh = 108; total = lh*len(lines)
    y0 = (H-total)//2 if path.endswith('verse_bg.png') else H-total-90
    for i,l in enumerate(lines):
        ff = fs if l.startswith('سورة') else f
        b = d.textbbox((0,0), l, font=ff, direction='rtl')
        w = b[2]-b[0]; x = (W-w)//2; y = y0+i*lh + (18 if ff is fs else 0)
        d.text((x+3,y+3), l, font=ff, fill=(0,0,0,200), direction='rtl')
        d.text((x,y), l, font=ff, fill=(242,206,120,255) if ff is f else (225,225,225,255), direction='rtl')
    img.save(path)

def render_shot(key, seconds, idx):
    src = os.path.join(MEDIA, match[key])
    out = os.path.join(OUT, f'{idx:02d}_{key}.mp4'); tmp = out[:-4] + '.tmp.mp4'
    enc = ['-c:v','libx264','-crf','18','-preset','veryfast','-pix_fmt','yuv420p','-r',str(FPS),'-an']
    base = f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1'
    if src.lower().endswith('.mp4'):
        cl = dur(src); factor = max(1.0, seconds/cl)  # slow clip down if narration is longer
        vf = f'{base},setpts={factor:.4f}*PTS,fps={FPS}'
        if factor > 1.6:  # too slow looks bad: hold last frame instead
            vf = f'{base},setpts=1.6*PTS,fps={FPS},tpad=stop_mode=clone:stop_duration={seconds}'
        cmd = ['ffmpeg','-y','-i',src,'-vf',vf+f',trim=duration={seconds:.3f}']
    else:  # still: slow Ken Burns push-in
        n = int(seconds*FPS)
        vf = (f'scale=3840:-2,crop=3840:2160,zoompan=z=\'1+0.08*on/{n}\':x=\'iw/2-(iw/zoom/2)\':'
              f'y=\'ih/2-(ih/zoom/2)\':d={n}:s={W}x{H}:fps={FPS},setsar=1')
        cmd = ['ffmpeg','-y','-i',src,'-vf',vf]
    fade = f',fade=t=in:st=0:d=0.5,fade=t=out:st={seconds-0.5:.3f}:d=0.5'
    if key in OVERLAYS:
        lines, st, _ = OVERLAYS[key]; png = os.path.join(OUT, key + '.png'); text_png(lines, png)
        fc = (f'[0:v]{cmd[cmd.index("-vf")+1]}{fade}[v];[1:v]format=rgba,fade=t=in:st={st}:d=1.2:alpha=1[t];'
              f'[v][t]overlay=0:0:format=auto[o]')
        cmd = cmd[:cmd.index('-vf')] + ['-loop','1','-t',f'{seconds:.3f}','-i',png,'-filter_complex',fc,'-map','[o]']
    else:
        cmd[cmd.index('-vf')+1] += fade
    run(cmd + ['-t',f'{seconds:.3f}'] + enc + [tmp]); os.replace(tmp, out)
    return out

# narration
narr = [os.path.join(MEDIA, f'ZADX_Ep01_scene{i}_Hamdan.mp3') for i in range(1,6)]
s4a, s4m, s4b = (os.path.join(MEDIA, n) for n in ('ZADX_Ep01_scene4a_Hamdan.mp3','Maher_AlMuaiqly_024040_AnNur40.mp3','ZADX_Ep01_scene4b_Hamdan.mp3'))
seg4 = [dur(s4a)+0.5, dur(s4m)+0.8, dur(s4b)]
s4 = os.path.join(OUT, 'scene4_full.wav')
run(['ffmpeg','-y','-i',s4a,'-i',s4m,'-i',s4b,'-filter_complex',
     '[0:a]aresample=48000,apad=pad_dur=0.5[a];[1:a]aresample=48000,volume=1.1,apad=pad_dur=0.8[m];[2:a]aresample=48000[b];[a][m][b]concat=n=3:v=0:a=1[o]',
     '-map','[o]','-ac','1',s4])
narr[3] = s4
PLAN[4] = [('lookup', None), ('verse_bg', None), ('cross', None)]
gap = 0.6  # breath between scenes
sdur = [dur(p) + gap for p in narr]
files = []; idx = 0
for s in range(1,6):
    for j,(key, share) in enumerate(PLAN[s]):
        secs = (seg4[j] + (gap if j==2 else 0)) if s == 4 else sdur[s-1]*share
        idx += 1; files.append(render_shot(key, round(secs, 3), idx))
open(os.path.join(OUT,'list.txt'),'w').write(''.join(f"file '{f}'\n" for f in files))
silent = os.path.join(OUT,'video_noaudio.mp4')
run(['ffmpeg','-y','-f','concat','-safe','0','-i',os.path.join(OUT,'list.txt'),'-c','copy',silent])
total = dur(silent)

# narration track with gaps
inputs=[]; fc=[]; t=0.0
for i,p in enumerate(narr):
    inputs += ['-i',p]; fc.append(f'[{i}:a]adelay={int(t*1000)}|{int(t*1000)},aresample=48000[n{i}]'); t += sdur[i]
mix = ''.join(f'[n{i}]' for i in range(5))
# natural ambience only (no music): wind for the desert, low water rumble for the deep sea
s1 = sdur[0]
fc.append(f'anoisesrc=c=pink:a=0.05:d={s1:.2f},highpass=f=300,lowpass=f=1800,afade=t=out:st={s1-3:.2f}:d=3,aresample=48000[wind]')
fc.append(f'anoisesrc=c=brown:a=0.10:d={total:.2f},lowpass=f=180,afade=t=in:st={s1*0.55:.2f}:d=4,afade=t=out:st={total-3:.2f}:d=3,volume=0.6,aresample=48000[deep]')
fc.append(f'{mix}amix=inputs=5:normalize=0,volume=1.0[voice]')
fc.append('[voice][wind][deep]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]')
audio = os.path.join(OUT,'audio.m4a')
run(['ffmpeg','-y',*inputs,'-filter_complex',';'.join(fc),'-map','[a]','-t',f'{total:.3f}','-c:a','aac','-b:a','192k',audio])
final = os.path.join(HERE,'Deep_Ocean_Darkness_Quran_Miracle_ZADX_AR_1080p.mp4')
run(['ffmpeg','-y','-i',silent,'-i',audio,'-map','0:v','-map','1:a','-c:v','copy','-c:a','copy','-shortest','-movflags','+faststart',final])
json.dump({'scene_durations': sdur, 'gap': gap, 'total': total}, open(os.path.join(OUT,'timing.json'),'w'))
subprocess.run(['python3', os.path.join(HERE,'make_srt.py'), json.dumps([d-gap for d in sdur]), str(gap), json.dumps(seg4)])
print('DONE', final, round(total,1), 's')
