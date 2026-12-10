"""Offline, opt-in human difficulty pilot. Never reads browser data or uploads it.
Run: python chesslab/research/calibration.py private-attempts.csv --output private-report.json
"""
import argparse, collections, csv, json, math, random, statistics
from pathlib import Path
FIELDS=("participant","course","item","level","objective","skill_band","policy","metric","first_exposure","status","phase_outcome","formal_success","formal_perfect","decision_ms")
LEVELS=("foundation","intermediate","advanced","expert","master")
BANDS=("unrated","under1200","1200-1599","1600-1999","2000plus","unknown")
def check(condition,message):
    if not condition:raise ValueError(message)
def parse_bool(value,allow_blank=False):
    if allow_blank and value=="":return None
    check(value in ("0","1"),"Expected 0/1");return int(value)
def read_attempts(stream):
    reader=csv.DictReader(stream)
    check(reader.fieldnames is not None and set(reader.fieldnames)==set(FIELDS) and len(reader.fieldnames)==len(FIELDS),"Unexpected CSV schema")
    rows=[];excluded=0;seen=set();metadata={};bands={};versions=set()
    for n,x in enumerate(reader,2):
        try:
            check(None not in x and all(v is not None for v in x.values()),"Malformed row")
            x={k:v.strip() for k,v in x.items()}
            first=parse_bool(x["first_exposure"])
            if not first:excluded+=1;continue
            check(bool(x["participant"] and x["item"]),"Missing pseudonym or exercise ID")
            check(x["course"] in ("kpk","kpkp"),"Invalid course")
            check(x["level"] in LEVELS and x["objective"] in ("win","draw"),"Invalid level or objective")
            check(x["skill_band"] in BANDS,"Invalid skill band")
            check(x["policy"].isdigit() and x["metric"].isdigit(),"Missing version")
            check(x["status"] in ("finished","abandoned"),"Invalid status")
            phase=x["phase_outcome"];check(phase in ("clean","error","incomplete"),"Invalid phase outcome")
            f=parse_bool(x["formal_success"],True);g=parse_bool(x["formal_perfect"],True)
            if x["status"]=="finished":
                check(f is not None and g is not None and phase!="incomplete","Incomplete finished record")
                check(g<=f and (not g or phase=="clean"),"Contradictory perfect result")
            else:check(f is None and g is None,"Abandoned game has formal result")
            ms=None if x["decision_ms"]=="" else int(x["decision_ms"])
            check(ms is None or ms>=0,"Negative decision time")
            k=(x["participant"],x["course"],x["item"]);check(k not in seen,"Duplicate first exposure");seen.add(k)
            i=(x["course"],x["item"]);meta=(x["level"],x["objective"],x["policy"],x["metric"])
            check(i not in metadata or metadata[i]==meta,"Inconsistent item metadata");metadata[i]=meta
            p=x["participant"];band=x["skill_band"]
            check(p not in bands or bands[p]==band,"Participant changes skill band within pilot");bands[p]=band
            versions.add((x["policy"],x["metric"]))
            rows.append(dict(x,phase=None if phase=="incomplete" else int(phase=="clean"),formal_success=f,formal_perfect=g,decision_ms=ms))
        except (ValueError,TypeError) as e:raise ValueError(f"CSV row {n}: {e}") from e
    check(len(versions)<=1,"Do not pool different policy/metric versions")
    return rows,excluded
def wilson(k,n):
    if not n:return None
    z=1.959963984540054;p=k/n;den=1+z*z/n;mid=(p+z*z/(2*n))/den
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,mid-half),min(1,mid+half)]
def mean(xs):
    return statistics.fmean(xs) if xs else None
def percentile(sorted_x,p):
    i=(len(sorted_x)-1)*p;j=math.floor(i);t=i-j
    return sorted_x[j]*(1-t)+sorted_x[min(j+1,len(sorted_x)-1)]*t
