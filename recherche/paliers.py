import os,json,sys;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,t,**v):
    try:r=api(t,**v);print("RES",n,json.dumps(r,ensure_ascii=False)[:3500],flush=True);return r
    except Exception as e:print("RES",n,"ERREUR",str(e)[:500],flush=True)
U=lambda n,x:q(n,"query($s:String!){user(slug:$s){%s}}"%x,s="martinobrie")
for f in("board{steps{level target}}","currentStep{level target}","steps{level target}","liveStep{level target}","step{level target}","setBoard{steps{level target}}","squadBoard{steps{level target}}"):
    U("squad."+f[:14],"squad(sport:NBA){%s}"%f)
for f in("squadBoard(sport:NBA){steps{level target}}","boards(sport:NBA,mode:SQUAD,engaged:true){title steps{level target}}","boards(sport:NBA,mode:SQUAD,rarities:[common]){title steps{level target}}","setBoard(sport:NBA,mode:SQUAD){id steps{level target}}","setLiveTasksTrackStep(sport:NBA){__typename id}","setTasksTrack(sport:NBA){__typename}"):
    U(f[:40],f)
