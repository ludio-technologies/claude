#!/usr/bin/env python3
"""Build the review dashboard for a batch: every question with its picture and
its clip, inline, for the writer and Ankit to read and comment on.

  python3 trivia/build_dashboard.py            # -> /tmp/.../trivia_<batch>.html

Artifacts are served under a CSP that blocks every external image and media
host, Cloudinary included, so nothing can be linked - each picture and clip is
compressed and embedded as a data URI. That is what keeps this page reviewable
away from the terminal, and it is why the media here is downsampled: these are
review proxies, not the assets the game serves.

Sources:
  trivia/questions_<batch>.json   the bank
  trivia/resolved.json            local picture files (from the sourcing pass)
  trivia/audio_out/<slug>.mp3     the cut clips
  trivia/audio_report_<batch>.json  where each clip came from (or $AUDIO_REPORT); without it the
                                    source and classifier lines silently drop off every audio card
"""
import base64, html, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_trivia import img_url, aud_url  # same delivery URLs the game is given

BATCH = "138"
IMG_W = 460          # review proxy, not the delivered asset
AUD_KBPS = "56"

NIGHT = {"fri": "Friday", "sat": "Saturday"}


# ------------------------------------------------------------------ encoding
def _run(cmd):
    return subprocess.run(cmd, capture_output=True, timeout=300).returncode == 0


def img_data(path, tmp):
    out = os.path.join(tmp, os.path.basename(path) + ".rev.jpg")
    if not os.path.exists(out):
        if not _run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf",
                     "scale='min(%d,iw)':-2:flags=lanczos" % IMG_W,
                     "-frames:v", "1", "-q:v", "6", out]):
            return None
    return "data:image/jpeg;base64," + base64.b64encode(open(out, "rb").read()).decode()


def aud_data(path, tmp):
    out = os.path.join(tmp, os.path.basename(path) + ".rev.mp3")
    if not os.path.exists(out):
        if not _run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ac", "1",
                     "-b:a", AUD_KBPS + "k", "-ar", "32000", out]):
            return None
    return "data:audio/mpeg;base64," + base64.b64encode(open(out, "rb").read()).decode()


