"""Recompute quantitative results from the released, relabelled data and consensus scores."""
from pathlib import Path
import itertools
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '06_Reproduction' / 'recomputed'
OUT.mkdir(exist_ok=True)
D = pd.read_csv(ROOT / '03_Data/paired_questionnaire.csv')
S = pd.read_csv(ROOT / '04_Statistical_Results/rating_statistics.csv')
assert len(D) == 32 and D.record_id.is_unique
assert D.group.value_counts().to_dict() == dict.fromkeys(['G1','G2','G3','G4'], 8)
assert D.iloc[:,2:56].isin(range(1,8)).all().all()
assert D.iloc[:,56:].isin([1,2]).all().all()
assert not D.isna().any().any()

def direction(i):
    return np.sign(D[f'S_Q{i}'] - D[f'C_Q{i}']).map({1:'S',0:'Equal',-1:'C'})

def choice(i):
    return D[f'Q{i}'].map({1:'S',2:'C'})

def ci(k,n,level=.95):
    if n==0: return (np.nan,np.nan)
    z=stats.binomtest(int(k),int(n)).proportion_ci(confidence_level=level,method='exact')
    return z.low,z.high

def bootstrap(x,seed):
    x=np.asarray(x); n=len(x)
    idx=np.random.default_rng(seed).integers(0,n,size=(25000,n))
    return np.quantile(x[idx].mean(axis=1),[.025,.975])

rating=[]; frequencies=[]
for i in range(1,28):
    s,c=D[f'S_Q{i}'],D[f'C_Q{i}']; delta=s-c
    pos,neg,tie=int((delta>0).sum()),int((delta<0).sum()),int((delta==0).sum())
    p=stats.binomtest(pos,pos+neg).pvalue if pos+neg else 1.0
    l,h=bootstrap(delta,20271124); test=stats.ttest_rel(s,c)
    rec=dict(item=f'Q{i}',n=len(delta),S_mean=s.mean(),C_mean=c.mean(),S_sd=s.std(ddof=1),C_sd=c.std(ddof=1),delta=delta.mean(),S_higher=pos,ties=tie,C_higher=neg,sign_p=p,bootstrap_low=l,bootstrap_high=h,paired_t_p=test.pvalue,dz=delta.mean()/delta.std(ddof=1))
    rating.append(rec)
    ref=S.loc[S.metric.eq(f'Q{i}')].iloc[0]
    assert np.allclose([rec['delta'],rec['S_mean'],rec['C_mean'],pos,tie,neg,p],[ref.estimate,ref.S_value,ref.C_value,ref.S_higher,ref.ties,ref.C_higher,ref.p_primary])
    for value in range(-6,7): frequencies.append(dict(item=f'Q{i}',difference=value,n=int((delta==value).sum())))
pd.DataFrame(rating).to_csv(OUT/'ratings.csv',index=False)
pd.DataFrame(frequencies).to_csv(OUT/'difference_frequencies.csv',index=False)

comparisons=[]
for i in range(28,32):
    s=int((D[f'Q{i}']==1).sum()); c=32-s
    comparisons.append(dict(item=f'Q{i}',S=s,C=c,Equal=0,exact_p=stats.binomtest(c,32).pvalue))
pd.DataFrame(comparisons).to_csv(OUT/'comparisons.csv',index=False)

r26=direction(26); q28=choice(28); q31=choice(31); r3=direction(3); q29=choice(29)
pref=pd.DataFrame({'Q26_direction':r26,'Q28_condition':q28,'Q31_condition':q31})
effort=pd.DataFrame({'Q3_direction':r3,'Q29_condition':q29})
for frame,name in [(pref,'figure3a_joint_counts.csv'),(effort,'figure3b_joint_counts.csv')]:
    j=frame.groupby(list(frame.columns)).size().reset_index(name='n'); j.to_csv(OUT/name,index=False)
    ref=pd.read_csv(ROOT/'04_Statistical_Results'/name)
    assert j.sort_values(list(frame.columns)).reset_index(drop=True).equals(ref.sort_values(list(frame.columns)).reset_index(drop=True))
