import sys,os,json;sys.path.insert(0,".")
import sorare_collecte as S
api=S.Api(os.environ["SORARE_API_KEY"].strip())
def q(n,x):
    try:print("RES",n,json.dumps(api('{user(slug:"martinobrie"){%s}}'%x)["user"])[:420])
    except BaseException as e:print("RES non",n,str(e)[:330].replace("\n"," "))
L="nodes{__typename ... on TaskLineup{id aasmState cancelledAt step{target} taskAppearances{game{date statusTyped}}}}"
q("board NBA","setBoard(sport:NBA,mode:CAREER){__typename steps{level target state}}")
for r in("common","limited","rare","super_rare","unique"):q("career "+r,"boardsLineups(sport:NBA,mode:CAREER,rarity:%s,first:5){%s}"%(r,L))
q("sans rareté","boardsLineups(sport:NBA,mode:CAREER,first:5){%s}"%L);q("mode faux","boardsLineups(sport:NBA,mode:XX,rarity:common,first:5){%s}"%L);q("foot common","boardsLineups(sport:FOOTBALL,mode:CAREER,rarity:common,first:5){nodes{... on TaskLineup{aasmState cancelledAt}}}")
q("arguments","boardsLineups(zz:1){%s}"%L);q("boards","boards(sport:NBA,mode:CAREER,rarities:[common,limited]){__typename ... on CareerBoard{so5Competition{slug} steps{target state}}}")