def duration(path):
    """Read the clip's real length - never hardcode it, the cut length changes."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, timeout=60)
    try:
        return "%gs" % round(float(r.stdout.decode().strip()), 1)
    except ValueError:
        return "clip"


# -------------------------------------------------------------------- markup
E = html.escape


def card(q, rnd, media, meta):
    n, night = q["n"], q["night"]
    # data-comment-target: a comment-mode click anywhere on the card anchors to the whole question
    bits = ['<article class="q" data-comment-target data-night="%s">' % night]
    # before sourcing, picture and audio cards say what is still to come
    pending = {"picture": "picture to come", "audio": "clip to come"}.get(rnd.get("kind"), "text round")
    bits.append('<div class="q-media">%s</div>' % (media or
                '<div class="media"><div class="nomedia">%s</div></div>' % pending))
    bits.append('<div class="q-body">')
    bits.append('<div class="q-head"><span class="num">%d</span>'
                '<span class="tag %s">%s</span>' % (n, night, NIGHT[night]))
    # per-question comments: opens claude.ai's own composer on this card; where the page can't open it (viewers
    # outside the org get no comments capability) the click explains how to comment with claude.ai's own tool
    bits.append('<button class="cmt" type="button" aria-label="Comment on this question">'
                '&#128172; Comment</button>')
    bits.append('</div>')
    bits.append('<p class="cmt-tip" hidden>Use the <b>Comment</b> tool in the bar at the top of this page, '
                'then click this question.</p>')
    bits.append('<p class="ask">%s</p>' % E(q["q"]))
    bits.append('<p class="ans"><span>Answer</span>%s</p>' % E(q["answer"]))
    if meta:
        bits.append(meta)
    bits.append('</div></article>')
    return "".join(bits)


def build():
    bank = json.load(open("%s/questions_%s.json" % (HERE, BATCH)))
    assets = json.load(open("%s/assets_%s.json" % (HERE, BATCH)))
    resolved = json.load(open("%s/resolved.json" % HERE))
    rep_path = os.environ.get("AUDIO_REPORT", "%s/audio_report_%s.json" % (HERE, BATCH))
    report = json.load(open(rep_path)) if rep_path and os.path.exists(rep_path) else {}
    tmp = os.path.join(tempfile.gettempdir(), "trivia_dash_%s" % BATCH)
    os.makedirs(tmp, exist_ok=True)

    for r in bank["rounds"]:
        r["_kept"] = bool(r.get("_note"))

    sections, nav = [], []
    n_img = n_aud = 0
    for rnd in sorted(bank["rounds"], key=lambda r: r["round"]):
        kind = {"audio": "Audio round", "picture": "Picture round",
                "text": "Text round"}.get(rnd.get("kind"), "Round")
        nav.append('<a href="#round-%d">%d &middot; %s</a>'
                   % (rnd["round"], rnd["round"], E(rnd["category"])))
        cards = []
        for q in sorted(rnd["questions"], key=lambda q: q["n"]):
            media, meta = "", ""
            if q.get("image"):
                src = resolved.get(q["image"], {}).get("raw")
                d = img_data(src, tmp) if src and os.path.exists(src) else None
                if d:
                    n_img += 1
                    # the thumbnail is a downsampled proxy; the link goes to the
                    # exact Cloudinary URL the game serves, at full size
                    full = img_url(bank, assets, q["image"],
                                   negate=bool(q.get("image_negate")))
                    media = ('<div class="media">'
                             '<a class="shot" href="%s" target="_blank" '
                             'rel="noopener noreferrer" title="Open the full-size '
                             'picture"><img src="%s" alt="Picture for question %d" '
                             'loading="lazy"></a>'
                             '<a class="slug" href="%s" target="_blank" '
                             'rel="noopener noreferrer">%s &middot; full size &#8599;</a>'
                             '</div>' % (full, d, q["n"], full, q["image"]))
            elif q.get("audio"):
                p = "%s/audio_out/%s.mp3" % (HERE, q["audio"])
                d = aud_data(p, tmp) if os.path.exists(p) else None
                if d:
                    n_aud += 1
                    # the player is a local proxy; the link opens the exact Cloudinary clip the game plays
                    clip = aud_url(bank, q["audio"])
                    media = ('<div class="media audio"><audio controls preload="none" '
                             'src="%s"></audio><a class="slug" href="%s" target="_blank" '
                             'rel="noopener noreferrer" title="Open the clip in Cloudinary">'
                             '%s &middot; %s &middot; Cloudinary &#8599;</a>'
                             '</div>' % (d, clip, q["audio"], duration(p)))
                info = report.get(q["audio"], {})
                if info:
                    line = E(info.get("label", ""))
                    tit = info.get("title") or ""
                    if tit and not tit.startswith("(cached)"):
                        line += " &mdash; " + E(tit[:70])
                    meta = '<p class="src">%s</p>' % line
                    cap = info.get("caption_sample")
                    if cap:
                        meta += ('<p class="ev"><span>Captions over this window</span>'
                                 '%s</p>' % E(cap[:120]))
                    ev = info.get("evidence")
                    if ev:
                        meta += ('<p class="ev"><span>What the audio classifier hears</span>'
                                 '%s</p>' % E(ev))
            if q.get("draft") and not media:
                # brainstorm stage: the planned line or picture, until the real one is sourced
                meta = '<p class="ev"><span>Planned</span>%s</p>' % E(q["draft"]) + meta
            if rnd.get("kind") == "text" and rnd["_kept"]:
                pass
            cards.append(card(q, rnd, media, meta))
        note = '<p class="rnote">%s</p>' % E(rnd["note"]) if rnd.get("note") else ""
        sections.append(
            '<section class="round" id="round-%d"><header class="round-head">'
            '<span class="rn">Round %d</span><h2>%s</h2>'
            '<span class="kind">%s &middot; 10 per night</span></header>%s'
            '<div class="grid">%s</div></section>'
            % (rnd["round"], rnd["round"], E(rnd["category"]), kind, note, "".join(cards)))

    doc = TEMPLATE
    n_rounds = len(bank["rounds"])
    n_q = sum(len(r["questions"]) for r in bank["rounds"])
    words = {3: "three", 4: "four", 5: "five", 6: "six"}
    for k, v in (("batch", BATCH), ("nav", "".join(nav)),
                 ("sections", "".join(sections)),
                 ("n_rounds", str(n_rounds)), ("n_q", str(n_q)),
                 ("n_rounds_word", words.get(n_rounds, str(n_rounds))),
                 ("n_img", str(n_img)), ("n_aud", str(n_aud))):
        doc = doc.replace("{{%s}}" % k, v)
    out = os.path.join(tmp, "trivia_%s.html" % BATCH)
    open(out, "w").write(doc)
    print("%s  (%.1f MB, %d pictures, %d clips)"
          % (out, len(doc.encode()) / 1e6, n_img, n_aud))
    return out


TEMPLATE = """<title>Trivia {{batch}} Run Sheet</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=Archivo:wght@400;500;600;700&display=swap">
<style>
:root{
  --ground:#F1F3F2; --raised:#FFFFFF; --sunk:#E4E8E7;
  --line:#D2D8D7; --line-soft:#E2E7E6;
  --text:#171D1C; --dim:#5A6564; --faint:#84908E;
  --fri:#3D6E93; --fri-soft:#E6EEF4;
  --sat:#B7752A; --sat-soft:#F6EDE0;
  --brick:#A8412C; --brick-soft:#F6E7E3;
  --moss:#4C7A5A; --moss-soft:#E7F0EA;
  --shadow:0 1px 2px rgba(23,29,28,.06),0 6px 18px rgba(23,29,28,.05);
  --display:"Fraunces",Georgia,"Times New Roman",serif;
  --ui:"Archivo","Helvetica Neue",Arial,sans-serif;
}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){
    --ground:#0F1416; --raised:#171E20; --sunk:#121819;
    --line:#2A3436; --line-soft:#212A2C;
    --text:#E8EDEC; --dim:#9AA6A5; --faint:#6E7A79;
    --fri:#79ADD3; --fri-soft:#1A2733;
    --sat:#E0A55C; --sat-soft:#2C2317;
    --brick:#E08670; --brick-soft:#2E1D19;
    --moss:#8FBFA0; --moss-soft:#1B2620;
    --shadow:0 1px 2px rgba(0,0,0,.4),0 6px 18px rgba(0,0,0,.3);
  }
}
:root[data-theme="dark"]{
  --ground:#0F1416; --raised:#171E20; --sunk:#121819;
  --line:#2A3436; --line-soft:#212A2C;
  --text:#E8EDEC; --dim:#9AA6A5; --faint:#6E7A79;
  --fri:#79ADD3; --fri-soft:#1A2733;
  --sat:#E0A55C; --sat-soft:#2C2317;
  --brick:#E08670; --brick-soft:#2E1D19;
  --moss:#8FBFA0; --moss-soft:#1B2620;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 6px 18px rgba(0,0,0,.3);
}
*{box-sizing:border-box}
body{background:var(--ground);color:var(--text);font-family:var(--ui);
  font-size:15px;line-height:1.5;-webkit-font-smoothing:antialiased}
