"""
StudyBuddy - your AI study assistant  (Streamlit + Google Gemini)

Features: Notes Summarizer, AI Quiz, Ask AI Tutor, Flashcards,
          Study Planner with reminders, My Study Space dashboard.

Run:
    pip install -r requirements.txt
    streamlit run app.py
"""

import base64
import hashlib
import hmac
import html as _html
import json
import os
import random
import re
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import streamlit as st

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
APP_NAME = "StudyBuddy"
DEFAULT_MODEL = "gemini-3.5-flash-lite"      # change in the sidebar if needed
BACKUP_MODEL = "gemini-3.1-flash-lite"       # tried if the main model stays busy
USERS_FILE = Path(__file__).parent / "users.json"      # accounts (passwords stored as salted hashes)
DATA_DIR = Path(__file__).parent / "user_data"         # one data file per user
MAX_CHARS = 60000                            # max note characters sent to AI

st.set_page_config(page_title=f"{APP_NAME} - AI Study Assistant", page_icon="🦉", layout="wide")

TOOLS = [
    ("summarizer", "📄", "Notes Summarizer", "Turn lengthy PDFs into clear study notes."),
    ("quiz", "🧠", "AI Quiz", "Test your knowledge with smart questions."),
    ("tutor", "💬", "Ask AI Tutor", "Understand difficult concepts easily."),
    ("flashcards", "🗂️", "Flashcards", "Revise important topics quickly."),
    ("planner", "📅", "Study Planner", "Organise lessons and get reminders."),
    ("space", "✨", "My Study Space", "Your personal learning dashboard."),
]
PAGE_NAMES = {k: (icon, name) for k, icon, name, _ in TOOLS}
PAGE_NAMES["home"] = ("🏠", "Home")

QUOTES = [
    "Small steps every day beat big plans someday.",
    "You don't need to be perfect, just consistent.",
    "Every concept feels hard until the moment it clicks.",
    "Future you is already proud of today's effort.",
    "Mistakes are just your brain taking notes.",
    "Twenty focused minutes can change your whole day.",
]

# --------------------------------------------------------------------------
# Styling (light background, darker headings, white text on dark blocks)
# --------------------------------------------------------------------------
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Nunito:wght@400;600;700&display=swap');

:root{
  --bg:#faf7ff; --lav:#efe6fc; --line:#e6dcf7; --ink:#2d1b5a;
  --purple:#5b2d91; --accent:#7c4dbd; --accent2:#a06cd5; --coral:#ff7a90; --muted:#6b6280;
}
.stApp{background:var(--bg);}
.stApp p, .stApp label, .stApp li, .stApp .stMarkdown{font-family:'Nunito',sans-serif;}
h1,h2,h3,h4{font-family:'Fredoka',sans-serif !important; color:var(--ink) !important;}
.block-container{max-width:1100px; padding-top:2rem;}
header[data-testid="stHeader"]{background:transparent;}

