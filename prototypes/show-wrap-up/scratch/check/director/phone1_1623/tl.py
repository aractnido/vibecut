import json,os;t=json.load(open('timeline.json',encoding='utf-8'))
for x in t['cameras']['Phone1']:
  if x['song_num'] in ('16','17','18','19','20','21','23'): print(x['song_num'],os.path.basename(x['file']),x['start'],x['end'],x.get('offset_in_song'),x.get('support'),x['verified'],x['placed_by'])
for x in t['cameras']['Nikon']:
  if str(x.get('song_num')) in ('18','19','20','23'): print('Nikon',{k:v for k,v in x.items() if k not in('file','audio_file')})
