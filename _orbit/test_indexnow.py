"""Offline checks. No messages leave this test."""
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
import json, indexnow as ix

with TemporaryDirectory() as tmp:
 site=Path(tmp)
 key='f'*32
 rev='a'*64
 home=ix.BASE
 post=ix.BASE+'question-010.html'
 (site/'sitemap.xml').write_text(f'<urlset><url><loc>{home}</loc></url><url><loc>{post}</loc></url></urlset>')
 (site/'index.html').write_text('Home')
 (site/'question-010.html').write_text('Test')
 ix.prepare(site,key)
 assert (site/(key+'.txt')).read_text()==key
 first=(site/'orbit-pages.json').read_bytes()
 with patch.object(ix,'download',side_effect=HTTPError(home,404,'not found',None,None)):
  assert ix.plan(site)==[home,post]
 with patch.object(ix,'download',return_value=first):
  assert ix.plan(site)==[]
  (site/'question-010.html').write_text('Revised')
  ix.prepare(site,key)
  assert ix.plan(site)==[post]
 assert ix.delta({post:1,'https://invalid.example/':1},{})==[post]
 with patch.object(ix,'urlopen') as submit,patch.object(ix.time,'sleep'),patch.object(ix,'download',return_value=b'stale') as get:
  ix.publish(key,[],rev)
  try:ix.publish(key,[post],rev)
  except ValueError:pass
  else:raise AssertionError('stale deployment')
  submit.assert_not_called()
  get.side_effect=[rev.encode(),key.encode()]
  submit.return_value.__enter__.return_value.status=200
  ix.publish(key,[post],rev)
  assert json.loads(submit.call_args.args[0].data)['urlList']==[post]
print('IndexNow offline checks passed')