unequal=r26.ne('Equal'); divergence=unequal & r26.ne(q31); effort_pattern=r3.eq('C') & q29.eq('S')
assert int(divergence.sum())==22 and int(effort_pattern.sum())==20
patterns=[]
for label,mask in [('Directional disagreement',divergence),('S reuse / C overall',r26.eq('S')&q31.eq('C')),('C reuse / S overall',r26.eq('C')&q31.eq('S')),('Equal reuse ratings',~unequal),('C immediate effort / S comparative demand',effort_pattern),('Both specified patterns',r26.eq('S')&q31.eq('C')&effort_pattern),('C processing effort / S comparative demand',direction(20).eq('C')&q29.eq('S')),('C decision time / S comparative demand',direction(21).eq('C')&q29.eq('S'))]:
    k=int(mask.sum());lo,hi=ci(k,32);patterns.append([label,k,32,k/32,lo,hi])
pd.DataFrame(patterns,columns=['pattern','count','N','proportion','exact_ci_low','exact_ci_high']).to_csv(OUT/'participant_patterns.csv',index=False)
# Comparing agreement indicators: ties are not explicit directional agreement.
a=q28.eq(q31); b=r26.eq(q31)
agreement=[]
for label,mask in [('All participants',pd.Series(True,index=D.index)),('Non-tied reuse sensitivity',unequal)]:
    aa,bb=a[mask],b[mask]; n=len(aa); x=int((aa&~bb).sum()); y=int((~aa&bb).sum()); l1,h1=ci(x,n,.975); l2,h2=ci(y,n,.975)
    agreement.append(dict(sample=label,n=n,revision_agrees=int(aa.sum()),reuse_agrees=int(bb.sum()),both=int((aa&bb).sum()),revision_only=x,reuse_only=y,neither=int((~aa&~bb).sum()),difference=(x-y)/n,conservative_ci_low=max(-1,l1-h2),conservative_ci_high=min(1,h1-l2),mcnemar_p=stats.binomtest(x,x+y).pvalue if x+y else 1.0))
pd.DataFrame(agreement).to_csv(OUT/'agreement.csv',index=False)
strata=pd.DataFrame({'group':D.group,'Q32':D.Q32,'preference_divergence':divergence.astype(int),'effort_divergence':effort_pattern.astype(int)})
for grouping in ['group','Q32']:
    strata.groupby(grouping).agg(n=('preference_divergence','size'),preference_divergence=('preference_divergence','sum'),effort_divergence=('effort_divergence','sum')).to_csv(OUT/f'{grouping}_strata.csv')

# Effect-coded task assignment and condition order, using HC3 and t reference.
a_code=D.group.map({'G1':.5,'G2':-.5,'G3':-.5,'G4':.5}); o_code=D.group.map({'G1':.5,'G2':-.5,'G3':.5,'G4':-.5})
X=pd.DataFrame({'constant':1.,'task_assignment':a_code,'condition_order':o_code,'interaction':a_code*o_code})
reg=[]
ref=pd.read_csv(ROOT/'04_Statistical_Results/task_order_interactions.csv')
for item in ref.item:
    y=D[f'S_{item}']-D[f'C_{item}']; fit=sm.OLS(y,X).fit(cov_type='HC3',use_t=True); lo,hi=fit.conf_int().loc['interaction'];
    reg.append(dict(item=item,interaction=fit.params['interaction'],se=fit.bse['interaction'],ci_low=lo,ci_high=hi,p=fit.pvalues['interaction'],**y.groupby(D.group).mean().to_dict()))
    q=ref[ref.item.eq(item)].iloc[0]; assert np.allclose([fit.params['interaction'],fit.pvalues['interaction']],[q.interaction_estimate,q.p_unadjusted])
