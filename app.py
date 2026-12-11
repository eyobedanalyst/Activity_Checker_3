import re
import io
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Internet Applications Evaluator", page_icon="🌐", layout="wide")

# ----------------------------------------------------------------------------
# MARKING SETUP
# Each question: (keywords, need, min_words, tip)
#   keywords  : word stems / regex. Each distinct one found = one idea covered.
#   need      : how many distinct ideas are needed for full credit
#   min_words : shorter answers lose half of the question's score
# Instruction-only questions (13, 22) are not scored.
# ----------------------------------------------------------------------------
Q = {
    1: (["purpose", "free", "learn", "educat", "lesson", "course", "practice", "teach"], 1, 5,
        "State the purpose (free online learning/education)"),
    2: (["math", "scien", "comput", "programm", "reading", "english", "econom", "history", "biology",
         "chemistry", "physics", "art", "grammar", "career", "test prep", "life skill", "grade"], 3, 3,
        "Name three subjects or learning areas"),
    3: (["online", "learn", "anywhere", "free", "video", "access", "student", "lesson", "internet", "remote"], 2, 10,
        "Explain how it shows the Internet used in education"),
    4: (["internet", "search", "article", "network", "typed"], 1, 3,
        "Say you searched for 'Internet' and what you saw"),
    5: (["history", "definition", "fact", "image", "reference", "link", "article", "text", "topic",
         "encyclopedia", "categor", "information"], 2, 6,
        "Describe the type of information (definitions, history, facts, images, references)"),
    6: (["free", "quick", "fast", "easy", "accessib", "reliab", "reference", "source", "many topics",
         "updated", "information", "research", "detail"], 2, 10,
        "Give two reasons for using Wikipedia-like sites"),
    7: (["music", "video", "tutorial", "movie", "gam", "vlog", "news", "short", "live", "cooking",
         "sport", "comed", "educational", "podcast", "cartoon", "documentar", "song"], 3, 3,
        "Identify three types of YouTube content"),
    8: (["watch", "music", "video", "movie", "funny", "stream", "relax", "short", "fun", "live", "song", "entertain"], 2, 8,
        "Explain how YouTube entertains"),
    9: (["tutorial", "lesson", "learn", "lecture", "how-to", "how to", "educational", "explain", "teach", "course"], 2, 8,
        "Explain how YouTube is used for education"),
    10: (["video", "meeting", "call", "conferenc", "online", "communicat", "chat", "virtual", "class", "talk"], 2, 5,
         "Say what Google Meet is used for (video meetings/calls)"),
    11: (["lesson", "class", "homework", "explain", "share screen", "assignment", "remote", "question",
          "feedback", "absent", "teach", "meet", "online class"], 2, 10,
         "Explain how teachers use online meetings with students"),
    12: (["communicat", "video conferenc", "online meeting", "video call", "email", "messag", "conferenc"], 1, 2,
         "Name the Internet application (communication / video conferencing)"),
    14: (["phone", "electronic", "fashion", "cloth", "shoe", "home", "kitchen", "applianc", "beauty", "health",
          "comput", "laptop", "grocer", "baby", "gaming", "tv", "sport", "book", "supermarket", "furniture",
          "accessor", "watch"], 3, 3,
         "Name three product categories"),
    15: (["search", "browse", "categor", "select", "click", "compar", "price", "review", "cart", "checkout",
          "detail", "filter", "choose", "open"], 3, 12,
         "Describe the steps (search/browse, compare, select, add to cart...)"),
    16: (["store", "save", "share", "file", "cloud", "backup", "upload", "access", "document"], 2, 5,
         "Say what Google Drive is used for (storing/sharing files online)"),
    17: (["document", "photo", "picture", "video", "pdf", "presentation", "spreadsheet", "music", "image", "word", "audio"], 2, 3,
         "Name kinds of files that can be stored"),
    18: (["anywhere", "backup", "share", "safe", "lost", "fail", "any device", "collaborat", "space",
          "multiple devices", "access", "damage", "secure"], 1, 6,
         "Explain one advantage of online storage"),
    19: (["covid", "malaria", "diabetes", "nutrition", "vaccin", "cancer", "hiv", "tubercul", "mental",
          "heart", "topic", "disease", "health", "pregnan", "cholera", "hygiene", "fever"], 1, 2,
         "Name a health topic you found"),
    20: (["symptom", "prevent", "treatment", "fact", "cause", "statistic", "advice", "guideline", "news",
          "information", "risk", "vaccin", "report", "research", "cure"], 2, 6,
         "Say what information the site gives about the topic"),
    21: (["quick", "fast", "anywhere", "online", "access", "information", "advice", "symptom", "awareness",
          "remote", "telemedicine", "clinic", "updated", "reliab", "learn", "save time"], 2, 10,
         "Explain how the Internet helps people reach health information"),
    23: (["account", "loan", "saving", "atm", "mobile bank", "internet bank", "branch", "exchange rate",
          "news", "card", "transfer", "contact", "deposit", "online bank", "birr", "service", "insurance"], 2, 4,
         "Identify two services or types of information"),
    24: (["24/7", "transfer", "pay", "bill", "mobile", "home", "save time", "queue", "balance", "anywhere",
          "online", "convenient", "remote", "easy", "fast", "anytime", "bank"], 2, 10,
         "Explain how the Internet makes banking more accessible"),
    26: (["website", "online", "email", "communicat", "e-learning", "learning platform", "record", "registration",
          "parent", "notice", "announcement", "librar", "research", "video", "meeting", "result", "cloud",
          "assignment", "payment", "fee", "social media", "newsletter", "portal", "grade", "attendance"], 3, 15,
         "Suggest three practical ways a school can use the Internet"),
    27: (["password", "https", "secure", "personal", "share", "official", "trusted", "scam", "phishing", "link",
          "log out", "logout", "antivirus", "public wi", "verify", "private", "stranger", "two-factor",
          "2fa", "update", "padlock", "careful", "protect", "never"], 2, 10,
         "Write two safety rules"),
}
UNSCORED = {13, 22}

