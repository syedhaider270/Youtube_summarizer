import re
import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi

st.set_page_config(page_title="YouTube Video Summarizer", page_icon="🎬")
st.title("🎬 YouTube Video Summarizer")
st.caption("Paste a YouTube link or a transcript, get a summary, then ask questions.")

# ---------- Sidebar: API key ----------
st.sidebar.header("Configuration")
api_key = st.sidebar.text_input("Enter your Groq API key", type="password")

if not api_key:
    st.info("👈 Paste your Groq API key in the sidebar to get started.")
    st.stop()

client = Groq(api_key=api_key)
MODEL = "llama-3.3-70b-versatile"


# ---------- Transcript helpers ----------
def get_video_id(url):
    match = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", url)
    return match.group(1) if match else None


def get_transcript(url):
    video_id = get_video_id(url)
    if not video_id:
        return None, "Could not find a video ID in that link."
    try:
        fetched = YouTubeTranscriptApi().fetch(video_id)
        text = " ".join(snippet.text for snippet in fetched)
        return text, None
    except Exception as e:
        return None, f"Could not get the transcript: {e}"


# ---------- Summarizer ----------
def summarize(transcript):
    prompt = f"""Summarize this video transcript in exactly this format:

## Overview
(2-3 sentences on what the video is about)

## Key Points
(5-8 bullet points with the most important ideas)

## Conclusion
(2-3 sentences on the main takeaway)

Transcript:
{transcript[:20000]}"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return response.choices[0].message.content


# ---------- Input and Summarize button ----------
mode = st.radio("Input type", ["YouTube link", "Paste transcript"], horizontal=True)

if mode == "YouTube link":
    url = st.text_input("YouTube link")
    pasted = ""
else:
    pasted = st.text_area("Paste the transcript here", height=200)
    url = ""

if st.button("Summarize"):
    if mode == "YouTube link":
        transcript, error = get_transcript(url)
    else:
        transcript, error = pasted.strip(), None

    if error or not transcript:
        st.error(error or "Please provide a link or a transcript.")
    else:
        with st.spinner("Summarizing..."):
            st.session_state.transcript = transcript
            st.session_state.summary = summarize(transcript)
            st.session_state.chat = []

if "summary" in st.session_state:
    st.markdown(st.session_state.summary)


# ---------- Follow-up questions ----------
if "transcript" in st.session_state:
    st.divider()
    st.subheader("💬 Ask about the video")

    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("Ask a follow-up question...")

    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        messages = [
            {
                "role": "system",
                "content": "Answer questions using only this video transcript. "
                           "If the answer is not in it, say so.\n\n"
                           f"Transcript:\n{st.session_state.transcript[:20000]}",
            }
        ] + st.session_state.chat

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = client.chat.completions.create(
                    model=MODEL, messages=messages, temperature=0.3
                )
                answer = response.choices[0].message.content
                st.markdown(answer)

        st.session_state.chat.append({"role": "assistant", "content": answer})