pd.DataFrame(reg).to_csv(OUT/'task_order_interactions.csv',index=False)

# Audit generation-level consensus scores; aggregate within each case and condition.
A=pd.read_csv(ROOT/'05_System_Audit/consensus_generation_scores.csv')
assert A.response_id.nunique()==96
summary=[]; ref=pd.read_csv(ROOT/'05_System_Audit/audit_case_statistics.csv')
for metric, frame in A.groupby('metric'):
    pivot=frame.groupby(['case_id','condition']).value.mean().unstack().dropna()
    if pivot.empty: continue
    d=(pivot.S-pivot.C).to_numpy(); obs=abs(d.mean()); signs=np.array(list(itertools.product([-1,1],repeat=len(d))),dtype=np.int8)
    p=float((np.abs(signs@d/len(d))>=obs-1e-12).mean()); lo,hi=bootstrap(d,20271125)
    rec=dict(metric=metric,cases=len(d),S_mean=pivot.S.mean(),C_mean=pivot.C.mean(),delta=d.mean(),ci_low=lo,ci_high=hi,exact_sign_flip_p=p);summary.append(rec)
    q=ref[(ref.metric==metric)&(ref.panel=='Available ratings or metadata')]
    if len(q):
        q=q.iloc[0]; assert np.allclose([len(d),rec['S_mean'],rec['C_mean'],rec['delta'],p],[q.paired_cases,q.S_mean,q.C_mean,q.S_minus_C,q.permutation_p_two_sided_unadjusted])
pd.DataFrame(summary).to_csv(OUT/'audit_case_statistics.csv',index=False)
# Pilot: paired participants, two tasks, no AI assistance.
P = pd.read_csv(ROOT / '03_Data/pilot_trials.csv')
assert len(P) == 20 and P.pilot_id.nunique() == 10
assert (P.groupby('pilot_id').task.nunique() == 2).all()
assert (P.requirements_total == 12).all()
assert P.difficulty_1_to_7.between(1, 7).all()
assert P.requirements_met.between(0, 12).all()
pilot_measures = {'time': 'completion_seconds', 'met': 'requirements_met', 'difficulty': 'difficulty_1_to_7'}
pilot_summary = []
pilot_paired = []
for label, field in pilot_measures.items():
    for task, frame in P.groupby('task'):
        x = frame[field]
        pilot_summary.append(dict(task=task, measure=label, n=len(x), mean=x.mean(), sd=x.std(ddof=1), min=x.min(), max=x.max()))
    wide = P.pivot(index='pilot_id', columns='task', values=field)
    d = wide.A - wide.B
    pilot_paired.append(dict(measure=label, n=len(d), A_minus_B_mean=d.mean(), difference_sd=d.std(ddof=1), A_higher=int((d>0).sum()), ties=int((d==0).sum()), B_higher=int((d<0).sum())))
pilot_summary = pd.DataFrame(pilot_summary)
ref_pilot = pd.read_csv(ROOT / '04_Statistical_Results/pilot_summary.csv')
check = pilot_summary.merge(ref_pilot, on=['task','measure'], suffixes=('_new','_archived'))
assert len(check) == 6
for k in ['n','mean','sd','min','max']:
    assert np.allclose(check[k+'_new'],check[k+'_archived'])
pilot_summary.to_csv(OUT / 'pilot_summary.csv', index=False)
pd.DataFrame(pilot_paired).to_csv(OUT / 'pilot_paired_descriptives.csv', index=False)

print('Validated pilot summaries, 27 rating means and exact sign tests, joint distributions, HC3 interactions and audit case estimates.')
print('Bootstrap intervals are re-estimated after public row relabelling/reordering; archived published intervals remain in the results directory.')