SITES = [r"khan", r"wikipedia", r"youtube", r"meet", r"jumia", r"drive",
         r"world health|\bwho\b", r"commercial bank|\bcbe\b|combanketh"]
TABLE_FIELDS = [r"website", r"purpose", r"application", r"benefit"]

PARTS = {
    "A": ("Education and Information & Research", [1, 2, 3, 4, 5, 6]),
    "B": ("Entertainment and Communication", [7, 8, 9, 10, 11, 12]),
    "C": ("E-commerce and Cloud Computing", [14, 15, 16, 17, 18]),
    "D": ("Healthcare and Banking & Finance", [19, 20, 21, 23, 24]),
    "E": ("Apply What You Learned", [25, 26, 27]),
}
PART_MARKS = 2.0

# ----------------------------------------------------------------------------
# AI-USE DETECTION (heuristic)
# ----------------------------------------------------------------------------
AI_STRONG = [
    "as an ai", "language model", "chatgpt", "gpt-4", "gpt4", "openai", "copilot", "gemini",
    "claude", "bard", "i hope this helps", "i cannot", "i can't browse", "i don't have access",
    "i do not have access", "here is a", "here's a", "certainly!", "sure!", "great question",
    "as of my last", "knowledge cutoff", "generated by", "ai-generated",
]
AI_SOFT = [
    "delve", "tapestry", "furthermore", "moreover", "in conclusion", "it is important to note",
    "it's important to note", "plays a crucial role", "plays a pivotal role", "ever-evolving",
    "seamless", "robust", "leverage", "paramount", "multifaceted", "underscore",
    "in today's digital age", "digital landscape", "foster", "pivotal", "comprehensive overview",
    "in summary", "ensuring that", "crucial", "intricate", "testament", "navigate the",
    "realm of", "cornerstone", "bolster", "safeguard", "empower", "revolutioniz",
]


