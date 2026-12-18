#!/usr/bin/env python3
"""ラジオ工場のガイド画面（~/ラジオ工場/ガイド.html）。Claude がチャットで進めるあいだ、ブラウザで「いまどこ・次に何をするか」を絵で見せる。

使い方（radio.py guide …）：
    guide open                         ガイド画面を作ってブラウザで開く
    guide now <段階> ["Claude がしていること"]    いまの段階（下の STEPS の id）
    guide todo <絵> "見出し" "説明"      使う人にしてほしいこと（絵：answer/allow/zoom_local/zoom_cloud/voicevox/teleprompter/standfm/wait/none）
    guide done <段階>                  その段階を終わりにする
    guide clear                        todo を消す
状態は ~/ラジオ工場/.guide.json。画面は5秒ごとに読み直す（音声を再生中・台本を表示中は読み直さない）。
"""
import datetime, glob, html, json, os, re, subprocess, sys

HOME = os.path.abspath(os.path.expanduser(os.environ.get("RADIO_HOME") or "~/ラジオ工場"))
STATE = os.path.join(HOME, ".guide.json")
OUT = os.path.join(HOME, "ガイド.html")

STEPS = [
    ("setup", "🧰", "準備", "道具を入れる"),
    ("design", "🪪", "アカウント設計", "番組名・紹介文"),
    ("axis", "🧭", "発信軸", "誰に・何を届けるか"),
    ("script", "📝", "収録台本", "ソロ回の台本"),
    ("record", "🎙️", "Zoom で収録", "台本を見ながら話す"),
    ("import", "📥", "取り込み", "録画を見つける"),
    ("make", "🎧", "番組にする", "マーケットインで仕上げ"),
    ("standfm", "📮", "stand.fm 下書き", "投稿はあなた"),
]
IDS = [s[0] for s in STEPS]


def load():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {"now": "setup", "doing": "", "todo": None, "done": []}


def save(st):
    os.makedirs(HOME, exist_ok=True)
    st["updated"] = datetime.datetime.now().strftime("%H:%M:%S")
    json.dump(st, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def md(text):
    """かんたんな Markdown → HTML（見出し・箇条書き・太字・表・引用・コード）"""
    out, inlist, intable = [], False, False
    def inline(s):
        s = html.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
        return s
    for line in text.splitlines():
        t = line.rstrip()
        if intable and not t.startswith("|"):
            out.append("</table>"); intable = False
        if inlist and not re.match(r"\s*[-*・] |\s*\d+\. ", t):
            out.append("</ul>"); inlist = False
        if not t.strip():
            continue
        if t.startswith("|"):
            cells = [c.strip() for c in t.strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c) for c in cells if c): continue
            if not intable: out.append("<table>"); intable = True
            out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells) + "</tr>")
        elif m := re.match(r"(#{1,4}) (.*)", t):
            n = min(len(m[1]) + 1, 5); out.append(f"<h{n}>{inline(m[2])}</h{n}>")
        elif m := re.match(r"\s*(?:[-*・]|\d+\.) (.*)", t):
            if not inlist: out.append("<ul>"); inlist = True
            out.append(f"<li>{inline(m[1])}</li>")
        elif t.startswith(">"):
            out.append(f"<blockquote>{inline(t.lstrip('> '))}</blockquote>")
        else:
            out.append(f"<p>{inline(t)}</p>")
    if inlist: out.append("</ul>")
    if intable: out.append("</table>")
    return "\n".join(out)


def read(p):
    try:
        return open(p, encoding="utf-8").read()
    except Exception:
        return ""


