"""Rebuild ../index.html from results.json, template.html and method.html.
Usage: python3 run.py && python3 build.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: open(os.path.join(HERE, f), encoding='utf-8').read()
t = rd('template.html')
d = json.loads(rd('results.json'))
t = t.replace('__DATA__', json.dumps(d, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/'))
t = t.replace('__METHOD__', json.dumps(rd('method.html')).replace('</', '<\\/'))
open(os.path.join(HERE, '..', 'index.html'), 'w', encoding='utf-8').write(t)
print('built index.html', len(t))