def detect_ai(text: str):
    low = text.lower()
    evidence = []
    strong = [p for p in AI_STRONG if p in low]
    soft = [p for p in AI_SOFT if p in low]
    md = len(re.findall(r"(?m)^\s*(?:#{1,6}\s|---+\s*$|\d+\.\s\*\*)", text)) + len(re.findall(r"\*\*[^*]+\*\*", text))
    dashes = text.count("—")
    emoji = len(re.findall(r"[✅❌🔒🌐🔥🚀💡📌]", text))

    if strong:
        evidence.append(f"Direct AI-related phrases found: {', '.join(strong)}")
    if len(soft) >= 4:
        evidence.append(f"Many AI-typical words/phrases ({len(soft)}): {', '.join(soft[:10])}")
    if md >= 4:
        evidence.append(f"Chatbot-style Markdown formatting (headings/bold) used {md} times")
    if dashes >= 4:
        evidence.append(f"Frequent em dashes ({dashes}) typical of AI text")
    if emoji >= 3:
        evidence.append("Chatbot-style emoji bullets/symbols")
    flagged = bool(strong) or len(evidence) >= 2 or len(soft) >= 6
    if flagged and not evidence:
        evidence.append(f"AI-typical vocabulary: {', '.join(soft[:10])}")
    return flagged, evidence


# ----------------------------------------------------------------------------
# PARSING + MARKING
# ----------------------------------------------------------------------------
def decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="ignore")


def parse_answers(text: str):
    """Split the text into answers by question number (1-27, in increasing order)."""
    pat = re.compile(r"(?m)^[ \t]*(?:q(?:uestion)?\.?\s*)?(\d{1,2})\s*[\.\):\-]\s*")
    marks, current = [], 0
    for m in pat.finditer(text):
        n = int(m.group(1))
        if current < n <= 27 and n - current <= 3:
            marks.append((n, m.start(), m.end()))
            current = n
    answers = {}
    header = text[: marks[0][1]] if marks else ""
    for i, (n, _, end) in enumerate(marks):
        stop = marks[i + 1][1] if i + 1 < len(marks) else len(text)
        answers[n] = answers.get(n, "") + text[end:stop]
    return header, answers, bool(marks)


def grade_question(n, ans):
    words = len(ans.split())
    if words == 0:
        return 0.0, [], "No answer found."
    low = ans.lower()

    if n == 25:  # table question
        sites = [s for s in SITES if re.search(s, low)]
        fields = [f for f in TABLE_FIELDS if re.search(f, low)]
        score = 0.6 * min(len(sites) / 4, 1) + 0.4 * min(len(fields) / 3, 1)
        reason = (f"{len(sites)} of 4 required websites listed and {len(fields)} of the table "
                  f"headings (purpose, application, benefit) found.")
        return round(score, 2), sites, reason

    keys, need, min_words, tip = Q[n]
    hits = [k for k in keys if re.search(r"\b" + k, low)]
    score = min(len(hits) / need, 1)
    note = ""
    if words < min_words:
        score *= 0.5
        note = f" The answer is too short ({words} words, at least {min_words} expected), so the score is halved."
    reason = f"{min(len(hits), need)} of {need} expected ideas found. Expected: {tip}.{note}"
    return round(score, 2), hits, reason


def evaluate(text):
    header, answers, found = parse_answers(text)
    use_whole = not found
    all_q = {}
    for n in list(Q) + [25]:
        ans = text if use_whole else answers.get(n, "")
        all_q[n] = grade_question(n, ans)

    parts = []
    for key, (title, qs) in PARTS.items():
        avg = sum(all_q[n][0] for n in qs) / len(qs)
        mark = round(avg * PART_MARKS * 4) / 4
        parts.append({"key": key, "title": title, "qs": qs, "mark": mark})
    names_ok = len(header.split()) >= 2 if found else None
    return parts, all_q, names_ok, use_whole


# ----------------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------------
st.title("🌐 Grade 11 Web Design & Development")
st.subheader("Practical Lab Activity: Applications of the Internet — Auto Evaluator")

