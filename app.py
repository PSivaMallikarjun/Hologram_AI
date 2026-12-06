"""Streamlit workspace for agent-orchestrated building hologram campaigns."""

from __future__ import annotations

import base64
import html
import json
import os
import re
import sqlite3
from pathlib import Path

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from hologram_agent import (
    CampaignBrief,
    CampaignError,
    delete_campaign,
    list_campaigns,
    run_campaign_agent,
    save_campaign,
)

ROOT = Path(__file__).resolve().parent
DATABASE_PATH = Path(
    os.environ.get("HOLOGRAM_CAMPAIGNS_DB", ROOT / "hologram_campaigns.sqlite3")
)
MAX_BUILDING_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}

st.set_page_config(
    page_title="LumaSpace | Hologram Campaign Studio",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _configured_api_key() -> str:
    environment_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if environment_key:
        return environment_key
    try:
        return str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except StreamlitSecretNotFoundError:
        return ""


def _validate_building_image(image: bytes, image_type: str) -> None:
    signatures = {
        "image/jpeg": image.startswith(b"\xff\xd8\xff"),
        "image/png": image.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": image.startswith(b"RIFF") and image[8:12] == b"WEBP",
    }
    if image_type not in ALLOWED_IMAGE_TYPES or not signatures.get(image_type, False):
        raise CampaignError("Upload a valid JPEG, PNG, or WebP building image.")


def _projection_preview(
    campaign: dict,
    variant_index: int,
    *,
    building_image: bytes | None = None,
    image_type: str = "image/jpeg",
    accent: str = "#70f3ff",
) -> str:
    creative = campaign["creative"]["variants"][variant_index]
    headline = html.escape(creative["headline"])
    body = html.escape(creative["body"])
    cta = html.escape(creative["cta"])
    if building_image:
        if image_type not in ALLOWED_IMAGE_TYPES:
            raise CampaignError("Building preview image must be JPEG, PNG, or WebP.")
        image_uri = (
            f"data:{image_type};base64,"
            f"{base64.b64encode(building_image).decode('ascii')}"
        )
        background = (
            f'<img class="building" src="{image_uri}" alt="Uploaded building preview">'
        )
    else:
        background = (
            '<div class="building placeholder"><div class="windows"></div>'
            "<span>BUILDING PHOTO PREVIEW</span></div>"
        )
    safe_accent = accent if re.fullmatch(r"#[0-9a-fA-F]{6}", accent) else "#70f3ff"
    return f"""
    <html><head><style>
      * {{ box-sizing: border-box; }}
      body {{ margin: 0; background: #070b15; color: white; font-family: Arial, sans-serif; }}
      .stage {{ position: relative; height: 430px; overflow: hidden; border-radius: 18px;
                background: radial-gradient(ellipse at 50% 20%, #263655 0, #10182b 52%, #080b14 100%); }}
      .building {{ position: absolute; inset: 5% 8% 0; width: 84%; height: 90%;
                   object-fit: cover; object-position: center; opacity: .73;
                   filter: saturate(.72) brightness(.78); clip-path: polygon(10% 0, 100% 0, 100% 100%, 0 100%, 0 13%); }}
      .placeholder {{ background: linear-gradient(110deg, transparent 10%, #1a2a3d 10% 90%, transparent 90%);
                      display: grid; place-items: center; }}
      .windows {{ position: absolute; inset: 14% 20% 5%;
                  background-image: linear-gradient(#ffffff12 1px, transparent 1px), linear-gradient(90deg, #ffffff12 1px, transparent 1px);
                  background-size: 34px 42px; }}
      .placeholder span {{ position: relative; margin-top: 250px; font-size: 11px; letter-spacing: 3px; color: #b6c1d2; }}
      .beam {{ position: absolute; width: 54%; height: 53%; left: 23%; top: 17%;
               display: flex; flex-direction: column; justify-content: center; align-items: center;
               text-align: center; padding: 18px; transform: perspective(700px) rotateY(-7deg) skewY(-1deg);
               border: 1px solid {safe_accent}b8; color: #fff;
               background: linear-gradient(135deg, {safe_accent}22, #a4d8ff12 65%, transparent);
               box-shadow: 0 0 18px {safe_accent}aa, inset 0 0 26px {safe_accent}2b;
               text-shadow: 0 0 12px {safe_accent}; backdrop-filter: blur(1.5px);
               animation: shimmer 3.2s ease-in-out infinite alternate; }}
      .beam::after {{ content: ""; position: absolute; inset: 0;
                      background: repeating-linear-gradient(0deg, transparent 0 5px, #d7fcff0d 6px 7px);
                      pointer-events: none; }}
      .brand {{ text-transform: uppercase; letter-spacing: 4px; font-size: 11px; color: {safe_accent}; margin-bottom: 12px; }}
      h1 {{ font-size: clamp(22px, 4vw, 40px); line-height: 1.05; margin: 0 0 12px; }}
      p {{ font-size: clamp(12px, 1.8vw, 16px); margin: 0 0 13px; max-width: 90%; }}
      .cta {{ border: 1px solid {safe_accent}; border-radius: 999px; padding: 7px 17px;
              color: {safe_accent}; font-size: 12px; letter-spacing: 1px; }}
      .floor {{ position: absolute; bottom: -96px; left: 15%; width: 70%; height: 140px;
                border-radius: 50%; border-top: 2px solid {safe_accent}77;
                box-shadow: 0 -12px 35px {safe_accent}33; transform: perspective(200px) rotateX(55deg); }}
      .note {{ position: absolute; bottom: 11px; right: 15px; color: #bac4d3; font-size: 10px; letter-spacing: 1px; }}
      @keyframes shimmer {{ from {{ opacity: .82; filter: brightness(.9); }} to {{ opacity: 1; filter: brightness(1.18); }} }}
    </style></head><body>
      <div class="stage">{background}
        <div class="beam">
          <div class="brand">{html.escape(campaign["brief"]["brand"])}</div>
          <h1>{headline}</h1><p>{body}</p><div class="cta">{cta}</div>
        </div><div class="floor"></div>
        <div class="note">HOLOGRAM-STYLE CONCEPT · NOT A LIVE PROJECTION</div>
      </div>
    </body></html>
    """


def _campaign_cards(workspace: str) -> list[dict]:
    try:
        return list_campaigns(DATABASE_PATH, workspace)
    except (OSError, sqlite3.Error) as error:
        st.error(f"Could not read the campaign library: {error}")
        return []


st.markdown(
    """
    <style>
      .stApp { background: radial-gradient(ellipse at 72% -10%, #17273a 0, #0b101b 45%, #080b12 100%); }
      [data-testid="stSidebar"] { background: #0c111c; }
      .hero { padding: 1.2rem 0 .4rem; }
      .eyebrow { color: #70f3ff; font-size: .78rem; font-weight: 700; letter-spacing: .22em; text-transform: uppercase; }
      .hero h1 { font-size: clamp(2.2rem, 5vw, 4rem); letter-spacing: -.05em; margin: .25rem 0; }
      .hero p { max-width: 760px; color: #aeb8c9; font-size: 1.05rem; }
      .metric-card { background: #111a28; border: 1px solid #26384b; border-radius: 14px; padding: 1rem 1.1rem; }
      .muted { color: #aeb8c9; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown("## ✦ LumaSpace")
workspace = st.sidebar.text_input(
    "Workspace",
    value=st.session_state.get("workspace", "My Studio"),
    max_chars=64,
)
st.session_state["workspace"] = workspace.strip() or "My Studio"
api_key_input = st.sidebar.text_input(
    "Gemini API key (optional)",
    type="password",
    help="Used only for creative copy generation. The building image is not sent to Gemini.",
)
configured_api_key = _configured_api_key()
effective_api_key = api_key_input or configured_api_key
if effective_api_key:
    st.sidebar.caption(
        "Key is held only in this browser session; it is not saved in the campaign library."
    )
else:
    st.sidebar.caption(
        "No key: use the local creative assistant. Add GEMINI_API_KEY to enable Gemini."
    )
st.sidebar.divider()
st.sidebar.markdown(
    "**Site concept only.** Real building projections require the owner’s "
    "permission, approved equipment, and local permits."
)

st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">Spatial advertising · campaign workspace</div>
      <h1>Make the building the <span style="color:#70f3ff">canvas.</span></h1>
      <p>Plan hologram-style advertising concepts for real-world facades.
         One creative agent orchestrates copy, placement guidance, and a
         building-scale visual preview.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

campaigns = _campaign_cards(st.session_state["workspace"])
if "active_campaign" not in st.session_state and campaigns:
    st.session_state["active_campaign"] = campaigns[0]["campaign"]

overview, builder, preview_tab, library = st.tabs(
    ["Overview", "Campaign builder", "Holo preview", "Campaign library"]
)

with overview:
    st.subheader("Studio overview")
    total_campaigns = len(campaigns)
    unique_brands = len({item["brand"] for item in campaigns})
    active_locations = len({item["location"] for item in campaigns})
    metrics = st.columns(4)
    for column, label, value in zip(
        metrics,
        ("Saved concepts", "Brands", "Locations", "Workspace"),
        (
            total_campaigns,
            unique_brands,
            active_locations,
            st.session_state["workspace"],
        ),
    ):
        column.metric(label, value)
    if campaigns:
        st.markdown("### Recent concepts")
        for item in campaigns[:3]:
            with st.container(border=True):
                left, right = st.columns([4, 1])
                left.text(
                    f"{item['brand']} · {item['product']}\n"
                    f"{item['location']} · {item['mode']}"
                )
                if right.button("Preview", key=f"overview-{item['id']}"):
                    st.session_state["active_campaign"] = item["campaign"]
                    st.info("Campaign selected. Open Holo preview to view it.")
    else:
        st.info("No campaigns yet. Start with the campaign builder.")
    st.caption(
        "MVP workspace uses a local SQLite campaign library. Authentication, "
        "team collaboration, billing, and cloud storage are not configured."
    )

with builder:
    st.subheader("Create a hologram campaign")
    st.caption(
        "Describe the offer and site. The agent returns three copy directions, "
        "a readability plan, and a visual mockup."
    )
    with st.form("campaign-brief"):
        col_a, col_b = st.columns(2)
        with col_a:
            brand = st.text_input("Brand name", max_chars=100)
            product = st.text_input("Product or service", max_chars=160)
            audience = st.text_input(
                "Intended audience", placeholder="e.g. commuters and local residents"
            )
            campaign_goal = st.selectbox(
                "Campaign objective",
                [
                    "Build awareness",
                    "Launch a product",
                    "Promote an event",
                    "Drive visits",
                    "Share a public message",
                ],
            )
            tone = st.selectbox(
                "Creative tone",
                ["Modern", "Playful", "Premium", "Welcoming", "Bold", "Calm"],
            )
            offer = st.text_input(
                "Offer or supporting detail (optional)",
                placeholder="Only include substantiated offers or details",
            )
            call_to_action = st.text_input(
                "Call to action", value="Discover more", max_chars=60
            )
        with col_b:
            building_type = st.selectbox(
                "Building type",
                [
                    "Office tower",
                    "Retail facade",
                    "Hotel",
                    "Venue",
                    "Civic building",
                    "Other",
                ],
            )
            location = st.text_input(
                "Site / city", placeholder="e.g. Central District, Singapore"
            )
            viewing_distance_m = st.slider(
                "Typical viewing distance (metres)",
                min_value=5,
                max_value=500,
                value=80,
            )
            ambient_light = st.selectbox(
                "Ambient conditions", ["Daylight", "Dusk", "Night"]
            )
            accent = st.color_picker("Hologram accent color", "#70f3ff")
            building_file = st.file_uploader(
                "Building photo (optional, stays in this app session)",
                type=["jpg", "jpeg", "png", "webp"],
            )
            save_to_library = st.checkbox(
                "Save this concept to the workspace library", value=True
            )
        submitted = st.form_submit_button(
            "✦ Generate campaign concepts", type="primary"
        )

    if submitted:
        try:
            image_bytes = (
                building_file.getvalue() if building_file is not None else None
            )
            if image_bytes is not None and len(image_bytes) > MAX_BUILDING_IMAGE_BYTES:
                raise CampaignError("Building image must be 5 MiB or smaller.")
            if image_bytes is not None:
                _validate_building_image(image_bytes, building_file.type)
            brief = CampaignBrief(
                workspace=st.session_state["workspace"],
                brand=brand,
                product=product,
                audience=audience,
                campaign_goal=campaign_goal,
                tone=tone,
                offer=offer,
                call_to_action=call_to_action,
                building_type=building_type,
                location=location,
                viewing_distance_m=viewing_distance_m,
                ambient_light=ambient_light,
            )
            campaign = run_campaign_agent(brief, api_key=effective_api_key or None)
            st.session_state["active_campaign"] = campaign
            st.session_state["building_image"] = image_bytes
            st.session_state["building_image_type"] = (
                building_file.type if building_file is not None else "image/jpeg"
            )
            st.session_state["accent"] = accent
            if save_to_library:
                campaign_id = save_campaign(DATABASE_PATH, campaign)
                st.success(
                    f"Generated and saved concept #{campaign_id} using {campaign['mode']}."
                )
            else:
                st.success(f"Generated concept using {campaign['mode']}.")
        except CampaignError as error:
            st.error(str(error))
        except (OSError, sqlite3.Error) as error:
            st.error(f"Campaign storage or image processing failed: {error}")

with preview_tab:
    campaign = st.session_state.get("active_campaign")
    if not campaign:
        st.info("Generate or select a campaign to see the building-scale concept.")
    else:
        st.subheader("Hologram concept preview")
        st.text(f"{campaign['brief']['brand']} · {campaign['brief']['product']}")
        variants = campaign["creative"]["variants"]
        selected_variant = st.radio(
            "Creative direction",
            options=range(len(variants)),
            format_func=lambda index: (
                f"Direction {index + 1}: {variants[index]['headline']}"
            ),
            horizontal=True,
        )
        image_bytes = st.session_state.get("building_image")
        image_type = st.session_state.get("building_image_type", "image/jpeg")
        accent = st.session_state.get("accent", "#70f3ff")
        st.iframe(
            _projection_preview(
                campaign,
                selected_variant,
                building_image=image_bytes,
                image_type=image_type,
                accent=accent,
            ),
            height=450,
            alt="Hologram-style building advertisement concept preview",
        )
        left, right = st.columns([3, 2])
        with left:
            st.markdown("### Creative strategy")
            st.text(campaign["creative"]["strategy"])
            st.markdown("### Agent run")
            for step in campaign["agent_trace"]:
                st.markdown(f"- {step}")
        with right:
            st.markdown("### Placement notes")
            for title, detail in campaign["placement"].items():
                st.markdown(f"**{title.title()}**")
                st.text(detail)
        st.warning(
            "This is a graphic concept simulation, not a physical hologram, "
            "projection mapping plan, or proof of visibility. Validate equipment, "
            "brightness, permissions, and sightlines on site."
        )
        st.download_button(
            "Download campaign brief (JSON)",
            data=json.dumps(campaign, ensure_ascii=False, indent=2),
            file_name="hologram-campaign.json",
            mime="application/json",
        )

with library:
    st.subheader(f"{st.session_state['workspace']} · campaign library")
    campaigns = _campaign_cards(st.session_state["workspace"])
    if not campaigns:
        st.info("Saved campaign concepts will appear here.")
    else:
        for item in campaigns:
            with st.container(border=True):
                left, middle, right = st.columns([4, 2, 1])
                left.text(
                    f"{item['brand']} · {item['product']}\n"
                    f"{item['location']} · {item['mode']}"
                )
                middle.caption(item["created_at"][:19].replace("T", " "))
                if right.button("Open", key=f"open-{item['id']}"):
                    st.session_state["active_campaign"] = item["campaign"]
                    st.session_state.pop("building_image", None)
                    st.info("Selected. Open Holo preview to inspect the concept.")
                if st.button("Delete", key=f"delete-{item['id']}"):
                    try:
                        if delete_campaign(
                            DATABASE_PATH, item["id"], st.session_state["workspace"]
                        ):
                            st.rerun()
                    except (OSError, sqlite3.Error) as error:
                        st.error(f"Could not delete campaign: {error}")
