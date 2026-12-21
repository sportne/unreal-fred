"""Cache a small independent visual comparison, separate from classification."""
from landscape_ground import OUT, ORIGIN, pyproj, digest, save
from datetime import datetime, timezone
import requests
import time
from PIL import Image

URL = "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer"
EXTENTS = dict(C2=(-496,72,-240,392), C1=(72,100,136,164))

def fetch():
    OUT.mkdir(exist_ok=True, parents=True)
    tf = pyproj.Transformer.from_crs(ORIGIN,3857,always_xy=True)
    for area,(l,b,r,t) in EXTENTS.items():
        file = OUT/(area+'_naip.jpg')
        if file.is_file() and file.with_suffix('.json').exists():
            continue
        bbox = ','.join(map(str,(*tf.transform(l,b),*tf.transform(r,t))))
        size = f'{4*(r-l)},{4*(t-b)}'
        res = requests.get(URL+'/exportImage', params=dict(bbox=bbox,bboxSR=3857,imageSR=3857,
                   size=size,format='jpg',adjustAspectRatio='false', f='image'),timeout=35)
        res.raise_for_status()
        file.write_bytes(res.content)
        with Image.open(file) as img:
            img.verify()
        meta = dict(file=file.name,url=res.url,sha256=digest(file),bounds_en_m=[l,b,r,t],
                    retrieved=datetime.now(timezone.utc).isoformat(),source='USDA FSA NAIP via USGS The National Map',
                    terms='Public domain. Review reference only.',capture='unconfirmed')
        time.sleep(1)
        try:
            q = requests.get(URL+'/query',params=dict(geometry=bbox,geometryType='esriGeometryEnvelope',
                  inSR=3857,spatialRel='esriSpatialRelIntersects',returnGeometry='false',f='json',
                  outFields='Name,Year,acquisition_date,resolution_value,resolution_units'),timeout=24)
            meta['query'] = q.url
            meta['intersecting'] = [f['attributes'] for f in q.json()['features']]
        except Exception as exc:
            print('metadata unavailable',exc)
        save(file.with_suffix('.json'),meta)
        print(meta,flush=True)
        time.sleep(1)

if __name__=='__main__':
    fetch()
