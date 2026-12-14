"""Prepare immutable ACTCalc app assets from the user-reviewed mobile HTML.
Runs at packaging time; no production secrets are embedded in the browser.
"""
from pathlib import Path
import re, hashlib, json, base64
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source'/'ACTCalc-Rev3-Mobile-Optimized.html'
if not SOURCE.exists():
    raise SystemExit('The reviewed mobile HTML was not found; do not package a substitute.')
s=SOURCE.read_text(encoding='utf-8')
assert 'globalThis.ACTOfflineReview=true;' in s
s=s.replace('globalThis.ACTOfflineReview=true;',"globalThis.ACTOfflineReview=(location.protocol==='file:');",1)
s=s.replace("'Proposed package: EUR 2,000 excluding VAT; scope subject to agreement.',", "'Pricing and scope are discussed before any commitment.',",1)
s=s.replace('Sending uses Resend to deliver to the ACT operator’s inbox; this site does not save the message body. Short-lived hashed identifiers help prevent spam.', 'Messages are stored for up to 30 days to support a reply. Short-lived anti-spam identifiers are used. Do not include passwords or confidential project data. See Privacy below.',1)
# Add scenario review to the existing result and saved-work views.
def insert_once(anchor, replacement):
    global s
    if s.count(anchor) != 1:
        raise ValueError(f'Update the scenario integration for {anchor!r}')
    s = s.replace(anchor, replacement, 1)

review = (ROOT / 'source' / 'scenario-review.js').read_text(encoding='utf-8')
s = s.replace('</head>', """<style id="scenario-review">
#case-review{line-height:1.5;overflow-wrap:anywhere}
#case-review .case-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:14px}
#case-review .field{display:grid;gap:5px;min-width:0;margin:10px 0}
#case-review :is(input,textarea,select){width:100%;min-width:0;max-width:100%;font-size:16px}
#case-review .case-values{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;font-variant-numeric:tabular-nums}
#case-review section{display:block;padding:12px 0;border-top:1px solid #8886}
#case-review small{display:block;opacity:.82}
#case-review .dialog-actions{display:flex;gap:8px;flex-wrap:wrap}
#case-review .case-warning{border-inline-start:3px solid #ff8a3d;padding-left:10px}
#case-review details{margin:14px 0}
#case-review summary{cursor:pointer}
#case-review + .r2-dialog-keys{display:none}
</style></head>""", 1)
insert_once("function workDetails(id){",
            review + "\n" + "function workDetails(id){")
insert_once("if(action==='work-details'){",
            "if(action==='scenario-review'){scenarioReview(b.dataset.id);return;}\n if(action==='work-details'){")
insert_once("<button data-do=\"work-details\" data-id=\"${esc(w.id)}\">Details</button>",
            "${root.ACTApp.canReview?.(w)?'<button data-do=\"scenario-review\" data-id=\"'+esc(w.id)+'\">Compare scenarios</button>':''}<button data-do=\"work-details\" data-id=\"${esc(w.id)}\">Details</button>")
insert_once("root.ACTApp={",
            "root.ACTApp={canReview:w=>scenarioFields(w).length>0,")
insert_once("<div class=\"result-actions\">${button('download-current',",
            "<div class=\"result-actions\">${!dirty&&editing&&scenarioFields(M.record(editing)).length?button('scenario-review','Compare scenarios','quiet-button','data-id=\"'+h(editing)+'\"'):''}${button('download-current',")
insert_once("Set the inputs, then calculate.",
            "Calculate to save your inputs and results. Numeric functions also support scenario comparisons.")
insert_once("<summary>Compare / find input</summary>",
            "<summary>Explore a range / find an input</summary>")
insert_once("['sweep','Compare']",
            "['sweep','Range']")
