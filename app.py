from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4
import os

import pandas as pd
import streamlit as st

from quiz import DEFAULT_MODELS, QuizError, generate_quiz
from workflow import (completed_minutes, load_state, log_study, make_work,
                      save_state, schedule_work)

# English and Chinese labels share the same keys.
LABELS = {
    "title": ("Adaptive Study Planner", "自适应学习规划助手"),
    "intro": ("Plan, track and review your study sessions.", "规划复习、记录进度并分析学习情况。"),
    "planner": ("Study Planner", "学习计划"),
    "progress": ("Progress Tracker", "进度追踪"),
    "dashboard": ("Analytics Dashboard", "数据看板"),
    "quiz": ("AI Quiz", "AI 测验"),
    "settings": ("Plan settings", "计划设置"),
    "start": ("Start date", "开始日期"),
    "daily": ("Daily study budget (minutes)", "每日学习时间（分钟）"),
    "spaced": ("Include spaced reviews", "安排间隔复习"),
    "topics": ("Topics and exam dates", "学习主题与考试日期"),
    "topic": ("Topic", "学习主题"),
    "confidence": ("Confidence (1–5)", "掌握程度（1–5）"),
    "base": ("Base minutes", "基础时间（分钟）"),
    "exam": ("Exam date (YYYY-MM-DD)", "考试日期（YYYY-MM-DD）"),
    "replace": ("Replace the current plan and erase its logs and quiz results", "替换当前计划并清除其学习记录和测验结果"),
    "create": ("Create plan", "创建计划"),
    "invalid": ("Check topics, dates and minutes. Exams must be after the start date and within one year.", "请检查主题、日期和时间。考试须在开始日期之后且不超过一年。"),
    "no_plan": ("Create a plan in Study Planner first.", "请先在学习计划页创建计划。"),
    "schedule": ("Upcoming schedule", "待完成的学习安排"),
    "date": ("Date", "日期"),
    "stage": ("Session", "学习阶段"),
    "minutes": ("Minutes", "分钟"),
    "initial": ("Initial study", "首次学习"),
    "review_1": ("Review 1", "第 1 次复习"),
    "review_2": ("Review 2", "第 2 次复习"),
    "review_3": ("Review 3", "第 3 次复习"),
    "remedial": ("Quiz follow-up", "测验补习"),
    "due": ("Deadline", "截止日期"),
    "unscheduled": ("Some minutes cannot fit before the exam. Increase daily time or review the plan.", "部分学习时间无法在考试前安排。请增加每日时间或检查计划。"),
    "download": ("Download schedule CSV", "下载计划 CSV"),
    "log": ("Log study time", "记录学习时间"),
    "task": ("Session to record", "选择学习阶段"),
    "log_date": ("Study date", "学习日期"),
    "save_log": ("Save study log", "保存学习记录"),
    "saved": ("Saved locally.", "已保存在本机。"),
    "done": ("All sessions are complete.", "所有学习阶段均已完成。"),
    "remaining": ("Remaining", "剩余"),
    "replan": ("Adjust daily time and replan", "调整每日时间并重新规划"),
    "apply": ("Apply new budget", "应用新时间"),
    "replanned": ("Schedule recalculated using remaining work.", "已根据剩余任务重新计算计划。"),
    "total": ("Planned minutes", "计划分钟数"),
    "actual": ("Logged minutes", "已记录分钟数"),
    "completion": ("Completion", "完成率"),
    "by_topic": ("Minutes by topic", "各主题学习时间"),
    "by_day": ("Study time by day", "每日学习时间"),
    "self_rating": ("Confidence after studying (1–5)", "学习后掌握程度（1–5）"),
    "rating": ("Confidence", "掌握程度"),
    "confidence_trend": ("Confidence over time", "掌握程度变化"),
    "history": ("Study log", "学习记录"),
    "quiz_history": ("Quiz results", "测验结果"),
    "no_logs": ("No study logs yet.", "暂无学习记录。"),
    "notes": ("Study notes to generate questions from", "用于生成题目的学习笔记"),
    "key": ("OpenAI API key", "OpenAI API 密钥"),
    "provider": ("AI provider", "AI 供应商"),
    "local_ollama": ("Uses the local Ollama server at localhost:11434. No API key is needed.",
                     "使用本机 localhost:11434 的 Ollama 服务，无需 API 密钥。"),
    "generating": ("Generating your quiz. The first local run may take a while.",
                   "正在生成测验。首次使用本地模型可能需要较长时间。"),
    "cloud_consent": ("Send these notes to {provider} to generate a quiz. API charges may apply.",
                      "同意将笔记发送至 {provider} 生成测验，可能产生 API 费用。"),
    "local_model": ("Choose a locally installed Ollama model without a cloud tag.",
                    "请选择已安装的 Ollama 本地模型，不能使用云端模型。"),
    "ollama_connection": ("Cannot reach local Ollama. Start Ollama and check that the model is installed.",
                          "无法连接本地 Ollama，请启动 Ollama 并确认模型已下载。"),
    "model": ("Model", "模型"),
    "consent": ("Send these notes to OpenAI to generate a quiz. API charges may apply.", "同意将笔记发送至 OpenAI 生成测验，可能产生 API 费用。"),
    "generate": ("Generate AI quiz", "生成 AI 测验"),
    "quiz_error": ("Could not generate the quiz. Check the key, model access and connection.", "生成失败。请检查密钥、模型权限和网络连接。"),
    "error_authentication": ("The provider did not accept the API key.", "供应商未接受此 API 密钥，请确认使用对应供应商的密钥。"),
    "error_quota": ("API credits or a spending limit were reached. Review API billing and limits.", "API 余额不足或已达到消费限额，请查看 API 账单和使用限额。"),
    "error_model_access": ("The requested model was not found or is unavailable to this project. Check the model name and access.", "当前项目找不到或无法使用所选模型，请检查模型名称和可用权限。"),
    "error_rate_limit": ("Requests are being rate limited. Wait a little before trying again.", "请求频率达到限制，请稍等后再试。"),
    "error_connection": ("Could not connect to the provider or the request timed out. Check your connection and try again.", "无法连接供应商或请求超时，请检查网络后重试。"),
    "error_service": ("The provider returned a service error. Try again later.", "AI 服务暂时出错，请稍后重试。"),
    "error_request": ("The provider rejected the request. Check the model name and notes.", "供应商拒绝了请求，请检查模型名称和笔记。"),
    "error_invalid_response": ("The response did not contain a complete quiz. Try generating again.", "返回的测验内容不完整，请重新生成。"),
    "error_missing_input": ("Enter notes and an API key first.", "请先填写笔记和 API 密钥。"),
    "submit": ("Submit answers", "提交答案"),
    "score": ("Score", "得分"),
    "explanation": ("Explanation", "解析"),
    "followup": ("Add 15-minute follow-up for this topic", "为此主题增加 15 分钟补习"),
    "followup_unavailable": ("Create a plan containing this topic with a future exam first.", "请先创建包含此主题且考试尚未到期的计划。"),
    "storage_error": ("Could not read or save local data. Check the local data folder.", "无法读取或保存本地数据，请检查本地数据文件夹。"),
    "local": ("Study records are stored on this computer.", "学习记录保存在本机。"),
}

