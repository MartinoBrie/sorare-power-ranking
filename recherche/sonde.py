import urllib.request
u="https://assets.sorare.com/playerpicture/79696798-02f6-498d-a018-7e96e1d22ec5/picture/avatar-d3b24e3b5f5606fce395bceb16851a26.png"
def g(**h):
    r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"outil-perso-sorare/1",**h}),timeout=30);return r.read(),dict(r.headers)
a,ha=g()
for n,h in (("github.io",{"Referer":"https://martinobrie.github.io/"}),("sorare.com",{"Referer":"https://sorare.com/"}),("fetch-dest seul",{"Sec-Fetch-Site":"cross-site","Sec-Fetch-Dest":"image"})):
    b,hb=g(**h);print("==",n,len(b),b==a);print(b[:24],b[-60:]);print({k:v for k,v in hb.items() if k.lower() not in("date","x-amz-cf-id","x-amz-request-id","x-amz-id-2")})
    if b!=a:
        try: print("utf8 relu ->",b.decode("utf8").encode("latin1")[:16])
        except Exception as e: print("pas du texte",e)
