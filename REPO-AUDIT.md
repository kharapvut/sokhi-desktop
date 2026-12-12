# 🔍 Desktop Sokhi v2.2 — GitHub রিপো অডিট (worker-D)

> যাচাই: ১২ ডিসেম্বর ২০২৬, web search / search-result পেজের তথ্য দিয়ে।
> অনুমান নয় — URL গুলো search result থেকে verbatim নেওয়া। যেখানে নামে
> একাধিক রিপো আছে বা লাইসেন্স পেজ-স্নিপেটে পাওয়া যায়নি, সেখানে স্পষ্ট
> করে "দ্ব্যর্থক / যাচাই হয়নি" লেখা আছে। অন্যের কোড কপি করা হয়নি —
> শুধু তথ্য ও লিংক, কৃতিত্বসহ। Sokhi-র কোড নিজের লেখা, ধারণা থেকে শেখা।

সূত্রের নামগুলো: Monir-এর শেয়ার করা রিল থেকে, ১২ ডিসেম্বর ২০২৬ নোট
(`REPOS-LIBRARY.md` দেখো — সেখানে Sokhi-তে কী বানানো হয়েছে তার তালিকা আছে)।

Desktop Sokhi (তুলনার ভিত্তি, v2.2): এক ফাইলের Python Windows app,
Gemini brain, Bangla voice, brain.md নিয়ম-ফাইল, RAG-lite নোট খোঁজা,
টিম বোর্ড, Telegram রিমোট, n8n bridge, রিপো লাইব্রেরি; পাঠানো/মোছা/
কোড চালানোতে মালিকের অনুমতি বাধ্যতামূলক।

---

## সারসংক্ষেপ টেবিল

| # | নোটের নাম | যাচাই অবস্থা | আসল repo (owner/name) | লাইসেন্স | মূল শক্তি |
|---|---|---|---|---|---|
| 1 | Browser Use | ✅ যাচাই হয়েছে | browser-use/browser-use | MIT (README-তে বলা) | আসল ব্রাউজার চালানো এজেন্ট |
| 2 | Agent Memory | ⚠️ দ্ব্যর্থক — সম্ভাব্য প্রার্থী আছে | rohitg00/agentmemory (সবচেয়ে পরিচিত) | Apache-2.0 | coding agent-এর স্থায়ী স্মৃতি |
| 3 | Scientific Agent Skills | ✅ যাচাই হয়েছে | K-Dense-AI/scientific-agent-skills | MIT | ১৭৭টি বিজ্ঞান-গবেষণা স্কিল |
| 4 | Diagram Design | ✅ যাচাই হয়েছে (লাইসেন্স স্নিপেটে নেই) | cathrynlavery/diagram-design | যাচাই হয়নি (স্নিপেটে পাওয়া যায়নি) | HTML+SVG ডায়াগ্রাম স্কিল |
| 5 | Anthropic Cybersecurity Skills | ✅ যাচাই হয়েছে (Anthropic-এর নয়!) | mukul975/Anthropic-Cybersecurity-Skills | Apache-2.0 | ৮১৮টি সাইবার-সিকিউরিটি স্কিল |
| 6 | Awesome Harness Engineering | ⚠️ দ্ব্যর্থক — একই নামে একাধিক | ai-boost/… ও walkinglabs/… দুটোই বড় | walkinglabs: CC0-1.0; ai-boost: স্নিপেটে নেই | harness engineering রিসোর্স-তালিকা |
| 7 | OpenViking | ✅ যাচাই হয়েছে | volcengine/OpenViking | AGPL-3.0 | context database (memory+RAG+skills) |
| 8 | Claude AI Developer Team (৬৪/২৬১ দাবি) | ✅ যাচাই হয়েছে — দাবি পুরনো সংখ্যা | affaan-m/ECC (আগের নাম everything-claude-code) | MIT | agents/skills/hooks-এর বিশাল প্যাক |

---

## ১. Browser Use ✅

- **আসল repo:** `browser-use/browser-use`
- **URL (verbatim):** https://github.com/browser-use/browser-use?utm_source=aitrustlist.com
- **লাইসেন্স:** MIT (README: "MIT licensed")
- **কী করে:** AI agent-এর জন্য stealth browser infrastructure; কাজ দিলে
  মডেল আসল ব্রাউজারে Python লিখে (persistent REPL + Chrome DevTools
  Protocol) কাজটা করে। Cloud / CLI / Python library — তিন পথ।