with st.expander("📋 Marking rules", expanded=False):
    st.markdown(
        """
- Total: **10 marks** (Parts A to E, **2 marks each**).
- Each part's mark is the average of its questions' scores, scaled to 2 marks.
- Q13 and Q22 are instructions only (no written answer needed), so they are not scored.
- If **AI-related content** is detected, **2 marks are deducted** from the total (minimum 0).
- This activity has no image or screenshot questions. If a teacher adds one, it must be **marked by the teacher**.
- Students should number their answers `1.` `2.` `3.` ... `27.` so each answer is matched to its question.
        """
    )

col1, col2 = st.columns([1, 2])
with col1:
    group = st.text_input("Group name (optional)")
with col2:
    files = st.file_uploader("Upload work as .txt file(s)", type=["txt"], accept_multiple_files=True)

if files:
    summary = []
    for f in files:
        text = decode(f.read())
        st.markdown("---")
        st.header(f"📄 {f.name}" + (f"  —  {group}" if group and len(files) == 1 else ""))

        if len(text.split()) < 40:
            st.error("The file is almost empty. Nothing to evaluate. Please upload the full answers.")
            summary.append({"File": f.name, "Group": group, "Total before deduction /10": 0,
                            "AI flagged": "No", "AI deduction": 0, "Final /10": 0, "Note": "File too short"})
            continue

        parts, qres, names_ok, whole = evaluate(text)
        raw_total = sum(p["mark"] for p in parts)
        flagged, evidence = detect_ai(text)
        deduction = 2 if flagged else 0
        final = max(0.0, raw_total - deduction)

        c1, c2, c3 = st.columns(3)
        c1.metric("Marks before deduction", f"{raw_total:.2f} / 10")
        c2.metric("AI deduction", f"-{deduction}")
        c3.metric("Final mark", f"{final:.2f} / 10")

        if flagged:
            st.error("⚠️ AI-related content detected: 2 marks deducted.")
            for e in evidence:
                st.write(f"- {e}")
            st.caption("This is a heuristic check, not proof. The teacher should review before confirming.")
        else:
            st.success("✅ No AI-related content detected.")

        if whole:
            st.warning("No numbered answers (1., 2., 3. ...) were found, so the whole file was searched for every "
                       "question. Marks may be less accurate.")
        if names_ok is False:
            st.warning("Group members' names were not found at the top of the file (teacher to confirm).")

        st.subheader("Evaluation per part (with reasons)")
        row = {"File": f.name, "Group": group}
        for p in parts:
            icon = "🟢" if p["mark"] >= 1.75 else ("🟡" if p["mark"] > 0 else "🔴")
            with st.expander(f"{icon} Part {p['key']}: {p['title']}  —  {p['mark']:.2f} / 2", expanded=True):
                for n in p["qs"]:
                    score, hits, reason = qres[n]
                    q_icon = "✅" if score >= 0.99 else ("🟡" if score > 0 else "❌")
                    shown = f" (found: {', '.join(hits[:6])})" if hits and n != 25 else ""
                    st.write(f"{q_icon} **Q{n}** — {score * 100:.0f}%. {reason}{shown}")
                st.info(f"Reason: the average score of questions {', '.join('Q' + str(n) for n in p['qs'])} "
                        f"is {p['mark'] / 2 * 100:.0f}%, so the part mark is {p['mark']:.2f}/2.")
            row[f"Part {p['key']}"] = p["mark"]

        row.update({
            "Total before deduction /10": raw_total,
            "AI flagged": "Yes" if flagged else "No",
            "AI deduction": deduction,
            "Final /10": final,
            "AI evidence": " | ".join(evidence),
        })
        summary.append(row)

    if summary:
        st.markdown("---")
        st.header("📊 Summary")
        df = pd.DataFrame(summary)
        st.dataframe(df, use_container_width=True)
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        st.download_button("⬇️ Download results (CSV)", buf.getvalue(),
                           file_name="evaluation_results.csv", mime="text/csv")
else:
    st.info("Upload one or more .txt files to start the evaluation.")