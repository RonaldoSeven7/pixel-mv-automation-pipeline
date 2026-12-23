from pathlib import Path
import json
R=Path(__file__).resolve().parents[1];A=R/'analysis';D=json.loads((A/'word-timing.json').read_text('utf-8'));lines={l['line_id']:l for l in D['lines']}
def save(p,d):
 with p.open('w',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def clip(label,ids):return {'label':label+'（'+', '.join(ids)+'）','start':round(max(0,min(lines[i]['display_start'] for i in ids)-.8),3),'end':round(max(lines[i]['display_end'] for i in ids)+.8,3)}
q=[
 {'id':'Q01','title':'开篇文字、句首与拖音','line_ids':['L01','L02','L03','L04','L05'],'description':'按简谱核对开篇五行的字词和断句；特别检查第一行进入是否合拍、L04密集小音符，以及L05末字是否应更早退出。机器识别在部分同音字与句首出现分歧，不能直接替换谱面。','clips':[clip('开篇',['L01','L02']),clip('后续三行',['L03','L04','L05'])]},
 {'id':'Q02','title':'两遍共同句的准确文字与进出时间','line_ids':['L06','L16'],'description':'分别核对两遍是否唱同一字数、同一用词；同音字的正字采用也请一并确认。时间候选优先保留谱面，不继承旧工程校对。','clips':[clip('第一遍',['L06']),clip('第二遍',['L16'])]},
 {'id':'Q03','title':'重复段的两处多字与不同拍位','line_ids':['L07','L17'],'description':'L17比L07多两个字，集中在开头第4、5字。m32相对m12末拍拆分不同，m33也多一个有字音符；请听这版演唱是否保留两字，并检查两行末尾的用词。不要把两遍全文或时间复制成一样。','clips':[clip('第一遍',['L07']),clip('第二遍',['L17'])]},
 {'id':'Q04','title':'短句接续与密集音符','line_ids':['L08','L09','L18','L19'],'description':'核对短句文字、短句末字接到下一小节的延音，以及随后句首／中间密集音符的高亮。两遍同音词识别不稳，保留简谱草案供听验。','clips':[clip('第一组',['L08','L09']),clip('第二组',['L18','L19'])]},
 {'id':'Q05','title':'跨小节长音与过渡句','line_ids':['L10','L11','L12','L13','L20','L21','L22','L23'],'description':'核对两组文字，并注意L20末字比首遍更早进入、延音跨小节；L23末尾与L13时值不同。请检查句首、长音退出和过渡到副歌前的停顿。','clips':[clip('第一组',['L10','L11','L12','L13']),clip('第二组',['L20','L21','L22','L23'])]},
 {'id':'Q06','title':'两次副歌及末字释放','line_ids':['L14','L15','L24','L25'],'description':'核对副歌字词和长音；两遍的乐谱节奏不能简单平移。重点听L15、L25最后一字的真实发声结束，避免字幕保留过久。','clips':[clip('首次副歌',['L14','L15']),clip('最后副歌',['L24','L25'])]},
 {'id':'Q07','title':'无词区与尾声起点','line_ids':[],'description':'整小节间奏候选为99.846–112.574秒，但第一遍副歌字尾应更早结束；172.574秒后为无词尾声，187.120秒后为尾奏。请确认这些区间不应保留正常歌词，听见不同进入点可直接报秒数。','clips':[{'label':'首遍字尾到第二遍进入','start':95.2,'end':114.2},{'label':'最后字尾、无词尾声与尾奏','start':169.0,'end':190.0}]}
]
total_chars=len(D['events'])
if lines['L07']['characters']==13:
 q[2]['title']='两遍13字与各自时间候选（r2）'
 q[2]['description']='已合入你保存的L07修词，两行现在均为13字。L07从首遍音频单独重新对齐；新增两字的落点仍需复听。L17过密的相邻起点已联合回退到稳定基准，请重点听两组相邻字是否自然衔接。'
save(A/'p2-review/questions.json',q)
up=json.loads((A/'p2-music/upstream-auto.json').read_text('utf-8'));music=json.loads((A/'p2-music/music-verification.json').read_text('utf-8'));add=json.loads((A/'p2-music/music-addendum.json').read_text('utf-8'))
data={'status':'pending_GATE-L','source':'../song.mp3','duration':music['duration_decoded_s'],'lufs':music['metering']['integrated_lufs'],'lra':music['metering']['lra_lu'],'true_peak':music['metering']['true_peak_dbtp'],'bpm':66,'bpm_basis':'Score working hypothesis supported by half-time fitted pulse; not a final user-approved clock.','measured_half_time_bpm':music['beat_fit']['half_time_bpm'],'algorithm_auto_bpm':up['bpm'],'beat_interval':.9091,'beats':[round(5.30+i*.9091,5) for i in range(221) if 5.30+i*.9091<205.662041],'downbeats':[round(5.30+i*3.6364,5) for i in range(56) if 5.30+i*3.6364<205.662041],'beat_labels':'Nominal 66 BPM score grid, not listener-verified downbeats. Tracker candidates remain in p2-music.','sections':D['sections'],'events':up['events'],'hits':up['hits'],'last_hit':up['last_hit'],'lyrics':{'lines':25,'characters':237,'text_source':'lyrics.txt / lyrics.srt only','word_timing':'word-timing.json uses line and character indices','approved':False,'questions':7},'source_analysis_files':['p2-music/music-verification.json','p2-music/music-addendum.json','p2-alignment/acoustic-candidates.json'],'limits':['4/4 and E-major signature read from supplied score; automatic key estimate supports but does not uniquely prove E major.','An anchor displaced one full bar can share beat phase; score phrase structure and voice entry still require confirmation.','Spectral boundaries cannot alone prove absence of vocals.','Whisper singing ASR and supplied-text alignment are fallible; GATE-L remains unapproved.','No story or final artwork is implied by the section labels.']}
data['source']=str(R.parent/'song.mp3')
data['lyrics']['characters']=total_chars
if D.get('revision')=='q03-r2':
 data['lyrics'].update(revision='q03-r2',requires_relisten=['L07','L17'])
save(A/'song-analysis.json',data)
print(json.dumps({'questions':len(q),'lines':25,'chars':total_chars,'gate':'pending'}))
