"""Bring the texture set down to web size (normals/roughness 1024, colour stays). Idempotent."""
import glob, os; from PIL import Image
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'tex')
for f in sorted(glob.glob(T + '/*.webp')):
    n = os.path.basename(f)[:-5]; im = Image.open(f); w, h = im.size; m = 1024 if n.endswith(('_n', '_r')) or n in ('asphalt_c', 'wood_clad_c') else 4096
    if max(w, h) > m: im.resize((m, m * h // w), Image.LANCZOS).save(f, quality=86, method=6)
    elif n.endswith('_n') and os.path.getsize(f) > 420000 and not os.path.exists('/tmp/shr_' + n): im.save(f, quality=78, method=6); open('/tmp/shr_' + n, 'w')
print(sum(os.path.getsize(f) for f in glob.glob(T + '/*.webp')) / 1e6, 'MB')
