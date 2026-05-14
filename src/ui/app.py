import streamlit as st
import requests

API_URL = "http://localhost:8000"


def search_query(query: str) -> dict:
    try:
        resp = requests.post(f"{API_URL}/api/v1/search", json={"text": query}, timeout=30)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"answer": f"Error: {str(e)}", "sources": [], "context_used": False}


def upload_document(text: str, source: str) -> dict:
    try:
        resp = requests.post(
            f"{API_URL}/api/v1/upload",
            json={"text": text, "metadata": {"source": source}},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"status": f"Error: {str(e)}", "chunks_added": 0}


def check_health() -> dict:
    try:
        resp = requests.get(f"{API_URL}/health", timeout=5)
        return resp.json() if resp.status_code == 200 else {}
    except:
        return {}


st.set_page_config(page_title="DocSearch Enterprise", layout="wide")

tab_chat, tab_admin = st.tabs(["Chat", "Admin"])

with tab_chat:
    st.header("Document Search Assistant")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ask a question about your documents..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Searching..."):
                result = search_query(prompt)

            answer = result.get("answer", "No answer")
            sources = result.get("sources", [])

            st.markdown(answer)

            if sources:
                st.caption(f"Sources: {', '.join(sources)}")

        st.session_state.messages.append({"role": "assistant", "content": answer})

    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.rerun()

with tab_admin:
    st.header("Document Management")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("Upload Document")

        doc_text = st.text_area("Document Text", height=200)
        doc_source = st.text_input("Source Name", value="manual-upload")

        if st.button("Upload to Index"):
            if doc_text and doc_source:
                with st.spinner("Uploading..."):
                    result = upload_document(doc_text, doc_source)

                if result.get("status") == "success":
                    st.success(f"Uploaded {result.get('chunks_added')} chunks")
                else:
                    st.error(result.get("status", "Upload failed"))
            else:
                st.warning("Please provide document text and source")

    with col2:
        st.subheader("System Status")

        health = check_health()

        if health:
            st.metric("Status", health.get("status", "unknown"))
            st.metric("Documents", health.get("collection_stats", {}).get("total_documents", 0))
            st.metric("Model Loaded", "Yes" if health.get("model_loaded") else "No")
        else:
            st.error("API not reachable")

    st.divider()

    st.subheader("Quick Actions")

    col_a, col_b = st.columns(2)

    with col_a:
        if st.button("Refresh Status"):
            st.rerun()

    with col_b:
        if st.button("Test Search"):
            test_result = search_query("test query")
            st.json(test_result)