- **ভাষা/stack:** Python ও TypeScript; CDP; যেকোনো LLM-এ চলে।
- **Activity ইঙ্গিত:** search-এ "Last Updated: 5 days ago", stars 123,195,
  commits 11,162, তৈরি 2024-10-31 — খুবই সক্রিয়।
- **Sokhi-র সাথে তুলনা:** ওদের শক্তি = আসল ব্রাউজার নিজে চালানো
  (ক্লিক/ফরম/লগইন সেশন)। Sokhi v2.2-তে আছে শুধু নিরাপদ পরিকল্পনা/খসড়া,
  পাঠাতে অনুমতি লাগে — আসল ব্রাউজার চালানো **নেই** (ইচ্ছাকৃত, নিরাপত্তা)।
  নেওয়া হলো ধারণা: "খোঁজা/খোলার পরিকল্পনা + ফরম খসড়া"। ভবিষ্যতে
  Browser Use-এর মতো CDP-পথ নিলে MIT লাইসেন্সে কৃতিত্ব দিয়ে ব্যবহার
  সম্ভব, তবে cloud/stealth অংশ Sokhi-র ফ্রি-লোকাল নীতির বাইরে।

## ২. Agent Memory ⚠️ দ্ব্যর্থক

নামটা generic — একই/কাছাকাছি নামে অনেক রিপো আছে, রিলে কোনটা ছিল
নিশ্চিত বলা যায় না। সবচেয়ে পরিচিত প্রার্থী:

- **সম্ভাব্য repo:** `rohitg00/agentmemory` (Rohit Ghumare)
- **URL (verbatim):** https://github.com/rohitg00/agentmemory
- **লাইসেন্স:** Apache-2.0 (একাধিক তালিকা-সাইটে GitHub API থেকে নেওয়া)
- **কী করে:** coding agent-দের (Claude Code, Cursor, Codex, Gemini CLI…)
  session-জুড়ে স্থায়ী স্মৃতি — hooks/MCP/REST দিয়ে ধরা, সংকুচিত করে
  খোঁজার মতো রাখা, পরের session-এ প্রসঙ্গ ঢুকিয়ে দেওয়া। Confidence
  scoring, lifecycle, knowledge graph, hybrid search।
