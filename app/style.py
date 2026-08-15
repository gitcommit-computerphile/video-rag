CSS = """
<style>
/* Chrome that doesn't belong in a client demo */
[data-testid="stToolbar"], #MainMenu, footer, .stDeployButton { display: none !important; }

.block-container { padding-top: 2.2rem; padding-bottom: 7rem; max-width: 1080px; }

/* --- Sidebar --------------------------------------------------------- */
[data-testid="stSidebar"] { background: #FAFAFD; border-right: 1px solid #E7E8F0; }
[data-testid="stSidebar"] .block-container { padding-top: 1.4rem; }

.vr-brand {
  display: flex; align-items: center; gap: .6rem;
  font-size: 1.12rem; font-weight: 700; letter-spacing: -.02em;
  color: #1B1F2A; margin-bottom: .2rem;
}
.vr-brand-mark {
  width: 30px; height: 30px; border-radius: 9px; flex: 0 0 auto;
  background: linear-gradient(135deg, #5B5BD6, #8B7BF0);
  display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: .9rem;
}
.vr-tagline { font-size: .78rem; color: #6B7185; margin: 0 0 1.1rem 2.35rem; }

.vr-section {
  font-size: .7rem; font-weight: 700; letter-spacing: .09em;
  text-transform: uppercase; color: #8A90A2; margin: 1.1rem 0 .45rem;
}

/* Session rows read as a list, not a stack of chunky buttons */
[data-testid="stSidebar"] .stButton > button {
  width: 100%; text-align: left; justify-content: flex-start;
  border: 1px solid transparent; background: transparent;
  padding: .42rem .6rem; border-radius: 8px; font-weight: 500;
  font-size: .875rem; color: #2C3140; line-height: 1.3;
}
[data-testid="stSidebar"] .stButton > button:hover {
  background: #ECEDF7; border-color: #DEDFF0; color: #1B1F2A;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
  background: #5B5BD6; color: #fff; font-weight: 600; justify-content: center;
  text-align: center;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover { background: #4A4AC4; }

/* --- Main ------------------------------------------------------------ */
.vr-header { margin-bottom: .9rem; }
.vr-title {
  font-size: 1.42rem; font-weight: 700; letter-spacing: -.025em;
  color: #14172099; margin: 0; color: #171A22;
}
.vr-meta { font-size: .82rem; color: #6B7185; margin-top: .2rem; }
.vr-pill {
  display: inline-block; padding: .12rem .5rem; border-radius: 999px;
  background: #EEF0FB; color: #4A4AC4; font-size: .72rem; font-weight: 600;
  margin-left: .4rem;
}

video { border-radius: 12px; }

/* Citation chips */
.vr-cite-label {
  font-size: .72rem; font-weight: 700; letter-spacing: .06em;
  text-transform: uppercase; color: #8A90A2; margin: .55rem 0 .3rem;
}
.stChatMessage .stButton > button {
  border-radius: 999px; border: 1px solid #DEDFF0; background: #F7F8FE;
  color: #3B3F70; font-size: .78rem; font-weight: 600;
  padding: .16rem .1rem; width: 100%;
}
.stChatMessage .stButton > button:hover {
  background: #5B5BD6; border-color: #5B5BD6; color: #fff;
}

.stChatMessage { background: transparent; }

/* Empty state */
.vr-empty {
  border: 1px dashed #D9DBEA; border-radius: 14px; padding: 2.4rem 2rem;
  text-align: center; background: #FBFBFE;
}
.vr-empty-title { font-size: 1.05rem; font-weight: 650; color: #2C3140; }
.vr-empty-body { font-size: .87rem; color: #6B7185; margin-top: .35rem; }

/* Suggestion buttons on the empty chat state */
.vr-suggest .stButton > button {
  border-radius: 10px; border: 1px solid #E3E4F0; background: #fff;
  color: #3B3F70; font-size: .82rem; font-weight: 500; text-align: left;
  justify-content: flex-start; padding: .55rem .75rem; width: 100%;
}
.vr-suggest .stButton > button:hover { border-color: #5B5BD6; background: #F7F8FE; }
</style>
"""