st.set_page_config(page_title="Study Planner", page_icon="📚", layout="wide")
language = st.sidebar.radio("Language / 语言", ["English", "中文"], key="language")
lang_index = 1 if language == "中文" else 0


def t(key):
    return LABELS[key][lang_index]


data_path = Path(os.environ.get("STUDY_PLANNER_DATA", ".local_data/planner.json"))
if "workspace" not in st.session_state:
    try:
        st.session_state.workspace = load_state(data_path)
    except (OSError, ValueError):
        st.error(t("storage_error"))
        st.stop()
state = st.session_state.workspace


def persist():
    try:
        save_state(data_path, state)
        return True
    except OSError:
        st.error(t("storage_error"))
        return False


def schedule():
    start = max(date.today(), date.fromisoformat(state["start"]))
    return schedule_work(state["items"], state["events"], start, state["daily"])


def display_blocks(blocks):
    rows = [{"date": b["date"], "topic": b["topic"], "stage": t(b["stage"]),
             "minutes": b["minutes"]} for b in blocks]
    return pd.DataFrame(rows, columns=["date", "topic", "stage", "minutes"]).rename(
        columns={key: t(key) for key in ("date", "topic", "stage", "minutes")})


st.title(t("title"))
st.write(t("intro"))
st.sidebar.caption(t("local"))
tabs = st.tabs([t(key) for key in ("planner", "progress", "dashboard", "quiz")])