# 使う人にしてほしいことの「絵」（HTML と CSS だけで描く）
PICS = {
    "answer": '<div class="pic chatpic"><div class="b ai">番組名は何にしますか？</div><div class="b me">ひだまりラジオ<span class="cur"></span></div><div class="cap">Claude の画面で、質問に答えて送ってください</div></div>',
    "allow": '<div class="pic"><div class="dlg"><p>コマンドを実行しますか？</p><div class="row"><span class="no">拒否</span><span class="yes ring">許可</span></div></div><div class="cap">Claude の画面に出る「許可」を押してください</div></div>',
    "zoom_local": '<div class="pic"><div class="zoom"><div class="zv"><div></div><div></div></div><div class="zbar"><span>🎤</span><span>📹</span><span>👥</span><span class="ring">⏺ レコーディング</span><span class="end">終了</span></div><div class="zmenu"><span class="ring">このコンピューターにレコーディング</span><span class="dim">クラウドにレコーディング</span></div></div><div class="cap">Zoom の下の「レコーディング」→「このコンピューターにレコーディング」</div></div>',
    "zoom_cloud": '<div class="pic"><div class="zoom"><div class="zv"><div></div><div></div></div><div class="zbar"><span>🎤</span><span>📹</span><span>👥</span><span class="ring">⏺ レコーディング</span><span class="end">終了</span></div><div class="zmenu"><span class="dim">このコンピューターにレコーディング</span><span class="ring">クラウドにレコーディング</span></div></div><div class="cap">Zoom の下の「レコーディング」→「クラウドにレコーディング」</div></div>',
    "voicevox": '<div class="pic"><div class="dlg"><p>VOICEVOX 利用規約</p><div class="lines"><i></i><i></i><i></i></div><div class="row"><span class="no">同意しない</span><span class="yes ring">同意する</span></div></div><div class="cap">VOICEVOX の画面で、規約を読んで「同意する」</div></div>',
    "teleprompter": '<div class="pic"><div class="tp">台本を大きな文字で表示します<br><b>▶ 台本を開く</b></div><div class="cap">下の「台本」から「大きな文字で開く」。Zoom の横に並べて読みます</div></div>',
    "standfm": '<div class="pic"><div class="sf"><div class="sfh">stand.fm　<span>下書き</span></div><div class="lines"><i></i><i></i></div><div class="row"><span class="no">下書き保存</span><span class="yes ring">投稿する</span></div></div><div class="cap">中身を見て、よければ「投稿する」はあなたが押します</div></div>',
    "upload": '<div class="pic"><div class="dlg"><p>脳汁マーケにアップロードしますか？</p><div class="lines"><i></i><i></i></div><div class="row"><span class="no">しない</span><span class="yes ring">アップロードする</span></div></div><div class="cap">Claude の画面で「はい」と答えると、研究所のサイトに届きます（脳汁王子が聴いてから公開）</div></div>',
    "connect": '<div class="pic"><div class="dlg"><p>ラジオ工場とつなぐ</p><div class="lines"><i></i></div><div class="row"><span class="yes" style="background:#06c755">LINE でログイン</span><span class="yes ring">つなぐ</span></div></div><div class="cap">開いたページで LINE でログインして、番号が同じなら「つなぐ」</div></div>',
    "wait": '<div class="pic"><div class="spin"></div><div class="cap">いまは待つだけ。ほかのことをしていて大丈夫です</div></div>',
}


def episodes():
    eps = []
    for d in sorted(glob.glob(os.path.join(HOME, "*回")), key=os.path.getmtime, reverse=True):
        if not os.path.isdir(d): continue
        name = os.path.basename(d)
        audio = (glob.glob(os.path.join(d, "*_仕上がり.m4a")) or [None])[0]
        eps.append({
            "name": name,
            "script": read(os.path.join(d, "収録台本.md")),
            "plan": read(os.path.join(d, "企画案.md")),
            "audio": os.path.relpath(audio, HOME) if audio else None,
            "standfm": read(os.path.join(d, "stand.fm下書き.md")),
            "has_src": bool(glob.glob(os.path.join(d, "src", "*"))),
        })
    return eps