# Empirical revision: descriptive within-participant autonomy cross-tabs.
# No additional hypothesis tests are performed for these cross-tabs.
autonomy_rows=[]
for item in (18,19):
    tab=pd.crosstab(direction(item),direction(16)).reindex(index=['S','Equal','C'],columns=['S','Equal','C'],fill_value=0)
    for row in tab.index:
        for col in tab.columns:
            autonomy_rows.append(dict(item=f'Q{item}',rating_direction=row,Q16_direction=col,n=int(tab.loc[row,col])))
    assert int(tab.loc['C','C'])==12
    assert int(tab.loc['C'].sum())==({18:22,19:24}[item])
pd.DataFrame(autonomy_rows).to_csv(OUT/'autonomy_joint_counts.csv',index=False)
# Full HC3 coefficient output, including the two main effects.
coefficients=[]
for item in pd.read_csv(ROOT/'04_Statistical_Results/task_order_interactions.csv').item:
    y=D[f'S_{item}']-D[f'C_{item}']; fit=sm.OLS(y,X).fit(cov_type='HC3',use_t=True)
    for term in X.columns:
        lo,hi=fit.conf_int().loc[term]
        coefficients.append(dict(item=item,term=term,n=len(y),df=int(fit.df_resid),estimate=fit.params[term],hc3_se=fit.bse[term],ci_low=lo,ci_high=hi,t=fit.tvalues[term],p_unadjusted=fit.pvalues[term]))
pd.DataFrame(coefficients).to_csv(OUT/'hc3_full_coefficients.csv',index=False)
print('Validated autonomy cross-tabs and exported full HC3 coefficients.')

# Preference magnitude and explicit table panels used in the revised manuscript.
abs_delta=(D.S_Q26-D.C_Q26).abs()
strong_pair=(D.S_Q26.eq(7)&D.C_Q26.eq(6)&q31.eq('C'))
assert int((divergence&abs_delta.eq(1)).sum())==19
assert int((divergence&strong_pair).sum())==14
assert int((r26.eq('S')&q31.eq('C')&q28.eq('C')).sum())==18
pd.DataFrame([{'absolute_reuse_difference':k,'all_participants':int(abs_delta.eq(k).sum()),'divergent_participants':int((divergence&abs_delta.eq(k)).sum())} for k in range(7)]).to_csv(OUT/'reuse_difference_magnitude.csv',index=False)
pd.DataFrame([
 {'pattern':'Opposite reuse and overall preference directions','count':int(divergence.sum()),'denominator':32},
 {'pattern':'One-point reuse difference among divergent participants','count':int((divergence&abs_delta.eq(1)).sum()),'denominator':int(divergence.sum())},
 {'pattern':'S=7, C=6, overall C among divergent participants','count':int((divergence&strong_pair).sum()),'denominator':int(divergence.sum())},
 {'pattern':'Revision helpfulness C among S-reuse/C-overall participants','count':int((r26.eq('S')&q31.eq('C')&q28.eq('C')).sum()),'denominator':int((r26.eq('S')&q31.eq('C')).sum())}
]).to_csv(OUT/'preference_magnitude_summary.csv',index=False)
T=OUT/'paper_tables';T.mkdir(exist_ok=True)
pd.DataFrame(rating).to_csv(T/'table_I_ratings.csv',index=False)
pd.DataFrame(comparisons).to_csv(T/'table_II_comparisons.csv',index=False)
pd.DataFrame([{'item':'Q32','Yes':int(D.Q32.eq(2).sum()),'No':int(D.Q32.eq(1).sum())}]).to_csv(T/'table_II_Q32.csv',index=False)
pd.crosstab(r26,q31).reindex(index=['S','Equal','C'],columns=['S','C'],fill_value=0).to_csv(T/'table_III_A_preference.csv')
pd.crosstab(b.rename('Q26_agrees'),a.rename('Q28_agrees')).reindex(index=[True,False],columns=[True,False],fill_value=0).to_csv(T/'table_III_B_agreement.csv')
rows=[]
for i in [3,20,21]:
    table=pd.crosstab(direction(i),q29).reindex(index=['S','Equal','C'],columns=['S','C'],fill_value=0)
    rows.append(dict(item=f'Q{i}',Q29_S_rating_S=int(table.loc['S','S']),Q29_S_rating_tie=int(table.loc['Equal','S']),Q29_S_rating_C=int(table.loc['C','S']),Q29_C_rating_S=int(table.loc['S','C']),Q29_C_rating_tie=int(table.loc['Equal','C']),Q29_C_rating_C=int(table.loc['C','C']),C_rating_S_choice=int(table.loc['C','S'])))