# Static policy links are only additions; do not rewrite calculator controls or mathematics.
footer='<nav class="act-legal-links" aria-label="Site information"><a href="/privacy">Privacy</a><a href="/terms">Terms & engineering limitations</a></nav>'
css='''<style id="act-production-legal">.act-legal-links{display:flex;flex-wrap:wrap;justify-content:center;gap:1.2rem;padding:16px 12px 24px;background:#071824;color:#c8d6df;font-size:13px}.act-legal-links a{color:inherit;text-underline-offset:3px}@media screen{.act-workspace .site-contact{display:flex!important;align-items:center;justify-content:flex-end;padding:9px 12px!important}.act-workspace .site-contact button{min-height:44px;color:#becfd6!important;font-size:14px}}@media(max-width:900px){.act-legal-links{padding-bottom:calc(24px + env(safe-area-inset-bottom))}}</style>'''
s=s.replace('</head>',css+'</head>',1)
s=s.replace('</body>',footer+'</body>',1)
s=s.replace('<button onclick=\"location.reload()\">Try again</button>', '<a href=\"/\">Try again</a>')
s=s.replace('<title>ACTCALC Rev3 — WORK1 Engineering Workspace</title>', '<title>ACTCalc — Engineering calculator</title>',1)
s,n=re.subn(r'data-product-build="[^"]+"','data-product-build="rev3-production-candidate"',s,count=1)
assert n==1,'The release build attribute was not found.'
s,n=re.subn(r'data-act-release="[^"]+"','data-act-release="rev3-candidate"',s,count=1)
assert n==1,'The release identifier was not found.'
s=s.replace('https://actcalc.com/social/actcalc-share.png','https://actcalc.com/icons/actcalc-512.png',1)
if '<link rel="canonical"' not in s:
    s=s.replace('</head>','<link rel="canonical" href="https://actcalc.com/"></head>',1)
# Inline custom module boot should be deployable on HTTP loopback or HTTPS host.
assert '/api/contact' in s and 'mobile-result-visibility.js' in s
(ROOT/'static'/'index.html').write_text(s, encoding='utf-8')
# Offline shell service worker: network-first navigation prevents stale pages after a release.
revision=hashlib.sha256(s.encode()).hexdigest()[:12]
sw=f'''const CACHE='actcalc-{revision}';\nconst SHELL=['/','/manifest.webmanifest','/icons/actcalc-192.png','/icons/actcalc-512.png'];\nself.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting())));\nself.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('actcalc-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));\nself.addEventListener('fetch',e=>{{const r=e.request;if(r.method!=='GET'||!r.url.startsWith(self.location.origin)||new URL(r.url).pathname.startsWith('/api/'))return;const path=new URL(r.url).pathname;if(r.mode==='navigate'){{e.respondWith(fetch(r).catch(()=>caches.match('/')));return;}}if(SHELL.includes(path)){{e.respondWith(caches.match(r).then(c=>c||fetch(r)));}}}});\n'''
(ROOT/'static'/'sw.js').write_text(sw)
manifest={"name":"ACTCalc — Engineering calculator","short_name":"ACTCalc","start_url":"/","scope":"/","display":"standalone","theme_color":"#061722","background_color":"#061722","icons":[{"src":"/icons/actcalc-192.png","sizes":"192x192","type":"image/png","purpose":"any maskable"},{"src":"/icons/actcalc-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]}
(ROOT/'static'/'manifest.webmanifest').write_text(json.dumps(manifest,ensure_ascii=False))
try:
 from PIL import Image
 from io import BytesIO
 import cairosvg
 icon=re.search(r'<link\s+rel="icon"\s+href="data:image/svg\+xml;base64,([^"\s]+)',s)
 if not icon:raise ValueError('Missing existing ACT brand mark')
 logo=base64.b64decode(icon.group(1))
 for sz in (192,512):
  rendered=Image.open(BytesIO(cairosvg.svg2png(bytestring=logo,output_width=int(sz*.82),output_height=int(sz*.82)))).convert('RGBA')
  background=Image.new('RGBA',(sz,sz),'#071824')
  background.alpha_composite(rendered,((sz-rendered.width)//2,(sz-rendered.height)//2))
  background.convert('RGB').save(ROOT/'static'/'icons'/f'actcalc-{sz}.png')
except Exception as exc:
 raise SystemExit(f'Cannot build official brand PWA icons: {exc}')
print('Prepared frontend, SW revision',revision)