with tabs[0]:
    st.subheader(t("settings"))
    start = st.date_input(t("start"), value=date.today(), key="new_start")
    daily = st.number_input(t("daily"), min_value=15, max_value=480, value=60, step=5,
                            key="new_daily")
    spaced = st.checkbox(t("spaced"), value=True)
    st.subheader(t("topics"))
    defaults = [
        {"topic": "Python", "confidence": 2, "base": 45,
         "exam": (start + timedelta(days=14)).isoformat()},
        {"topic": "Statistics", "confidence": 4, "base": 30,
         "exam": (start + timedelta(days=21)).isoformat()},
    ]
    edited = st.data_editor(pd.DataFrame(defaults), num_rows="dynamic", hide_index=True,
        column_config={
            "topic": st.column_config.TextColumn(t("topic"), required=True),
            "confidence": st.column_config.NumberColumn(t("confidence"), min_value=1, max_value=5, step=1, required=True),
            "base": st.column_config.NumberColumn(t("base"), min_value=1, max_value=600, step=1, required=True),
            "exam": st.column_config.TextColumn(t("exam"), required=True),
        }, key="topics_editor")
    replace = st.checkbox(t("replace")) if state else True
    if st.button(t("create"), type="primary", disabled=not replace):
        try:
            if edited.empty or edited.isna().any().any() or start < date.today():
                raise ValueError()
            topics = [{"name": str(r.topic), "confidence": int(r.confidence),
                       "minutes": int(r.base), "exam": str(r.exam)}
                      for r in edited.itertuples(index=False)]
            items = make_work(topics, start, spaced)
            schedule_work(items, [], start, int(daily))
            new_state = {"topics": topics, "start": start.isoformat(), "daily": int(daily),
                         "items": items, "events": [], "quizzes": []}
            save_state(data_path, new_state)
            st.session_state.workspace = new_state
            st.session_state.pop("active_quiz", None)
            st.rerun()
        except (ValueError, TypeError, KeyError):
            st.error(t("invalid"))
        except OSError:
            st.error(t("storage_error"))
    if state:
        blocks, missing = schedule()
        st.subheader(t("schedule"))
        if missing:
            st.warning(t("unscheduled"))
            lookup = {i["id"]: i for i in state["items"]}
            st.dataframe(pd.DataFrame([{
                t("topic"): lookup[k]["topic"], t("stage"): t(lookup[k]["stage"]),
                t("due"): lookup[k]["due"], t("remaining"): v
            } for k, v in missing.items()]), hide_index=True)
        table = display_blocks(blocks)
        st.dataframe(table, hide_index=True)
        st.download_button(t("download"), table.to_csv(index=False).encode("utf-8-sig"),
                           "study_schedule.csv", "text/csv")

with tabs[1]:
    if not state:
        st.info(t("no_plan"))
    else:
        done = completed_minutes(state["events"])
        remaining = {i["id"]: i for i in state["items"] if i["minutes"] > done.get(i["id"], 0)}
        st.subheader(t("log"))
        if remaining:
            def describe(key):
                item = remaining[key]
                return f'{item["topic"]} · {t(item["stage"])} · {t("remaining")}: {item["minutes"] - done.get(key, 0)}'
            selected = st.selectbox(t("task"), list(remaining), format_func=describe)
            left = remaining[selected]["minutes"] - done.get(selected, 0)
            minutes = st.number_input(t("minutes"), min_value=1, max_value=left, value=min(25, left), key=f"log_{selected}_{left}")
            study_day = st.date_input(t("log_date"), value=date.today(), max_value=date.today())
            rating = st.slider(t("self_rating"), 1, 5, int(remaining[selected]["confidence"]),
                               key=f"rating_{selected}")
            if st.button(t("save_log")):
                log_study(state, selected, int(minutes), study_day)
                state["events"][-1]["confidence"] = rating
                if persist():
                    st.rerun()
                else:
                    state["events"].pop()
        else:
            st.success(t("done"))
        st.subheader(t("replan"))
        budget = st.number_input(t("daily"), min_value=15, max_value=480, value=state["daily"],
                                 step=5, key="adjust_daily")
        if st.button(t("apply")):
            old = state["daily"]
            state["daily"] = int(budget)
            if persist():
                st.session_state.budget_updated = True
                st.rerun()
            else:
                state["daily"] = old
        if st.session_state.pop("budget_updated", False):
            st.success(t("replanned"))

with tabs[2]:
    if not state:
        st.info(t("no_plan"))
    else:
        total = sum(i["minutes"] for i in state["items"])
        actual = sum(e["minutes"] for e in state["events"])
        a, b, c = st.columns(3)
        a.metric(t("total"), total)
        b.metric(t("actual"), actual)
        c.metric(t("completion"), f"{actual / total:.0%}" if total else "0%")
        if state["events"]:
            names = {i["id"]: i["topic"] for i in state["items"]}
            logs = pd.DataFrame([{"date": e["date"], "topic": names[e["item_id"]],
                                  "minutes": e["minutes"], "rating": e.get("confidence")}
                                 for e in state["events"]])
            st.subheader(t("by_topic"))
            st.bar_chart(logs.groupby("topic")["minutes"].sum().rename_axis(t("topic")).rename(t("minutes")))
            st.subheader(t("by_day"))
            st.line_chart(logs.groupby("date")["minutes"].sum().sort_index().rename_axis(t("date")).rename(t("minutes")))
            st.subheader(t("history"))
            st.dataframe(logs.rename(columns={k: t(k) for k in ("date", "topic", "minutes", "rating")}), hide_index=True)
            ratings = logs.dropna(subset=["rating"])
            if not ratings.empty:
                st.subheader(t("confidence_trend"))
                st.line_chart(ratings.pivot_table(index="date", columns="topic", values="rating",
                                                  aggfunc="mean").sort_index())
        else:
            st.info(t("no_logs"))
        if state["quizzes"]:
            st.subheader(t("quiz_history"))
            st.dataframe(pd.DataFrame(state["quizzes"])[["date", "topic", "score"]].rename(
                columns={k: t(k) for k in ("date", "topic", "score")}), hide_index=True)