- **ভাষা/stack:** TypeScript / Node.js 20+, লোকাল সার্ভার (localhost)।
- **Activity ইঙ্গিত:** ~30.9k stars, search-এ "Last Updated: 5 days ago"।
- **অন্য প্রার্থী (একই নাম):** `agent-memory-lab/agent-memory`
  (https://github.com/agent-memory-lab/agent-memory — Python+SQLite,
  alpha v0.1.2, evidence-ভিত্তিক স্মৃতি), `openJiuwen-ai/agent-memory`
  (https://github.com/openJiuwen-ai/agent-memory — Python, MCP+SDK)।
  কোনটা রিলেরটা — **যাচাই হয়নি**।
- **Sokhi-র সাথে তুলনা:** ওদের শক্তি = স্বয়ংক্রিয় ধরা+খোঁজা+আত্মবিশ্বাস-স্কোর
  সহ স্মৃতি, একাধিক agent-এ ভাগ করা। Sokhi-তে আছে brain.md (মানুষের
  লেখা নিয়ম) + RAG-lite নোট খোঁজা + v2.2 স্মৃতির স্তর — হালকা, স্বচ্ছ,
  কিন্তু স্বয়ংক্রিয় session-ধরা / confidence / graph **নেই**।
  নেওয়া হলো ধারণা: স্তরে স্তরে স্মৃতি দেখা।

## ৩. Scientific Agent Skills ✅

- **আসল repo:** `K-Dense-AI/scientific-agent-skills`
- **URL (verbatim):** https://github.com/K-Dense-AI/scientific-agent-skills
- **লাইসেন্স:** MIT
- **কী করে:** যেকোনো AI agent-কে "AI Scientist" বানানোর স্কিল-লাইব্রেরি —
  README অনুযায়ী ১৭৭টি validated স্কিল + ১০০+ scientific database
  (biology, chemistry, medicine, drug discovery); open Agent Skills
  standard, Cursor/Claude Code/Codex ইত্যাদিতে চলে। arXiv পেপারও আছে
  (arXiv:2609.00065, সেখানে ১৬৩ স্কিলের কথা — সংখ্যা বেড়েছে)।
- **ভাষা/stack:** মূলত SKILL.md প্যাক (Markdown + স্ক্রিপ্ট), plugin.json।
- **Activity ইঙ্গিত:** তৈরি 2025-10-19; README-তে v2.72.0 পর্যন্ত
  "What's new" — সক্রিয়। (পেপার অনুযায়ী 2026-08-29-এ 37,905 stars।)
- **Sokhi-র সাথে তুলনা:** ওদের শক্তি = গভীর ডোমেইন-স্কিল + আসল database
  সংযোগ। Sokhi-তে আছে শুধু গবেষণা মোড (সূত্রের নামসহ সারাংশ, সূত্র ছাড়া
  দাবি নয়) — বিজ্ঞান-database বা ১৭৭ স্কিল **নেই**, দরকারও নেই (Sokhi
  পড়াশোনা/ল্যাপটপ সহকারী)। নেওয়া হলো ধারণা: সূত্র-বাধ্যতামূলক গবেষণা।

## ৪. Diagram Design ✅ (লাইসেন্স যাচাই হয়নি)

- **আসল repo:** `cathrynlavery/diagram-design` (Cathryn Lavery)
- **URL (verbatim):** https://github.com/cathrynlavery/diagram-design
- **লাইসেন্স:** **যাচাই হয়নি** — search স্নিপেটে লাইসেন্সের উল্লেখ পাওয়া
  যায়নি; ব্যবহারের আগে repo-র LICENSE দেখতে হবে।
- **কী করে:** agent skill যা ডায়াগ্রাম আঁকে একটাই self-contained
  HTML+SVG ফাইলে, নিজের brand-এ; README অনুযায়ী ৫৪ ধরনের ডায়াগ্রাম,
  "No shadows. No Mermaid slop."
- **ভাষা/stack:** HTML/SVG + SKILL.md; `npx skills add` দিয়ে ইনস্টল।
- **Activity ইঙ্গিত:** তৈরি 2026-04-16, "Last Updated: 2 days ago"।
- **Sokhi-র সাথে তুলনা:** ওদের শক্তি = editorial মানের ছবি-ডায়াগ্রাম,
  brand মেলানো। Sokhi v2.2-তে আছে Mermaid লেখা + ধাপ-ছবি চ্যাটে —
  হালকা, কিন্তু HTML+SVG সৌন্দর্য/৫৪ ধরন **নেই**। নেওয়া হলো ধারণা:
  কাজকে ধাপ-ডায়াগ্রামে দেখানো। (মজার: ওরা Mermaid-কে "slop" বলে,
  Sokhi ঠিক সেটাই ব্যবহার করে — সরলতার জন্য সচেতন পছন্দ।)

## ৫. Anthropic Cybersecurity Skills ✅ — তবে Anthropic-এর নয়

- **আসল repo:** `mukul975/Anthropic-Cybersecurity-Skills`
- **URL (verbatim):** https://github.com/mukul975/Anthropic-Cybersecurity-Skills
- **লাইসেন্স:** Apache-2.0
- **কী করে:** README অনুযায়ী ৮১৮টি structured cybersecurity স্কিল,
  ৩৪টি domain, ৬টি framework-এ ম্যাপ করা (MITRE ATT&CK, NIST CSF 2.0,
  MITRE ATLAS, D3FEND, NIST AI RMF, MITRE F3); agentskills.io standard।
  ⚠️ README নিজেই বলে: "independent, community-created project.
  Not affiliated with Anthropic PBC." — নাম দেখে Anthropic-এর ভাবা যাবে না।
  Offensive/dual-use কৌশলও আছে — শুধু authorized ব্যবহারের সতর্কতা দেওয়া।
- **ভাষা/stack:** SKILL.md (YAML frontmatter + Markdown) প্যাক।
- **Activity ইঙ্গিত:** তৈরি 2026-02-25; এক তালিকা অনুযায়ী last push
  2026-12-10, ~37.4k stars — সক্রিয়।
- **Sokhi-র সাথে তুলনা:** ওদের শক্তি = বিশাল, framework-ম্যাপ করা নিরাপত্তা
  জ্ঞানভাণ্ডার। Sokhi-তে আছে শুধু নিজের PC-র নিরাপত্তা checklist
  (PIN, backup, আপডেট ঠিকানা, guardian — secret না দেখিয়ে)। Offensive
  স্কিল Sokhi-তে **নেই এবং থাকবে না** — নেওয়া হলো শুধু রক্ষণাত্মক
  checklist-এর ধারণা।

## ৬. Awesome Harness Engineering ⚠️ দ্ব্যর্থক

একই নামে অন্তত তিনটি রিপো; রিলে কোনটা ছিল নিশ্চিত নয়। বড় দুটো:

- **প্রার্থী A:** `ai-boost/awesome-harness-engineering`
  - URL (verbatim): https://github.com/ai-boost/awesome-harness-engineering
  - লাইসেন্স: স্নিপেটে পাওয়া যায়নি — **যাচাই হয়নি**।
  - কী করে: AI agent harness engineering-এর awesome-list — tools,
    patterns, evals, memory, MCP, permissions, observability, orchestration।
  - ভাষা: Python (তালিকা অনুযায়ী), stars 5,345, "Last Updated: 4 days ago"।
- **প্রার্থী B:** `walkinglabs/awesome-harness-engineering`
  - URL (verbatim): https://github.com/walkinglabs/awesome-harness-engineering
  - লাইসেন্স: CC0-1.0 (Creative Commons Zero)
  - কী করে: harness engineering-এর tools ও guides-এর awesome-list;
    context engineering, evaluation, observability, orchestration,
    safe autonomy-তে জোর।
  - Activity: stars 4,883, commits 210, তৈরি 2026-03-29।
- (আরেকটা ছোট: `jiji262/awesome-harness-engineering`, ৫২ stars।)
- **Sokhi-র সাথে তুলনা:** এগুলো কোড নয়, **পড়ার তালিকা** — শক্তি হলো
  কোন pattern কোথায় আছে তার মানচিত্র। Sokhi-তে আছে টিম বোর্ড (v2.1) +
  ধাপ-পরিকল্পনা (v2.2) — নিজের ছোট orchestration। Eval/observability/
  sandbox-এর গভীরতা **নেই**। নেওয়া হলো ধারণা: কাজ ভাগ করে বোর্ডে
  গোছানো; ভবিষ্যতে এই তালিকা থেকে pattern পড়ে শেখা যায় (CC0 হলে
  কৃতিত্বসহ অবাধে)।

## ৭. OpenViking ✅

- **আসল repo:** `volcengine/OpenViking` (Volcengine / ByteDance-ঘরানা)
- **URL (verbatim):** https://github.com/volcengine/OpenViking
- **লাইসেন্স:** AGPL-3.0 ⚠️ (copyleft — কোড নিলে একই লাইসেন্সে ছাড়তে হয়;
  Sokhi-তে কোড নেওয়া হয়নি, শুধু ধারণা)
- **কী করে:** AI agent-এর "context database" — memory, knowledge RAG আর
  skills এক virtual filesystem-এ (`viking://`), agent ফাইলের মতো
  ls/tree/read/grep করে; L0/L1/L2 স্তরে সারাংশ→বিস্তারিত লোড, token বাঁচে;
  session থেকে নিজে নিজে long-term memory বের করে (self-evolving)।
- **ভাষা/stack:** Python প্যাকেজ + server, Rust CLI (ঐচ্ছিক); VLM +
  embedding মডেল লাগে; hosted সার্ভিসও আছে (Volcengine)।
- **Activity ইঙ্গিত:** তৈরি 2026-01-05, crawl ১ দিন আগে — সক্রিয়।
- **Sokhi-র সাথে তুলনা:** ওদের শক্তি = একীভূত context ব্যবস্থা, স্তরভিত্তিক
  লোড, স্বয়ংক্রিয় স্মৃতি-নিষ্কাশন, benchmark দাবি। Sokhi-তে আছে
  context manager (v2.2 — brain/নোট/ডায়েরি/কাজের মধ্যে কোনটা উত্তরে
  যাবে বাছাই) + brain.md + RAG-lite — হালকা ও স্বচ্ছ, কিন্তু server,
  embedding, self-evolving নিষ্কাশন **নেই**। AGPL-এর কারণে কোড ধার
  করা যাবে না (Sokhi-র লাইসেন্স বদলাতে হতো) — ধারণা-শেখাই ঠিক পথ।

## ৮. Claude AI Developer Team repo ✅ — ECC, দাবির সংখ্যা পুরনো

- **আসল repo:** `affaan-m/ECC` (Affaan Mustafa; আগের নাম
  `everything-claude-code`, পুরনো ঠিকানা redirect হয়)
- **URL (verbatim):** https://github.com/affaan-m/ECC
- **লাইসেন্স:** MIT
- **কী করে:** Claude Code (ও Codex/Cursor ইত্যাদি)-এর ওপর বসা agent
  harness প্যাক — বিশেষজ্ঞ agent, স্কিল, command/hook, rules, memory,
  security scanning (AgentShield)। রিলের দাবি "৬৪ AI ডেভেলপার, ২৬১ স্কিল,
  ৮৪ কমান্ড" — একাধিক রিলে একই সংখ্যা দেখা গেছে, অর্থাৎ দাবিটা এই
  রিপোকেই নির্দেশ করে; তবে বর্তমান README অনুযায়ী সংখ্যা বেড়ে
  **৭২ agents, ৩২৮ skills, ৯৯ command shims** — রিলের সংখ্যা পুরনো।
  "Anthropic hackathon winner" দাবিটাও রিল/নিবন্ধে আছে, repo পেজ থেকে
  আলাদাভাবে যাচাই করা হয়নি।
- **ভাষা/stack:** মূলত Markdown/config প্যাক + npm (`ecc-universal`);
  Claude Code plugin (`ecc@ecc`)।
- **Activity ইঙ্গিত:** তৈরি 2026-01-18, "Last Updated: 2 days ago",
  releases 19 — খুব সক্রিয়। ⚠️ README-র সতর্কতা: শুধু অফিসিয়াল
  চ্যানেল থেকে ইনস্টল করতে হবে, mirror-এ malware থাকতে পারে।
- **Sokhi-র সাথে তুলনা:** ওদের শক্তি = শত শত তৈরি agent/skill, hook,
  rules, memory, security — এক ইনস্টলে পুরো টিম। Sokhi-তে আছে ছোট
  ডেভেলপার টিম ক্যাটালগ (v2.2 — গবেষক, লেখক, কোডার, যাচাইকারী,
  নিরাপত্তা, ডিজাইনার; কোডার শুধু খসড়া, চালাতে অনুমতি লাগে) + টিম
  বোর্ড। ৩২৮ স্কিলের ভাণ্ডার **নেই** — Sokhi একজনের ল্যাপটপ-সহকারী,
  Gemini brain + Bangla voice-ই তার আলাদা শক্তি, যা ECC-তে নেই।
  নেওয়া হলো ধারণা: ভূমিকা-ভাগ করা টিম। MIT হলেও কোড কপি করা হয়নি।

---

## শেষ কথা — Sokhi কোথায় এগিয়ে, কোথায় পিছিয়ে

- **Sokhi-র নিজের শক্তি (এই ৮টার কারো নেই একসাথে):** Bangla voice,
  এক ফাইলের Windows app, ফ্রি/লোকাল, অনুমতি-গেট (পাঠানো/মোছা/কোডে
  মালিকের হ্যাঁ), Telegram রিমোট, n8n bridge, পড়াশোনা-কেন্দ্রিক।
- **পিছিয়ে যেখানে:** আসল ব্রাউজার চালানো (Browser Use), স্বয়ংক্রিয়
  গভীর স্মৃতি (agentmemory/OpenViking), স্কিলের পরিমাণ (ECC/Scientific/
  Cybersecurity), ডায়াগ্রামের সৌন্দর্য (Diagram Design), eval/observability
  (Harness তালিকা)।
- **লাইসেন্স সতর্কতা:** OpenViking AGPL-3.0 — কোড নেওয়া যাবে না।
  Diagram Design ও ai-boost তালিকার লাইসেন্স যাচাই হয়নি — ব্যবহারের
  আগে দেখতে হবে। বাকিগুলো MIT/Apache-2.0/CC0 — কৃতিত্ব দিয়ে ধারণা
  বা কোড ব্যবহার আইনত সম্ভব, তবু Sokhi-তে এখন পর্যন্ত শুধু ধারণা নেওয়া।
- **নাম-বিভ্রান্তি:** "Anthropic Cybersecurity Skills" Anthropic-এর নয়;
  "Agent Memory" ও "Awesome Harness Engineering" নামে একাধিক রিপো।

কৃতিত্ব: browser-use, rohitg00 (সম্ভাব্য), K-Dense-AI, cathrynlavery,
mukul975, ai-boost / walkinglabs (দ্ব্যর্থক), volcengine, affaan-m —
সবার ধারণার জন্য ধন্যবাদ। Sokhi-র কোড নিজের লেখা।
