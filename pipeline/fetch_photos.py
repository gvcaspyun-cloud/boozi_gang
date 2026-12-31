# usage: UNSPLASH_KEY=... python3 fetch_photos.py <workdir>
# news.json: {"date":..., "intro_q":"...", "scenes":[{..., "q":"english search query"}]}
# writes bg0 (intro) bg1..bgN (stories), by.json (photographer names)
import os,sys,json,urllib.request,urllib.parse
W=sys.argv[1];K=os.environ["UNSPLASH_KEY"];nj=json.load(open(f"{W}/news.json"))
H={"Authorization":"Client-ID "+K,"Accept-Version":"v1"}
def get(u,raw=False):
    r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read();return r if raw else json.loads(r)
import glob
# 사진가는 최근 7개 날짜, 사진 id는 전체 기록에서 피한다 (reels/*/by.json, ids.json)
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","reels")
recent=sorted(d for d in glob.glob(root+"/*/") if os.path.exists(d+"by.json") and os.path.basename(d.rstrip("/"))<nj.get("date","9999"))
avoid_by=set();avoid_id=set()
for d in recent[-7:]:
    avoid_by|=set(json.load(open(d+"by.json")).values())
for d in recent:  # 사진 id는 지난 전체 기록에서 제외
    if os.path.exists(d+"ids.json"):avoid_id|=set(json.load(open(d+"ids.json")).values())
used=set();by={};ids={};used_by=set()
# ONLY="3,8" 처럼 번호(0=인트로)를 주면 그 장면 사진만 다시 받는다(나머지는 기존 bgN.jpg·by.json·ids.json 유지). Unsplash 요청 한도 절약용
ONLY=set(int(x) for x in os.environ["ONLY"].split(",")) if os.environ.get("ONLY") else None
if ONLY:
    _b=json.load(open(f"{W}/by.json"));_i=json.load(open(f"{W}/ids.json"))
    for k in _b:
        if int(k) not in ONLY:by[int(k)]=_b[k];ids[int(k)]=_i[k];used.add(_i[k]);used_by.add(_b[k])
qs=[nj.get("intro_q","korea apartment complex sunrise")]+[s["q"] for s in nj["scenes"]]
for i,q in enumerate(qs):
    if ONLY and i not in ONLY:continue
    _t=lambda r:((r.get("alt_description") or "")+" "+(r.get("description") or "")).lower()
    bad=lambda r:((not any(k in q for k in("airport","airplane","aircraft")))and any(k in _t(r) for k in("airplane","aircraft","airport","jet ")))or((not any(k in q for k in("crypto","bitcoin","coin")))and any(k in _t(r) for k in("crypto","bitcoin","binance","ethereum","trading app")))or((not any(k in q for k in("road","traffic","highway","street","expressway","commuter","subway","car")))and any(k in _t(r) for k in("traffic","taxi","cars","car park")))or(("apartment" in q and not any(k in q for k in("village","rural","farm","mountain","countryside")))and any(k in _t(r) for k in("small town","village","farm","countryside","rural")))or((not any(k in q for k in("calendar","planner","diary")))and any(k in _t(r) for k in("calendar","planner","diary","agenda")))or((not any(k in q for k in("palace","hanok","temple","gwanghwamun","gyeongbok","traditional")))and any(k in _t(r) for k in("palace","hanok","temple","pagoda","traditional korean","tiled roof")))or((not any(k in q for k in("chandelier","ballroom","banquet","wedding","restaurant","hotel")))and any(k in _t(r) for k in("chandelier","ballroom","banquet","wedding","restaurant")))  # 비행기·암호화폐 화면·시골 마을·달력 사진 제외  # 도로 뉴스에 비행기 사진이 섞이는 것 방지
    ok=lambda r:not bad(r) and r["id"] not in used and r["id"] not in avoid_id and r["user"]["name"] not in avoid_by and r["user"]["name"] not in used_by
    pick=None;w=q.split()
    for qq in [q]+[" ".join(w[:n]) for n in range(len(w)-1,1,-1)]:  # 결과 없으면 단어를 줄여 재시도
        res=get("https://api.unsplash.com/search/photos?"+urllib.parse.urlencode(dict(query=qq,orientation="portrait",content_filter="high",per_page=30)))["results"]
        pick=next((r for r in res if ok(r)),None)
        if pick:break
    if not pick:  # 마지막 폴백: 최근 사진가 제외만 풀고(사진 id·오늘 사진가 중복은 계속 금지) 다시 찾는다
        for qq in [q]+[" ".join(w[:n]) for n in range(len(w)-1,1,-1)]:
            res=get("https://api.unsplash.com/search/photos?"+urllib.parse.urlencode(dict(query=qq,orientation="portrait",content_filter="high",per_page=30)))["results"]
            pick=next((r for r in res if not bad(r) and r["id"] not in used and r["id"] not in avoid_id and r["user"]["name"] not in used_by),None)
            if pick:break
    if not pick: raise SystemExit(f"no photo for {q}")
    used.add(pick["id"]);by[i]=pick["user"]["name"];ids[i]=pick["id"];used_by.add(by[i])
    open(f"{W}/bg{i}.jpg","wb").write(get(pick["urls"]["raw"]+"&w=1400&h=2000&fit=crop&q=85&fm=jpg",True))
    try:get(pick["links"]["download_location"])
    except Exception:pass
by=dict(sorted(by.items()));ids=dict(sorted(ids.items()))
json.dump(by,open(f"{W}/by.json","w"),ensure_ascii=False);json.dump(ids,open(f"{W}/ids.json","w"));print(by)
