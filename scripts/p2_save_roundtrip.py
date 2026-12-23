"""Exercise save with unchanged text; immediately restore exact pre-test bytes.

Never runs if real review content is present; preserves test-only metadata separately.
"""
from pathlib import Path
import urllib.request,json,hashlib,os
R=Path(__file__).resolve().parents[1];A=R/'analysis';P=A/'lyrics.txt';O=A/'p2-review';meta=O/'user-review.json';before=P.read_bytes()
marker='P2 automated save roundtrip - no user approval'
if b'[USER_PROPOSED_LINES]' in before or meta.exists():
 prior=json.load(urllib.request.urlopen('http://127.0.0.1:8775/data'))
 if prior.get('notes')!=marker or any(x.get('checked') or x.get('proposed')!=x['text'] for x in prior['lines']):raise SystemExit('Existing user review found; do not touch')
 record=json.loads(meta.read_text('utf-8'));assert not record['changed_lines'] and not record['checked_lines'] and record['lyrics_sha256']==hashlib.sha256(before).hexdigest()
 prefix=before.split(b'\r\n[USER_PROPOSED_LINES]')[0];assert prefix!=before
 with (O/'save-roundtrip-first-attempt.json').open('x',encoding='utf-8') as f:json.dump({'automated_test_only':True,'issue':'Expected LF bytes compared to Windows CRLF serialization; no user change present.','metadata':record,'recovered_prefix_sha256':hashlib.sha256(prefix).hexdigest()},f,ensure_ascii=False,indent=2)
 P.write_bytes(prefix);meta.unlink();before=prefix
data=json.load(urllib.request.urlopen('http://127.0.0.1:8775/data'));rows=[{'id':x['id'],'text':x['text'],'checked':False} for x in data['lines']]
req=urllib.request.Request('http://127.0.0.1:8775/save',data=json.dumps({'lines':rows,'notes':marker},ensure_ascii=False).encode(),headers={'Content-Type':'application/json'},method='POST');response=json.load(urllib.request.urlopen(req));after=P.read_bytes()
expected=before.decode('utf-8').replace('\r\n','\n').split('\n[USER_PROPOSED_LINES]')[0]+'\n[USER_PROPOSED_LINES]\n# line_id checked proposed_text; pending incorporation, not gate approval\n'+'\n'.join(f"{x['id']}\t0\t{x['text'].strip()}" for x in rows)+'\n\n[USER_REVIEW_NOTES]\n'+marker+'\n'
if after!=expected.replace('\n',os.linesep).encode('utf-8'):raise RuntimeError('Unexpected concurrent content; did not restore or overwrite it')
saved=json.loads(meta.read_text('utf-8'));assert saved['checked_lines']==[] and saved['changed_lines']==[] and saved['gate_approved'] is False
P.write_bytes(before);assert P.read_bytes()==before
saved['automated_test_only']=True;saved['restored_pretest_lyrics_sha256']=hashlib.sha256(before).hexdigest()
with (O/'save-roundtrip-test.json').open('x',encoding='utf-8') as f:json.dump({'response':response,'saved_metadata':saved,'roundtrip_pass':True,'restored_bytes':True},f,ensure_ascii=False,indent=2)
# Remove only the test-generated metadata after verifying it belongs to this test.
assert json.loads(meta.read_text('utf-8'))['lyrics_sha256']==hashlib.sha256(after).hexdigest();meta.unlink()
print(json.dumps({'roundtrip_pass':True,'original_lyrics_restored':True,'no_user_approval_created':True}))
