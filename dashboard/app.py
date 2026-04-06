"""
Super AI Assistant — Streamlit Dashboard
==========================================
Phase 1: Marketing Campaign Engine UI

Features:
- Campaign brief form
- Live agent progress tracking
- Human-in-loop review panel
- Cost tracking display
- Campaign history

Run: streamlit run dashboard/app.py
"""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

import streamlit as st
from loguru import logger

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Super AI Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #01696F, #0C4E54);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .agent-card {
        background: #F9F8F5;
        border: 1px solid #D4D1CA;
        border-left: 4px solid #01696F;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }
    .cost-badge {
        background: #E8F4F5;
        color: #0C4E54;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-weight: bold;
        font-size: 0.9rem;
    }
    .status-pending   { color: #7A7974; }
    .status-generating { color: #D19900; }
    .status-review    { color: #006494; }
    .status-approved  { color: #437A22; }
    .status-failed    { color: #A12C7B; }
    .platform-tab { border-radius: 8px; }
    div[data-testid="metric-container"] {
        background: #F9F8F5;
        border: 1px solid #D4D1CA;
        border-radius: 8px;
        padding: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


# ── Session state init ────────────────────────────────────────────────────────
if "campaigns" not in st.session_state:
    st.session_state.campaigns = {}
if "current_campaign_id" not in st.session_state:
    st.session_state.current_campaign_id = None
if "workflow_app" not in st.session_state:
    st.session_state.workflow_app = None
if "thread_config" not in st.session_state:
    st.session_state.thread_config = None


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1 style="margin:0; font-size:2rem;">🤖 Super AI Assistant</h1>
    <p style="margin:0.25rem 0 0 0; opacity:0.85;">Phase 1: Marketing Campaign Engine</p>
</div>
""", unsafe_allow_html=True)


# ── Sidebar: Campaign History ─────────────────────────────────────────────────
with st.sidebar:
    st.title("📋 Campaigns")

    if st.session_state.campaigns:
        for cid, camp in list(st.session_state.campaigns.items())[:10]:
            status_emoji = {
                "pending": "⏳",
                "generating": "⚙️",
                "awaiting_review": "👁️",
                "approved": "✅",
                "published": "✅",
                "failed": "❌",
            }.get(camp.get("status", ""), "❓")

            if st.button(
                f"{status_emoji} {camp.get('product', 'Campaign')[:25]}",
                key=f"hist_{cid}",
                use_container_width=True,
            ):
                st.session_state.current_campaign_id = cid
    else:
        st.info("No campaigns yet. Create your first one →")

    st.divider()
    st.caption("🔑 API Keys configured:")
    try:
        from src.config import settings
        tiers = settings.get_available_tiers()
        for tier in ["tier1", "tier2", "tier3"]:
            icon = "✅" if tier in tiers else "❌"
            label = {"tier1": "Groq (Free)", "tier2": "DeepSeek", "tier3": "Claude"}[tier]
            st.caption(f"{icon} {label}")
    except Exception:
        st.caption("⚠️ Could not load config")


# ── Main tabs ─────────────────────────────────────────────────────────────────
tab_new, tab_results, tab_history = st.tabs([
    "🆕 New Campaign",
    "📊 Results",
    "📁 History"
])


# ── Tab 1: New Campaign ───────────────────────────────────────────────────────
with tab_new:
    st.subheader("Create a Marketing Campaign")

    col1, col2 = st.columns([2, 1])

    with col1:
        with st.form("campaign_form"):
            st.markdown("**Product / Service Details**")
            product_name = st.text_input(
                "Product/Service Name *",
                placeholder="e.g. Friends Cars Airport Transfer",
            )
            product_description = st.text_area(
                "Description *",
                placeholder="Describe your product/service in 2-3 sentences...",
                height=100,
            )
            target_audience = st.text_input(
                "Target Audience *",
                placeholder="e.g. Business travellers in South London",
            )

            st.markdown("**Campaign Settings**")
            platforms = st.multiselect(
                "Platforms",
                options=["facebook", "instagram", "linkedin", "whatsapp", "email"],
                default=["facebook", "instagram", "linkedin"],
            )

            col_tone, col_lang = st.columns(2)
            with col_tone:
                tone = st.selectbox(
                    "Tone",
                    ["professional", "friendly", "exciting", "urgent", "informative"],
                )
            with col_lang:
                language = st.selectbox(
                    "Language",
                    ["en", "bn", "en+bn"],
                    format_func=lambda x: {"en": "English", "bn": "Bangla", "en+bn": "English + Bangla"}[x],
                )

            key_benefits = st.text_area(
                "Key Benefits (one per line)",
                placeholder="Fixed prices\n24/7 availability\nProfessional drivers",
                height=80,
            )
            cta = st.text_input("Call to Action", value="Book Now")
            special_offer = st.text_input("Special Offer (optional)", placeholder="10% off first booking")
            instructions = st.text_area("Additional Instructions", height=60)

            col_blog, col_ads = st.columns(2)
            with col_blog:
                generate_blog = st.checkbox("Generate SEO Blog Post", value=True)
            with col_ads:
                generate_ads = st.checkbox("Generate Google Ads Copy", value=False)

            submitted = st.form_submit_button("🚀 Generate Campaign", use_container_width=True)

    with col2:
        st.markdown("**⚡ Quick Tips**")
        st.info("""
        **Most effective briefs include:**
        - Specific location/audience
        - 3+ clear benefits
        - Price anchor (even just "from £X")
        - Unique differentiator

        **Cost estimate:**
        - Facebook + Instagram + LinkedIn:
          ~$0.01-0.03 total
        - With blog post: ~$0.03-0.05
        """)
        st.markdown("**🤖 Agent Pipeline**")
        for step in [
            ("🎯", "Orchestrator", "Parses brief, loads brand context"),
            ("✍️", "Copy Agent", "Generates all platform copy"),
            ("🎨", "Visual Agent", "Refines image prompts"),
            ("🔧", "Adapter", "Validates & formats"),
            ("📝", "Blog Agent", "SEO blog post (optional)"),
            ("🔍", "Quality", "Brand safety check"),
            ("👁️", "You Review", "Approve or request changes"),
        ]:
            st.caption(f"{step[0]} **{step[1]}** — {step[2]}")

    # ── Handle form submission ─────────────────────────────────────────────
    if submitted:
        if not product_name or not product_description or not target_audience:
            st.error("Please fill in all required fields (*)")
        elif not platforms:
            st.error("Please select at least one platform")
        else:
            try:
                from src.state import CampaignBrief, initial_campaign_state
                from src.graph.workflow import create_campaign_workflow
                from langgraph.types import Command

                campaign_id = f"camp_{uuid.uuid4().hex[:8]}"
                thread_id = f"thread_{uuid.uuid4().hex[:8]}"

                brief = CampaignBrief(
                    campaign_id=campaign_id,
                    product_name=product_name,
                    product_description=product_description,
                    target_audience=target_audience,
                    platforms=platforms,
                    tone=tone,
                    key_benefits=[b.strip() for b in key_benefits.split("\n") if b.strip()],
                    call_to_action=cta,
                    special_offer=special_offer,
                    language=language,
                    additional_instructions=instructions,
                )

                # Create workflow
                app_wf = create_campaign_workflow()
                config = {"configurable": {"thread_id": thread_id}}
                initial_state = initial_campaign_state(brief)
                initial_state["should_generate_blog"] = generate_blog
                initial_state["should_generate_ads"] = generate_ads

                # Store in session
                st.session_state.workflow_app = app_wf
                st.session_state.thread_config = config
                st.session_state.current_campaign_id = campaign_id

                st.session_state.campaigns[campaign_id] = {
                    "campaign_id": campaign_id,
                    "thread_id": thread_id,
                    "product": product_name,
                    "status": "generating",
                    "result": None,
                }

                # Show progress
                progress_bar = st.progress(0)
                status_text = st.empty()
                agent_steps = [
                    (10, "🎯 Orchestrator: Loading brand context..."),
                    (30, "✍️  Copy Agent: Generating platform content..."),
                    (50, "🎨 Visual Agent: Refining image prompts..."),
                    (65, "🔧 Adapter: Validating and formatting..."),
                    (80, "📝 Blog Agent: Writing SEO content...") if generate_blog else (80, "⏭️  Skipping blog..."),
                    (90, "🔍 Quality Agent: Brand safety check..."),
                    (95, "⏸️  Waiting for your review..."),
                ]

                # Run workflow
                with st.spinner("Running campaign pipeline..."):
                    status_text.info("🚀 Starting campaign pipeline...")
                    result = app_wf.invoke(initial_state, config)

                    for prog, msg in agent_steps:
                        progress_bar.progress(prog)
                        status_text.info(msg)
                        time.sleep(0.1)

                    progress_bar.progress(100)

                # Check if paused for review
                graph_state = app_wf.get_state(config)

                if graph_state.next:
                    st.session_state.campaigns[campaign_id]["status"] = "awaiting_review"
                    st.session_state.campaigns[campaign_id]["result"] = result
                    status_text.success("✅ Content generated! Review it in the **Results** tab.")
                    st.info("👆 Switch to the **Results** tab to review and approve your campaign.")
                else:
                    st.session_state.campaigns[campaign_id]["status"] = result.get("status", "done")
                    st.session_state.campaigns[campaign_id]["result"] = result
                    status_text.success("✅ Campaign complete!")

            except Exception as e:
                st.error(f"❌ Campaign failed: {e}")
                logger.exception(e)


# ── Tab 2: Results / Review ───────────────────────────────────────────────────
with tab_results:
    cid = st.session_state.current_campaign_id
    campaign_data = st.session_state.campaigns.get(cid) if cid else None

    if not campaign_data:
        st.info("👈 Create a campaign first, or select one from the sidebar.")
    else:
        result = campaign_data.get("result", {})
        status = campaign_data.get("status", "unknown")

        # Status header
        status_colors = {
            "generating": "🟡",
            "awaiting_review": "🔵",
            "approved": "🟢",
            "published": "🟢",
            "failed": "🔴",
        }
        col_s1, col_s2, col_s3 = st.columns(3)
        with col_s1:
            st.metric("Status", f"{status_colors.get(status, '⚪')} {status.replace('_', ' ').title()}")
        with col_s2:
            st.metric("Product", campaign_data.get("product", "—"))
        with col_s3:
            cost = result.get("total_cost_usd", 0) if result else 0
            st.metric("Campaign Cost", f"${cost:.4f}")

        if not result:
            st.warning("⏳ Campaign is still generating...")
            if st.button("🔄 Refresh"):
                st.rerun()
        else:
            # ── Human Review Panel ──────────────────────────────────
            if status == "awaiting_review":
                st.warning("👁️ **Your Review Required** — Check content below and approve or request changes")

                with st.container():
                    col_approve, col_reject = st.columns(2)
                    with col_approve:
                        if st.button("✅ Approve & Save Campaign", type="primary", use_container_width=True):
                            try:
                                from langgraph.types import Command
                                app_wf = st.session_state.workflow_app
                                config = st.session_state.thread_config
                                final = app_wf.invoke(
                                    Command(resume={"approved": True, "feedback": ""}),
                                    config,
                                )
                                st.session_state.campaigns[cid]["status"] = "published"
                                st.session_state.campaigns[cid]["result"] = final
                                st.success(f"✅ Campaign saved! File: {final.get('output_file', 'See outputs/')}")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error: {e}")

                    with col_reject:
                        with st.expander("✏️ Request Changes"):
                            feedback = st.text_area("What should be changed?", height=80)
                            if st.button("🔄 Regenerate", use_container_width=True):
                                if feedback:
                                    try:
                                        from langgraph.types import Command
                                        app_wf = st.session_state.workflow_app
                                        config = st.session_state.thread_config
                                        new_result = app_wf.invoke(
                                            Command(resume={"approved": False, "feedback": feedback}),
                                            config,
                                        )
                                        st.session_state.campaigns[cid]["result"] = new_result
                                        st.session_state.campaigns[cid]["status"] = "awaiting_review"
                                        st.info("🔄 Content regenerated!")
                                        st.rerun()
                                    except Exception as e:
                                        st.error(f"Error: {e}")
                                else:
                                    st.warning("Please provide feedback before regenerating")

            # ── Quality Issues ──────────────────────────────────────
            issues = result.get("quality_issues", [])
            if issues:
                with st.expander(f"⚠️ {len(issues)} Quality Notices", expanded=False):
                    for issue in issues:
                        st.caption(f"• {issue}")

            # ── Platform Content Tabs ───────────────────────────────
            platform_copy = result.get("platform_copy", {})
            blog_post = result.get("blog_post", {})

            if platform_copy or blog_post:
                st.subheader("📝 Generated Content")
                tab_labels = list(platform_copy.keys())
                if blog_post:
                    tab_labels.append("blog")

                if tab_labels:
                    content_tabs = st.tabs([t.capitalize() for t in tab_labels])
                    for i, platform in enumerate(tab_labels):
                        with content_tabs[i]:
                            if platform == "blog" and blog_post:
                                _render_blog_tab(blog_post)
                            elif platform in platform_copy:
                                _render_platform_tab(platform, platform_copy[platform])

            # ── Cost Report ─────────────────────────────────────────
            cost_report = result.get("cost_report", {})
            if cost_report:
                st.subheader("💰 Cost Report")
                tiers_data = cost_report.get("tiers", {})
                cost_cols = st.columns(max(len(tiers_data), 1) + 1)
                for j, (tier, data) in enumerate(tiers_data.items()):
                    with cost_cols[j]:
                        st.metric(
                            tier.upper(),
                            f"${data.get('cost_usd', 0):.6f}",
                            f"{data.get('calls', 0)} calls",
                        )
                with cost_cols[-1]:
                    st.metric("TOTAL", f"${cost_report.get('total_cost_usd', 0):.6f}")


def _render_platform_tab(platform: str, content: dict):
    """Render content for a single platform."""
    st.markdown(f"**Headline:** {content.get('headline', '')}")
    st.markdown("**Body Text:**")
    st.text_area(
        "",
        value=content.get("body_text", ""),
        height=200,
        key=f"body_{platform}_{id(content)}",
    )
    hashtags = content.get("hashtags", [])
    if hashtags:
        st.markdown("**Hashtags:** " + " ".join(hashtags[:10]))
    cta = content.get("cta_button", "")
    if cta:
        st.markdown(f"**CTA:** {cta}")
    img_prompt = content.get("image_prompt", "")
    if img_prompt:
        with st.expander("🎨 Image Prompt"):
            st.text(img_prompt)
    img_url = content.get("image_url", "")
    if img_url:
        st.image(img_url, caption=f"{platform.capitalize()} image")
    char_count = content.get("character_count", len(content.get("body_text", "")))
    st.caption(f"📏 {char_count} characters")


def _render_blog_tab(blog: dict):
    """Render blog post content."""
    st.markdown(f"**Title:** {blog.get('title', '')}")
    col1, col2, col3 = st.columns(3)
    col1.metric("Word Count", blog.get("word_count", 0))
    col2.metric("SEO Score", f"{blog.get('seo_score', 0)}/100")
    col3.metric("Keyword", blog.get("focus_keyword", "—"))
    st.markdown("**Meta Description:**")
    st.text(blog.get("meta_description", ""))
    with st.expander("📝 Full Blog Post (Markdown)", expanded=True):
        st.markdown(blog.get("body_markdown", ""))


# ── Tab 3: History ────────────────────────────────────────────────────────────
with tab_history:
    st.subheader("📁 Campaign History")
    output_dir = Path("outputs/campaigns")
    saved_files = sorted(output_dir.glob("*.json"), reverse=True) if output_dir.exists() else []

    if not saved_files:
        st.info("No saved campaigns yet. Create and approve a campaign to see it here.")
    else:
        for file in saved_files[:20]:
            with st.expander(f"📄 {file.stem}"):
                with open(file) as f:
                    data = json.load(f)
                col1, col2 = st.columns(2)
                col1.write(f"**Product:** {data.get('brief', {}).get('product_name', 'Unknown')}")
                col2.write(f"**Approved:** {data.get('approved_at', 'Unknown')}")
                cost = data.get("cost_report", {}).get("total_cost_usd", 0)
                st.caption(f"💰 Total cost: ${cost:.6f}")
                if st.button("Load Campaign", key=f"load_{file.stem}"):
                    st.json(data)
