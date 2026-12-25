#!/usr/bin/env python3
"""Generate skills.json + skills/<id>/SKILL.md + stats.json from the exact
300-skill list Ahyan provided on 2026-12-25. Stdlib only."""
import json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent

CATEGORIES = [
    (1, "Video Editing & Production", [
        "Video Editing","Video Cutting & Trimming","Video Rendering","Video Encoding & Decoding",
        "Video Transcoding","Video Compression","Video Stabilization","Video Enhancement",
        "Video Upscaling","Video Color Correction","Video Color Grading","Visual Effects (VFX)",
        "Motion Graphics","Motion Tracking","Keyframe Animation","Video Compositing",
        "Green Screen Removal","Background Removal","Auto Subtitles","Subtitle Generation",
        "Subtitle Translation","Audio Synchronization","Noise Reduction","Scene Detection",
        "Transition Effects","Speed Ramping","Slow Motion","Text Animation",
        "Thumbnail Generation","Automated Video Editing"]),
    (2, "Coding & Software Development", [
        "Code Generation","Code Completion","Code Explanation","Code Review","Code Debugging",
        "Bug Detection","Bug Fixing","Code Refactoring","Code Optimization","Algorithm Design",
        "Data Structure Design","Programming Language Translation","Unit Testing","Integration Testing",
        "Automated Testing","API Development","API Integration","Backend Development",
        "Frontend Development","Full-Stack Development","Database Programming","SQL Development",
        "Security Code Analysis","Git Integration","CI/CD Pipeline Development","Build Automation",
        "Deployment Automation","Documentation Generation","Dependency Management","Software Architecture"]),
    (3, "Web & App Development", [
        "Website Development","Web Application Development","Frontend Development","Backend Development",
        "Full-Stack Development","Responsive Web Design","UI Design","UX Design",
        "Landing Page Development","E-commerce Development","Dashboard Development","Admin Panel Development",
        "REST API Development","GraphQL API Development","WebSocket Integration","Database Integration",
        "Authentication System","Payment Gateway Integration","Android App Development","iOS App Development",
        "Cross-Platform App Development","Flutter Development","React Native Development",
        "Progressive Web App Development","Firebase Integration","Supabase Integration",
        "Third-Party API Integration","App Testing","App Security","Website Performance Optimization"]),
    (4, "Writing & Content Creation", [
        "Article Writing","Blog Writing","Creative Writing","Technical Writing","SEO Writing",
        "Copywriting","Ad Copywriting","Product Description Writing","Email Writing","Social Media Writing",
        "Video Script Writing","Story Writing","Dialogue Writing","Speech Writing","Report Writing",
        "Documentation Writing","Summarization","Text Rewriting","Text Paraphrasing","Grammar Correction",
        "Proofreading","Language Translation","Localization","Transcription","Content Planning",
        "Headline Generation","Storytelling","Brand Voice Development","Fact Checking","Prompt Optimization"]),
    (5, "Thinking, Reasoning & Problem Solving", [
        "Logical Reasoning","Critical Thinking","Analytical Thinking","Mathematical Reasoning",
        "Scientific Reasoning","Deductive Reasoning","Inductive Reasoning","Causal Reasoning",
        "Multi-Step Reasoning","Decision Making","Strategic Thinking","Creative Thinking",
        "Systems Thinking","First-Principles Thinking","Pattern Recognition","Root Cause Analysis",
        "Complex Problem Solving","Task Planning","Project Planning","Risk Assessment",
        "Scenario Analysis","Cost-Benefit Analysis","Prioritization","Forecasting","Evidence Evaluation",
        "Argument Analysis","Contradiction Detection","Answer Verification","Knowledge Synthesis",
        "Adaptive Planning"]),
    (6, "Image & Graphic Design", [
        "Image Generation","Image Editing","Image Enhancement","Image Upscaling","Image Restoration",
        "Image Inpainting","Image Outpainting","Background Removal","Object Removal","Object Replacement",
        "Image Recognition","Image Captioning","OCR","Photo Retouching","Portrait Editing",
        "Product Photo Editing","Image Compositing","Color Correction","Image Denoising","Logo Design",
        "Brand Identity Design","Graphic Design","Poster Design","Banner Design","Thumbnail Design",
        "Infographic Design","UI Design","Icon Design","Illustration","Advertisement Design"]),
    (7, "Audio, Music & Voice Production", [
        "Audio Editing","Audio Mixing","Audio Mastering","Audio Enhancement","Audio Noise Reduction",
        "Audio Separation","Vocal Isolation","Audio Compression","Speech Recognition","Speech-to-Text",
        "Text-to-Speech","Voice Generation","Voice Activity Detection","Speaker Diarization",
        "Audio Transcription","Audio Translation","Voice Enhancement","Voiceover Generation",
        "Podcast Production","Music Generation","Music Composition","Music Arrangement","Melody Generation",
        "Beat Generation","Sound Design","Sound Effects Generation","Background Music Generation",
        "Music Transcription","MIDI Generation","Audio Quality Analysis"]),
    (8, "Research, Knowledge & Data Analysis", [
        "Web Research","Deep Research","Academic Research","Market Research","Competitor Research",
        "Information Retrieval","Knowledge Retrieval","Knowledge Graph Creation","Semantic Search",
        "Vector Search","Document Search","Source Verification","Fact Checking","Data Collection",
        "Data Extraction","Data Cleaning","Data Processing","Data Transformation","Data Validation",
        "Data Integration","Data Analysis","Statistical Analysis","Predictive Analytics","Trend Analysis",
        "Sentiment Analysis","Data Visualization","Chart Generation","Report Generation","PDF Analysis",
        "Anomaly Detection"]),
    (9, "AI Agents & Automation", [
        "AI Agent Development","Autonomous Agent Development","Multi-Agent Systems","Agent Orchestration",
        "Agent Collaboration","Agent Communication","Agent Planning","Agent Memory Management",
        "Agent Reasoning","Agent Tool Calling","Agent Workflow Management","Agent Task Execution",
        "Agent Monitoring","Agent Evaluation","Agent Debugging","Agent Routing","Agent Delegation",
        "Context Management","State Management","Skill Discovery","Skill Registry Management",
        "Skill Installation","Skill Dependency Resolution","Skill Compatibility Checking","Skill Testing",
        "Tool Discovery","Tool Integration","Workflow Automation","Browser Automation","Task Queue Management"]),
    (10, "Business, Marketing & Productivity", [
        "Business Strategy","Business Planning","Business Analysis","Market Analysis","Competitor Analysis",
        "Customer Research","Customer Segmentation","Lead Generation","Sales Strategy","Sales Automation",
        "Digital Marketing","Content Marketing","Social Media Marketing","Email Marketing",
        "Affiliate Marketing","Influencer Marketing","Search Engine Optimization","Keyword Research",
        "Backlink Analysis","Advertisement Campaign Planning","Ad Copy Generation","Ad Creative Generation",
        "Ad Performance Analysis","Conversion Rate Optimization","Brand Strategy","E-commerce Management",
        "Product Listing Creation","Sales Forecasting","Project Management","Task Management"]),
]

