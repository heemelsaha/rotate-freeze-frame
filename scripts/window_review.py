"""Phase 5. Private anonymous review with no model overlays or outcome frames."""

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from window_data import WORK, load
from window_draws import simulate
from window_sweep import observe

from rotate.screens.unthrown import estimate

FIELDS = ["gap", "return"] + [f"{role}_{q}" for role in "SABC" for q in ("pass", "shoot", "open")]
PACK = WORK / "review"
PAGE = """<!doctype html><meta charset=utf-8><title>Second Look | Independent review</title>
<style>body{font:17px system-ui;background:#f9f6ed;color:#172f36;max-width:900px;margin:auto}
canvas{background:#fff;width:100%;max-width:492px;display:block}
select,input,button{font:inherit;margin:.25rem}
label{display:inline-block}input[type=number]{width:4em}input[type=range]{width:65%}</style>
<h2>Independent review · <span id=count></span></h2>
<p>Orange attacks left. H has the ball. Use only the shown positions.
At the last frame, rate each receiver for a direct pass, time to shoot after a catch,
and overall catch-and-shoot availability. Use ? when unsure.
Across frames 0–15, did all direct catch-and-shoot options disappear?
Was anyone open at frame 15 after a gap? Use N for return if there was no gap.
Record the first empty frame if known.</p>
<canvas width=492 height=526 id=c></canvas>
<button id=play>Play at half speed</button>
<input type=range min=0 max=15 value=0 id=t><span id=stamp></span>
<div id=form></div>
<label>First empty frame <input type=number min=0 max=15 id=first></label><br>
<button id=prev>Previous</button><button id=next>Next</button>
<button id=save>Save answers</button> Resume <input type=file id=resume>
<script>
const clips=CLIPS, fields=FIELDS, answers={}, $=id=>document.getElementById(id);
let i=0,timer;
const ctx=$('c').getContext('2d');
function draw(){
let j=+$('t').value;$('stamp').textContent=j+' / 15';
ctx.clearRect(0,0,492,526);ctx.strokeStyle='#b8af9d';ctx.lineWidth=1.5;
ctx.strokeRect(16,16,460,494);ctx.strokeRect(16,183,190,160);
ctx.beginPath();ctx.arc(206,263,60,0,Math.PI*2);ctx.stroke();
ctx.beginPath();ctx.moveTo(16,46);ctx.lineTo(112,46);
ctx.arc(67,263,221.5,-Math.acos(45/221.5),Math.acos(45/221.5));
ctx.lineTo(16,480);ctx.stroke();
ctx.beginPath();ctx.arc(67,263,7,0,7);ctx.stroke();
clips[i].x[j].forEach(([a,b],k)=>{
let x=16+(a+46)*10,y=263+b*10;
ctx.fillStyle=k<5?'#bc4b15':'#195870';ctx.beginPath();ctx.arc(x,y,k===0?13:10,0,7);ctx.fill();
ctx.fillStyle='white';ctx.font='bold 13px Arial';ctx.textAlign='center';
ctx.fillText('HSABChsabc'[k],x,y+4)})}
function show(){
clearInterval(timer);let id=clips[i].id, a=answers[id]??={};
$('count').textContent=id+' of '+clips.length;$('form').replaceChildren();
fields.forEach((k,n)=>{if([2,5,8,11].includes(n)) $('form').append(document.createElement('br'));
let l=document.createElement('label');l.textContent=k.replace('_',' ');
let s=document.createElement('select');['','Y','N','?'].forEach(v=>s.add(new Option(v,v)));
s.value=a[k]||'';s.onchange=()=>a[k]=s.value;l.append(s);$('form').append(l)});
$('first').value=a.first??'';$('first').oninput=()=>a.first=$('first').value;
$('t').value=0;draw()}
$('t').oninput=draw;$('play').onclick=()=>{clearInterval(timer);$('t').value=0;draw();
timer=setInterval(()=>{$('t').value++;draw();if(+$('t').value===15)clearInterval(timer)},80)};
$('prev').onclick=()=>{if(i>0){i--;show()}};$('next').onclick=()=>{if(i<clips.length-1){i++;show()}};
$('save').onclick=()=>{let a=document.createElement('a');a.download='answers.json';
a.href=URL.createObjectURL(new Blob([JSON.stringify(answers)]));a.click()};
$('resume').onchange=async e=>{
Object.assign(answers,JSON.parse(await e.target.files[0].text()));show()};
show()</script>"""


