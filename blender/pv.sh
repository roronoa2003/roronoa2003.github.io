cd /home/claude/aftertide/blender; for g in $*; do python3 build_god.py $g --preview --noexport $X 2>&1 | grep -E '^\[.*(obj|pre|EMPTY)|Error|line' ; done; python3 -c "
import sys
from PIL import Image
g=sys.argv[1:];o=Image.new('RGB',(1680,860*len(g)))
for i,n in enumerate(g):o.paste(Image.open(f'/tmp/pv_{n}.jpg'),(0,860*i))
o.save('/tmp/m.jpg')" $*
