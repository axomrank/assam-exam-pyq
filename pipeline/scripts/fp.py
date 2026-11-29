import json,re,os,hashlib,collections,random,sys
B=str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; s=open(B+'_trash/pipeline/keys.py').read()
a=s.index('def lines('); b=s.index('SUB=['); code=s[a:b].replace("B+src","src").replace("{B}ocr-tools/cache","{B}_trash/ocr-tools/cache")
import pymupdf; g={'json':json,'re':re,'os':os,'hashlib':hashlib,'collections':collections,'pymupdf':pymupdf,'B':B}; exec(code,g); parse=g['parse']
T={'APSC-CCE-Prelims/2020/GS-I':'2020_GS_I_','APSC-CCE-Prelims/2020/GS-II':'2020_GS_II_','APSC-CCE-Prelims/2022/GS-II':'2022_GS_II.','APSC-Forensic-Scientific-Officer/2025/Sci-Offic-Bio-GS-Directorate-01-2025':'Dir_01_2025_Bio','APSC-Forensic-Scientific-Officer/2025/Sci-Offic-Toxi-GS-Directr-01-2025':'Toxicology','APSC-Forensic-Scientific-Officer/2025/Sci-Offic-Inst-GS-RegionalLab-01-2025':'Instrumnt','APSC-Forensic-Scientific-Officer/2025/Sci-Offic-Drugs-Narco-GS-Directr-01-2025':'Directorate_01_2025','APSC-Inspector-of-Schools/2025/Inspt-of-Schools-GS-07-2025':'Insp','APSC-Research-Assistant-Finance/2025/RA-Finance-Budget-Question-Paper-28-2025':'RA_','APSC-Soil-Conservation-Ranger/2025/25-2025-SCR-QP-GK':'GK_Ans','APSC-Urban-Technical-Officer/2025/UTO-GS-General-Eng-Question-Paper-29-2025':'GS_GE','APSC-AEGCL-Assistant-Accounts-Officer/2024/Paper-II-Part-II-Mathematics-AAO-AEGCL':'Mathematics','APSC-APDCL-Assistant-Manager-HR/2023/Asst-Mana-HR-GS-APDCL-07-2023':'AKey','APSC-CCE-Prelims/2015/GS':'GS_','APSC-District-Museum-Officer/2025/DMO-GS-Question-Paper-34-2025':'Museum'}
out={}
for k,v in T.items():
    e,c,p=k.split('/'); d=f'{B}dataset/exams/{e}/{c}/answer_keys/'; S={}
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if v in f:
            for x,y in parse(d+f,f).items():
                S.setdefault(x,{}).update(y)
    out[k]=S
json.dump(out,open(B+"pipeline/fp_keys.json","w"))
random.seed(4)
for k in T:
    e,c,p=k.split('/'); Q=json.load(open(f'{B}dataset/exams/{e}/{c}/questions/{p}.json')); Q=[q for q in Q if len(q['options'])==4 and all(q['options'].values()) and 18<len(q['question'])<120 and max(map(len,q['options'].values()))<34 and not set(q['flags'])-{'layout'}]
    print('##',k[5:40],{a:len(b) for a,b in out[k].items()})
    for q in sorted(random.sample(Q,min(int(sys.argv[1]),len(Q))),key=lambda q:q['q_no']): print(q['q_no'],re.sub(r'\s+',' ',q['question'])[:115],'|',' / '.join(q['options'].values()))
