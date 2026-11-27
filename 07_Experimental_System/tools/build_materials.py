"""Build model task text and a printable HTML from the same editable task source."""
import pathlib,json,html
ROOT=pathlib.Path(__file__).resolve().parents[1]
def build():
 tasks=json.loads((ROOT/'app/materials.json').read_text(encoding='utf-8'));parts=[]
 for key,t in tasks.items():
  lines=[f'Task {key}: '+t['title'],t['background'],'Basic information']+[f'{a}: {b}' for a,b in t['facts']]+['Mandatory requirements']+[f'R{i:02d} {x}' for i,x in enumerate(t['requirements'],1)]
  for name,rows in t['plan_sections']:lines.append(name);lines.extend(a+': '+b for a,b in rows)
  lines+=['Participant instructions']+t['instructions'];(ROOT/f'app/task_{key}.txt').write_text('\n'.join(lines),encoding='utf-8')
  esc=html.escape
  table=lambda rows:'<table>'+''.join('<tr><th>'+esc(a)+'</th><td>'+esc(b)+'</td></tr>' for a,b in rows)+'</table>'
  parts.append('<section><h1>Task '+key+' | '+esc(t['title'])+'</h1><p>'+esc(t['background'])+'</p><h2>Basic information</h2>'+table(t['facts'])+'<h2>Mandatory requirements</h2><ol>'+''.join('<li>'+esc(x)+'</li>' for x in t['requirements'])+'</ol></section>')
  parts.append('<section><h1>Task '+key+' | Existing plan</h1>'+''.join('<h2>'+esc(name)+'</h2>'+table(rows) for name,rows in t['plan_sections'])+'<h2>Instructions</h2><ol>'+''.join('<li>'+esc(x)+'</li>' for x in t['instructions'])+'</ol></section>')
 dest=ROOT/'printable_materials';dest.mkdir(exist_ok=True)
 (dest/'task_cards.html').write_text('<!doctype html><meta charset="utf-8"><title>Task cards</title><style>body{font:11pt/1.65 Arial,sans-serif;color:#111;max-width:190mm;margin:auto}section{break-before:page;padding:5mm}section:first-child{break-before:auto}h1{font-size:19pt}h2{font-size:12pt;margin:16px 0 5px}table{border-collapse:collapse;width:100%;font-size:9pt;line-height:1.5}th,td{border:1px solid #ccc;padding:4px 7px;text-align:left}th{width:30%;font-weight:500}li{padding:2px 0}ol{padding-left:23px}p{margin:10px 0}@page{size:A4;margin:15mm}@media screen{body{padding:20px}section{border-bottom:1px solid #ddd}}</style>'+''.join(parts),encoding='utf-8')
 print('Task text and printable HTML updated.')
if __name__=='__main__':build()