.wrap{max-width:1240px;margin:0 auto;padding:0 24px 96px}

.top{padding:44px 0 26px;border-bottom:2px solid var(--text)}
.eyebrow{font-size:11px;letter-spacing:.16em;text-transform:uppercase;
  color:var(--faint);font-weight:600;margin:0 0 12px}
h1{font-family:var(--display);font-weight:700;font-size:clamp(34px,5.4vw,58px);
  line-height:1.02;margin:0;text-wrap:balance;letter-spacing:-.015em}
.sub{margin:12px 0 0;color:var(--dim);max-width:63ch}
.facts{display:flex;flex-wrap:wrap;gap:10px 28px;margin-top:22px;
  font-variant-numeric:tabular-nums}
.fact{display:flex;flex-direction:column;gap:1px}
.fact b{font-family:var(--display);font-size:21px;font-weight:700;line-height:1.1}
.fact span{font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--faint)}

.status{margin:26px 0 0;padding:16px 18px;background:var(--raised);
  border:1px solid var(--line);border-left:3px solid var(--brick);border-radius:3px}
.status h3{margin:0 0 6px;font-family:var(--display);font-size:16px;font-weight:700}
.status p{margin:0;color:var(--dim);max-width:72ch}
.status p+p{margin-top:8px}
.status b{color:var(--text)}

