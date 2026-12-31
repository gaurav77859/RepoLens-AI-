from __future__ import annotations
import streamlit as st
from repolens.graph import build_graph
import uuid

def _render_card(r: dict):
    c = r["candidate"]
    st.markdown(f"### [{c['full_name']}]({c['html_url']})")
    st.caption(
        f"★ {c['stars']} · ⑂ {c['forks']} · {c.get('language') or 'n/a'} · "
        f"{(c.get('license_spdx') or 'no license')} · "
        f"{'archived' if c.get('archived') else 'active'}"
    )
    if r.get("explanation"):
        st.write(r["explanation"])
    if r.get("verification"):
        st.write("**Feature checks**")
        for v in r["verification"]:
            icon = "✅" if v["status"] == "static_evidence_found" else "❓"
            st.write(f"{icon} {v['feature']} — `{v['status']}`")
            for cl in v["claims"]:
                for cite in cl.get("citations", []):
                    st.markdown(f"- [{cl['text']}]({cite})")
    ci = r.get("ci") or {}
    if ci.get("status") and ci["status"] != "unavailable":
        st.write(
            f"**CI**: {ci['status']}"
            + (f" — [run]({ci['url']})" if ci.get("url") else "")
        )
    if r.get("missing"):
        st.write("**Missing / not found in static evidence:** " + ", ".join(r["missing"]))
    st.divider()


def main():
    st.set_page_config(page_title="RepoLens AI — Phase 1", layout="wide")
    st.title("RepoLens AI — Phase 1")
    st.caption("Public GitHub repository discovery with verifiable evidence.")

    if "graph" not in st.session_state:
        st.session_state.graph = build_graph()
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = str(uuid.uuid4())
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "displayed_ids" not in st.session_state:
        st.session_state.displayed_ids = []
    if "cursor" not in st.session_state:
        st.session_state.cursor = 0
    if "ranked_ids" not in st.session_state:
        st.session_state.ranked_ids = []
    if "last_query" not in st.session_state:
        st.session_state.last_query = ""
    if "results" not in st.session_state:
        st.session_state.results = []
    if "last_error" not in st.session_state:
        st.session_state.last_error = None

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    def run_graph(query: str, *, continue_search: bool) -> dict:
        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        initial = {
            "user_input": query,
            "thread_id": st.session_state.thread_id,
            "displayed_ids": st.session_state.displayed_ids,
            "cursor": st.session_state.cursor,
            "continue_search": continue_search,
        }

        with st.status("Working…", expanded=True) as status:
            for event in st.session_state.graph.stream(initial, config=config):
                for node, update in event.items():
                    st.write(f"• {node}")
            status.update(label="Done", state="complete")

        return st.session_state.graph.get_state(config).values

    user_input = st.chat_input("Describe what you're looking for…")
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        st.session_state.last_query = user_input
        st.session_state.displayed_ids = []
        st.session_state.ranked_ids = []
        st.session_state.cursor = 0
        st.session_state.results = []
        st.session_state.last_error = None

        final = run_graph(user_input, continue_search=False)
        new_results = final.get("results", [])
        st.session_state.displayed_ids = final.get("displayed_ids", [])
        st.session_state.ranked_ids = final.get("ranked_ids", [])
        st.session_state.cursor = final.get("cursor", 0) + len(new_results)
        st.session_state.results = new_results
        st.session_state.last_error = final.get("error")

        if new_results:
            st.session_state.messages.append(
                {"role": "assistant", "content": f"Returned {len(new_results)} results."}
            )
        else:
            st.session_state.last_error = st.session_state.last_error or (
                "No repositories found. Try a broader or more specific search."
            )

    results = st.session_state.results
    if results:
        with st.chat_message("assistant"):
            for r in results:
                _render_card(r)

        if st.session_state.last_error:
            st.warning(st.session_state.last_error)

        if len(st.session_state.ranked_ids) > len(st.session_state.displayed_ids):
            if st.button("Explore more"):
                st.session_state.messages.append(
                    {"role": "user", "content": "Explore more"}
                )
                final = run_graph(
                    st.session_state.last_query,
                    continue_search=True,
                )
                next_results = final.get("results", [])
                st.session_state.results.extend(next_results)
                st.session_state.displayed_ids = final.get(
                    "displayed_ids",
                    st.session_state.displayed_ids,
                )
                st.session_state.ranked_ids = final.get(
                    "ranked_ids",
                    st.session_state.ranked_ids,
                )
                st.session_state.cursor = final.get(
                    "cursor",
                    st.session_state.cursor,
                ) + len(next_results)
                st.session_state.last_error = final.get("error")

                if next_results:
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": f"Returned {len(next_results)} more results.",
                        }
                    )
                elif st.session_state.last_error:
                    st.session_state.messages.append(
                        {"role": "assistant", "content": st.session_state.last_error}
                    )
                st.rerun()
    elif st.session_state.last_error:
        with st.chat_message("assistant"):
            st.warning(st.session_state.last_error)