"""Balanced four-sequence blocks. Requires explicit N; does not set research sample size."""
import argparse,random,csv,pathlib,json,datetime
p=argparse.ArgumentParser();p.add_argument('--n',type=int,required=True);p.add_argument('--seed',type=int,required=True);p.add_argument('--output',type=pathlib.Path,default=pathlib.Path('sequence_allocation.csv'));a=p.parse_args()
if a.n<1:p.error('n must be a positive integer')
r=random.Random(a.seed);groups=[]
while len(groups)<a.n:
 block=['G1','G2','G3','G4'];r.shuffle(block);groups.extend(block)
with a.output.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['slot','participant_code','sequence','allocated_date','notes']);w.writerows([i,'',g,'',''] for i,g in enumerate(groups[:a.n],1))
a.output.with_suffix('.allocation.json').write_text(json.dumps({'n':a.n,'seed':a.seed,'created':datetime.datetime.now().isoformat(),'method':'permuted blocks of four; final incomplete block may be unbalanced'},indent=2),encoding='utf-8');print(a.output)
