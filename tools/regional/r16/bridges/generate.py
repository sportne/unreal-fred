"""Build regional bridge finishes from the C1-C3 publishes and R16 repair."""
from profiles import ROOT, OUT, PIVOT, cambridge
from alignment import extract
from shape import FORM, MATERIALS, MIX, STOCK, Mesh
from highway import highway, original_piers, abutment
from balustrades import chatham, us1
from viaduct import viaduct
from access import fills
import json
import sys
import numpy as np
sys.path.insert(0, str(ROOT / "tools/regional/r17"))
import station


def generate():
    OUT.mkdir(parents=True,exist_ok=True)
    meshes,sources,decks=extract()
    chatham(meshes,decks["chatham"])
    us1(meshes,decks["falmouth"],decks["cambridge"],decks["median"])
    viaduct(meshes,decks["viaduct"])
    for key in ("north","south","overN","overS"):
        highway(meshes["C315"],decks[key],not key.startswith("over"))
    original_piers(meshes)
    for key in ("north","south"):
        deck=decks[key]
        abutment(meshes["C315"],deck,max(v[0,0] for v in deck.data.values())+.34,2)
        abutment(meshes["C315"],deck,min(v[0,-1] for v in deck.data.values())-.34,3)
    abutment(meshes["C320"],decks["falmouth"],-372)
    abutment(meshes["C326"],decks["cambridge"],55,5)
    abutment(meshes["C1"],decks["chatham"],-151)
    abutment(meshes["C2"],decks["chatham"],155,4)

    # The two VA 3 slivers meet the original road exactly. At US 1 a thin
    # transverse joint covers both sides of the six millimetre vertical step.
    meshes["C315"].faces["deck"].extend(fills()["C315"])
    d=decks["falmouth"]
    d.run(meshes["C320"]).bar("Joint",-330.985,-330.854,-7.99,7.99,-.048,.015)
    collision = Mesh("C315")
    detail = station.build(meshes["C315"], collision)
    sources["C315"]["retained"] = len(meshes["C315"].kept)
    solids = np.concatenate(list(collision.faces.values()))
    folder = ROOT / "Saved/R17"
    folder.mkdir(exist_ok=True)
    (folder / "collision.json").write_text(json.dumps(solids.tolist(), allow_nan=False), encoding="utf8")
    print("Station", detail, len(solids), "collision triangles")
    rows={tile:m.pack() for tile,m in meshes.items()}
    stock={k:cambridge.digest(cambridge.file(k)) for k in STOCK.values()}
    mix={MATERIALS[k]:args for k,args in MIX.items()}
    plan=dict(sources=sources,meshes=rows,stock=stock,form=FORM,mix=mix)
    (OUT/"inputs.json").write_text(json.dumps(plan,indent=2)+"\n",encoding="utf8")
    print({k:r["triangles"] for k,r in rows.items()})
    print(sum(r["triangles"] for r in rows.values()),"triangles")
    return plan,decks


if __name__ == "__main__":
    generate()