def render():
    st = load()
    show = {}
    try:
        show = json.load(open(os.path.join(HOME, "番組.json"), encoding="utf-8"))
    except Exception:
        pass
    now, done = st.get("now", "setup"), set(st.get("done", []))
    E = html.escape
    # ロードマップ
    road = []
    for i, (sid, emo, title, sub) in enumerate(STEPS, 1):
        cls = "done" if sid in done else ("now" if sid == now else "")
        mark = "✓" if sid in done else str(i)
        road.append(f'<li class="{cls}"><span class="n">{mark}</span><span class="e">{emo}</span><b>{E(title)}</b><small>{E(sub)}</small>{"<em>いまここ</em>" if cls == "now" else ""}</li>')
    # いま
    cur = next((s for s in STEPS if s[0] == now), STEPS[0])
    todo = st.get("todo")
    if todo:
        pic = PICS.get(todo.get("pic", ""), "")
        todo_html = f'<div class="todo"><div class="tl">👉 あなたがやること</div><h3>{E(todo.get("title", ""))}</h3><p>{E(todo.get("text", ""))}</p>{pic}</div>'
    else:
        todo_html = '<div class="todo calm"><div class="tl">☕ いまは Claude におまかせ</div><p>あなたがやることはありません。Claude の画面に質問が出たら答えてください。</p></div>'
    doing = st.get("doing") or ""
    # できたもの
    cards = []
    design = read(os.path.join(HOME, "アカウント設計.md"))
    axis = read(os.path.join(HOME, "発信軸.md"))
    name = show.get("番組名") if show.get("番組名") not in (None, "", "〇〇ラジオ") else None
    if name or design:
        cards.append(f'<div class="card"><div class="ch">🪪 あなたの番組</div>{"<h3>" + E(name) + "</h3>" if name else ""}'
                     f'{"<p>聞き手：" + E(show.get("あなたの呼び方", "")) + "</p>" if show.get("あなたの呼び方") not in (None, "", "〇〇") else ""}'
                     f'{md(design) if design else ""}</div>')
    if axis:
        cards.append(f'<div class="card axis"><div class="ch">🧭 発信軸</div>{md(axis)}</div>')
    tp_data = {}
    for ep in episodes():
        parts = [f'<div class="ch">🎙️ {E(ep["name"])}</div>']
        if ep["audio"]:
            parts.append(f'<audio controls preload="metadata" src="{E(ep["audio"])}"></audio>')
        if ep["script"]:
            key = f"tp{len(tp_data)}"; tp_data[key] = ep["script"]
            parts.append(f'<button class="btn" data-tp="{key}">📖 台本を大きな文字で開く</button>')
            parts.append(f'<details><summary>台本を読む</summary>{md(ep["script"])}</details>')
        if ep["plan"]:
            parts.append(f'<details><summary>企画案</summary>{md(ep["plan"])}</details>')
        if ep["standfm"]:
            key = f"sf{len(tp_data)}"; tp_data[key] = ep["standfm"]
            parts.append(f'<button class="btn ghost" data-copy="{key}">📋 stand.fm の説明文をコピー</button>')
        if len(parts) == 1:
            parts.append("<p class='muted'>" + ("録画を取り込みました" if ep["has_src"] else "これから") + "</p>")
        cards.append('<div class="card">' + "".join(parts) + "</div>")
    if not cards:
        cards.append('<div class="card muted">ここに、あなたの番組・発信軸・台本・できあがった音声が並びます。</div>')

    page = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ラジオ工場 ガイド</title>
