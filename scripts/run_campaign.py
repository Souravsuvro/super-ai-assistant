#!/usr/bin/env python3
"""
run_campaign.py — CLI tool to run a marketing campaign end-to-end.

Usage:
    python scripts/run_campaign.py --product "Friends Cars" --platforms facebook,instagram
    python scripts/run_campaign.py --brief "Launch our new airport transfer service"
    python scripts/run_campaign.py --interactive     # guided input mode
    python scripts/run_campaign.py --no-review       # skip human-in-loop review step
    python scripts/run_campaign.py --output-dir ./my_outputs

The script drives the LangGraph workflow directly (no FastAPI server required).
It pauses at the human review node and prompts you in the terminal.
"""

import argparse
import json
import sys
import uuid
from datetime import datetime
from pathlib import Path

# Ensure project root is on sys.path when run directly
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the Super AI Assistant Marketing Campaign Engine from the CLI.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--product",
        type=str,
        default=None,
        help="Product or service name (e.g. 'Friends Cars', 'Crystal Cars')",
    )
    parser.add_argument(
        "--brief",
        type=str,
        default=None,
        help="Free-text campaign brief (overrides --product if both given)",
    )
    parser.add_argument(
        "--target-audience",
        type=str,
        default="General audience",
        help="Target audience description",
    )
    parser.add_argument(
        "--platforms",
        type=str,
        default="facebook,instagram,linkedin",
        help="Comma-separated list of platforms (default: facebook,instagram,linkedin)",
    )
    parser.add_argument(
        "--tone",
        type=str,
        default="professional",
        choices=["professional", "casual", "enthusiastic", "authoritative", "friendly"],
        help="Desired tone for the campaign content",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Prompt interactively for all campaign brief fields",
    )
    parser.add_argument(
        "--no-review",
        action="store_true",
        help="Auto-approve the human review step (skip terminal prompt)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "outputs" / "campaigns",
        help="Directory to save campaign output JSON",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print each agent step as it runs",
    )
    return parser.parse_args()


def interactive_brief() -> dict:
    """Gather campaign brief interactively."""
    print("\n--- Campaign Brief Builder ---\n")
    product = input("Product/Service name: ").strip() or "Super AI SaaS"
    description = input("Brief description (press Enter to skip): ").strip()
    audience = input("Target audience [General audience]: ").strip() or "General audience"
    platforms_input = input("Platforms [facebook,instagram,linkedin]: ").strip()
    platforms = [p.strip() for p in (platforms_input or "facebook,instagram,linkedin").split(",")]
    tone = input("Tone [professional]: ").strip() or "professional"
    key_message = input("Key message/USP (press Enter to skip): ").strip()

    return {
        "product_name": product,
        "description": description or f"Campaign for {product}",
        "target_audience": audience,
        "platforms": platforms,
        "tone": tone,
        "key_message": key_message or f"Discover {product} today",
    }


def print_banner() -> None:
    print(f"\n{'='*60}")
    print("  Super AI Assistant — Marketing Campaign Engine CLI")
    print(f"{'='*60}\n")


def print_state_summary(state: dict) -> None:
    """Pretty-print key fields from the final campaign state."""
    print(f"\n{'='*60}")
    print("  CAMPAIGN COMPLETE")
    print(f"{'='*60}")

    campaign_id = state.get("campaign_id", "unknown")
    print(f"  Campaign ID : {campaign_id}")

    # Cost summary
    cost = state.get("total_cost_usd", 0.0)
    print(f"  Total cost  : ${cost:.4f}")

    # Errors
    errors = state.get("errors", [])
    if errors:
        print(f"\n  Warnings ({len(errors)}):")
        for err in errors:
            print(f"    • {err}")

    # Copy output
    copy_output = state.get("copy_output", {})
    if copy_output:
        print(f"\n  Generated copy for platforms: {', '.join(copy_output.keys())}")

    # Blog
    blog = state.get("blog_post", {})
    if blog.get("title"):
        print(f"\n  Blog post   : {blog['title']}")
        word_count = blog.get("word_count", 0)
        print(f"  Word count  : {word_count}")

    # Quality
    qc = state.get("quality_checks", {})
    if qc:
        passed = sum(1 for v in qc.values() if v)
        total = len(qc)
        print(f"\n  QC checks   : {passed}/{total} passed")