def build():
    os.umask(0o077)
    PACK.mkdir(exist_ok=False)
    pool = []
    for r in load():
        a = observe(r)
        if a["state"] in ("restored", "empty", "continuous"):
            pool.append((r, a))
    rng = np.random.default_rng(20419)
    rng.shuffle(pool)
    selected = (
        pool[:150]
        + sorted(
            pool[150:],
            key=lambda pair: {"restored": 0, "empty": 1, "continuous": 2}[pair[1]["state"]],
        )[:50]
    )
    random = {r["key"] for r, _ in selected[:150]}
    rng.shuffle(selected)
    clips = []
    key = {}
    for i, (r, a) in enumerate(selected):
        name = f"P{i + 1:03}"
        s = a["start"]
        x = r["x"][s : s + 16].copy()
        if x[:, :, 0].mean() > 0:
            x[:, :, 0] *= -1
        clips.append(dict(id=name, x=x.tolist()))
        gap = np.flatnonzero(~a["live"][:16].any(1))
        e = estimate(r["x"][: s + 16])
        pred = dict(gap=bool(len(gap)), **{"return": a["state"] == "restored"})
        for j, k in enumerate("SABC"):
            pred[k + "_open"] = bool(a["live"][15, j])
            pred[k + "_pass"] = bool(e["score"][-1, j] > 0.5 and e["flight"][-1, j] > 0)
            pred[k + "_shoot"] = bool(e["margin"][-1, j] > 0 and e["gap"][-1, j] > 6)
        sims = (
            simulate(r["x"][: s + 16], r["err"][: s + 16], int(r["key"][:12], 16))
            if s <= 10
            else None
        )
        key[name] = dict(
            sample="random" if r["key"] in random else "challenge",
            first=int(gap[0]) if len(gap) else None,
            pred=pred,
            frequency=sims["receiver"][-1].tolist() if sims else None,
        )
    (PACK / "private-key.json").write_text(json.dumps(key))
    page = PAGE.replace("CLIPS", json.dumps(clips)).replace("FIELDS", json.dumps(FIELDS))
    (PACK / "review.html").write_text(page)
    (PACK / "blank.json").write_text(
        json.dumps({k: dict.fromkeys(FIELDS + ["first"], "") for k in key})
    )


def validate(key, answers):
    if set(answers) != set(key):
        raise ValueError("Incomplete or unexpected panel")
    for a in answers.values():
        if any(a.get(k) not in ("Y", "N", "?") for k in FIELDS):
            raise ValueError("Missing response")
        if a["gap"] == "N" and a["return"] != "N":
            raise ValueError("Inconsistent return")
        if a.get("first", "") != "" and (
            a["gap"] != "Y" or str(a["first"]) not in map(str, range(16))
        ):
            raise ValueError("Invalid first gap")


def agreement(pairs):
    n = len(pairs)
    if not n:
        return dict(n=0)
    a, b = np.array(pairs).T
    same = np.mean(a == b)
    chance = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    tp = int((a & b).sum())
    return dict(
        n=n,
        agreement=same,
        kappa=(same - chance) / (1 - chance) if chance < 1 else None,
        precision=tp / int(a.sum()) if a.any() else None,
        recall=tp / int(b.sum()) if b.any() else None,
        f1=2 * tp / int(a.sum() + b.sum()) if a.any() or b.any() else None,
    )


def report(key, a, b, adj=None):
    for answers in [a, b] + ([adj] if adj is not None else []):
        validate(key, answers)
    out = {}
    for group in ("random", "challenge"):
        ids = [i for i in key if key[i]["sample"] == group]
        result = {}
        for field in FIELDS:
            pairs = [
                (a[i][field] == "Y", b[i][field] == "Y")
                for i in ids
                if "?" not in (a[i][field], b[i][field])
            ]
            result[field] = dict(reviewers=agreement(pairs), uncertain=len(ids) - len(pairs))
            if adj is not None:
                result[field]["model"] = agreement(
                    [
                        (key[i]["pred"][field], adj[i][field] == "Y")
                        for i in ids
                        if adj[i][field] != "?"
                    ]
                )
        if adj is not None:
            errors = [
                abs(key[i]["first"] - int(adj[i]["first"])) * 40
                for i in ids
                if key[i]["first"] is not None and adj[i].get("first", "") != ""
            ]
            obs = [
                (key[i]["frequency"][j], int(adj[i][k + "_open"] == "Y"))
                for i in ids
                if key[i]["frequency"] is not None
                for j, k in enumerate("SABC")
                if adj[i][k + "_open"] != "?"
            ]
            result.update(
                timing_n=len(errors),
                mae_ms=np.mean(errors) if errors else None,
                calibrated_n=len(obs),
                brier=np.mean([(p - y) ** 2 for p, y in obs]) if obs else None,
                bins=[
                    [len(v), np.mean(v, axis=0).tolist()]
                    for j in range(5)
                    if (v := [o for o in obs if min(4, int(o[0] * 5)) == j])
                ],
            )
        out[group] = result
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--build", action="store_true")
    p.add_argument("--independent", action="store_true")
    p.add_argument("files", nargs="*", type=Path)
    args = p.parse_args()
    if args.build:
        return build()
    if not args.independent or len(args.files) not in (2, 3):
        p.error("Require independent, locked ratings and optional adjudication")
    raw = [f.read_bytes() for f in args.files]
    if len(set(raw)) != len(raw):
        raise ValueError("Duplicate ratings")
    print(
        json.dumps(
            dict(
                sha256=[hashlib.sha256(x).hexdigest() for x in raw],
                results=report(
                    json.loads((PACK / "private-key.json").read_text()),
                    *[json.loads(s) for s in raw],
                ),
            ),
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