pd.DataFrame(rows).to_csv(T/'table_III_C_effort.csv',index=False)
panel_d=[]
for i in [18,19]:
    tab=pd.crosstab(direction(i),direction(16)).reindex(index=['S','Equal','C'],columns=['S','Equal','C'],fill_value=0)
    row=tab.loc['C']
    panel_d.append(dict(item=f'Q{i}',Q16_S=int(row['S']),Q16_tie=int(row['Equal']),Q16_C=int(row['C']),total=int(row.sum())))
pd.DataFrame(panel_d).to_csv(T/'table_III_D_autonomy.csv',index=False)

# Fixed design values are sourced from the distributed task cards, not estimated from pilot outcomes.
import json,re
materials=json.loads((ROOT/'07_Experimental_System/app/materials.json').read_text(encoding='utf-8'))
fixed={}
for task,m in materials.items():
    if task not in ('A','B'):continue
    facts=dict(m['facts']); attendance,groups,size=map(int,re.findall(r'\d+',facts['Attendance and groups']))
    budget=int(re.sub(r'[^0-9]','',facts['Budget ceiling']))
    duration=int(re.search(r'(\d+) minutes',next(x for x in m['requirements'] if 'duration' in x.lower())).group(1))
    fixed[task]={'planned_attendees':attendance,'groups':groups,'group_size':size,'budget_limit_CNY':budget,'duration_limit_min':duration,'mandatory_requirements':len(m['requirements'])}
    for label in pilot_measures:fixed[task]['pilot_'+label+'_mean']=float(pilot_summary.loc[(pilot_summary.task==task)&(pilot_summary.measure==label),'mean'].iloc[0])
pd.DataFrame(fixed).rename_axis('characteristic').to_csv(T/'figure_1_II_task_and_pilot.csv')
# Validate response identities and consensus information-unit aggregation.
R=pd.read_csv(ROOT/'05_System_Audit/Responses_English.csv');M=pd.read_csv(ROOT/'05_System_Audit/generation_metadata.csv');U=pd.read_csv(ROOT/'05_System_Audit/consensus_information_units.csv');H=pd.read_csv(ROOT/'05_System_Audit/source_output_hashes.csv')
keys=['response_id','case_id','task','condition','repetition']
assert len(R)==96 and R.response_id.is_unique and set(R.response_id)==set(M.response_id)==set(H.response_id)==set(A.response_id)
assert R.groupby(['case_id','condition']).size().eq(3).all() and R.case_id.nunique()==16
assert M.response_id.is_unique and H.response_id.is_unique
assert not A.duplicated(['response_id','metric']).any()
assert not U.duplicated(['response_id','unit_id']).any() and U.consensus_score.isin([0,1]).all()
unit=U.groupby('response_id').consensus_score.mean(); info=A.loc[A.metric.eq('information_completeness')].set_index('response_id').value.dropna()
assert set(unit.index)==set(info.index) and np.allclose(unit.sort_index(),info.sort_index())
print('Validated preference magnitude, manuscript table panels and audit response/unit identities.')

# Figure 1(II): four system-validation metrics, case-level estimates.
figure_metrics=['directness','interpersonal_acknowledgment','factual_accuracy','information_completeness']
audit_figure=pd.read_csv(OUT/'audit_case_statistics.csv').set_index('metric').loc[figure_metrics].reset_index()
audit_figure.to_csv(T/'figure_1_II_system_validation.csv',index=False)