def main() -> None:
    args = parse_args()

    print_banner()

    # Build the campaign brief
    if args.interactive:
        brief_data = interactive_brief()
    else:
        product_name = args.product or "Super AI SaaS"
        raw_brief = args.brief or f"Create a compelling marketing campaign for {product_name}"
        platforms = [p.strip() for p in args.platforms.split(",")]

        brief_data = {
            "product_name": product_name,
            "description": raw_brief,
            "target_audience": args.target_audience,
            "platforms": platforms,
            "tone": args.tone,
            "key_message": f"Discover {product_name}",
        }

    print(f"[INFO] Product    : {brief_data['product_name']}")
    print(f"[INFO] Platforms  : {', '.join(brief_data['platforms'])}")
    print(f"[INFO] Tone       : {brief_data['tone']}")
    print(f"[INFO] Audience   : {brief_data['target_audience']}")
    print()

    # Lazy import after path is set up
    from src.config import get_settings
    from src.graph.workflow import build_campaign_graph

    settings = get_settings()
    campaign_id = f"cli_{uuid.uuid4().hex[:8]}"
    thread_id = f"thread_{campaign_id}"

    print(f"[INFO] Campaign ID: {campaign_id}")
    print(f"[INFO] Thread ID  : {thread_id}\n")

    # Build graph
    app = build_campaign_graph()
    thread_config = {"configurable": {"thread_id": thread_id}}

    initial_state = {
        "campaign_id": campaign_id,
        "raw_brief": brief_data["description"],
        "campaign_brief": {
            "product_name": brief_data["product_name"],
            "target_audience": brief_data["target_audience"],
            "platforms": brief_data["platforms"],
            "tone": brief_data["tone"],
            "key_message": brief_data["key_message"],
        },
        "messages": [],
        "errors": [],
    }

    print("[RUNNING] Starting campaign graph...\n")

    try:
        # Stream events so user sees progress
        for event in app.stream(initial_state, config=thread_config, stream_mode="updates"):
            for node_name, node_output in event.items():
                if node_name == "__interrupt__":
                    # Human review pause
                    interrupt_value = node_output
                    print(f"\n{'─'*60}")
                    print("  HUMAN REVIEW REQUIRED")
                    print(f"{'─'*60}")

                    if isinstance(interrupt_value, list) and interrupt_value:
                        payload = interrupt_value[0].value if hasattr(interrupt_value[0], "value") else interrupt_value[0]
                    else:
                        payload = interrupt_value

                    if isinstance(payload, dict):
                        print(f"\n  Platforms ready: {', '.join(payload.get('platforms_ready', []))}")
                        blog_title = payload.get("blog_title", "")
                        if blog_title:
                            print(f"  Blog title: {blog_title}")
                        qc = payload.get("quality_summary", {})
                        if qc:
                            passed = sum(1 for v in qc.values() if v)
                            print(f"  QC checks: {passed}/{len(qc)} passed")

                    if args.no_review:
                        approved = True
                        feedback = "Auto-approved by CLI --no-review flag"
                        print("\n[AUTO] Auto-approving (--no-review flag set)")
                    else:
                        print("\n  Options: [a]pprove / [r]eject / [f]eedback")
                        choice = input("  Your choice [a]: ").strip().lower() or "a"
                        if choice in ("a", "approve", "yes", "y"):
                            approved = True
                            feedback = input("  Optional feedback (Enter to skip): ").strip() or ""
                        else:
                            approved = False
                            feedback = input("  Rejection reason: ").strip() or "Rejected by user"

                    print(f"{'─'*60}\n")

                    # Resume graph
                    from langgraph.types import Command
                    for resume_event in app.stream(
                        Command(resume={"approved": approved, "feedback": feedback}),
                        config=thread_config,
                        stream_mode="updates",
                    ):
                        for rn, ro in resume_event.items():
                            if args.verbose:
                                print(f"  [{rn}] completed")

                elif args.verbose:
                    print(f"  [{node_name}] completed")
                else:
                    print(f"  ✓ {node_name}")

    except Exception as e:
        print(f"\n[ERROR] Campaign failed: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

    # Retrieve final state
    final_state = app.get_state(thread_config).values

    print_state_summary(final_state)

    # Save output
    args.output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    output_file = args.output_dir / f"{campaign_id}_{timestamp}.json"

    # Build serialisable output
    output_data = {
        "campaign_id": campaign_id,
        "thread_id": thread_id,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "brief": brief_data,
        "copy_output": final_state.get("copy_output", {}),
        "adapted_content": final_state.get("adapted_content", {}),
        "image_prompts": final_state.get("image_prompts", []),
        "blog_post": final_state.get("blog_post", {}),
        "quality_checks": final_state.get("quality_checks", {}),
        "total_cost_usd": final_state.get("total_cost_usd", 0.0),
        "errors": final_state.get("errors", []),
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False, default=str)

    print(f"\n[SAVED] Output written to: {output_file}\n")
    print("[DONE]\n")


if __name__ == "__main__":
    main()