<link href="https://fonts.googleapis.com/css2?family=Zen+Maru+Gothic:wght@500;700;900&display=swap" rel="stylesheet">
<style>
:root{{--bg:#fff8ee;--ink:#2a2118;--sub:#76675a;--line:#f0e2cc;--brand:#ff8a1f;--bd:#d96500;--ok:#20a86b;--soft:#fff1dc;--chat:#f6f1ea}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Zen Maru Gothic",system-ui,sans-serif;font-weight:500;line-height:1.75}}
header{{background:var(--ink);color:#fff;padding:12px 16px;display:flex;align-items:center;gap:10px}}header b{{font-size:18px}}header small{{margin-left:auto;opacity:.7}}
.wrap{{max-width:1100px;margin:0 auto;padding:16px}}
.road{{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(8,1fr);gap:8px}}
.road li{{background:#fff;border-radius:16px;padding:10px 6px 12px;text-align:center;box-shadow:0 2px 0 var(--line);position:relative;opacity:.75}}
.road .n{{display:inline-grid;place-items:center;width:24px;height:24px;border-radius:50%;background:var(--line);font-size:12px;font-weight:900}}
.road .e{{display:block;font-size:26px;line-height:1.3}}.road b{{display:block;font-size:14px;line-height:1.35}}.road small{{display:block;font-size:11px;color:var(--sub);line-height:1.4}}
.road li.done{{opacity:1}}.road li.done .n{{background:var(--ok);color:#fff}}
.road li.now{{opacity:1;outline:3px solid var(--brand);transform:translateY(-3px)}}.road li.now .n{{background:var(--brand);color:#fff}}
.road em{{position:absolute;top:-11px;left:50%;transform:translateX(-50%);background:var(--brand);color:#fff;font-style:normal;font-size:11px;font-weight:900;border-radius:999px;padding:0 8px;white-space:nowrap}}
@media(max-width:860px){{.road{{grid-template-columns:repeat(4,1fr)}}}}
.main{{display:grid;grid-template-columns:1.1fr .9fr;gap:16px;margin-top:18px}}@media(max-width:860px){{.main{{grid-template-columns:1fr}}}}
.panel{{background:#fff;border-radius:20px;padding:18px;box-shadow:0 2px 0 var(--line)}}
.now h2{{margin:0;font-size:24px}}.now .doing{{margin:6px 0 12px;color:var(--sub)}}.now .doing:before{{content:"";display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--brand);margin-right:8px;animation:p 1.2s infinite}}
@keyframes p{{50%{{opacity:.25}}}}
.todo{{border:3px solid var(--brand);border-radius:18px;padding:14px 16px;background:#fffaf2}}.todo.calm{{border-color:var(--line);background:#fff}}
.todo .tl{{font-weight:900;color:var(--bd)}}.todo.calm .tl{{color:var(--sub)}}.todo h3{{margin:4px 0;font-size:21px}}.todo p{{margin:4px 0}}
.pic{{margin-top:12px;background:var(--chat);border-radius:14px;padding:14px;text-align:center}}.pic .cap{{font-weight:700;font-size:14px;margin-top:10px}}
.ring{{outline:3px solid var(--brand);outline-offset:2px;animation:r 1.4s infinite}}@keyframes r{{50%{{outline-color:transparent}}}}
.chatpic{{display:flex;flex-direction:column;gap:8px}}.chatpic .b{{max-width:80%;padding:8px 12px;border-radius:14px;text-align:left}}.chatpic .ai{{background:#fff;align-self:flex-start}}.chatpic .me{{background:var(--brand);color:#fff;align-self:flex-end}}
.cur{{display:inline-block;width:2px;height:1em;background:#fff;margin-left:2px;vertical-align:middle;animation:p 1s infinite}}
.dlg,.sf{{background:#fff;border-radius:12px;padding:12px;max-width:300px;margin:0 auto;text-align:left;box-shadow:0 4px 12px rgba(0,0,0,.08)}}.dlg p{{margin:0 0 8px;font-weight:700}}
.row{{display:flex;gap:8px;justify-content:flex-end}}.row span{{border-radius:8px;padding:4px 12px;font-weight:900;font-size:13px}}.row .no{{background:var(--chat)}}.row .yes{{background:var(--ink);color:#fff}}
.lines i{{display:block;height:8px;border-radius:4px;background:var(--line);margin:6px 0}}.lines i:nth-child(2){{width:80%}}.lines i:nth-child(3){{width:60%}}
.zoom{{background:#1f1f1f;border-radius:12px;padding:10px;max-width:380px;margin:0 auto}}.zv{{display:grid;grid-template-columns:1fr 1fr;gap:6px}}.zv div{{height:70px;border-radius:8px;background:#3a3a3a}}
.zbar{{display:flex;gap:6px;justify-content:center;align-items:center;margin-top:8px;color:#fff;font-size:12px;flex-wrap:wrap}}.zbar span{{padding:3px 6px;border-radius:6px}}.zbar .end{{background:#e04848}}
.zmenu{{display:flex;flex-direction:column;gap:4px;background:#fff;border-radius:8px;padding:6px;margin:8px auto 0;max-width:260px;font-size:13px;font-weight:700}}.zmenu span{{padding:4px;border-radius:6px}}.zmenu .dim{{opacity:.45}}
.sfh{{font-weight:900}}.sfh span{{background:var(--soft);color:var(--bd);border-radius:6px;padding:0 6px;font-size:12px}}
.tp{{background:var(--ink);color:#fff;border-radius:12px;padding:16px;font-size:15px}}.tp b{{color:#ffd29e}}
.spin{{width:46px;height:46px;border-radius:50%;border:5px solid var(--line);border-top-color:var(--brand);margin:6px auto;animation:s 1s linear infinite}}@keyframes s{{to{{transform:rotate(360deg)}}}}
.cards{{display:flex;flex-direction:column;gap:12px}}.card{{background:#fff;border-radius:18px;padding:14px 16px;box-shadow:0 2px 0 var(--line);font-size:15px}}
.card .ch{{font-weight:900;color:var(--bd);margin-bottom:4px}}.card h3{{margin:2px 0;font-size:20px}}.card h2,.card h3,.card h4,.card h5{{margin:10px 0 4px}}.card ul{{margin:4px 0;padding-left:20px}}
.card table{{border-collapse:collapse;width:100%;font-size:13px}}.card td{{border:1px solid var(--line);padding:4px 6px;vertical-align:top}}
.card audio{{width:100%;margin:6px 0}}.card details{{margin-top:6px}}.card summary{{cursor:pointer;font-weight:700}}
.axis{{border:3px solid #ffd29e}}.muted{{color:var(--sub)}}
.btn{{display:block;width:100%;margin-top:8px;border:0;border-radius:12px;padding:10px;font:inherit;font-weight:900;cursor:pointer;background:var(--brand);color:#fff}}.btn.ghost{{background:#fff;color:var(--ink);border:2px solid var(--line)}}
#tp{{position:fixed;inset:0;background:#111;color:#fff;display:none;z-index:9;flex-direction:column}}#tp.on{{display:flex}}
#tp .bar{{display:flex;gap:8px;align-items:center;padding:10px 14px;background:#222;flex-wrap:wrap}}#tp .bar button{{border:0;border-radius:8px;padding:6px 12px;font:inherit;font-weight:900;cursor:pointer}}
#tp .txt{{flex:1;overflow:auto;padding:30px 8vw 60vh;font-size:40px;line-height:1.7;font-weight:700}}#tp .txt h2,#tp .txt h3,#tp .txt h4{{color:#ffd29e;font-size:.6em;margin:1.2em 0 .3em}}#tp .txt ul{{padding-left:1em}}
#tp .txt p,#tp .txt li{{margin:.2em 0}}
.toast{{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);background:var(--ink);color:#fff;padding:8px 16px;border-radius:10px;opacity:0;transition:.2s}}.toast.on{{opacity:1}}
footer{{text-align:center;color:var(--sub);font-size:13px;padding:20px}}
</style></head><body>
<header><b>📻 ラジオ工場 ガイド</b><small>更新 {E(st.get("updated", ""))}</small></header>
<div class="wrap">
<ol class="road">{"".join(road)}</ol>
<div class="main">
  <div class="panel now"><h2>{cur[1]} {E(cur[2])}</h2><p class="doing">{E(doing) if doing else "Claude が進めています"}</p>{todo_html}</div>
  <div class="cards">{"".join(cards)}</div>
</div>
</div>
<div id="tp"><div class="bar"><b>📖 台本</b><button id="tpPlay">▶ 自動でスクロール</button><button id="tpSlow">ゆっくり</button><button id="tpFast">はやく</button><button id="tpBig">文字＋</button><button id="tpSmall">文字−</button><button id="tpClose" style="margin-left:auto">閉じる ✕</button></div><div class="txt" id="tpTxt"></div></div>
<div class="toast" id="toast">コピーしました</div>
<footer>この仕組みは、脳汁マーケティング研究所が応援しています。</footer>
<script>
const DATA={json.dumps(tp_data, ensure_ascii=False)};
const HTML={json.dumps({k: md(v) for k, v in tp_data.items()}, ensure_ascii=False)};
let playing=false,speed=1,timer=null,fs=40;
const tp=document.getElementById('tp'),tx=document.getElementById('tpTxt');
document.querySelectorAll('[data-tp]').forEach(b=>b.onclick=()=>{{tx.innerHTML=HTML[b.dataset.tp];tp.classList.add('on');tx.scrollTop=0}});
document.getElementById('tpClose').onclick=()=>{{tp.classList.remove('on');stop()}};
function stop(){{playing=false;clearInterval(timer);document.getElementById('tpPlay').textContent='▶ 自動でスクロール'}}
document.getElementById('tpPlay').onclick=()=>{{if(playing)return stop();playing=true;document.getElementById('tpPlay').textContent='⏸ 止める';timer=setInterval(()=>tx.scrollTop+=speed,40)}};
document.getElementById('tpSlow').onclick=()=>speed=Math.max(.5,speed-.5);document.getElementById('tpFast').onclick=()=>speed+=.5;
document.getElementById('tpBig').onclick=()=>{{fs+=6;tx.style.fontSize=fs+'px'}};document.getElementById('tpSmall').onclick=()=>{{fs=Math.max(20,fs-6);tx.style.fontSize=fs+'px'}};
document.querySelectorAll('[data-copy]').forEach(b=>b.onclick=async()=>{{try{{await navigator.clipboard.writeText(DATA[b.dataset.copy])}}catch(e){{}}const t=document.getElementById('toast');t.classList.add('on');setTimeout(()=>t.classList.remove('on'),1400)}});
try{{const y=sessionStorage.getItem('gy');if(y)scrollTo(0,+y)}}catch(e){{}}
setInterval(()=>{{const busy=tp.classList.contains('on')||[...document.querySelectorAll('audio')].some(a=>!a.paused)||[...document.querySelectorAll('details')].some(d=>d.open);
if(!busy&&!document.hidden){{try{{sessionStorage.setItem('gy',scrollY)}}catch(e){{}}location.reload()}}}},5000);
</script></body></html>"""
    open(OUT, "w", encoding="utf-8").write(page)
    return OUT


def _open(path):
    """ブラウザで開く（Mac は open、Windows は既定のアプリ）"""
    if sys.platform == "darwin": subprocess.call(["open", path])
    elif os.name == "nt": os.startfile(path)
    else: import webbrowser; webbrowser.open("file://" + path)


def main():
    a = sys.argv[1:]
    cmd = a[0] if a else "open"
    st = load()
    if cmd == "open":
        save(st); render(); _open(OUT); print(f"✓ ガイド画面を開きました：{OUT}"); return 0
    if cmd == "now":
        if a[1] not in IDS: sys.exit(f"段階は {IDS} のどれか")
        st["now"] = a[1]; st["doing"] = a[2] if len(a) > 2 else ""; st["todo"] = None
    elif cmd == "todo":
        st["todo"] = {"pic": a[1], "title": a[2] if len(a) > 2 else "", "text": a[3] if len(a) > 3 else ""}
    elif cmd == "done":
        if a[1] not in IDS: sys.exit(f"段階は {IDS} のどれか")
        st.setdefault("done", []); st["done"] = sorted(set(st["done"]) | {a[1]}, key=IDS.index)
        if st.get("now") == a[1]: st["todo"] = None
    elif cmd == "clear":
        st["todo"] = None
    elif cmd == "doing":
        st["doing"] = a[1] if len(a) > 1 else ""
    else:
        sys.exit(__doc__)
    save(st); render(); print("✓ ガイドを更新"); return 0


if __name__ == "__main__":
    sys.exit(main())