# Honest per-category workflow guidance (playbook, not a capability claim).
CATEGORY_GUIDE = {
    1: ("a video task needs editing, cutting, effects, subtitles, or rendering",
        ["Confirm source file, target platform, aspect ratio, duration, and language first.",
         "Work on a copy; keep the original untouched.",
         "Edit/render with available local tools (e.g. ffmpeg) or media tools; verify output by extracting frames and checking duration/resolution.",
         "Check audio sync, subtitle spelling, and that no text is cut off at phone width.",
         "Deliver the file and state format, size, and anything unverified (e.g. audio Muse cannot hear)."]),
    2: ("a coding task needs writing, reviewing, debugging, testing, or shipping software",
        ["Read the existing code and reproduce/confirm the problem before changing anything.",
         "Make the smallest correct change; match existing style and dependencies.",
         "Run tests/build/lint that exist; add a test when the change is non-trivial.",
         "Verify the actual behaviour end-to-end, not just that code compiles.",
         "Report what changed, what was tested, and any remaining risk."]),
    3: ("a website or app needs building, fixing, or improving",
        ["Confirm audience, pages/features, phone + desktop behaviour, and where it will be hosted.",
         "Build mobile-first, fast, and accessible; reuse existing stack/conventions.",
         "Verify live at phone and desktop width, logged in and out where relevant.",
         "Check forms, links, and error states end-to-end before calling it done.",
         "Report the live URL/path and anything not yet verified."]),
    4: ("writing, editing, translation, or content planning is needed",
        ["Confirm audience, language (Bangla/English), tone, length, and purpose first.",
         "Draft in the requested voice; keep facts sourced and do not invent claims, prices, or results.",
         "Proofread for grammar, flow, and exact names/numbers copied from source.",
         "Match platform rules (no spam, no fake reviews/engagement, disclose where required).",
         "Deliver clean copy ready to paste/post, with title/options if useful."]),
    5: ("a decision, plan, or hard problem needs structured thinking",
        ["State the goal, constraints, and what a good answer must satisfy.",
         "Break the problem into parts; separate facts, assumptions, and unknowns.",
         "Compare options with honest pros/cons, cost, risk, and reversibility.",
         "Check the conclusion against the evidence; flag contradictions.",
         "Give a clear recommendation plus the next concrete step."]),
    6: ("an image or design asset needs creating or editing",
        ["Confirm size, platform, text that must appear, and brand colours/logo first.",
         "Use image/design tools available; keep text minimal and readable at phone size.",
         "Inspect the rendered result visually; fix spelling, cropping, and contrast.",
         "Export in the right format/size; keep an editable source when possible.",
         "Deliver the file and note any part that could not be verified."]),
    7: ("audio, music, voice, or a beat/BGM needs making or editing",
        ["Confirm purpose, duration, tempo/style, language, and delivery format first.",
         "Use available audio tools (ffmpeg, TTS, music generation) honestly; do not copy someone else's audio as your own work.",
         "Check levels, clipping, silence gaps, and that voice reaches the final words.",
         "Muse cannot hear the result — label demos as unverified by ear and let Ahyan judge.",
         "Deliver the audio file with duration/format; revise from his feedback, not by guessing repeatedly."]),
    8: ("research, fact-checking, or data analysis is needed",
        ["Define the exact question and what evidence would answer it.",
         "Prefer primary/official sources; cross-check important claims.",
         "Separate verified facts from estimates; cite sources and dates.",
         "Clean/validate data before analysing; show method so results can be checked.",
         "Summarise findings with limits and what remains unknown."]),
    9: ("an agent, automation, or skill workflow needs designing or running",
        ["Define the goal, inputs, tools allowed, and stop conditions before automating.",
         "Keep the workflow observable: log steps, counts, and failures; skip blocked items fast.",
         "Never automate spam, fake engagement, credential misuse, or rule-breaking.",
         "Verify results from tool output, not from the plan; report partial progress honestly.",
         "Leave state (logs/watermarks) where the next run can resume safely."]),
    10: ("business, marketing, sales, or productivity work is needed",
        ["Confirm offer, audience, budget (often zero), channel rules, and approval needed first.",
         "Use only legitimate, disclosed promotion; no spam, fake reviews, or ranking/income guarantees.",
         "Get Ahyan's approval on exact outreach/buyer text before sending.",
         "Track results with real counts/links; report live vs pending honestly.",
         "Recommend the next step based on evidence, not hype."]),
}