with tabs[3]:
    topic_name = st.text_input(t("topic"), key="quiz_topic")
    notes = st.text_area(t("notes"), max_chars=12000)
    providers = {"openai": "OpenAI", "deepseek": "DeepSeek", "ollama": "Ollama", "gemini": "Gemini"}
    provider = st.selectbox(t("provider"), list(providers), format_func=providers.get, key="quiz_provider")
    if st.session_state.get("last_provider") != provider:
        st.session_state.pop("active_quiz", None)
        st.session_state.pop("quiz_result", None)
        st.session_state.last_provider = provider
    if provider == "ollama":
        st.info(t("local_ollama"))
        api_key = ""
        consent = True
    else:
        key_label = t("key") if provider == "openai" else f'{providers[provider]} API ' + ("密钥" if lang_index else "key")
        api_key = st.text_input(key_label, type="password", key=f"quiz_key_{provider}")
        consent_label = t("consent") if provider == "openai" else t("cloud_consent").format(provider=providers[provider])
        consent = st.checkbox(consent_label, key=f"quiz_consent_{provider}")
    model = st.text_input(t("model"), value=DEFAULT_MODELS[provider], key=f"quiz_model_{provider}")
    if st.button(t("generate"), disabled=not (topic_name.strip() and notes.strip()
                                              and model.strip() and (api_key.strip() or provider == "ollama") and consent)):
        try:
            with st.spinner(t("generating")):
                questions = generate_quiz(notes, "Chinese" if lang_index else "English", api_key, model, provider)
            st.session_state.active_quiz = {"id": uuid4().hex, "topic": topic_name.strip(), "questions": questions}
        except QuizError as exc:
            key = "error_" + str(exc)
            if provider == "ollama" and str(exc) == "connection":
                st.error(t("ollama_connection"))
            elif str(exc) == "local_model":
                st.error(t("local_model"))
            else:
                st.error(t(key) if key in LABELS else t("quiz_error"))
    quiz = st.session_state.get("active_quiz")
    if quiz:
        result = st.session_state.get("quiz_result", {})
        answered = result.get("id") == quiz["id"]
        with st.form(f'quiz_{quiz["id"]}'):
            answers = [st.radio(q["question"], q["options"],
                                key=f'{quiz["id"]}_{n}', index=None)
                       for n, q in enumerate(quiz["questions"])]
            submitted = st.form_submit_button(t("submit"), disabled=answered)
        if submitted and all(a is not None for a in answers):
            score = sum(a == q["options"][q["answer"]] for a, q in zip(answers, quiz["questions"]))
            st.session_state.quiz_result = {"id": quiz["id"], "score": score}
            if state and not any(q["id"] == quiz["id"] for q in state["quizzes"]):
                state["quizzes"].append({"id": quiz["id"], "date": date.today().isoformat(),
                                         "topic": quiz["topic"], "score": score})
                if not persist():
                    state["quizzes"].pop()
        result = st.session_state.get("quiz_result", {})
        if result.get("id") == quiz["id"]:
            st.metric(t("score"), f'{result["score"]}/3')
            for q in quiz["questions"]:
                st.write(q["options"][q["answer"]], "·", t("explanation"), q["explanation"])
            matching = [i for i in state.get("items", []) if i["topic"] == quiz["topic"]
                        and i["due"] >= date.today().isoformat()]
            follow_id = "quiz:" + quiz["id"]
            if result["score"] < 3:
                if matching and not any(i["id"] == follow_id for i in state["items"]):
                    if st.button(t("followup")):
                        template = matching[0]
                        item = {**template, "id": follow_id, "stage": "remedial", "minutes": 15,
                                "release": max(date.today().isoformat(), state["start"]),
                                "previous": None, "gap": 0}
                        state["items"].append(item)
                        if persist():
                            st.rerun()
                        else:
                            state["items"].pop()
                elif not matching:
                    st.info(t("followup_unavailable"))
