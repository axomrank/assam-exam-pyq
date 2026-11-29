import json,re,sys
B=str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; K=json.load(open(B+'pipeline/fp_keys.json'))
M={'2022/GS-II':'20C 23D 38B 53D 62A 78D','Bio-GS-Dir':'16B 38C 42C 48C 49B 60C 83B 87C','Toxi':'18B 26D 29C 32D 96A','Drugs':'16D 29A 36C 38C 61B 64B 86B 98D','RA-Fin':'14B 30D 33D 55B 58B 70D 73C 75C','SCR-QP-GK':'27D 40B 46A 47D 59A 62A 72A','UTO':'20B 31B 44A 48C 55A 63D 75C 88C','Mathematics-AAO':'29C 35B 39A 41B','HR-GS':'29C 35D 42B 49B 51C 61C 87D 91C','2015/GS':'18B 33D 34C 60B 62D 80C','DMO':'8B 15C 33A 47C 51A 63A 70C'}
M.update(json.load(open(sys.argv[1])) if len(sys.argv)>1 else {})
for m,a in M.items():
    k=next(x for x in K if m in x); A={int(x[:-1]):x[-1] for x in a.split()}
    print(m,len(A),{s:f"{sum(v.get(str(n))==l for n,l in A.items())}/{sum(str(n) in v for n in A)}" for s,v in K[k].items()})