def slugify(name):
    s = name.lower().replace("&", "and")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s

def main():
    skills = []
    n = 0
    for cat_num, cat_name, names in CATEGORIES:
        assert len(names) == 30, (cat_num, len(names))
        for name in names:
            n += 1
            sid = f"{n:03d}-{slugify(name)}"
            skills.append({
                "id": sid,
                "number": n,
                "name": name,
                "category_number": cat_num,
                "category": cat_name,
                "keywords": sorted(set(re.findall(r"[a-z0-9]+", (name + " " + cat_name).lower()))),
            })
    assert n == 300, n
    (ROOT / "skills.json").write_text(json.dumps(
        {"title": "Muse AI — 300 Core Skills", "total": 300, "categories": 10,
         "source": "List provided by Ahyan, 2026-12-25", "skills": skills},
        indent=1, ensure_ascii=False) + "\n")

    skills_dir = ROOT / "skills"
    if skills_dir.exists():
        shutil.rmtree(skills_dir)
    for s in skills:
        when, steps = CATEGORY_GUIDE[s["category_number"]]
        d = skills_dir / s["id"]
        d.mkdir(parents=True)
        desc = (f"{s['name']} playbook (Skill #{s['number']} of 300, "
                f"Category {s['category_number']:02d}: {s['category']}). "
                f"Use when {when}, specifically for {s['name'].lower()} work.")
        body = [f"---\nname: {s['id']}\ndescription: {desc}\n---\n",
                f"# {s['number']}. {s['name']}\n",
                f"Category {s['category_number']:02d}: {s['category']} · Catalog id: `{s['id']}`\n",
                "## When to use\n",
                f"Install and follow this playbook when {when} — in particular when the task is "
                f"about **{s['name'].lower()}**. Uninstall it when the task is done so the active "
                "skill set stays small and relevant.\n",
                "## Workflow\n"]
        body += [f"{i}. {step}" for i, step in enumerate(steps, 1)]
        body += ["\n## Honest limits\n",
                 "This is a playbook/catalog entry, not a new ability by itself. What Muse can "
                 "actually do depends on its available tools, connectors, accounts, and Ahyan's "
                 "approvals. If a needed tool/account is missing, say so plainly and offer the "
                 "closest safe alternative instead of faking the result.\n"]
        (d / "SKILL.md").write_text("\n".join(body))
    # Embed catalog into index.html so the dashboard also works from file://
    index = ROOT / "index.html"
    if index.exists():
        html = index.read_text()
        data = json.dumps({"skills": skills}, ensure_ascii=False)
        html2 = re.sub(r"const EMBEDDED = .*?;\n",
                       "const EMBEDDED = " + data + ";\n", html, count=1, flags=re.S)
        index.write_text(html2)
        print("Embedded catalog into index.html")
    print(f"Wrote skills.json + {len(skills)} SKILL.md files")

if __name__ == "__main__":
    main()
