"""Decide where each file goes. Writes pipeline/plan.json: [{src,exam,cycle,role,name,action,reason}]"""
import csv,re,json,collections,os
M=[r for r in csv.DictReader(open('downloads/manifest.csv')) if r['path'] and os.path.exists('downloads/'+r['path'])]
POST={'13-2021':'Librarian-cum-Archive-Officer','04-2022':'Conservation-Officer','25-2022':'Assistant-Research-Officer','04-2023':'Inspector-of-Statistics','06-2023':'APDCL-Assistant-Manager','07-2023':'APDCL-Assistant-Manager-HR','08-2023':'APDCL-Junior-Manager','09-2023':'Research-Officer-RRSC','11-2023':'APGCL-Assistant-Manager','12-2023':'APGCL-Junior-Manager','13-2023':'AEGCL-Assistant-Manager','14-2023':'AEGCL-Junior-Manager','16-2023':'Urban-Technical-Officer','18-2023':'Senior-IPR-Officer','19-2023':'Junior-IPR-Officer','25-2023':'Cultural-Development-Officer','26-2023':'Forensic-Scientific-Officer','27-2023':'Chemical-Examiner','28-2023':'AE-PHE','29-2023':'JE-PHE','32-2023':'Inspector-of-Schools','33-2023':'CDPO','34-2023':'AE-PWD','01-2024':'Inspector-of-Factories','03-2024':'Law-Assistant','05-2024':'Tourism-Development-Officer','06-2024':'Veterinary-Officer','07-2024':'Computer-Operator','08-2024':'Motor-Vehicle-Inspector','09-2024':'Research-Assistant-Economic-Affairs','10-2024':'JE-PWD-Mechanical','12-2024':'AEGCL-Assistant-Accounts-Officer','13-2024':'APDCL-Assistant-Accounts-Officer','17-2024':'Enforcement-Inspector','19-2024':'Stenographer','24-2024':'Junior-Administrative-Assistant','01-2025':'Forensic-Scientific-Officer','02-2025':'Assistant-Architect','03-2025':'Inspector-of-Statistics','05-2025':'JE-PWD-Civil','06-2025':'Assistant-Director-Cottage-Industries','07-2025':'Inspector-of-Schools','09-2025':'Agricultural-Development-Officer','10-2025':'Inspector-of-Legal-Metrology','11-2025':'Junior-Development-Officer','13-2025':'AE-WRD-Civil','14-2025':'JE-WRD-Civil','15-2025':'AE-WRD-Mechanical','17-2025':'JE-Fishery','18-2025':'JE-WRD-Mechanical','19-2025':'Functional-Manager','22-2025':'Forest-Ranger','25-2025':'Soil-Conservation-Ranger','26-2025':'JE-Soil-Conservation','27-2025':'JE-PHE','28-2025':'Research-Assistant-Finance','29-2025':'Urban-Technical-Officer','30-2025':'APSC-Grade-IV','31-2025':'AE-PHE','34-2025':'District-Museum-Officer','02-2026':'Home-Guards-Class-I','03-2026':'JE-PWD-Electrical'}
ENG=re.compile(r'(?i)JE_PHE_(Chem|Elec|Mech)|engg|enginee|civil(?!_serv)|mecha|mech_|elect|_ee_|_me_|_ce_|_it_|instru(?!.*_so_)|auto_|archite|^EE_|^ME_|^CE_|^IT_|comp.*eng')
GS=re.compile(r'(?i)(^|[_-])(gs|gk|general|gstu|gscience)(?=[&_\-. ]|$)|general_?(studies|knowledge|english)|_GS|GK')
KEEP={ # non-APSC-Other: path -> (exam,cycle,name)
'Assam-Police-Constable/2020/source/Set1-SeriesA.pdf':0,'Assam-Police-Constable/2020/source/Set2-SeriesA.pdf':0,'Assam-Police-SI/2019/source/SI-2019.pdf':0,'Assam-Police-SI/2020/source/SI-2020-11-22_memory-based.pdf':0,
'Assam-Police-Commando-Constable/2019/source/Q1_morning_SetA_official.pdf':'Paper-I','Assam-Police-Commando-Constable/undated/source/Assam-Police-Commando-Constable-Set-A-Series-2-PYP.pdf':('Assam-Police-Commando-Constable','2019','Paper-II'),
'TET/2012/source/freshersnow-2012.pdf':'Paper-unverified','TET/2019/source/Paper-I_SetE_official.pdf':'Paper-I','TET/2019/source/TET-2019-TEST-BOOKLET-Paper-2-Set-L-1.pdf':'Paper-II','TET/2021/source/Paper-I_SetA_official.pdf':'Paper-I','TET/2021/source/Paper-II_SetA_official.pdf':'Paper-II','TET/2023/source/Assam-TET-2023-Question-Paper-I-SET-A.pdf':'Paper-I','TET/2023/source/Assam-TET-2023-Question-Paper-II-SET-A.pdf':'Paper-II','TET/2026/source/Special-Paper-I-SetA.pdf':'Special-Paper-I','TET/2026/source/Special-Paper-II-SetA.pdf':'Special-Paper-II',
'TET-cum-Recruitment/2025/source/Paper-I_2025-01-19.pdf':'Paper-I','TET-cum-Recruitment/2025/source/Paper-II_2025-01-19.pdf':'Paper-II','TET-cum-Recruitment/2024/source/BTR-Graduate-Teacher_2024-11-24.pdf':'BTR-Graduate-Teacher','HS-TET/2021/source/Paper-II-OptionC_SetA_official.pdf':'Paper-II-OptionC',
'DHS-Grade-III/2021/source/DHS-GrIII_2021-01-03.pdf':'Paper','DHS-Grade-III/2022/source/DHS-GrIII-Technical_2022-05-29.pdf':'Technical','PNRD/2020/source/PNRD_2020-08-28.pdf':'Paper','PNRD/2020/source/PNRD_2020-08-28_English.pdf':'Paper-English','Secretariat-JAA/2018/source/SAD-JAA_2018-01-28.pdf':'Paper','Forest-Guard/2021/source/Forest-Guard_2021-09-19.pdf':'Paper',
'APDCL-AAO/undated/source/AAO-1-series-A.pdf':('APDCL-AAO','2016','Paper-I'),'APDCL-AAO/undated/source/AAO-2-series-A.pdf':('APDCL-AAO','2016','Paper-II')}
for y in (2018,2019,2020,2022,2023): KEEP[{2018:'Dibrugarh-University-BEd-CET/2018/source/DU-BEd-CET_2018-06-24.pdf',2019:'Dibrugarh-University-BEd-CET/2019/source/DU-BEd-CET_2019-06-30.pdf',2020:'Dibrugarh-University-BEd-CET/2020/source/DU-BEd-CET_2020-11-24.pdf',2022:'Dibrugarh-University-BEd-CET/2022/source/DU-BEd-CET_2022-08.pdf',2023:'Dibrugarh-University-BEd-CET/2023/source/DU-BEd-CET_2023-07.pdf'}[y]]='Paper'
for d in ('2012-04-22','2014-04-06','2018-07-15','2023-10-01'): KEEP[f'Gauhati-High-Court-JAA/{d[:4]}/source/GHC-JAA_{d}.pdf']='Paper'
out=[]
def add(p,e,c,role,name,act,why=''): out.append(dict(src='downloads/'+p,exam=e,cycle=c,role=role,name=name,action=act,reason=why))
seen=set()
for r in M:
    p=r['path']; b=os.path.basename(p); s=p.split('/')
    if p in seen: continue
    seen.add(p); key='answer_keys' in p
    T=lambda why:add(p,'','','','','trash',why)
    if p.startswith('_truncated') and b=='Paper-II-OptionB_SetA_official.pdf': add(p,'HS-TET','2021','partial','Paper-II-OptionB_INCOMPLETE.pdf','keep'); continue
    if p.startswith('_'): T('set aside: '+s[0][1:]); continue
    if r['status'].startswith('dup'): T('exact duplicate'); continue
    if s[0]=='APSC-Other':
        a=re.match(r'\d\d-\d{4}',s[2]); a=a and a[0]
        if a in('16-2024','35-2025'): T('departmental promotion exam'); continue
        if a not in POST: T('key only, no paper' if key else 'engineering paper'); continue
        gs=bool(GS.search(b)); b0=b; en=bool(ENG.search(re.sub(r'(?i)(general|gen|gs|ge).{0,3}eng(lish)?','',b.replace('Civil_Serv',''))))
        if en and not (gs and not re.search(r'(?i)engg_ga|ce_01|GS&(CE|EI)|Elect_?Engg',b)):
            T('engineering subject'); continue
        if re.search(r'(?i)notif|corrig|corri_',b) and not re.search(r'(?i)JAA_Ans|Notif_Ans_keys_GS_Steno|Notif_Anskey_GS_El',b) and key: T('notice, not a key'); continue
        e=POST[a]; e=e if e.startswith('APSC') else 'APSC-'+e
        add(p,e,a[-4:],'answer_keys' if key else 'papers',b,'keep')
    elif s[0]=='APSC-CCE-Prelims':
        if not key: add(p,s[0],s[1],'papers',b,'keep')
        elif s[1]=='2015': add(p,s[0],s[1],'answer_keys',b,'keep') if re.search(r'(?i)GS_[A-D]\.',b) else T('optional-subject key, no paper')
        elif re.search(r'(?i)notif',b) and 'FAns' not in b: T('notice, not a key')
        elif s[1]=='2016' and re.search(r'(?i)(AGRI|ANTH|BOT)',b): T('optional-subject key, no paper')
        else: add(p,s[0],s[1],'answer_keys',b,'keep')
    elif s[0]=='APSC-CCE-Mains': add(p,s[0],s[1],'papers',b,'keep')
    elif s[0]=='Gauhati-University-BEd-CET': add(p,s[0],s[1],'data' if b.endswith('.json') else 'papers',b,'keep')
    elif p in KEEP:
        k=KEEP[p]; e,c,n=(k if isinstance(k,tuple) else (s[0],s[1],k or b[:-4])); add(p,e,c,'papers',n+'.pdf','keep')
    elif key and s[0]=='TET' and s[1]=='2026': add(p,'TET','2026','answer_keys',b,'keep')
    else: T('other set of a kept paper' if re.search(r'(?i)set|series|official|collegedekho|freshersnow|drive_|adda|careerpower',b) else 'not needed')
for f in sorted(os.listdir('downloads')):
    if os.path.isfile('downloads/'+f) and f not in('manifest.csv','manual-downloads.md'): add(f,'','','','','trash','your manual download; copy kept or in repo')
json.dump(out,open('pipeline/plan.json','w'),indent=0)
c=collections.Counter((o['action'],o['role'] or o['reason']) for o in out); [print(v,k) for k,v in c.most_common()]
u=collections.Counter((o['exam'],o['cycle'],o['role'],o['name']) for o in out if o['action']=='keep'); print('collisions',[k for k,v in u.items() if v>1][:6]); miss=[k for k in KEEP if k not in seen]; print('missing keeps',miss)
print('kept APSC papers:',sorted(os.path.basename(o['src'])[:34] for o in out if o['action']=='keep' and o['role']=='papers' and o['exam'].startswith('APSC-') and 'CCE' not in o['exam']))