.bar{position:sticky;top:0;z-index:20;background:var(--ground);
  border-bottom:1px solid var(--line);padding:12px 0;margin-bottom:8px;
  display:flex;flex-wrap:wrap;gap:16px;align-items:center}
.seg{display:flex;gap:2px;background:var(--sunk);padding:2px;border-radius:3px}
.seg button{font:inherit;font-size:13px;font-weight:600;border:0;cursor:pointer;
  background:transparent;color:var(--dim);padding:6px 14px;border-radius:2px}
.seg button[aria-pressed="true"]{background:var(--raised);color:var(--text);
  box-shadow:var(--shadow)}
.seg button:focus-visible{outline:2px solid var(--fri);outline-offset:1px}
.jump{display:flex;flex-wrap:wrap;gap:2px 14px;font-size:12.5px}
.jump a{color:var(--dim);text-decoration:none;border-bottom:1px solid transparent;
  padding-bottom:1px}
.jump a:hover{color:var(--text);border-bottom-color:var(--line)}
.jump a:focus-visible{outline:2px solid var(--fri);outline-offset:2px}

.round{padding-top:40px}
.round-head{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;
  padding-bottom:12px;border-bottom:1px solid var(--line)}
.rn{font-size:11px;letter-spacing:.14em;text-transform:uppercase;
  color:var(--faint);font-weight:700}
.round-head h2{font-family:var(--display);font-weight:700;font-size:27px;margin:0;
  letter-spacing:-.01em}
.kind{margin-left:auto;font-size:12px;color:var(--faint);letter-spacing:.04em}
.rnote{margin:10px 0 0;font-size:13px;color:var(--moss);padding-left:9px;
  border-left:2px solid var(--moss)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(430px,1fr));
  gap:1px;background:var(--line-soft);margin-top:14px}

.q{display:grid;grid-template-columns:170px 1fr;gap:16px;padding:16px;
  background:var(--raised);align-content:start}
.q.hide{display:none}
.q-media{align-self:start}
.media{display:flex;flex-direction:column;gap:5px}
.media img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:2px;
  background:var(--sunk);display:block}
.shot{display:block;border-radius:2px;position:relative;cursor:zoom-in;
  outline-offset:2px}
.shot img{transition:opacity .12s ease}
.shot:hover img{opacity:.82}
.shot:focus-visible{outline:2px solid var(--fri)}
a.slug{text-decoration:none;color:var(--faint)}
a.slug:hover{color:var(--fri)}
a.slug:focus-visible{outline:2px solid var(--fri);outline-offset:2px}
.media.audio{gap:4px}
.media audio{width:100%;height:32px}
.nomedia{font-size:11px;letter-spacing:.08em;text-transform:uppercase;
  color:var(--faint);background:var(--sunk);border-radius:2px;padding:14px 10px;
  text-align:center}
.slug{font-size:10.5px;color:var(--faint);letter-spacing:.05em;
  font-variant-numeric:tabular-nums}
.q-head{display:flex;align-items:center;gap:8px;margin-bottom:7px}
.q-head .cmt{margin-left:auto;font:inherit;font-size:12px;font-weight:600;color:var(--dim);background:var(--sunk);
  border:1px solid var(--line);border-radius:3px;padding:3px 9px;cursor:pointer}
.q-head .cmt:hover{color:var(--text);border-color:var(--faint)}
.q-head .cmt:focus-visible{outline:2px solid var(--fri);outline-offset:2px}
.cmt-tip{margin:0 0 8px;font-size:12px;color:var(--dim);background:var(--fri-soft);border-radius:3px;padding:6px 9px}
.num{font-family:var(--display);font-weight:700;font-size:18px;
  font-variant-numeric:tabular-nums;color:var(--faint);min-width:22px}
.tag{font-size:10.5px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;
  padding:3px 7px;border-radius:2px}
.tag.fri{background:var(--fri-soft);color:var(--fri)}
.tag.sat{background:var(--sat-soft);color:var(--sat)}
.tag.keep{background:var(--moss-soft);color:var(--moss)}
.ask{margin:0 0 8px;font-size:15px;line-height:1.42;text-wrap:pretty}
.ans{margin:0;font-size:14px;font-weight:600;color:var(--text)}
.ans span{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;
  color:var(--faint);margin-right:6px;font-weight:600}
