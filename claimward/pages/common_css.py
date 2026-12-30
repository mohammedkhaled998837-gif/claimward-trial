"""Stylesheet for the local web UI pages.

Split out of :mod:`claimward.pages.common` by job; ``common``
re-exports ``CSS`` so existing imports are unchanged.
"""

CSS = """
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
body{font-family:system-ui,'Segoe UI',Tahoma,sans-serif;margin:1.2rem auto;
max-width:1180px;padding:0 1rem;color:#1c2430;background:#f7f8fa;
line-height:1.55}
h1{font-size:1.5rem} h2{font-size:1.15rem;margin-top:1.6rem}
table{border-collapse:collapse;width:100%;background:#fff;margin:.6rem 0}
th,td{border:1px solid #ccd3dd;padding:.35rem .5rem;text-align:start;
font-size:.92rem;overflow-wrap:anywhere;vertical-align:top}
th{background:#e8edf4;position:sticky;top:0;z-index:1}
.total{font-weight:bold;background:#e8edf4}
.num{text-align:end;font-variant-numeric:tabular-nums;direction:ltr;
unicode-bidi:isolate;white-space:nowrap}
.code{white-space:nowrap;overflow-wrap:normal;word-break:keep-all}
.card{background:#fff;border:1px solid #ccd3dd;border-radius:8px;
padding:1rem;margin:1rem 0}
.err{background:#fdecec;border:1px solid #a83232;border-radius:8px;padding:.8rem}
.ok{background:#e9f7ec;border:1px solid #357035;border-radius:8px;padding:.8rem}
.warn{background:#fff6e0;border:1px solid #8f620f;border-radius:8px;padding:.8rem}
.over{color:#b00020;font-weight:700}
label{display:block;margin:.5rem 0 .2rem;font-weight:600}
input,select,textarea{padding:.4rem;border:1px solid #5f7089;border-radius:6px;
min-width:12rem;font-size:1rem;font-family:inherit}
input[type=number],input.qty{min-width:7rem}
button{background:#175a9c;color:#fff;border:0;border-radius:6px;
padding:.5rem 1.1rem;cursor:pointer;font-size:1rem}
button.secondary{background:#5a6b7f}
a:focus-visible,button:focus-visible,input:focus-visible,
select:focus-visible,textarea:focus-visible{outline:3px solid #b45309;
outline-offset:2px}
.skip{position:absolute;inset-inline-start:1rem;top:-4rem;background:#175a9c;
color:#fff;padding:.5rem 1rem;border-radius:0 0 6px 6px;z-index:1}
.skip:focus{top:0}
main:focus{outline:3px solid #b45309;outline-offset:4px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));
gap:0 1.2rem}
small{color:#556}
@media (max-width:900px){table{display:block;overflow-x:auto;
-webkit-overflow-scrolling:touch;min-width:34rem}
th:first-child,td:first-child{position:sticky;inset-inline-start:0;z-index:1}
td:first-child{background:#fff}
th:first-child{z-index:2}}
@media (max-width:640px){body{margin:.6rem auto;padding:0 .6rem}
.card{padding:.7rem}
table{display:block;overflow-x:auto;-webkit-overflow-scrolling:touch}
input,select,textarea{width:100%;min-width:0;box-sizing:border-box}
input[type=number],input.qty{min-width:0}
.grid{grid-template-columns:1fr}
button{width:100%;margin:.3rem 0}}
.printonly{display:none}
@media print{body{background:#fff} .noprint{display:none} form{display:none} .printonly{display:block;color:#556;font-size:.85rem}
.card{break-inside:avoid} tr{break-inside:avoid}
thead{display:table-header-group}
th{position:static}
th:first-child,td:first-child{position:static}
table{display:table;overflow:visible;min-width:0;font-size:.82rem}
th,.err,.ok,.warn{-webkit-print-color-adjust:exact;print-color-adjust:exact}
th,td,.card{border-color:#5f7089}
a{color:#1c2430;text-decoration:none}}
@page{margin:14mm 12mm;
@bottom-center{content:"Claimward — page " counter(page) " of " counter(pages)}}
"""
