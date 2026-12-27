from __future__ import annotations
import json, sys
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'/'src'))
from atlas.sources.http_client import WikimediaHttpClient
from atlas.sources.commons import duration_seconds, plain_extmetadata
M=ROOT/'data'/'phase_01'/'manifests'; RAW=ROOT/'data'/'phase_01'/'raw_samples'
MEDIA=M/'commons_media.jsonl'; API='https://commons.wikimedia.org/w/api.php'
FIELD_MAP={'Artist':'creator_or_artist','Credit':'credit_text','ImageDescription':'description','Language':'language','InLanguage':'language','License':'license_identifier','LicenseShortName':'license_name','LicenseUrl':'license_url','UsageTerms':'usage_terms','AttributionRequired':'attribution_required','Copyrighted':'copyright_status','Restrictions':'restrictions'}
def main():
 records=[json.loads(x) for x in MEDIA.read_text(encoding='utf-8').splitlines() if x.strip()]
 RAW.mkdir(parents=True,exist_ok=True); client=WikimediaHttpClient(timeout_seconds=30,min_interval_seconds=1,max_attempts=3)
 by_title={r['title'].casefold():r for r in records}; titles=list(by_title); errors=[]; batches=0
 for batch,beg in enumerate(range(0,len(titles),50),1):
  part=titles[beg:beg+50]
  params={'action':'query','format':'json','formatversion':2,'prop':'info|imageinfo','inprop':'url','iiprop':'url|size|mime|sha1|timestamp|user|extmetadata|metadata','titles':'|'.join(by_title[t].get('title',t) for t in part)}
  result=client.get_json(API,params); payload=result['data']; raw=RAW/f'commons_refresh_batch_{batch:03d}.json'; raw.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8'); batches+=1
  for page in payload.get('query',{}).get('pages',[]):
   infos=page.get('imageinfo',[])
   if not infos: errors.append({'title':page.get('title'),'reason':'imageinfo not returned'}); continue
   info=infos[0]; rec=by_title.get(page['title'].casefold())
   if rec is None: errors.append({'title':page['title'],'reason':'not in selected manifest'}); continue
   ext=plain_extmetadata({'extmetadata':info.get('extmetadata',{})})
   rec['canonical_url']=page.get('canonicalurl') or rec.get('canonical_url'); rec['description_url']=info.get('descriptionurl') or rec.get('description_url')
   for source,target in FIELD_MAP.items():
    val=ext.get(source)
    if source=='Language' and not val: val=ext.get('InLanguage')
    if val is not None: rec[target]=val
   rec['mime_type']=info.get('mime'); rec['file_size_bytes']=info.get('size'); rec['width_pixels']=info.get('width'); rec['height_pixels']=info.get('height'); rec['sha1']=info.get('sha1'); rec['upload_timestamp']=info.get('timestamp'); rec['uploader']=info.get('user')
   if rec.get('modality') in {'audio','video'}: rec['duration_seconds']=duration_seconds(info.get('metadata'))
   rec['raw_metadata_batch']=str(raw); rec['http_status']=result['http_status']; rec['response_size_bytes']=result['response_size_bytes']; rec['retrieved_at_utc']=datetime.now(timezone.utc).isoformat(); rec['request_endpoint']=API
   rec['request_parameters']={'action':'query','prop':'info|imageinfo','inprop':'url','iiprop':'url|size|mime|sha1|timestamp|user|extmetadata|metadata','batch_index':batch,'batch_size':len(part),'requested_title':page['title']}
  print(f'Batch {batch}: HTTP {result["http_status"]}, pages {len(payload.get("query",{}).get("pages",[]))}, bytes {result["response_size_bytes"]}')
 MEDIA.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records),encoding='utf-8')
 (M/'commons_metadata_refresh_summary.json').write_text(json.dumps({'records_requested':len(records),'batches':batches,'errors':errors,'media_binary_downloads':0,'refreshed_at_utc':datetime.now(timezone.utc).isoformat()},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(f'Refreshed records: {len(records)}; errors: {len(errors)}; batches: {batches}')
if __name__=='__main__': main()