.src{margin:9px 0 0;font-size:12px;color:var(--faint);line-height:1.4}
.ev{margin:6px 0 0;font-size:12px;color:var(--dim);line-height:1.45;
  padding-left:9px;border-left:2px solid var(--line)}
.ev span{display:block;font-size:10px;letter-spacing:.1em;text-transform:uppercase;
  color:var(--faint);font-weight:600;margin-bottom:2px}

footer{margin-top:56px;padding-top:20px;border-top:1px solid var(--line);
  color:var(--faint);font-size:12.5px}
footer code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px;
  background:var(--sunk);padding:1px 5px;border-radius:2px;color:var(--dim)}
footer p{max-width:72ch}

@media (max-width:900px){
  .grid{grid-template-columns:1fr}
  .q{grid-template-columns:130px 1fr}
}
@media (max-width:560px){
  .q{grid-template-columns:1fr}
  .media img{aspect-ratio:16/9}
}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>

<div class="wrap">
<header class="top">
  <p class="eyebrow">Batch {{batch}} &middot; assets in trivia_{{batch}}</p>
  <h1>This weekend&rsquo;s {{n_rounds_word}} rounds</h1>
  <p class="sub">Every question for Ankit&rsquo;s Friday Trivia and Ankit&rsquo;s Saturday
  Trivia, with the picture and the clip that will actually play. Odd numbers run Friday,
  even numbers Saturday. Click <b>Comment</b> on any question to leave a note on it.</p>
  <div class="facts">
    <div class="fact"><b>{{n_rounds}}</b><span>Rounds</span></div>
    <div class="fact"><b>{{n_q}}</b><span>Questions</span></div>
    <div class="fact"><b>{{n_img}}</b><span>Pictures</span></div>
    <div class="fact"><b>{{n_aud}}</b><span>Clips</span></div>
    <div class="fact"><b>~7/10</b><span>Target score</span></div>
  </div>
</header>

<nav class="bar">
  <div class="seg" role="group" aria-label="Filter by night">
    <button data-f="all" aria-pressed="true">Both nights</button>
    <button data-f="fri" aria-pressed="false">Friday</button>
    <button data-f="sat" aria-pressed="false">Saturday</button>
  </div>
  <div class="jump">{{nav}}</div>
</nav>

{{sections}}

<footer>
  <p>Built from <code>trivia/questions_{{batch}}.json</code>. The bank is the only file
  anyone edits by hand &mdash; <code>build_trivia.py</code> turns it into both game setups
  and validates them, and this page is regenerated from the same bank so it cannot drift
  from what the room sees. Pictures and clips here are downsampled review proxies; the
  game serves the full-quality versions from Cloudinary.</p>
</footer>
</div>

<script>
(function(){
  var buttons = document.querySelectorAll('.seg button');
  var cards = document.querySelectorAll('.q');
  buttons.forEach(function(b){
    b.addEventListener('click', function(){
      var f = b.dataset.f;
      buttons.forEach(function(o){ o.setAttribute('aria-pressed', String(o === b)); });
      cards.forEach(function(c){
        c.classList.toggle('hide', f !== 'all' && c.dataset.night !== f);
      });
    });
  });
})();
</script>
<script>
/* Per-question comments: the button opens claude.ai's own comment composer anchored to the question card.
   Publish with capabilities {"comments": {"composer_only": true}}; threads live in claude.ai's comment panel. */
(async () => {
  // Buttons are always shown. Where the page can't open the composer itself (comments === null, e.g. a viewer
  // outside the org), a click shows how to comment with claude.ai's own Comment tool instead.
  let comments = null;
  let off = false;
  const showTip = (card) => { const t = card.querySelector(".cmt-tip"); if (t) t.hidden = false; };
  document.addEventListener("click", async (ev) => {
    const b = ev.target.closest(".cmt");
    if (!b) return;
    ev.preventDefault();
    const card = b.closest(".q");
    if (!comments || off) { showTip(card); return; }
    try {
      await comments.openComposer({ element: card });
    } catch (e) {
      if (e && ["unavailable", "not_granted", "capability_disabled", "capability_removed"].includes(e.code)) off = true;
      showTip(card);
    }
  });
  try { comments = await window.claude?.use?.("comments"); } catch (e) { comments = null; }
})();
</script>
"""


if __name__ == "__main__":
    build()
