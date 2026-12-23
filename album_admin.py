"""Owner-committed member album edits, applied only at site build time.

Public page is a request composer. It has no secret and no write endpoint.
GitHub owner commits a request, and build validates revision, IDs and capacities.
Photo originals are never deleted by this module.
"""
from pathlib import Path
import copy, hashlib, json, re
from uye_archive import sections, read_selection

CAPACITY = 100
REQUEST_RE = re.compile(r"edit-[0-9]{13}-[a-f0-9]{16}\.json")
def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def local_photo_id(src):
    return -int(hashlib.sha256(src.encode()).hexdigest()[:10],16)-1

def today_rows(data):
    path=data/"fotograflar.json"
    photos=json.loads(path.read_text())["photos"] if path.is_file() else []
    return {local_photo_id(x["src"]):[local_photo_id(x["src"]),x["src"],x["src"],x["w"],x["h"]," · ".join(str(x.get(k,"")) for k in ("title","place","note","by") if x.get(k))] for x in photos}

def snapshot(data, archive):
    # Freeze original numbering; no mutation to uye-arsivi.json.
    _,_,hidden=read_selection(data,archive)
    today=today_rows(data)
    albums=[{"id":n,"group":g,"name":f"Albüm {n:02d}","ids":[r[0] for r in rs if r[0] not in hidden]} for g,n,rs in sections(archive)]
    albums.append({"id":0,"group":"Günümüz","name":"Bugünün Acıpayam’ı","kind":"today","ids":list(today)})
    return {"version":1,"sourceIds":sorted([r[0] for rs in archive.values() for r in rs]+list(today)),"albums":albums}


def get_state(data, archive):
    path = data / "uye-album-duzeni.json"
    initial = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else snapshot(data,archive)
    albums=copy.deepcopy(initial["albums"])
    source = {row[0]:row for rows in archive.values() for row in rows}
    source.update(today_rows(data))
    # Remove disappeared source rows, but reserve previous identifiers.
    for a in albums:a["ids"]=[i for i in a["ids"] if i in source]
    _,_,legacy_hidden = read_selection(data,archive)
    revision = digest(initial)
    assigned=set(initial["sourceIds"])
    newer=[i for i in source if i>0 and i not in assigned and i not in legacy_hidden]
    future_today=[i for i in source if i<0 and i not in assigned]
    if future_today:
        a=next(x for x in albums if x["id"]==0)
        a["ids"]+=future_today
    if newer:
        # Fixed high range, no collision with the initial catalog or normal IDs.
        # New future imports form separate albums; their source IDs remain usable.
        for k in range(0,len(newer),CAPACITY):
            nid=100000+k//CAPACITY
            albums.append({"id":nid,"group":"Yeni","name":f"Yeni albüm {k//CAPACITY+1}","ids":newer[k:k+CAPACITY]})
    rejected=[]
    requests=data/"album-yonetimi-istekleri"
    pending={}
    for p in sorted(requests.glob("edit-*.json")):
        if not REQUEST_RE.fullmatch(p.name) or p.stat().st_size > 256000:continue
        try:
            body=json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(body,dict) or set(body)!={"version","base","ops"} or type(body["version"])!=int or body["version"]!=1 or not isinstance(body["base"],str):
                raise ValueError("Geçersiz istek.")
            pending[p.name]=body
        except (ValueError,TypeError,AttributeError):
            rejected.append(p.name)
    # Follow the revision chain, independent of a client's wall-clock accuracy.
    while True:
        candidate=next((n for n,b in pending.items() if b["base"]==revision),None)
        if candidate is None:break
        body=pending.pop(candidate)
        try:
            albums=apply(albums,body["ops"],set(source),CAPACITY)
            revision=digest([revision,body])
        except (ValueError,KeyError,TypeError,AttributeError) as exc:
            rejected.append(candidate)
            print(f"Albüm yönetimi: {candidate} uygulanmadı ({exc})")
    rejected.extend(pending)
    hidden=set(source)-{i for a in albums for i in a["ids"]} | set(legacy_hidden)
    # Hide legacy requests after all replay, so historical operations stay valid.
    visible=[{**a,"ids":[i for i in a["ids"] if i not in hidden]} for a in albums]
    return visible,source,hidden,revision,rejected

