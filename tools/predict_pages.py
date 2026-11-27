#!/usr/bin/env python3
"""【検証用】Word版ver4と同じ規則（1行40字・ぶら下げ・追い出し禁則・16行/頁）で本文を頁割りし、
Word版プレビューPDFの各頁のテキストと突き合わせる。LuaTeXが無い環境でも動く。
使い方: python3 tools/predict_pages.py 04_drafts/旧版docx/sample.docx 04_drafts/旧版docx/sample_見開きプレビュー.pdf
"""
import sys, re, subprocess, docx
NOSTART = set("、。，．」』）〕］｝〉》！？‼⁉ゃゅょっぁぃぅぇぉゎー・…‥々ゝゞ―")  # 行頭禁則（簡易）
HANG = set("、。，．")
CH = 40; LINES = 16
ps = docx.Document(sys.argv[1]).paragraphs
IM = {0:'img',2:'img',49:'img',152:'img',289:'img',378:'img',531:'img',652:'img',713:'img'}
def clean(t): return t.replace("︎","").replace("️","")
def wrap(t):
    chars=list(clean(t)); out=[]; cur=[]
    i=0
    while i<len(chars):
        c=chars[i]
        if len(cur)<CH: cur.append(c); i+=1; continue
        if c in HANG: cur.append(c); i+=1; out.append(cur); cur=[]; continue  # ぶら下げ
        if c in NOSTART:                                                       # 追い出し
            while cur and cur[-1] in NOSTART|set("（「『〔［｛〈《"): 
                chars.insert(i,cur.pop()); 
                if len(cur)==0: break
            if cur and cur[-1] in "（「『": chars.insert(i,cur.pop())
            else:
                chars.insert(i,cur.pop())
            out.append(cur); cur=[]; continue
        out.append(cur); cur=[]
    if cur or not chars: out.append(cur)
    return ["".join(l) for l in out]
# 論理行の列を作る（画像段落は頁区切りとして扱う）
pages=[]; cur=[]
def flush():
    global cur
    if cur: pages.append(cur); cur=[]
def addlines(ls):
    global cur
    for l in ls:
        cur.append(l)
        if len(cur)==LINES: flush()
# p1 表紙(画像), p2 白, p3 口絵(画像), p4 キャラクター → 本文はp5から
front=[ ["<img>"], [""], ["<img>"], ["キャラクター：キャラクター："] ]
pages.extend(front)
seq=[]
for i in range(19,714):
    t=ps[i].text
    if i in IM: seq.append(('img',None)); continue
    if i in (35,) : seq.append(('pb',None))   # １・エピローグ・あとがき は頁頭（Word版の空行構成より）
    seq.append(('t',t))
for k,t in seq:
    if k=='img':
        # 画像直前までで頁を締める（Word版はセクション区切り）
        flush(); pages.append(["<img>"]); continue
    if k=='pb': flush(); continue
    addlines(wrap(t) if t else [""])
flush()
sim=["".join(l for l in p) for p in pages]
# プレビューPDFの各頁テキスト（右頁=偶数, 左頁=奇数）
def pdftext(pg,half):
    x = 0 if half=='L' else 298
    r=subprocess.run(["pdftotext","-f",str(pg),"-l",str(pg),"-x",str(x),"-y","0","-W","298","-H","420","-raw",sys.argv[2],"-"],capture_output=True,text=True).stdout
    return re.sub(r"[\s\n]","",clean(r))
prev={1:pdftext(1,'R')}
for k in range(2,33):
    prev[2*k-2]=pdftext(k,'R'); prev[2*k-1]=pdftext(k,'L')
prev[64]=pdftext(33,'L') or pdftext(33,'R')
ok=0; bad=[]
for n in range(1,65):
    s=re.sub(r"\s","",sim[n-1]) if n-1<len(sim) else "<なし>"
    p=re.sub(r"^\d+","",prev.get(n,"")); p=re.sub(r"p\.\d+$","",p)
    p=re.sub(r"^(p\.\d+)?\d*","",p) if False else p
    s2=re.sub(r"^[０-９]+|[０-９]+$","",s.replace("<img>",""))
    # 頁番号（先頭/末尾の数字）を除いて比較
    p2=re.sub(r"^\d+|\d+$","",p)
    if s2==p2: ok+=1
    else:
        k=next((j for j,(a,b) in enumerate(zip(s2,p2)) if a!=b),min(len(s2),len(p2)))
        bad.append((n,"最初の相違位置",k,"予測:"+s2[max(0,k-6):k+8],"プレビュー:"+p2[max(0,k-6):k+8],len(s2),len(p2)))
print("頁数: 予測",len(sim),"/ プレビュー 64")
print("一致",ok,"/ 64")
for b in bad[:40]: print(b)
