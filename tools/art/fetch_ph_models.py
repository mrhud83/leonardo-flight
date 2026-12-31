#!/usr/bin/env python3
"""Fetch Poly Haven (CC0) plant scans as glTF, 1K textures. usage: python3 -I fetch_ph_models.py OUTDIR asset [asset...]"""
import sys, json, os, time, urllib.request
def get(u):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'FlightSimResearch/1.0'}), timeout=90).read()
        except Exception as e: err = e; time.sleep(2 ** i)
    raise err
for a in sys.argv[2:]:
    d = f'{sys.argv[1]}/{a}'; f = json.loads(get('https://api.polyhaven.com/files/' + a))['gltf']['1k']['gltf']; n = 0
    for rel, u in [(f'{a}.gltf', f['url'])] + [(k, v['url']) for k, v in f['include'].items()]:
        p = os.path.normpath(f'{d}/{rel}'); assert p.startswith(os.path.normpath(d)); os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p): open(p, 'wb').write(get(u))
        n += os.path.getsize(p)
    print(a, n // 1024, 'KB', flush=True)