def apply(albums, ops, valid, cap=100):
    if not isinstance(ops,list) or not ops or len(ops)>2000:raise ValueError("Geçersiz işlem listesi.")
    work=copy.deepcopy(albums)
    def album(n):
        if type(n)!=int:raise ValueError("Albüm numarası.")
        a=next((x for x in work if x["id"]==n),None)
        if a is None or a.get("deleted"):raise ValueError("Albüm bulunamadı.")
        return a
    def name(s):
        if not isinstance(s,str) or not 1<=len(s.strip())<=100 or any(ord(c)<32 for c in s):raise ValueError("Albüm adı geçersiz.")
        return s.strip()
    def ids(seq):
        if not isinstance(seq,list) or not seq or len(seq)!=len(set(seq)) or any(type(i)!=int or i not in valid for i in seq):raise ValueError("Fotoğraf numarası geçersiz.")
        present={i for a in work for i in a["ids"]}
        if not set(seq)<=present:raise ValueError("Fotoğraf artık bu katalogda yok.")
        return set(seq)
    for op in ops:
        if not isinstance(op,dict):raise ValueError("Geçersiz işlem")
        t=op.get("t")
        if t=="create" and set(op)=={"t","id","name"}:
            n=op["id"]
            if type(n)!=int or n <= max([a["id"] for a in work]+[0]) or n>999999:raise ValueError("Yeni albüm numarası geçersiz.")
            work.append({"id":n,"name":name(op["name"]),"group":"Düzenlenen albümler","ids":[]})
        elif t=="rename" and set(op)=={"t","id","name"}:
            album(op["id"])["name"]=name(op["name"])
        elif t=="delete" and set(op)=={"t","id"}:
            a=album(op["id"]); a["ids"]=[]; a["deleted"]=True
        elif t=="hide" and set(op)=={"t","ids"}:
            chosen=ids(op["ids"])
            for a in work:a["ids"]=[i for i in a["ids"] if i not in chosen]
        elif t=="move" and set(op)=={"t","to","ids"}:
            chosen=ids(op["ids"]); dest=album(op["to"])
            remaining=[i for i in dest["ids"] if i not in chosen]
            if any((i<0)!=(dest.get("kind")=="today") for i in chosen):raise ValueError("Ayrı arşiv türüne taşınamaz.")
            if len(remaining)+len(chosen)>cap:raise ValueError("Albüm en çok 100 fotoğraf içerebilir.")
            ordered=[i for a in work for i in a["ids"] if i in chosen]
            for a in work:a["ids"]=[i for i in a["ids"] if i not in chosen]
            dest["ids"]+=ordered
        elif t=="merge" and set(op)=={"t","from","to"}:
            source,dest=album(op["from"]),album(op["to"])
            if source is dest:raise ValueError("Aynı albüm.")
            if source.get("kind")!=dest.get("kind"):raise ValueError("Ayrı arşiv türleri birleştirilemez.")
            if len(dest["ids"])+len(source["ids"])>cap:raise ValueError("Birleşim en çok 100 fotoğraf içerebilir.")
            dest["ids"]+=source["ids"];source["ids"]=[];source["deleted"]=True
        else:raise ValueError("Bilinmeyen işlem.")
    if any(len(a["ids"])>cap for a in work):raise ValueError("Albüm kapasitesi aşıldı.")
    all_ids=[i for a in work for i in a["ids"]]
    if len(all_ids)!=len(set(all_ids)):raise ValueError("Mükerrer kayıt.")
    return work

def write_panel(out,data,archive):
    albums,source,hidden,revision,rejected=get_state(data,archive)
    dest=out/"album-yonetimi"
    dest.mkdir(exist_ok=True)
    # Only visible photo records; no unlisted records, no auth token.
    body={"revision":revision,"albums":albums,"pictures":{i:source[i] for a in albums for i in a["ids"]},"rejected":rejected}
    (dest/"veri.json").write_text(json.dumps(body,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
