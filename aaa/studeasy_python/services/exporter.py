import json
from typing import Any, Dict, List


def build_offline_study_pack_html(
    quiz: List[Dict[str, Any]], flashcards: List[Dict[str, Any]]
) -> str:
    """Build a self-contained standalone offline HTML Study Pack."""
    json_payload = json.dumps({"quiz": quiz, "flashcards": flashcards}).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>StudEasy — Offline Study Pack</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:#0e1818;color:#f3f6f5;line-height:1.55;padding-bottom:3rem}}
  header{{background:#122020;border-bottom:1.5px solid #e5b95c;padding:1.3rem 1.4rem}}
  header h1{{font-size:1.75rem;font-weight:800}}
  header h1 span{{color:#e5b95c}}
  main{{max-width:860px;margin:1.5rem auto;padding:0 1rem}}
  .tabs{{display:flex;gap:.5rem;margin-bottom:1.1rem}}
  .tab{{padding:.6rem 1.15rem;border-radius:10px;border:1px solid rgba(229,185,92,.35);background:#162626;color:#cbd5d3;font-weight:700;cursor:pointer}}
  .tab.active{{background:#b87a1e;color:#fff;border-color:#fde68a}}
  .card{{background:#142222;border:1px solid rgba(229,185,92,.28);border-radius:14px;padding:1.15rem;margin-bottom:.95rem}}
  .meta{{display:flex;justify-content:space-between;font-size:.78rem;color:#93a3a0;font-weight:700;margin-bottom:.5rem}}
  .badge{{padding:.18rem .58rem;border-radius:999px;background:#6d28d9;color:#fff}}
  .q{{font-weight:700;margin-bottom:.75rem;white-space:pre-line;color:#fff}}
  .opts{{display:grid;gap:.45rem}}
  .opt{{text-align:left;padding:.68rem .95rem;border:1px solid rgba(255,255,255,.15);border-radius:10px;background:#1b2e2e;color:#f3f6f5;cursor:pointer;font:inherit}}
  .opt.ok{{background:rgba(16,185,129,.22);border-color:#10b981;color:#6ee7b7;font-weight:700}}
  .opt.no{{background:rgba(239,68,68,.22);border-color:#ef4444;color:#fca5a5;font-weight:700}}
  .exp{{display:none;margin-top:.68rem;padding:.68rem .85rem;background:#0e1818;border-left:3px solid #e5b95c;border-radius:6px;font-size:.84rem;color:#cbd5d3}}
  .fc{{cursor:pointer;text-align:center;padding:1.6rem 1.2rem}}
  .fc-ans{{display:none;margin-top:1rem;padding-top:1rem;border-top:1px dashed rgba(229,185,92,.35);color:#e5b95c;font-weight:700}}
  .hidden{{display:none}}
</style>
</head>
<body>
<header>
  <h1><span>Stud</span>Easy — Offline Study Pack</h1>
  <p style="color:#93a3a0;font-size:.86rem;margin-top:.2rem">Self-Contained Offline Reviewer &bull; Works Anywhere Without Internet</p>
</header>
<main>
  <div class="tabs">
    <button class="tab active" id="tQ" onclick="sw('q')">Quiz</button>
    <button class="tab" id="tC" onclick="sw('c')">Flashcards</button>
  </div>
  <div id="qView"></div>
  <div id="cView" class="hidden"></div>
</main>
<script>
const D={json_payload};
document.getElementById("tQ").textContent="Quiz ("+D.quiz.length+")";
document.getElementById("tC").textContent="Flashcards ("+D.flashcards.length+")";
function esc(s){{return String(s).replace(/[&<>"']/g,m=>({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[m]));}}
document.getElementById("qView").innerHTML=D.quiz.map(q=>'<div class="card"><div class="meta"><span>Question '+q.id+' • '+esc(q.type)+'</span><span class="badge">'+esc(q.priority)+'</span></div><div class="q">'+esc(q.question)+'</div><div class="opts">'+q.options.map(o=>'<button class="opt" onclick="chk(this,'+q.id+')">'+esc(o)+'</button>').join('')+'</div><div class="exp" id="e'+q.id+'"><strong style="color:#e5b95c">Source Fact:</strong> '+esc(q.explanation)+'</div></div>').join('');
document.getElementById("cView").innerHTML=D.flashcards.map(c=>'<div class="card fc" onclick="this.querySelector(\\'.fc-ans\\').style.display=this.querySelector(\\'.fc-ans\\').style.display===\\'block\\'?\\'none\\':\\'block\\'"><div class="meta"><span>Card '+c.id+' • '+esc(c.tag)+'</span><span class="badge">'+esc(c.priority)+'</span></div><div class="q" style="margin-top:.75rem">'+esc(c.front)+'</div><div style="font-size:.78rem;color:#93a3a0">(Click to reveal answer)</div><div class="fc-ans">'+esc(c.back)+(c.context&&c.context!==c.back?'<div style="font-weight:400;color:#cbd5d3;font-size:.84rem;margin-top:.5rem">'+esc(c.context)+'</div>':'')+'</div></div>').join('');
function chk(btn,id){{const q=D.quiz.find(x=>x.id===id);btn.parentNode.querySelectorAll('.opt').forEach(b=>{{b.disabled=true;if(b.textContent===q.answer)b.classList.add('ok');else if(b===btn)b.classList.add('no');}});document.getElementById('e'+id).style.display='block';}}
function sw(m){{document.getElementById('qView').classList.toggle('hidden',m!=='q');document.getElementById('cView').classList.toggle('hidden',m!=='c');document.getElementById('tQ').classList.toggle('active',m==='q');document.getElementById('tC').classList.toggle('active',m==='c');}}
</script>
</body>
</html>"""
