import urllib.request, re
r = urllib.request.Request("https://www.fantasyfootballpundit.com/fantasy-premier-league-team-news/", headers={"User-Agent": "sorare-power-ranking (outil perso, 4 lectures par jour ; github.com/MartinoBrie/sorare-power-ranking)"})
x = urllib.request.urlopen(r, timeout=60); h = x.read().decode(); print(x.status, len(h))
h2 = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", "", h, flags=re.S)
h2 = re.sub(r' (class|style)="[^"]*"', "", h2)
i = h2.find("Bournemouth Predicted Lineup"); print(h2[i-200:i+3500].replace("\n", " "))
i = h2.find("Alex Scott", i); print("SCOTT", h2[i-300:i+700].replace("\n", " "))
print("SECTIONS", re.findall(r"<h2[^>]*>(.*?)</h2>", h2, re.S)[:30])
