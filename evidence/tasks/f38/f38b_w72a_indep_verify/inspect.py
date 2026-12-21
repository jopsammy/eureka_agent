# -*- coding: utf-8 -*-
import json, os
p=r'D:\eureka_agent\test_reports\f38\f38b_w72a_indep_verify\indep_table.json'
d=json.load(open(p,encoding='utf-8'))
for tag,key in (('RAW','compare_vs_main_raw'),('CAPPED','compare_vs_main_capped')):
    c=d[key]
    print('==',tag,'oexp_ok=',c['oexp_within_0.5_all'],'sort_ok=',c['sort_match_all'])
    for L in ['100','1000','10000','100000','1000000','10000000']:
        row=[]
        for st in ['S-stride','S-DP','qhat-DP','oracle']:
            x=c['per_cell'][L][st]
            row.append(f"{st[:4]}:dE={x['d_O_exp']:+.3f},dCv={x['d_O_cvar']:+.3f},ok={int(x['oexp_ok'])}")
        print('  L=',L,'|',' ; '.join(row))
        print('     sort=',c['per_cell'][L]['_sort'])
print('== answers_raw', {k:d['answers_raw'][k] for k in ['N_star_O_exp','spearman','q_cov_ever_beats_struct','cvar_stable_favorable_flip','q_minus_oracle_Oexp_last_scale','q_at_oracle_last']})
print('== answers_capped', {k:d['answers_capped'][k] for k in ['N_star_O_exp','spearman','q_cov_ever_beats_struct','cvar_stable_favorable_flip','q_minus_oracle_Oexp_last_scale','q_at_oracle_last']})
print('== Nstar', d['N_star_compare'])