def bootstrap(xs,reps=2000):
    if len(xs)<2:return None
    rng=random.Random(20261210)
    draws=sorted(statistics.fmean(rng.choices(xs,k=len(xs))) for _ in range(reps))
    return [percentile(draws,.025),percentile(draws,.975)]
def groups(rows,keys):
    out=collections.defaultdict(list)
    for x in rows:out[tuple(x[k] for k in keys)].append(x)
    return sorted(out.items())
def describe(rows):
    n=len(rows);known=[r["phase"] for r in rows if r["phase"] is not None];k=sum(known)
    times=[r["decision_ms"] for r in rows if r["decision_ms"] is not None]
    complete=[r for r in rows if r["status"]=="finished"]
    return dict(firstExposures=n,knownPawnPhase=len(known),clean=k,incomplete=n-len(known),
        abandoned=n-len(complete),completeCase=mean(known),missingAsFailure=k/n if n else None,
        missingAsSuccess=(k+n-len(known))/n if n else None,
        formalSuccess=mean([r["formal_success"] for r in complete]),
        formalPerfect=mean([r["formal_perfect"] for r in complete]),
        medianMeasuredDecisionMs=statistics.median(times) if times else None,measuredTimes=len(times))
def participant_means(rows,missing=None):
    d=collections.defaultdict(list)
    for r in rows:
        v=r["phase"] if r["phase"] is not None else missing
        if v is not None:d[r["participant"]].append(v)
    return {p:statistics.fmean(v) for p,v in sorted(d.items())}
def paired(expert,master,missing=None):
    a=participant_means(expert,missing);b=participant_means(master,missing);p=sorted(a.keys()&b.keys())
    diffs=[a[x]-b[x] for x in p]
    return dict(participants=len(p),expertMinusMaster=mean(diffs),participantBootstrap95=bootstrap(diffs))
def analyze(rows,excluded):
    items=[];levels=[];contrasts=[]
    for key,rs in groups(rows,("course","objective","skill_band","item","level")):
        d=describe(rs);items.append(dict(zip(("course","objective","skillBand","item","level"),key),
             **d,wilson95=wilson(d["clean"],d["knownPawnPhase"]),pilotMinimumMet=d["knownPawnPhase"]>=10))
    for key,rs in groups(rows,("course","objective","skill_band","level")):
        p=list(participant_means(rs).values())
        levels.append(dict(zip(("course","objective","skillBand","level"),key),
            **describe(rs),participants=len({r["participant"] for r in rs}),participantsWithKnownPhase=len(p),
            equalParticipantClean=mean(p),participantBootstrap95=bootstrap(p)))
    for key,rs in groups(rows,("course","objective","skill_band")):
        e=[r for r in rs if r["level"]=="expert"];m=[r for r in rs if r["level"]=="master"]
        if not e or not m:continue
        p=paired(e,m)
        contrasts.append(dict(zip(("course","objective","skillBand"),key),completeCase=p,
            incompleteAsFailure=paired(e,m,0),incompleteAsSuccess=paired(e,m,1),
            pilotMinimumMet=p["participants"]>=20))
    return {"schema":1,"status":"no-human-data" if not rows else "exploratory-human-pilot",
        "policy":rows[0]["policy"] if rows else None,"metric":rows[0]["metric"] if rows else None,
        "participants":len({r["participant"] for r in rows}),"firstExposures":len(rows),
        "excludedRepeatExposures":excluded,"items":items,"levels":levels,"pairedExpertMaster":contrasts,
        "calibratedLabels":False,
        "interpretation":"Positive expert-minus-master means Masters had lower clean pawn-phase success in matched participants. No Elo inference or automatic label update; independent held-out human validation and pedagogical review required."}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("csv",type=Path);ap.add_argument("--output",type=Path,required=True);a=ap.parse_args()
    with a.csv.open(newline="",encoding="utf-8") as f:rows,excluded=read_attempts(f)
    result=analyze(rows,excluded);a.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("status","participants","firstExposures","excludedRepeatExposures","calibratedLabels")}))
if __name__=="__main__":main()
