"""Joint-onset checks. Never truncate a preceding syllable to conceal collapse."""
def jointly_select(base_starts, acoustic, max_shift=.25, minimum_probability=.35):
 accepted=[abs(a['start']-b)<=max_shift and a['probability']>=minimum_probability and not a.get('subdivided_word',False) for b,a in zip(base_starts,acoustic)]
 rejected=[]
 while True:
  times=[a['start'] if ok else b for a,b,ok in zip(acoustic,base_starts,accepted)];bad=set()
  for i in range(len(times)-1):
   nominal=base_starts[i+1]-base_starts[i];minimum=max(.10,.65*nominal)
   if times[i+1]-times[i]<minimum-1e-7:
    for j in (i,i+1):
     if accepted[j]:bad.add(j)
    rejected.append({'left_char_index':i,'right_char_index':i+1,'proposed_gap_s':round(times[i+1]-times[i],6),'base_gap_s':round(nominal,6),'minimum_gap_s':round(minimum,6),'rejected_acoustic_indices':[j for j in (i,i+1) if accepted[j]]})
  if not bad:break
  for j in bad:accepted[j]=False
 return accepted,rejected
