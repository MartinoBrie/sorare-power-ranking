import urllib.request
U=["https://assets.sorare.com/playerpicture/79696798-02f6-498d-a018-7e96e1d22ec5/picture/avatar-d3b24e3b5f5606fce395bceb16851a26.png","https://assets.sorare.com/card/1546ee75-0da2-41b5-949a-b89769b6fef9/picture/tinified-52e92caeee15ea96aba28c2e60cada59.png"]
for u in U:
    for n,h in (("sans",{}),("depuis le site",{"Referer":"https://martinobrie.github.io/","Sec-Fetch-Site":"cross-site","Sec-Fetch-Mode":"no-cors","Sec-Fetch-Dest":"image"}),("autre site",{"Referer":"https://example.com/"})):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"outil-perso-sorare/1",**h}),timeout=30);x=r.read();print(n,r.status,len(x),{k:v for k,v in r.headers.items() if k.lower() in("content-type","cross-origin-resource-policy","access-control-allow-origin","content-disposition","vary","server","x-content-type-options")})
        except Exception as e: print(n,repr(e),dict(getattr(e,"headers",{}) or {}))
