#!/usr/bin/env python3
"""build_errata.py — the page /errata/: every erratum in the archive on one page, with what each corrects.

At the operator's word (2026-12-15 10:27: "where do errata live? i think they probably need a dedicated collection on metadatapacket, as they are
coming to take over some of the function of the metadata packet"; 10:51 "create the errata collection at metadatapacket"; 10:52 "anything labelled
erratum gets included. and yes to the main catalogue in their own section"). Membership is derived: every catalog entry in the errata section,
which refresh_catalog.py fills with every deposit labelled erratum or errata. What each corrects is read from the archive's registry: the
deposits its record relates to as corrected, qualified, developed, superseded or extended, and any record named in its title. Nothing is typed by hand.

    python3 scripts/build_errata.py --archive /path/to/alexanarch
"""
import argparse, html, json, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]; PUB = ROOT / "public"; SITE = "https://www.metadatapacket.dev"; A = "https://www.alexanarch.org"
esc = lambda s: html.escape(s or "", quote=True)
REL = re.compile(r"correct|qualif|develop|supersed|extend|withdraw|erratum to|retract|re-?scop|amend", re.I)

PAGE = """<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"/><meta content="width=device-width,initial-scale=1" name="viewport"/>
<title>Errata — MPAI Catalog</title>
<link rel="canonical" href="{site}/errata/">
<meta content="Every erratum in the Crimson Hexagonal Archive, with what each corrects: {n} errata, the latest {latest}." name="description"/>
<script type="application/ld+json">{jsonld}</script>
<style>
:root{{--bg:#fafaf7;--fg:#1c1c1a;--dim:#6b6b66;--accent:#1a3a5c;--rule:#d9d9d0;--card:#fff}}
@media (prefers-color-scheme:dark){{:root{{--bg:#111214;--fg:#e4e2dc;--dim:#9a9a94;--accent:#8fb4d9;--rule:#2a2b2f;--card:#18191c}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:17px/1.6 Georgia,'Times New Roman',serif}}
.wrap{{max-width:820px;margin:0 auto;padding:28px 16px 48px}}a{{color:var(--accent)}}
.crumb{{font:12px/1.4 ui-monospace,Menlo,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--dim)}}
h1{{font-size:1.6em;margin:.5em 0 .2em}}.lede{{color:var(--dim);margin:0 0 1.4em}}
article{{border-top:1px solid var(--rule);padding:1em 0}}h2{{font-size:1.12em;margin:.2em 0 .3em}}h2 a{{text-decoration:none}}
.m{{font:12px/1.5 ui-monospace,Menlo,monospace;color:var(--dim);overflow-wrap:anywhere}}.d{{font-size:.93em;margin:.35em 0}}
.c{{font-size:.9em;margin:.3em 0 0}}.c b{{font:11px/1.4 ui-monospace,Menlo,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--dim);font-weight:normal}}
.sup{{color:#a0522d}}
.colophon{{font:11px/1.5 ui-monospace,Menlo,monospace;color:var(--dim);border-top:1px solid var(--rule);margin-top:2.5em;padding-top:.8em;overflow-wrap:anywhere}}
</style></head><body><div class="wrap">
<div class="crumb"><a href="/">metadatapacket.dev</a> · <a href="/packets/">every packet</a> · errata</div>
<h1>Errata</h1>
<p class="lede">{n} errata, newest first: every deposit in the Crimson Hexagonal Archive labelled erratum or errata. An erratum here is the form in which a programme states what it now knows that it did not know when it wrote, often as a primary genre of developmental thought rather than a correction alone; some are anticipatory, issued before the work they correct. Each links to its page in the catalog, with its full text, and to its canonical record. Under each are the records it corrects, qualifies or develops, as its record states them.</p>
{rows}
<div class="colophon">surface_id: metadatapacket.dev/errata · generator_version: scripts/build_errata.py (from public/catalog.json and the archive registry) · membership: every deposit labelled erratum or errata · {n} errata · latest {latest}</div>
</div></body></html>
"""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--archive", required=True); a = ap.parse_args()
    reg = {d["deposit_number"]: d for d in json.loads((pathlib.Path(a.archive) / "data/registry.json").read_text(encoding="utf-8"))["deposits"]}
    HEX = {str(d.get("hex") or "").zfill(4).upper(): n for n, d in reg.items()}
    cat = json.loads((PUB / "catalog.json").read_text(encoding="utf-8"))
    E = sorted([p for p in cat["packets"] if p.get("section") == "errata"], key=lambda p: (p.get("date") or "", p["deposit"]), reverse=True)
    rows = []
    for p in E:
        r = reg[p["deposit"]]
        allrel = [x if isinstance(x, dict) else {"deposit": int(x), "relation": "related"} for x in (r.get("related_deposits") or [])]
        rel = [x for x in allrel if REL.search(str(x.get("relation") or ""))] or [x for x in allrel if x.get("relation") == "related"][:4]
        named = {int(n) for n in re.findall(r"(?:#|[Dd]eposit #?)(\d{2,4})\b", p["title"])}
        named |= {HEX[h.upper()] for h in re.findall(r"AXN:([0-9A-Fa-f]{4})\b", p["title"]) if h.upper() in HEX}
        named -= {p["deposit"]}
        for n in sorted(named):
            if n in reg and all(x.get("deposit") != n for x in rel): rel.insert(0, {"deposit": n, "relation": "named in the title"})
        def lab(x):
            n = x.get("deposit"); t = " ".join(str((reg.get(n) or {}).get("title") or "").split())
            t = (t[:90].rsplit(" ", 1)[0] + "…") if len(t) > 90 else t
            return f'<a href="{A}/s/records/{n}/">#{n}</a> {esc(t)} <span class="m">({esc(str(x.get("relation") or ""))})</span>'
        corr = ('<p class="c"><b>Corrects or develops</b><br>' + "<br>".join(lab(x) for x in rel) + "</p>") if rel else ""
        sup = f' · <span class="sup">superseded by #{r["superseded_by_deposit_number"]}</span>' if r.get("superseded_by_deposit_number") else ""
        meta = " · ".join(x for x in [f"#{p['deposit']}", p.get("ea_id"), esc(p["axn"]), p.get("date"), esc(r.get("version") or "")] if x)
        d = re.sub(r"\s+", " ", p.get("description") or ""); d = (d[:360].rsplit(" ", 1)[0] + "…") if len(d) > 360 else d
        rows.append(f'<article><h2><a href="/packets/{p["deposit"]}/">{esc(p["title"])}</a></h2><div class="m">{meta}{sup} · <a href="{p["record"]}">record</a></div>'
                    f'<p class="d">{esc(d)}</p>{corr}</article>')
    latest = max((p.get("date") or "" for p in E), default="")
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "@id": SITE + "/errata/", "name": "Errata — MPAI Catalog",
          "isPartOf": {"@type": "Dataset", "name": "MPAI Catalog", "url": SITE + "/"},
          "hasPart": [{"@type": "CreativeWork", "name": p["title"], "url": p["page"], "sameAs": p["record"]} for p in E]}
    d = PUB / "errata"; d.mkdir(exist_ok=True)
    (d / "index.html").write_text(PAGE.format(site=SITE, n=len(E), latest=latest, rows="\n".join(rows),
                                              jsonld=json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")), encoding="utf-8")
    print(f"errata page: {len(E)} errata · latest {latest} · with relations {sum('class=\"c\"' in x for x in rows)}")


if __name__ == "__main__":
    main()