/* soft floating background blobs */
.stApp::before,.stApp::after{content:""; position:fixed; border-radius:50%; pointer-events:none; z-index:0; opacity:.55;}
.stApp::before{width:420px;height:420px;top:-140px;right:-120px;
  background:radial-gradient(circle,#e3d4fa 0%,rgba(227,212,250,0) 70%); animation:drift 14s ease-in-out infinite alternate;}
.stApp::after{width:360px;height:360px;bottom:-120px;left:-100px;
  background:radial-gradient(circle,#ffd9e2 0%,rgba(255,217,226,0) 70%); animation:drift 18s ease-in-out infinite alternate-reverse;}

/* sidebar */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#efe6fc 0%,#e2d3f7 100%); border-right:1px solid var(--line);}
.brand{display:flex;align-items:center;gap:10px;margin:4px 0 14px;}
.brand .owl{font-size:2rem;animation:bob 3s ease-in-out infinite;}
.brand .name{font-family:'Fredoka',sans-serif;font-size:1.5rem;font-weight:700;color:var(--ink);}

/* buttons */
button[data-testid^="stBaseButton-primary"], button[kind="primary"]{
  background:linear-gradient(135deg,#6a3aa8,#8a5ccc) !important; color:#fff !important; border:0 !important;
  border-radius:14px !important; padding:.6rem 1rem !important; font-weight:700 !important;
  box-shadow:0 6px 16px rgba(106,58,168,.25); transition:transform .15s ease, box-shadow .15s ease;}
button[data-testid^="stBaseButton-primary"] *, button[kind="primary"] *{color:#fff !important;}
button[data-testid^="stBaseButton-primary"]:hover, button[kind="primary"]:hover{
  transform:translateY(-2px); box-shadow:0 10px 22px rgba(106,58,168,.35); filter:brightness(1.06);}
button[data-testid^="stBaseButton-secondary"], button[kind="secondary"]{
  background:#fff !important; color:var(--purple) !important; border:1.5px solid var(--line) !important;
  border-radius:14px !important; font-weight:700 !important; transition:transform .15s ease, border-color .15s ease;}
button[data-testid^="stBaseButton-secondary"] *, button[kind="secondary"] *{color:var(--purple) !important;}
button[data-testid^="stBaseButton-secondary"]:hover, button[kind="secondary"]:hover{
  transform:translateY(-2px); border-color:var(--accent2) !important;}

/* hero */
.hero{position:relative; overflow:hidden; display:flex; align-items:center; justify-content:space-between; gap:20px;
  border-radius:28px; padding:34px 40px; margin-bottom:26px;
  background:linear-gradient(120deg,#4b2380,#7c4dbd,#a06cd5,#7c4dbd,#4b2380); background-size:300% 300%;
  animation:gradientShift 9s ease infinite; box-shadow:0 14px 40px rgba(91,45,145,.28);}
.hero h1{color:#fff !important; margin:0 0 8px; font-size:2.1rem; line-height:1.2;}
.hero p{color:#f1e8ff !important; margin:0; font-size:1.05rem;}
.hero .pill{display:inline-block; background:rgba(255,255,255,.2); color:#fff; border-radius:999px;
  padding:6px 14px; margin:16px 8px 0 0; font-weight:700; font-size:.9rem; backdrop-filter:blur(4px);}
.hero .mascot{font-size:5.2rem; animation:bob 3s ease-in-out infinite; filter:drop-shadow(0 8px 12px rgba(0,0,0,.25));}
.hero .float{position:absolute; font-size:1.6rem; opacity:.85; animation:floatUp 7s ease-in-out infinite;}
.hero .f1{left:52%; bottom:-10px; animation-delay:0s;}
.hero .f2{left:64%; bottom:-10px; animation-delay:1.6s;}
.hero .f3{left:76%; bottom:-10px; animation-delay:3.2s;}
.hero .f4{left:44%; bottom:-10px; animation-delay:4.8s;}
.hero .f5{left:88%; bottom:-10px; animation-delay:2.4s;}

/* tool cards */
.tool-card{background:#fff; border:1px solid var(--line); border-radius:22px; padding:22px 24px; margin-bottom:8px;
  box-shadow:0 6px 20px rgba(124,77,189,.08); transition:transform .25s ease, box-shadow .25s ease;
  animation:fadeUp .6s ease both;}
.tool-card:hover{transform:translateY(-5px); box-shadow:0 16px 34px rgba(124,77,189,.2);}
.tool-card .icon{font-size:2.1rem; display:inline-block; margin-bottom:6px;}
.tool-card:hover .icon{animation:wiggle .6s ease;}
.tool-card h4{margin:0 0 4px; color:var(--purple) !important; font-size:1.2rem;}
.tool-card p{margin:0; color:var(--muted); font-size:.95rem;}

/* generic cards */
.soft-card{background:#fff; border:1px solid var(--line); border-radius:20px; padding:20px 24px; margin:10px 0;
  box-shadow:0 6px 20px rgba(124,77,189,.07); animation:fadeUp .4s ease both;}
.page-head{display:flex; align-items:center; gap:14px; margin:4px 0 14px;}
.page-head .big{font-size:2.4rem; animation:bob 3.5s ease-in-out infinite;}
.page-head h2{margin:0; font-size:1.9rem;}
.page-head p{margin:0; color:var(--muted);}

/* flashcards */
.flash{border-radius:26px; padding:46px 34px; min-height:210px; display:flex; flex-direction:column;
  align-items:center; justify-content:center; text-align:center; animation:popIn .35s ease both;
  box-shadow:0 14px 34px rgba(91,45,145,.18);}
.flash.front{background:#fff; border:2px solid var(--line);}
.flash.back{background:linear-gradient(135deg,#4b2380,#7c4dbd);}
.flash .tag{font-size:.78rem; letter-spacing:.14em; font-weight:700; margin-bottom:12px;}
.flash.front .tag{color:var(--accent2);} .flash.back .tag{color:#e3d4fa;}
.flash .text{font-family:'Fredoka',sans-serif; font-size:1.55rem; line-height:1.35;}
.flash.front .text{color:var(--ink);} .flash.back .text{color:#fff;}

/* quiz result */
.score-card{background:linear-gradient(135deg,#4b2380,#7c4dbd); border-radius:24px; padding:26px; text-align:center;
  box-shadow:0 12px 30px rgba(91,45,145,.25); animation:popIn .4s ease both; margin:8px 0 14px;}
.score-card .num{font-family:'Fredoka',sans-serif; font-size:3.2rem; color:#fff; font-weight:700;}
.score-card .msg{color:#efe6fc; font-size:1.05rem;}
.ans{border-radius:16px; padding:14px 18px; margin:10px 0; animation:fadeUp .4s ease both;}
.ans.ok{background:#e9f9ef; border:1px solid #bfe8cd; color:#14532d;}
.ans.bad{background:#fff0f2; border:1px solid #f7c5cd; color:#7f1d2d;}
.ans b{color:inherit;}

/* reminders + chips */
.remind{background:linear-gradient(135deg,#ff7a90,#ff9a6a); color:#fff; border-radius:18px; padding:14px 20px; margin:0 0 14px;
  font-weight:700; animation:pulse 1.8s ease-in-out infinite; box-shadow:0 8px 22px rgba(255,122,144,.35);}
.chip{display:inline-block; border-radius:999px; padding:3px 12px; font-size:.78rem; font-weight:700; margin-left:6px;}
.chip.up{background:#ece3fb; color:#5b2d91;} .chip.now{background:#ffe3e8; color:#b4233f;}
.chip.done{background:#e0f6e8; color:#1b6b3a;} .chip.miss{background:#f1eef6; color:#6b6280;}
.chip.subj{background:#fff3d6; color:#8a5a00;}
.quote{color:var(--muted); font-style:italic; margin:4px 0 12px;}

/* keyframes */
@keyframes gradientShift{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}
@keyframes floatUp{0%{transform:translateY(0) rotate(0deg);opacity:0}15%{opacity:.9}100%{transform:translateY(-190px) rotate(25deg);opacity:0}}
@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}
@keyframes wiggle{0%,100%{transform:rotate(0)}25%{transform:rotate(-12deg)}75%{transform:rotate(12deg)}}
@keyframes drift{from{transform:translate(0,0) scale(1)}to{transform:translate(40px,30px) scale(1.12)}}
@keyframes popIn{from{opacity:0;transform:scale(.94)}to{opacity:1;transform:scale(1)}}
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.015)}}

/* illustrations */
.art{background:linear-gradient(135deg,#d9c9f7 0%,#bfe8f6 100%); border-radius:26px; overflow:hidden; width:100%;
  max-width:230px; box-shadow:0 8px 22px rgba(91,45,145,.18);}
.art img{display:block; width:100%; height:auto;}
.art.small{max-width:130px; border-radius:20px;}
.hero .mascot{font-size:inherit; width:210px; flex-shrink:0; position:relative; z-index:1; filter:none;}
.hero .float{z-index:0;}
.page-head .grow{flex:1;}
.head-art{width:130px; flex-shrink:0;}
.step-card{background:#fbfaf6; border:1px solid #ebe5dc; border-radius:22px; padding:20px 20px 0; overflow:hidden;
  animation:fadeUp .6s ease both; transition:transform .25s ease, box-shadow .25s ease;}
.step-card:hover{transform:translateY(-5px); box-shadow:0 16px 34px rgba(124,77,189,.18);}
.step-tag{display:inline-block; background:#e7eefc; color:#3b4f8a; border-radius:8px; padding:3px 10px;
  font-size:.72rem; font-weight:700; letter-spacing:.08em;}
.step-card h4{font-size:1.3rem; line-height:1.25; margin:12px 0 6px; padding:0 !important; color:var(--ink) !important;}
.step-card p{color:var(--muted); font-size:.93rem; margin:0 0 14px; min-height:2.8em;}
.step-card .art{width:calc(100% + 40px); max-width:none; margin:0 -20px; border-radius:0; box-shadow:none;}
.empty{text-align:center;}
.empty .art{margin:0 auto 10px;}
@media (max-width:700px){ .head-art{display:none;} .hero .mascot{width:170px;} }

@media (max-width:700px){
  .hero{flex-direction:column; text-align:center; padding:26px 20px;}
  .hero h1{font-size:1.6rem;} .hero .mascot{font-size:4rem;}
}
"""


def inject_css():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def esc(x):
    return _html.escape(str(x))


def H(s):
    """Collapse multi-line HTML into one line (markdown would treat indented lines as code)."""
    return "".join(line.strip() for line in s.strip().splitlines())


def fmt_time(hhmm):
    return datetime.strptime(hhmm, "%H:%M").strftime("%I:%M %p").lstrip("0")


def go(page):
    st.session_state.page = page


# --------------------------------------------------------------------------
# Illustrations: "Buddy", the study mascot (original art drawn as SVG, no image files needed)
# --------------------------------------------------------------------------
INK, SKIN, HOOD = "#1b1230", "#ffe8d2", "#7c4dbd"
POSES = {"Notes Summarizer": "read", "AI Quiz": "think", "Ask AI Tutor": "chat",
         "Flashcards": "cards", "Study Planner": "plan", "My Study Space": "trophy"}

_SVG_CSS = (
    ".buddy{animation:bob 3.4s ease-in-out infinite}"
    ".blink{transform-box:fill-box;transform-origin:center;animation:blink 4.5s infinite}"
    ".wave{transform-box:view-box;animation:wave 1.4s ease-in-out infinite}"
    ".spark{transform-box:fill-box;transform-origin:center;animation:twinkle 2.4s ease-in-out infinite}"
    ".dot{animation:dot 1.2s ease-in-out infinite}"
    "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}"
    "@keyframes blink{0%,90%,100%{transform:scaleY(1)}95%{transform:scaleY(.1)}}"
    "@keyframes wave{0%,100%{transform:rotate(-8deg)}50%{transform:rotate(14deg)}}"
    "@keyframes twinkle{0%,100%{transform:scale(.7);opacity:.6}50%{transform:scale(1.15);opacity:1}}"
    "@keyframes dot{0%,100%{opacity:.25}50%{opacity:1}}"
)


def _arm(d):
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="22" stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="{HOOD}" stroke-width="14" stroke-linecap="round"/>')


def _hand(x, y):
    return f'<circle cx="{x}" cy="{y}" r="9" fill="{SKIN}" stroke="{INK}" stroke-width="4"/>'


def _spark(x, y, scale, delay):
    return (f'<g class="spark" style="animation-delay:{delay}s"><path transform="translate({x} {y}) scale({scale})" '
            'd="M0 -12 L3 -3 L12 0 L3 3 L0 12 L-3 3 L-12 0 L-3 -3 Z" fill="#fff"/></g>')


def _text(x, y, size, ch):
    return (f'<text x="{x}" y="{y}" text-anchor="middle" font-size="{size}" font-weight="700" '
            f'font-family="Arial, sans-serif" fill="{INK}">{ch}</text>')


_OUT = f'stroke="{INK}" stroke-width="4" stroke-linejoin="round"'
_ARM_DOWN = _arm("M68 168 C62 186 62 214 66 238")
_ARM_DOWN_R = _arm("M152 168 C158 186 158 214 154 238")

# pose -> (parts drawn over the hoodie but under the face, parts drawn over the face)
_POSE_PARTS = {
    "wave": (_ARM_DOWN + '<g class="wave" style="transform-origin:148px 162px">'
             + _arm("M148 162 C170 152 178 130 174 108") + _hand(174, 104) + "</g>", ""),
    "read": (_arm("M68 168 C66 180 76 188 90 190") + _arm("M152 168 C154 180 144 188 130 190"),
             f'<path d="M64 178 L110 188 L156 178 L156 214 L110 224 L64 214 Z" fill="#fff" {_OUT}/>'
             f'<path d="M110 188 V224" stroke="{INK}" stroke-width="3"/>'
             '<path d="M76 194 L100 198 M76 204 L100 208 M120 198 L144 194 M120 208 L144 204" '
             'stroke="#b9a6dc" stroke-width="3" stroke-linecap="round"/>' + _hand(88, 186) + _hand(132, 186)),
    "think": (_ARM_DOWN, _arm("M150 170 C172 160 152 146 128 132") + _hand(126, 130)
              + f'<circle cx="176" cy="46" r="21" fill="#fff" {_OUT}/>' + _text(176, 57, 30, "?")
              + f'<circle cx="156" cy="78" r="4.5" fill="#fff" {_OUT}/><circle cx="148" cy="90" r="2.5" fill="#fff" {_OUT}/>'),
    "chat": (_ARM_DOWN + _ARM_DOWN_R,
             f'<path d="M150 60 L146 74 L164 60 Z" fill="#fff" {_OUT}/><rect x="138" y="22" width="66" height="40" rx="14" fill="#fff" {_OUT}/>'
             + "".join(f'<circle class="dot" style="animation-delay:{i * .25}s" cx="{156 + i * 14}" cy="42" r="4.5" fill="{INK}"/>' for i in range(3))
             + f'<rect x="12" y="62" width="46" height="30" rx="12" fill="#ffe3e8" {_OUT}/>'
             + f'<circle cx="28" cy="77" r="3.5" fill="{INK}"/><circle cx="40" cy="77" r="3.5" fill="{INK}"/>'),
    "cards": (_arm("M68 168 C58 178 62 190 74 196") + _arm("M152 168 C162 178 158 190 146 196"),
              f'<g transform="rotate(-12 92 180)"><rect x="66" y="150" width="52" height="62" rx="9" fill="#fff" {_OUT}/>'
              + _text(92, 190, 28, "Q") + "</g>"
              + f'<g transform="rotate(10 130 180)"><rect x="104" y="150" width="52" height="62" rx="9" fill="#ffe3e8" {_OUT}/>'
              + _text(130, 190, 28, "A") + "</g>" + _hand(72, 196) + _hand(148, 196)),
    "plan": (_ARM_DOWN, _arm("M150 168 C152 184 140 194 128 198")
             + f'<rect x="116" y="146" width="70" height="62" rx="10" fill="#fff" {_OUT}/>'
             + f'<path d="M116 158 a10 10 0 0 1 10 -12 h50 a10 10 0 0 1 10 12 z" fill="#ff7a90" {_OUT}/>'
             + "".join(f'<circle cx="{130 + c * 14}" cy="{174 + r * 14}" r="2.8" fill="#b9a6dc"/>' for r in range(2) for c in range(4))
             + f'<path d="M158 190 l6 6 l12 -12" fill="none" stroke="#25a35a" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
             + _hand(122, 198)),
    "trophy": (_ARM_DOWN + _arm("M148 162 C168 154 178 142 174 124"),
               f'<path d="M158 62 h32 v16 c0 12 -8 20 -16 20 c-8 0 -16 -8 -16 -20 z" fill="#ffc94d" {_OUT}/>'
               f'<rect x="170" y="98" width="8" height="9" fill="#ffc94d" {_OUT}/><rect x="162" y="106" width="24" height="7" rx="2" fill="#ffc94d" {_OUT}/>'
               + _hand(174, 122) + _spark(150, 60, 1.1, .3) + _spark(200, 84, .8, 1.1)),
}


@lru_cache(maxsize=None)
def buddy_svg(pose):
    under, over = _POSE_PARTS.get(pose, _POSE_PARTS["wave"])
    face = (f'<circle cx="68" cy="102" r="8" fill="{SKIN}" {_OUT}/><circle cx="152" cy="102" r="8" fill="{SKIN}" {_OUT}/>'
            f'<circle cx="110" cy="98" r="42" fill="{SKIN}" {_OUT}/>'
            f'<path d="M68 92 C64 56 92 44 112 48 C134 46 156 62 152 92 C140 76 126 72 110 74 C94 74 80 78 68 92 Z" fill="{INK}"/>'
            f'<path d="M104 50 C104 36 118 32 124 40" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
            f'<g class="blink"><circle cx="93" cy="102" r="4.5" fill="{INK}"/><circle cx="127" cy="102" r="4.5" fill="{INK}"/></g>'
            '<ellipse cx="82" cy="116" rx="7" ry="4" fill="#ff9ab0" opacity=".7"/><ellipse cx="138" cy="116" rx="7" ry="4" fill="#ff9ab0" opacity=".7"/>'
            f'<path d="M100 118 Q110 128 120 118" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round"/>')
    body = (f'<path d="M60 242 C60 160 82 144 110 144 C138 144 160 160 160 242 Z" fill="{HOOD}" {_OUT}/>'
            f'<path d="M92 147 Q110 162 128 147" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 230">'
            f"<style>{_SVG_CSS}</style>" + _spark(30, 46, 1, 0) + _spark(198, 156, .8, .8) + _spark(24, 128, .6, 1.4)
            + '<g class="buddy">' + body + under + face + over + "</g></svg>")


@lru_cache(maxsize=None)
def buddy_art(pose="wave", small=False):
    uri = "data:image/svg+xml;base64," + base64.b64encode(buddy_svg(pose).encode("utf-8")).decode("ascii")
    return f'<div class="art{" small" if small else ""}"><img src="{uri}" alt="Buddy the study mascot"/></div>'


def empty_state(pose, text):
    st.markdown(H(f'<div class="soft-card empty">{buddy_art(pose, True)}<p>{esc(text)}</p></div>'), unsafe_allow_html=True)


def page_header(icon, title, subtitle):
    if st.session_state.page != "home":
        st.button("← Home", key=f"home_{title}", on_click=go, args=("home",))
    st.markdown(H(f"""
    <div class="page-head"><div class="big">{icon}</div>
    <div class="grow"><h2>{esc(title)}</h2><p>{esc(subtitle)}</p></div>
    <div class="head-art">{buddy_art(POSES.get(title, "wave"), True)}</div></div>"""), unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Saved data (a simple JSON file next to app.py)
# --------------------------------------------------------------------------
EMPTY_DATA = {"summaries": [], "quizzes": [], "decks": [], "sessions": [], "activity_days": []}


def data_path():
    user = st.session_state.get("user") or {}
    if not user or user.get("guest"):
        return None  # guests are not saved
    return DATA_DIR / f"{user['id']}.json"


def load_data():
    data = {k: list(v) for k, v in EMPTY_DATA.items()}
    path = data_path()
    if path and path.exists():
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            for k in data:
                if isinstance(saved.get(k), list):
                    data[k] = saved[k]
        except (json.JSONDecodeError, OSError):
            pass
    return data


def save_data():
    path = data_path()
    if path is None:  # guest mode: nothing is saved
        return
    try:
        DATA_DIR.mkdir(exist_ok=True)
        path.write_text(json.dumps(st.session_state.data, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as e:
        st.warning(f"Could not save your data: {e}")


def D():
    return st.session_state.data


def mark_active():
    today = date.today().isoformat()
    if today not in D()["activity_days"]:
        D()["activity_days"].append(today)
    save_data()


def current_streak():
    days = {date.fromisoformat(d) for d in D()["activity_days"]}
    d = date.today()
    if d not in days:
        d -= timedelta(days=1)
    n = 0
    while d in days:
        n += 1
        d -= timedelta(days=1)
    return n


# --------------------------------------------------------------------------
# Gemini helpers
# --------------------------------------------------------------------------
class AIError(Exception):
    """A problem we can explain to the student in plain words."""


def get_api_key():
    key = (st.session_state.get("api_key_input") or "").strip()
    if not key:
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    if not key:
        try:
            key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            key = ""
    return key.strip()


@st.cache_resource(show_spinner=False)
def get_client(key):
    from google import genai
    return genai.Client(api_key=key)


def is_busy_error(e):
    msg = str(e).lower()
    return any(w in msg for w in ("503", "unavailable", "high demand", "overloaded", "504", "deadline"))


def friendly_error(e):
    msg = str(e)
    low = msg.lower()
    if is_busy_error(e):
        return "Gemini is very busy right now (this is on Google's side, not your app). Please try again in a minute."
    if "api key" in low or "api_key" in low or "permission" in low or "401" in msg or "403" in msg:
        return "Gemini rejected the API key. Please check it in the sidebar."
    if "429" in msg or "quota" in low or "resource_exhausted" in low:
        return "Rate limit reached. Wait a minute and try again (free keys have daily limits)."
    if "404" in msg or "not found" in low:
        return f"Model '{st.session_state.get('model_name', DEFAULT_MODEL)}' was not found. Check the model name in the sidebar."
    return f"Gemini error: {msg[:300]}"


def ask_gemini(prompt, system=None, json_mode=False):
    key = get_api_key()
    if not key:
        raise AIError("Add your Gemini API key in the sidebar first (or set the GEMINI_API_KEY environment variable).")
    try:
        from google.genai import types
    except ImportError:
        raise AIError("The Gemini library is missing. Run:  pip install google-genai")
    cfg = {}
    if system:
        cfg["system_instruction"] = system
    if json_mode:
        cfg["response_mime_type"] = "application/json"
    main_model = st.session_state.get("model_name") or DEFAULT_MODEL
    # Busy server? Retry the main model 3 times (waiting a bit longer each time), then try the backup model once.
    plan = [(main_model, 0), (main_model, 2), (main_model, 4)]
    if BACKUP_MODEL != main_model:
        plan.append((BACKUP_MODEL, 1))
    resp, last_error = None, None
    for model, wait in plan:
        if wait:
            time.sleep(wait)
        try:
            resp = get_client(key).models.generate_content(
                model=model, contents=prompt, config=types.GenerateContentConfig(**cfg))
            break
        except Exception as e:  # network, quota, bad key ...
            last_error = e
            if not is_busy_error(e):
                raise AIError(friendly_error(e)) from e
    if resp is None:
        raise AIError(friendly_error(last_error)) from last_error
    text = (resp.text or "").strip()
    if not text:
        raise AIError("Gemini sent an empty reply. Please try again.")
    return text


def parse_json(text):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"(\[.*\]|\{.*\})", t, re.S)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
    raise AIError("The AI reply was not in the expected format. Please try again.")


def as_list(obj, key):
    if isinstance(obj, dict):
        obj = obj.get(key, [])
    return obj if isinstance(obj, list) else []


def run_ai(message, fn, *args):
    """Run an AI call with a spinner and show friendly errors."""
    with st.spinner(message):
        try:
            return fn(*args)
        except AIError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Something went wrong: {e}")
    return None


def lang_rule(language):
    if language.startswith("Hinglish"):
        return "Write in Hinglish (Hindi in Roman script mixed with simple English). Keep technical terms in English."
    return "Write in clear, simple English."


def extract_text(uploaded):
    if uploaded.name.lower().endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError:
            raise AIError("PDF support needs:  pip install pypdf")
        reader = PdfReader(uploaded)
        return "\n".join((p.extract_text() or "") for p in reader.pages).strip()
    return uploaded.getvalue().decode("utf-8", errors="ignore").strip()


# --------------------------------------------------------------------------
# AI tasks
# --------------------------------------------------------------------------
STYLES = {
    "Short bullet points": "Summarize as 6-10 concise bullet points covering the most important ideas.",
    "Detailed notes": "Write well-organised study notes with headings, sub-points and small examples (Markdown).",
    "Explain like I'm 15": "Explain the content in very simple words with everyday analogies.",
    "Exam revision sheet": "Make a one-page revision sheet: key points, definitions/formulas, and 5 likely exam questions at the end.",
    "Key terms & definitions": "List the key terms with a one-line definition each (Markdown list).",
}


def ai_summarize(text, style, language):
    prompt = (f"{STYLES[style]}\n{lang_rule(language)}\n"
              "Use only the content below. Do not invent facts.\n\n--- NOTES ---\n" + text[:MAX_CHARS])
    return ask_gemini(prompt, system="You are a careful study assistant that turns messy notes into clear study material.")


def ai_quiz(topic, notes, n, difficulty):
    source = f"Notes:\n{notes[:MAX_CHARS]}" if notes.strip() else f"Topic: {topic}"
    prompt = (f"Create a {difficulty} multiple-choice quiz with exactly {n} questions.\n{source}\n\n"
              'Return ONLY a JSON array. Each item: {"question": str, "options": [4 short strings], '
              '"answer_index": int (0-3), "explanation": one or two sentences}. '
              "Exactly one option must be correct. Make the wrong options believable.")
    items = as_list(parse_json(ask_gemini(prompt, json_mode=True)), "questions")
    out = []
    for q in items:
        try:
            opts = [str(o) for o in q["options"]]
            ai = int(q["answer_index"])
            if len(opts) < 2 or not 0 <= ai < len(opts):
                continue
            correct = opts[ai]
            random.shuffle(opts)
            out.append({"question": str(q["question"]), "options": opts, "answer_index": opts.index(correct),
                        "explanation": str(q.get("explanation", ""))})
        except (KeyError, TypeError, ValueError):
            continue
    if not out:
        raise AIError("Could not build a quiz from the AI reply. Please try again.")
    return out


def ai_flashcards(topic, notes, n):
    source = f"Notes:\n{notes[:MAX_CHARS]}" if notes.strip() else f"Topic: {topic}"
    prompt = (f"Create exactly {n} flashcards for revision.\n{source}\n\n"
              'Return ONLY a JSON array. Each item: {"front": a short question or term, "back": a clear answer in 1-2 sentences}.')
    items = as_list(parse_json(ask_gemini(prompt, json_mode=True)), "cards")
    cards = [{"front": str(c["front"]), "back": str(c["back"]), "known": False}
             for c in items if isinstance(c, dict) and c.get("front") and c.get("back")]
    if not cards:
        raise AIError("Could not build flashcards from the AI reply. Please try again.")
    return cards


def ai_plan(subjects, goal_date, hours, start_time):
    today = date.today()
    prompt = (f"Today is {today.isoformat()}. Create a realistic study schedule.\n"
              f"Subjects/topics: {subjects}\nGoal or exam date: {goal_date.isoformat()}\n"
              f"Study hours available per day: {hours}\nDaily start time: {start_time}\n\n"
              "Rules: sessions must be between today and the goal date; each session 25-90 minutes; "
              "never exceed the daily hours; leave short gaps between sessions on the same day; "
              "use the last day or two for revision; at most 40 sessions in total.\n"
              'Return ONLY a JSON array. Each item: {"title": str, "subject": str, "date": "YYYY-MM-DD", '
              '"time": "HH:MM" (24h), "duration_min": int, "notes": a short tip}.')
    out = []
    for s in as_list(parse_json(ask_gemini(prompt, json_mode=True)), "sessions"):
        try:
            d = datetime.strptime(str(s["date"]), "%Y-%m-%d").date()
            t = datetime.strptime(str(s["time"]), "%H:%M").strftime("%H:%M")
            if d < today:
                continue
            out.append({"title": str(s["title"]), "subject": str(s.get("subject", "")), "date": d.isoformat(),
                        "time": t, "duration": max(10, min(240, int(s.get("duration_min", 45)))),
                        "notes": str(s.get("notes", ""))})
        except (KeyError, TypeError, ValueError):
            continue
    if not out:
        raise AIError("Could not build a plan from the AI reply. Please try again.")
    return out[:40]


def ai_tutor_reply(history, level, language):
    transcript = "\n".join(f"{'Student' if m['role'] == 'user' else 'Tutor'}: {m['content']}" for m in history[-12:])
    system = ("You are StudyBuddy, a friendly and patient tutor for a college student. "
              f"The student's name is {st.session_state.user['name']}. Their level: {level}. {lang_rule(language)} "
              "Explain step by step with a simple example. Use short Python or C code when it helps. "
              "Keep answers focused (under about 250 words unless asked for more). "
              "If you are not sure about something, say so instead of guessing.")
    return ask_gemini(f"{transcript}\nTutor:", system=system)


# --------------------------------------------------------------------------
# Study sessions, reminders, calendar export
# --------------------------------------------------------------------------
def session_start(s):
    return datetime.strptime(f"{s['date']} {s['time']}", "%Y-%m-%d %H:%M")


def session_end(s):
    return session_start(s) + timedelta(minutes=s.get("duration", 30))


def new_session(title, subject, d, t, duration, remind_before, notes=""):
    return {"id": uuid.uuid4().hex[:10], "title": title.strip(), "subject": subject.strip(),
            "date": d.isoformat() if isinstance(d, date) else d,
            "time": t.strftime("%H:%M") if hasattr(t, "strftime") else t,
            "duration": int(duration), "remind_before": int(remind_before), "notes": notes,
            "done": False, "notified": False}


def due_sessions():
    now = datetime.now()
    out = []
    for s in D()["sessions"]:
        if s["done"]:
            continue
        if session_start(s) - timedelta(minutes=s.get("remind_before", 10)) <= now <= session_end(s):
            out.append(s)
    return out


@st.fragment(run_every=30)
def reminder_watcher():
    """Checks every 30 seconds while the app is open in the browser."""
    due = due_sessions()
    fresh = [s for s in due if not s.get("notified")]
    for s in fresh:
        st.toast(f"{s['title']} starts at {fmt_time(s['time'])}", icon="⏰")
        s["notified"] = True
    if fresh:
        save_data()
    for s in due:
        started = session_start(s) <= datetime.now()
        label = "is on now" if started else f"starts at {fmt_time(s['time'])}"
        st.markdown(H(f'<div class="remind">⏰ Study time! <b>{esc(s["title"])}</b> {label}.</div>'),
                    unsafe_allow_html=True)


def make_ics(sessions):
    def clean(x):
        return str(x).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

    f = "%Y%m%dT%H%M%S"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//{APP_NAME}//EN"]
    for s in sessions:
        lines += ["BEGIN:VEVENT", f"UID:{s['id']}@studybuddy", f"DTSTAMP:{stamp}",
                  f"DTSTART:{session_start(s).strftime(f)}", f"DTEND:{session_end(s).strftime(f)}",
                  f"SUMMARY:{clean(s['title'])}", f"DESCRIPTION:{clean(s.get('notes') or s.get('subject') or 'Study session')}",
                  "BEGIN:VALARM", f"TRIGGER:-PT{int(s.get('remind_before', 10))}M", "ACTION:DISPLAY",
                  "DESCRIPTION:Time to study!", "END:VALARM", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)


def session_status(s):
    now = datetime.now()
    if s["done"]:
        return "Done", "done"
    if session_start(s) <= now <= session_end(s):
        return "Now", "now"
    if session_end(s) < now:
        return "Missed", "miss"
    return "Upcoming", "up"


def toggle_done(sid):
    for s in D()["sessions"]:
        if s["id"] == sid:
            s["done"] = bool(st.session_state.get(f"done_{sid}"))
            if s["done"]:
                mark_active()
    save_data()


def delete_session(sid):
    D()["sessions"] = [s for s in D()["sessions"] if s["id"] != sid]
    save_data()


# --------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
# Accounts (simple local sign-in; passwords are stored as salted hashes)
# --------------------------------------------------------------------------
class AuthError(Exception):
    pass


def load_users():
    try:
        return json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000).hex()


def create_account(name, username, password, password2):
    key = username.strip().lower()
    if not name.strip():
        raise AuthError("Please tell me your name.")
    if not re.fullmatch(r"[a-z0-9_.-]{3,20}", key):
        raise AuthError("Username: 3-20 letters, numbers, dot, dash or underscore.")
    if len(password) < 6:
        raise AuthError("Password must be at least 6 characters.")
    if password != password2:
        raise AuthError("The two passwords don't match.")
    users = load_users()
    if key in users:
        raise AuthError("That username is taken. Try another one.")
    salt = os.urandom(16)
    users[key] = {"name": name.strip(), "salt": salt.hex(), "hash": hash_password(password, salt)}
    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")
    return key, name.strip()


def check_login(username, password):
    key = username.strip().lower()
    user = load_users().get(key)
    if user and hmac.compare_digest(hash_password(password, bytes.fromhex(user["salt"])), user["hash"]):
        return key, user["name"]
    raise AuthError("Wrong username or password.")


def start_session(user_id, name, guest=False):
    st.session_state.user = {"id": user_id, "name": name, "guest": guest}
    st.session_state.data = load_data()
    st.session_state.page = "home"


def sign_out():
    keep = {"api_key_input", "model_name"}
    for k in list(st.session_state.keys()):
        if k not in keep:
            del st.session_state[k]


def login_page():
    st.markdown(H(f"""
    <div class="hero"><div>
    <h1>Hi! I'm StudyBuddy 👋</h1>
    <p>Your friendly study partner. Tell me your name to get started!</p>
    </div><div class="mascot">{buddy_art('wave')}</div>
    <span class="float f1">📚</span><span class="float f2">✏️</span><span class="float f3">⭐</span>
    <span class="float f4">💡</span><span class="float f5">🧠</span></div>"""), unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        tab_in, tab_new, tab_guest = st.tabs(["🔑 Sign in", "✨ Create account", "👋 Just try it"])
        with tab_in:
            with st.form("login_form"):
                u = st.text_input("Username", key="li_user")
                p = st.text_input("Password", type="password", key="li_pass")
                if st.form_submit_button("Sign in", type="primary", width="stretch"):
                    try:
                        start_session(*check_login(u, p))
                        st.rerun()
                    except AuthError as e:
                        st.error(str(e))
        with tab_new:
            with st.form("signup_form"):
                name = st.text_input("Your name", key="su_name", placeholder="What should I call you?")
                user = st.text_input("Choose a username", key="su_user")
                p1 = st.text_input("Password", type="password", key="su_pass")
                p2 = st.text_input("Confirm password", type="password", key="su_pass2")
                if st.form_submit_button("Create my account", type="primary", width="stretch"):
                    try:
                        start_session(*create_account(name, user, p1, p2))
                        st.rerun()
                    except (AuthError, OSError) as e:
                        st.error(str(e))
        with tab_guest:
            with st.form("guest_form"):
                gname = st.text_input("Your name", key="guest_name", placeholder="What should I call you?")
                st.caption("Guest progress is not saved when you close the app.")
                if st.form_submit_button("Start studying", type="primary", width="stretch"):
                    start_session("guest", gname.strip() or "Friend", guest=True)
                    st.rerun()


def sidebar():
    with st.sidebar:
        st.markdown(f'<div class="brand"><span class="owl">🦉</span><span class="name">{APP_NAME}</span></div>',
                    unsafe_allow_html=True)
        st.markdown(f"Hi, **{esc(st.session_state.user['name'])}** 👋")
        for key, (icon, name) in PAGE_NAMES.items():
            active = st.session_state.page == key
            st.button(f"{icon}  {name}", key=f"nav_{key}", on_click=go, args=(key,),
                      type="primary" if active else "secondary", width="stretch")
        st.divider()
        with st.expander("🔑 Gemini settings", expanded=not get_api_key()):
            st.text_input("API key", type="password", key="api_key_input",
                          help="Stays only in this browser session. You can also set the GEMINI_API_KEY environment variable.")
            st.text_input("Model", key="model_name")
            st.caption("✅ API key found" if get_api_key() else "⚠️ Add your key to use the AI tools.")
        if st.session_state.user.get("guest"):
            st.caption("👋 Guest mode: your progress isn't saved.")
        st.button("🚪 Sign out", key="sign_out", on_click=sign_out, width="stretch")
        st.caption("AI can make mistakes. Double-check important facts.")


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def page_home():
    hour = datetime.now().hour
    greet = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
    user_name = esc(st.session_state.user["name"])
    today = date.today().isoformat()
    today_n = sum(1 for s in D()["sessions"] if s["date"] == today and not s["done"])
    cards_n = sum(len(d["cards"]) for d in D()["decks"])
    st.markdown(H(f"""
    <div class="hero">
      <div>
        <h1>{greet}, {user_name}! Ready to learn something new? 👋</h1>
        <p>Summarize notes, quiz yourself, ask doubts and plan your study time, all in one place.</p>
        <span class="pill">🔥 {current_streak()}-day streak</span>
        <span class="pill">📅 {today_n} lesson{'s' if today_n != 1 else ''} today</span>
        <span class="pill">🗂️ {cards_n} flashcards saved</span>
      </div>
      <div class="mascot">{buddy_art('wave')}</div>
      <span class="float f1">📚</span><span class="float f2">✏️</span><span class="float f3">⭐</span>
      <span class="float f4">💡</span><span class="float f5">🧠</span>
    </div>"""), unsafe_allow_html=True)

    st.markdown("## How StudyBuddy works")
    steps = [("1 · SUMMARIZE", "Summarize it.", "Drop in notes or a PDF and get clean study notes.", "read"),
             ("2 · QUIZ", "Quiz it.", "AI writes questions so you can test yourself.", "think"),
             ("3 · FLIP", "Flip it.", "Flashcards make quick revision easy.", "cards"),
             ("4 · MASTER", "Master it.", "Plan your days, grow your streak, celebrate wins.", "trophy")]
    for col, (tag, title, desc, pose) in zip(st.columns(4, gap="small"), steps):
        col.markdown(H(f'<div class="step-card"><span class="step-tag">{tag}</span><h4>{title}</h4><p>{desc}</p>{buddy_art(pose)}</div>'),
                     unsafe_allow_html=True)
    st.markdown("## Explore your study tools")
    for i in range(0, len(TOOLS), 2):
        cols = st.columns(2, gap="medium")
        for col, (key, icon, name, desc) in zip(cols, TOOLS[i:i + 2]):
            with col:
                delay = 0.08 * (i + cols.index(col) if hasattr(cols, "index") else i)
                st.markdown(H(f"""
                <div class="tool-card" style="animation-delay:{delay:.2f}s">
                <div class="icon">{icon}</div><h4>{esc(name)}</h4><p>{esc(desc)}</p></div>"""),
                            unsafe_allow_html=True)
                st.button(f"Open {name} →", key=f"open_{key}", on_click=go, args=(key,),
                          type="primary", width="stretch")


def page_summarizer():
    page_header("📄", "Notes Summarizer", "Paste notes or upload a PDF and get clean study material.")
    left, right = st.columns([3, 2], gap="large")
    with left:
        tab_paste, tab_file = st.tabs(["✍️ Paste text", "📎 Upload file"])
        with tab_paste:
            pasted = st.text_area("Your notes", height=240, key="sum_text", placeholder="Paste your notes here...")
        with tab_file:
            up = st.file_uploader("PDF, TXT or MD file", type=["pdf", "txt", "md"], key="sum_file")
    with right:
        style = st.selectbox("Style", list(STYLES))
        language = st.selectbox("Language", ["English", "Hinglish (Hindi + English mix)"])
        go_btn = st.button("✨ Summarize", type="primary", width="stretch")

    if go_btn:
        text = pasted.strip()
        if up is not None:
            try:
                text = extract_text(up)
            except AIError as e:
                st.error(str(e))
                text = ""
            if up is not None and not text:
                st.warning("No readable text found in that file (scanned PDFs need OCR). Try pasting the text.")
        if not text:
            st.warning("Add some notes first (paste text or upload a file).")
        else:
            if len(text) > MAX_CHARS:
                st.info(f"Your notes are long, so only the first {MAX_CHARS:,} characters were used.")
            result = run_ai("Reading your notes...", ai_summarize, text, style, language)
            if result:
                st.session_state.summary = {"text": result, "source": text[:MAX_CHARS], "style": style}
                mark_active()

    s = st.session_state.get("summary")
    if s:
        st.markdown("### Your summary")
        st.markdown('<div class="soft-card">', unsafe_allow_html=True)
        st.markdown(s["text"])
        st.markdown("</div>", unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.download_button("⬇️ Download", s["text"], file_name="summary.md", width="stretch")
        with c2:
            if st.button("💾 Save", width="stretch", key="save_summary"):
                D()["summaries"].append({"id": uuid.uuid4().hex[:10], "title": s["source"][:50].replace("\n", " ") + "...",
                                         "style": s["style"], "text": s["text"],
                                         "date": datetime.now().strftime("%d %b %Y")})
                save_data()
                st.toast("Saved to My Study Space", icon="💾")
        with c3:
            st.button("🧠 Quiz me", width="stretch", key="sum_to_quiz", on_click=_seed, args=("quiz", s["source"]))
        with c4:
            st.button("🗂️ Flashcards", width="stretch", key="sum_to_cards", on_click=_seed, args=("flashcards", s["source"]))


def _seed(page, text):
    """Send notes to the quiz or flashcard page."""
    st.session_state["quiz_source" if page == "quiz" else "fc_source"] = text
    st.session_state.page = page


def page_quiz():
    page_header("🧠", "AI Quiz", "Test yourself on any topic or on your own notes.")
    st.session_state.setdefault("quiz_source", "")
    c1, c2 = st.columns([3, 2], gap="large")
    with c1:
        topic = st.text_input("Topic", key="quiz_topic", placeholder="e.g. Pointers in C")
        notes = st.text_area("...or paste your notes (optional)", key="quiz_source", height=150)
    with c2:
        n = st.slider("Number of questions", 3, 15, 5)
        diff = st.select_slider("Difficulty", ["Easy", "Medium", "Hard"], value="Medium")
        gen = st.button("✨ Generate quiz", type="primary", width="stretch")

    if gen:
        if not (topic.strip() or notes.strip()):
            st.warning("Type a topic or paste some notes first.")
        else:
            qs = run_ai("Writing your questions...", ai_quiz, topic, notes, n, diff)
            if qs:
                st.session_state.quiz = {"id": uuid.uuid4().hex[:8], "questions": qs,
                                         "topic": topic.strip() or "My notes", "result": None}
    quiz = st.session_state.get("quiz")
    if not quiz:
        return

    st.divider()
    if quiz["result"] is None:
        with st.form(f"quiz_form_{quiz['id']}"):
            st.markdown(f"### Quiz: {quiz['topic']}")
            for i, q in enumerate(quiz["questions"]):
                st.markdown(f"**Q{i + 1}. {q['question']}**")
                labels = [f"{chr(65 + j)}. {o}" for j, o in enumerate(q["options"])]
                st.radio("Choose", labels, index=None, key=f"q_{quiz['id']}_{i}", label_visibility="collapsed")
            submitted = st.form_submit_button("Submit answers", type="primary")
        if submitted:
            picks = []
            for i, q in enumerate(quiz["questions"]):
                label = st.session_state.get(f"q_{quiz['id']}_{i}")
                picks.append(ord(label[0]) - 65 if label else None)
            score = sum(1 for p, q in zip(picks, quiz["questions"]) if p == q["answer_index"])
            quiz["result"] = {"picks": picks, "score": score}
            D()["quizzes"].append({"id": quiz["id"], "topic": quiz["topic"], "score": score,
                                   "total": len(quiz["questions"]), "date": datetime.now().strftime("%d %b %Y %H:%M")})
            mark_active()
            st.rerun()
        return

    res, total = quiz["result"], len(quiz["questions"])
    pct = round(100 * res["score"] / total)
    msg = ("Amazing work! 🌟" if pct >= 80 else "Good effort, you're getting there! 💪" if pct >= 50
           else "Don't worry, review the answers below and try again. 🌱")
    st.markdown(H(f'<div class="score-card"><div class="num">{res["score"]} / {total}</div><div class="msg">{pct}% · {msg}</div></div>'),
                unsafe_allow_html=True)
    if pct >= 80 and not quiz.get("celebrated"):
        quiz["celebrated"] = True
        st.balloons()
    for i, (q, p) in enumerate(zip(quiz["questions"], res["picks"])):
        ok = p == q["answer_index"]
        yours = q["options"][p] if p is not None else "No answer"
        extra = "" if ok else f"<br>Your answer: {esc(yours)}<br>Correct answer: <b>{esc(q['options'][q['answer_index']])}</b>"
        st.markdown(H(f"""
        <div class="ans {'ok' if ok else 'bad'}"><b>{'✅' if ok else '❌'} Q{i + 1}. {esc(q['question'])}</b>{extra}
        <br><i>{esc(q['explanation'])}</i></div>"""), unsafe_allow_html=True)
    b1, b2 = st.columns(2)
    with b1:
        if st.button("🔁 New quiz", width="stretch"):
            st.session_state.quiz = None
            st.rerun()
    with b2:
        st.button("🗂️ Make flashcards", width="stretch", on_click=_seed, args=("flashcards", quiz["topic"]))


def page_tutor():
    page_header("💬", "Ask AI Tutor", "Ask any doubt. I'll explain step by step.")
    with st.expander("⚙️ Tutor settings"):
        c1, c2 = st.columns(2)
        level = c1.selectbox("Your level", ["Beginner", "College", "Advanced"], index=1)
        language = c2.selectbox("Reply language", ["English", "Hinglish (Hindi + English mix)"])
    msgs = st.session_state.setdefault("tutor_msgs", [])

    if not msgs:
        st.markdown("Not sure where to start? Try one of these:")
        starters = ["Explain pointers in C", "Python list vs tuple", "What is machine learning?"]
        cols = st.columns(len(starters))
        for col, text in zip(cols, starters):
            col.button(text, key=f"starter_{text}", width="stretch",
                       on_click=lambda t=text: st.session_state.__setitem__("pending_prompt", t))
    for m in msgs:
        with st.chat_message(m["role"], avatar="🦉" if m["role"] == "assistant" else None):
            st.markdown(m["content"])

    prompt = st.chat_input("Ask your doubt...") or st.session_state.pop("pending_prompt", None)
    if prompt:
        msgs.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="🦉"):
            reply = run_ai("Thinking...", ai_tutor_reply, msgs, level, language)
            if reply:
                st.markdown(reply)
                msgs.append({"role": "assistant", "content": reply})
                mark_active()
            else:
                msgs.pop()  # let the student retry
    if msgs and st.button("🧹 Clear chat"):
        st.session_state.tutor_msgs = []
        st.rerun()


def _fc_reset():
    st.session_state.fc_idx = 0
    st.session_state.fc_flipped = False


def _fc_flip():
    st.session_state.fc_flipped = not st.session_state.get("fc_flipped", False)


def _fc_move(delta):
    st.session_state.fc_idx = st.session_state.get("fc_idx", 0) + delta
    st.session_state.fc_flipped = False


def _fc_mark(deck_id, card_i, known):
    for d in D()["decks"]:
        if d["id"] == deck_id:
            d["cards"][card_i]["known"] = known
    save_data()
    if known:
        mark_active()
    if not (known and st.session_state.get("fc_only_review")):
        st.session_state.fc_idx = st.session_state.get("fc_idx", 0) + 1
    st.session_state.fc_flipped = False


def _fc_delete(deck_id):
    D()["decks"] = [d for d in D()["decks"] if d["id"] != deck_id]
    save_data()
    _fc_reset()


def page_flashcards():
    page_header("🗂️", "Flashcards", "Create a deck with AI, then flip through it to revise.")
    st.session_state.setdefault("fc_source", "")
    st.session_state.setdefault("fc_idx", 0)
    st.session_state.setdefault("fc_flipped", False)
    tab_study, tab_new = st.tabs(["📖 Study", "➕ Create deck"])

    with tab_new:
        c1, c2 = st.columns([3, 2], gap="large")
        with c1:
            topic = st.text_input("Topic", key="fc_topic", placeholder="e.g. Python loops")
            notes = st.text_area("...or paste your notes (optional)", key="fc_source", height=150)
        with c2:
            name = st.text_input("Deck name (optional)", key="fc_name")
            n = st.slider("Number of cards", 5, 25, 10)
            gen = st.button("✨ Generate deck", type="primary", width="stretch")
        if gen:
            if not (topic.strip() or notes.strip()):
                st.warning("Type a topic or paste some notes first.")
            else:
                cards = run_ai("Making your flashcards...", ai_flashcards, topic, notes, n)
                if cards:
                    deck_name = name.strip() or topic.strip() or "My deck"
                    deck = {"id": uuid.uuid4().hex[:8], "name": deck_name, "cards": cards,
                            "created": datetime.now().strftime("%d %b %Y")}
                    D()["decks"].append(deck)
                    save_data()
                    mark_active()
                    st.session_state.fc_deck = deck["id"]
                    _fc_reset()
                    st.success(f"Deck '{deck_name}' is ready with {len(cards)} cards. Open the Study tab!")

    with tab_study:
        decks = D()["decks"]
        if not decks:
            empty_state("cards", "No decks yet. Create your first one in the next tab!")
            return
        ids = [d["id"] for d in decks]
        if st.session_state.get("fc_deck") not in ids:
            st.session_state.fc_deck = ids[0]
        deck_id = st.selectbox("Deck", ids, key="fc_deck", on_change=_fc_reset,
                               format_func=lambda i: next(f"{d['name']} ({len(d['cards'])} cards)" for d in decks if d["id"] == i))
        deck = next(d for d in decks if d["id"] == deck_id)
        only_review = st.checkbox("Only show cards I haven't mastered", key="fc_only_review", on_change=_fc_reset)
        view = [(i, c) for i, c in enumerate(deck["cards"]) if not (only_review and c["known"])]
        known_n = sum(1 for c in deck["cards"] if c["known"])
        if not view:
            st.balloons()
            st.success("You've mastered every card in this deck! 🎉 Untick the box above to revise again.")
        else:
            idx = st.session_state.fc_idx % len(view)
            card_i, card = view[idx]
            flipped = st.session_state.fc_flipped
            side, tag, text = ("back", "ANSWER", card["back"]) if flipped else ("front", "QUESTION", card["front"])
            st.progress((idx + 1) / len(view), text=f"Card {idx + 1} of {len(view)} · ✅ {known_n} mastered")
            st.markdown(H(f'<div class="flash {side}"><div class="tag">{tag}</div><div class="text">{esc(text)}</div></div>'),
                        unsafe_allow_html=True)
            b1, b2, b3, b4, b5 = st.columns(5)
            b1.button("⬅️ Prev", key="fc_prev", on_click=_fc_move, args=(-1,), width="stretch")
            b2.button("🔄 Flip", key="fc_flip", on_click=_fc_flip, type="primary", width="stretch")
            b3.button("🔁 Again", key="fc_again", on_click=_fc_mark, args=(deck_id, card_i, False), width="stretch")
            b4.button("✅ Got it", key="fc_got", on_click=_fc_mark, args=(deck_id, card_i, True), width="stretch")
            b5.button("Next ➡️", key="fc_next", on_click=_fc_move, args=(1,), width="stretch")
        st.button("🗑️ Delete this deck", key="fc_del", on_click=_fc_delete, args=(deck_id,))


def page_planner():
    page_header("📅", "Study Planner", "Schedule lessons and get a reminder before each one.")
    st.session_state.setdefault("plan_time", (datetime.now() + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0).time())
    tab_sched, tab_add, tab_ai = st.tabs(["📋 My schedule", "➕ Add lesson", "🤖 Auto-plan with AI"])

    with tab_add:
        with st.form("add_session", clear_on_submit=True):
            c1, c2 = st.columns(2)
            title = c1.text_input("Lesson / topic *", placeholder="e.g. C arrays and strings")
            subject = c2.text_input("Subject", placeholder="e.g. Programming in C")
            c3, c4, c5, c6 = st.columns(4)
            d = c3.date_input("Date", value=date.today(), min_value=date.today())
            t = c4.time_input("Time", key="plan_time", step=300)
            dur = c5.number_input("Minutes", 10, 240, 45, step=5)
            rem = c6.selectbox("Remind me", [0, 5, 10, 15, 30, 60], index=2, format_func=lambda m: "At start" if m == 0 else f"{m} min before")
            notes = st.text_input("Notes (optional)")
            if st.form_submit_button("Add to schedule", type="primary"):
                if not title.strip():
                    st.warning("Give the lesson a title.")
                else:
                    D()["sessions"].append(new_session(title, subject, d, t, dur, rem, notes))
                    save_data()
                    st.success("Added! Check it in the My schedule tab.")

    with tab_ai:
        st.caption("Tell me what to study and by when. I'll build a plan you can edit later.")
        subjects = st.text_area("Subjects / topics", placeholder="C basics, Python lists and dictionaries, Maths unit 1", key="plan_subjects")
        c1, c2, c3 = st.columns(3)
        goal = c1.date_input("Exam / goal date", value=date.today() + timedelta(days=14), min_value=date.today(), key="plan_goal")
        hours = c2.slider("Hours per day", 1, 8, 2, key="plan_hours")
        start = c3.time_input("Start time", value=datetime.strptime("18:00", "%H:%M").time(), key="plan_start", step=900)
        if st.button("✨ Build my plan", type="primary"):
            if not subjects.strip():
                st.warning("List the subjects or topics first.")
            else:
                plan = run_ai("Planning your study days...", ai_plan, subjects, goal, hours, start.strftime("%H:%M"))
                if plan:
                    st.session_state.plan_preview = plan
        preview = st.session_state.get("plan_preview")
        if preview:
            st.markdown(f"**Preview: {len(preview)} sessions**")
            st.dataframe([{"Date": p["date"], "Time": fmt_time(p["time"]), "Min": p["duration"], "Topic": p["title"], "Tip": p["notes"]}
                          for p in preview], width="stretch", hide_index=True)
            a, b = st.columns(2)
            if a.button("✅ Add all to my schedule", type="primary", width="stretch"):
                for p in preview:
                    D()["sessions"].append(new_session(p["title"], p["subject"], p["date"], p["time"], p["duration"], 10, p["notes"]))
                save_data()
                mark_active()
                st.session_state.plan_preview = None
                st.toast("Plan added to your schedule", icon="📅")
                st.rerun()
            if b.button("Discard", width="stretch"):
                st.session_state.plan_preview = None
                st.rerun()

    with tab_sched:
        sessions = sorted(D()["sessions"], key=session_start)
        if not sessions:
            empty_state("plan", "No lessons yet. Add one in the next tab, or let AI plan for you!")
            return
        upcoming = [s for s in sessions if not s["done"] and session_end(s) >= datetime.now()]
        c1, c2 = st.columns([3, 2])
        c1.markdown(f"**{len(upcoming)} upcoming** · {sum(1 for s in sessions if s['done'])} done")
        if upcoming:
            c2.download_button("📲 Add to phone calendar (.ics)", make_ics(upcoming), file_name="study_plan.ics",
                               mime="text/calendar", width="stretch",
                               help="Import into Google Calendar or your phone calendar to get reminders even when this app is closed.")
        st.caption("⏰ Pop-up reminders work while this app is open in your browser. Use the calendar file for reminders anywhere.")
        last_day = None
        for s in sessions:
            if s["date"] != last_day:
                last_day = s["date"]
                st.markdown(f"#### 📅 {session_start(s).strftime('%a, %d %b')}")
            label, cls = session_status(s)
            col_a, col_b, col_c = st.columns([0.7, 6, 1])
            col_a.checkbox("done", value=s["done"], key=f"done_{s['id']}", on_change=toggle_done, args=(s["id"],), label_visibility="collapsed")
            subj = f'<span class="chip subj">{esc(s["subject"])}</span>' if s["subject"] else ""
            note = f'<br><span style="color:#6b6280">💡 {esc(s["notes"])}</span>' if s.get("notes") else ""
            col_b.markdown(H(f"""
            <div class="soft-card" style="margin:0 0 6px;padding:12px 18px;">
            <b>{esc(s['title'])}</b>{subj}<span class="chip {cls}">{label}</span><br>
            🕒 {fmt_time(s['time'])} to {session_end(s).strftime('%I:%M %p').lstrip('0')} · {s['duration']} min{note}</div>"""),
                            unsafe_allow_html=True)
            col_c.button("🗑️", key=f"del_{s['id']}", on_click=delete_session, args=(s["id"],), help="Delete")


def page_space():
    page_header("✨", "My Study Space", "Your progress, saved notes and decks in one place.")
    st.markdown(f'<div class="quote">“{QUOTES[date.today().toordinal() % len(QUOTES)]}”</div>', unsafe_allow_html=True)
    quizzes = D()["quizzes"]
    avg = round(sum(100 * q["score"] / q["total"] for q in quizzes) / len(quizzes)) if quizzes else 0
    mastered = sum(1 for d in D()["decks"] for c in d["cards"] if c["known"])
    total_cards = sum(len(d["cards"]) for d in D()["decks"])
    done_n = sum(1 for s in D()["sessions"] if s["done"])
    m = st.columns(4)
    m[0].metric("🔥 Day streak", current_streak())
    m[1].metric("📄 Notes saved", len(D()["summaries"]))
    m[2].metric("🧠 Quiz average", f"{avg}%" if quizzes else "-")
    m[3].metric("✅ Lessons done", done_n)
    m2 = st.columns(4)
    m2[0].metric("🗂️ Cards mastered", f"{mastered}/{total_cards}")
    m2[1].metric("📚 Decks", len(D()["decks"]))
    m2[2].metric("📝 Quizzes taken", len(quizzes))
    m2[3].metric("📅 Upcoming", sum(1 for s in D()["sessions"] if not s["done"] and session_end(s) >= datetime.now()))

    if len(quizzes) >= 2:
        st.markdown("### Quiz progress")
        st.line_chart({"Score %": [round(100 * q["score"] / q["total"]) for q in quizzes]})

    tab_notes, tab_quiz, tab_decks = st.tabs(["📄 Saved notes", "🧠 Quiz history", "🗂️ Decks"])
    with tab_notes:
        if not D()["summaries"]:
            st.info("Summaries you save will show up here.")
        for s in reversed(D()["summaries"]):
            with st.expander(f"{s['title']} · {s['style']} · {s['date']}"):
                st.markdown(s["text"])
                st.button("🗑️ Delete", key=f"delsum_{s['id']}", on_click=_delete_item, args=("summaries", s["id"]))
    with tab_quiz:
        if quizzes:
            st.dataframe([{"Date": q["date"], "Topic": q["topic"], "Score": f"{q['score']}/{q['total']}"} for q in reversed(quizzes)],
                         width="stretch", hide_index=True)
        else:
            st.info("Take a quiz and your scores will appear here.")
    with tab_decks:
        if not D()["decks"]:
            st.info("Your flashcard decks will appear here.")
        for d in D()["decks"]:
            k = sum(1 for c in d["cards"] if c["known"])
            st.markdown(f"**{esc(d['name'])}** · {len(d['cards'])} cards · {k} mastered · created {d['created']}")
            st.progress(k / max(1, len(d["cards"])))


def _delete_item(kind, item_id):
    D()[kind] = [x for x in D()[kind] if x["id"] != item_id]
    save_data()


PAGES = {"home": page_home, "summarizer": page_summarizer, "quiz": page_quiz, "tutor": page_tutor,
         "flashcards": page_flashcards, "planner": page_planner, "space": page_space}


def main():
    inject_css()
    st.session_state.setdefault("model_name", DEFAULT_MODEL)
    if "user" not in st.session_state or "data" not in st.session_state:
        login_page()
        return
    st.session_state.setdefault("page", "home")
    sidebar()
    reminder_watcher()
    PAGES.get(st.session_state.page, page_home)()


main()
